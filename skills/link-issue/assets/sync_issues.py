#!/usr/bin/env python3
"""Show the repository's feature status in GitHub Issues and a GitHub Project. One way only.

The repository is the official record. This script reads docs/specs/*/ on main and the open pull
requests, works out what each issue and board card should say, and changes only what differs.

  One issue per feature (docs/specs/NNN-name/), one sub-issue per slice of an accepted plan.
  Status comes from the "Status:" lines on main, plus the state of open PRs:
    a slice is Done when plan.md on main says so, In review while a PR for it is ready for review,
    In progress while that PR is a draft (or plan.md on main says In progress), otherwise To do.
  Quick-lane issues (label "lane: quick") go on the board too, moved by the PRs that fix them.

It owns, and overwrites on every run: the title, the block between the sdlc markers in the body,
the "sdlc:", "stage:" and (when the intent names one) "lane:" labels, open or closed, the sub-issue
links, and every card's Status on the board. It leaves alone: text above the block, comments,
assignees, milestones and other labels.

  sync_issues.py                  apply the changes
  sync_issues.py --dry-run        print what would change, change nothing
  sync_issues.py --check-pr-body  check that $PR_BODY fills in Spec and Slice (CI, on each PR)

Environment:
  GH_TOKEN         token for issues and pull requests (issues: write, pull-requests: read)
  PROJECT_URL      optional: https://github.com/orgs/ORG/projects/N or .../users/USER/projects/N
  PROJECT_TOKEN    token that can write to that project (a GitHub App token or a classic PAT)
  SPECS_DIR        default docs/specs
  GITHUB_REPOSITORY, GITHUB_SERVER_URL   set by GitHub Actions; found with gh when run locally
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

# The board's Status field must have exactly these options.
STATUSES = ["Plan", "Design", "To do", "In progress", "In review", "Done"]
STAGE_STATUS = {"plan": "Plan", "design": "Design", "build": "In progress", "review": "In review", "done": "Done"}
CLOSED_WORDS = {"rejected", "withdrawn", "deferred", "superseded"}

FEATURE_LABEL, SLICE_LABEL, QUICK_LABEL = "sdlc: feature", "sdlc: slice", "lane: quick"
LABEL_COLOURS = {FEATURE_LABEL: "5319e7", SLICE_LABEL: "c5def5", "stage: ": "0e8a16", "lane: ": "fbca04"}
NOTE = ("> **Managed by the repository.** The `sync-issues` workflow rewrites this block, the title, "
        "the labels it owns and whether the issue is open. Change the files instead. Write your own notes above this block.")

BLOCK = re.compile(r"<!-- sdlc:start id=(\S+) -->.*?<!-- sdlc:end -->", re.S)
FEATURE_DIR = re.compile(r"^(\d{3})-")
H1 = re.compile(r"^#\s+(.+?)\s*$", re.M)
STATUS = re.compile(r"^Status:\s*(\S+)", re.M)
LANE = re.compile(r"^Lane:\s*(quick|standard|high-risk)\b", re.M | re.I)
SLICE_HEAD = re.compile(r"^###\s+(S\d+)\b[ \t]*(.*?)[ \t]*$", re.M)
SLICE_STATUS = re.compile(r"^[ \t]*-[ \t]*Status:[ \t]*(.*?)[ \t]*$", re.M)
COMMENT = re.compile(r"<!--.*?-->", re.S)
CLOSING = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)\b", re.I)
THREE_DIGITS = re.compile(r"(?<!\d)(\d{3})(?!\d)")


def pr_field(name: str) -> re.Pattern:
    """A "Name: value" field, alone on its line or beside the other PR template fields."""
    return re.compile(rf"(?:^|[ \t]){name}:[ \t]*(.*?)[ \t]*(?=(?:Spec|Slice|Lane):|$)", re.M | re.I)


SPEC_FIELD, SLICE_FIELD = pr_field("Spec"), pr_field("Slice")


# ---------------------------------------------------------------- reading the repository

@dataclass
class Slice:
    id: str
    title: str
    status: str  # "to do", "in progress" or "done", as plan.md on main says
    pr: int | None = None


@dataclass
class Feature:
    num: str
    folder: str
    title: str
    intent: str = ""  # first word of each file's Status line, lower case; "" when the file is missing
    spec: str = ""
    plan: str = ""
    lane: str = ""
    source_issue: int | None = None
    slices: list[Slice] = field(default_factory=list)


def status_word(text: str) -> str:
    m = STATUS.search(text)
    return m.group(1).lower().rstrip(".,;") if m else ""


def doc_title(text: str, num: str) -> str:
    m = H1.search(text)
    if not m:
        return ""
    title = re.sub(rf"^{num}\s+", "", m.group(1))
    return re.sub(r":\s*(intent|spec|plan)\s*$", "", title, flags=re.I).strip()


def source_issue(text: str, repo: str) -> int | None:
    """The issue in this repository that the intent's Source: line names, if any."""
    m = re.search(r"^Source:(.*)$", text, re.M)
    if not m:
        return None
    url = re.search(r"github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)", m.group(1))
    if url:
        return int(url.group(2)) if url.group(1).lower() == repo.lower() else None
    bare = re.search(r"(?<![\w/])#(\d+)\b", m.group(1))
    return int(bare.group(1)) if bare else None


def parse_slices(plan: str) -> list[Slice]:
    slices, seen = [], set()
    heads = list(SLICE_HEAD.finditer(plan))
    for i, head in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(plan)
        section = re.split(r"^##\s", plan[head.end():end], maxsplit=1, flags=re.M)[0]
        m = SLICE_STATUS.search(section)
        raw = m.group(1).lower() if m else ""
        status = "done" if raw.startswith("done") else "in progress" if raw.startswith("in progress") else "to do"
        pr = re.search(r"#(\d+)", raw) if status == "done" else None
        if head.group(1) in seen:
            warn(f"plan.md names slice {head.group(1)} twice; using the first")
            continue
        seen.add(head.group(1))
        slices.append(Slice(head.group(1), head.group(2) or head.group(1), status, int(pr.group(1)) if pr else None))
    return slices


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def parse_feature(folder: Path, repo: str) -> Feature | None:
    m = FEATURE_DIR.match(folder.name)
    if not m or not folder.is_dir():
        return None
    num = m.group(1)
    intent, spec, plan = (read(folder / f"{name}.md") for name in ("intent", "spec", "plan"))
    if not (intent or spec or plan):
        return None
    title = next((t for t in (doc_title(x, num) for x in (intent, spec, plan)) if t), folder.name[4:].replace("-", " "))
    lane = LANE.search(intent)
    return Feature(
        num=num, folder=folder.as_posix(), title=title,
        intent=status_word(intent), spec=status_word(spec), plan=status_word(plan),
        lane=lane.group(1).lower() if lane else "",
        source_issue=source_issue(intent, repo),
        slices=parse_slices(plan) if status_word(plan) == "accepted" else [],
    )


def read_features(specs: Path, repo: str) -> list[Feature]:
    features, seen = [], {}
    for folder in sorted(specs.iterdir()) if specs.is_dir() else []:
        f = parse_feature(folder, repo)
        if not f:
            continue
        if f.num in seen:
            warn(f"{folder} reuses number {f.num} (also {seen[f.num]}); skipping it")
            continue
        seen[f.num] = folder
        features.append(f)
    return features


# ---------------------------------------------------------------- reading pull requests

@dataclass
class PrRef:
    feature: str | None = None
    slices: list[str] = field(default_factory=list)
    none: bool = False  # "Spec: none": a quick fix, or work outside any feature
    fixes: list[int] = field(default_factory=list)
    has_spec: bool = False
    slice_none: bool = False  # "Slice: none": the PR only changes the intent, spec or plan


def parse_pr(body: str | None) -> PrRef:
    text = COMMENT.sub("", body or "")
    ref = PrRef(fixes=[int(n) for n in CLOSING.findall(text)])
    spec = SPEC_FIELD.search(text)
    if spec and spec.group(1).strip():
        ref.has_spec = True
        value = spec.group(1).strip()
        ref.none = bool(re.fullmatch(r"(none|n/?a|-)\.?", value, re.I))
        num = THREE_DIGITS.search(value)
        ref.feature = None if ref.none or not num else num.group(1)
    sl = SLICE_FIELD.search(text)
    if sl and sl.group(1).strip():
        ref.slices = re.findall(r"\bS\d+\b", sl.group(1))
        ref.slice_none = bool(re.fullmatch(r"(none|n/?a|-)\.?", sl.group(1).strip(), re.I))
    return ref


def check_pr_body(body: str | None, specs: Path) -> list[str]:
    ref = parse_pr(body)
    if not ref.has_spec or not (ref.none or ref.feature):
        return ["Fill in 'Spec:' with the feature folder, such as 003-team-invites, or 'none' for a quick fix."]
    if ref.none:
        return []
    if not ref.slices and not ref.slice_none:
        return [f"Fill in 'Slice:' with the slice of feature {ref.feature} this PR builds, such as S2, "
                "or 'none' if it only changes the intent, spec or plan."]
    folders = [p for p in specs.glob(f"{ref.feature}-*") if p.is_dir()] if specs.is_dir() else []
    if not folders:
        return [f"'Spec:' names feature {ref.feature}, but there is no {specs}/{ref.feature}-* folder."]
    known = {s.id for s in parse_slices(read(folders[0] / "plan.md"))}
    unknown = [s for s in ref.slices if s not in known]
    return [f"'Slice:' names {', '.join(unknown)}, which {folders[0]}/plan.md doesn't have."] if unknown else []


def pr_state(prs: list[dict]) -> str | None:
    """Board status that open PRs give a piece of work, or None when there is no open PR."""
    if not prs:
        return None
    return "In review" if any(not p["draft"] for p in prs) else "In progress"


def index_prs(prs: list[dict]) -> tuple[dict, dict]:
    by_slice, by_issue = {}, {}
    for p in prs:
        ref = parse_pr(p.get("body"))
        entry = {"number": p["number"], "draft": bool(p.get("draft"))}
        if ref.feature:
            for s in ref.slices:
                by_slice.setdefault((ref.feature, s), []).append(entry)
        for n in ref.fixes:
            by_issue.setdefault(n, []).append(entry)
    return by_slice, by_issue


# ---------------------------------------------------------------- what each issue should say

def slice_status(s: Slice, prs: list[dict]) -> str:
    if s.status == "done":
        return "Done"
    return pr_state(prs) or ("In progress" if s.status == "in progress" else "To do")


def feature_stage(f: Feature, slice_statuses: list[str]) -> str | None:
    """plan, design, build, review or done. None when the intent or spec was withdrawn."""
    if f.intent in CLOSED_WORDS or f.spec in CLOSED_WORDS:
        return None
    if f.spec == "implemented":
        return "done"
    if f.plan == "accepted" and slice_statuses and all(s == "Done" for s in slice_statuses):
        return "done"
    if f.spec == "approved":
        left = [s for s in slice_statuses if s != "Done"]
        if f.plan == "accepted" and left and all(s == "In review" for s in left):
            return "review"
        return "build"
    if f.intent == "accepted":
        return "design"
    return "plan"


@dataclass
class Want:
    key: str                    # "003" or "003/S2"
    kind: str                   # "feature" or "slice"
    title: str | None           # None: keep what the issue has
    block: str | None
    labels: set[str]
    owned: tuple[str, ...]      # label names or prefixes this script owns on the issue
    open: bool
    reason: str = "completed"   # state_reason when closed
    status: str | None = None   # board Status; None removes the card
    parent: str | None = None
    adopt: int | None = None


def pr_list(prs: list[dict]) -> str:
    return ", ".join(f"#{p['number']}" + (" (draft)" if p["draft"] else "") for p in prs)


def feature_block(f: Feature, stage: str | None, link) -> str:
    rows = []
    for name, word in (("intent", f.intent), ("spec", f.spec), ("plan", f.plan)):
        path = f"{f.folder}/{name}.md"
        rows.append(f"| [{name}.md]({link(path)}) | {word.capitalize()} |" if word else f"| {name}.md | Not written yet |")
    head = f"**Stage:** {stage or 'withdrawn'}" + (f" · **Lane:** {f.lane}" if f.lane else "")
    tail = "Each slice of the plan is a sub-issue below." if f.slices else "Slices appear as sub-issues once the plan is accepted."
    return "\n".join([f"<!-- sdlc:start id={f.num} -->", NOTE, "", head, "",
                      "| Document | Status |", "|---|---|", *rows, "", tail, "<!-- sdlc:end -->"])


def slice_block(f: Feature, s: Slice, status: str, prs: list[dict], link) -> str:
    parts = [f"**Status:** {status}"]
    if s.status == "done" and s.pr:
        parts.append(f"**Merged in:** #{s.pr}")
    elif prs:
        parts.append(f"**Pull requests:** {pr_list(prs)}")
    parts.append(f"[{s.id} in plan.md]({link(f.folder + '/plan.md')})")
    return "\n".join([f"<!-- sdlc:start id={f.num}/{s.id} -->", NOTE, "", " · ".join(parts), "<!-- sdlc:end -->"])


def build_wants(features: list[Feature], prs_by_slice: dict, link) -> tuple[dict[str, Want], set[str]]:
    """What each managed issue should be, and the features whose slice issues must be left alone."""
    wants, frozen = {}, set()
    for f in features:
        statuses = {s.id: slice_status(s, prs_by_slice.get((f.num, s.id), [])) for s in f.slices}
        stage = feature_stage(f, list(statuses.values()))
        active = stage is not None
        feature_labels = {FEATURE_LABEL} | ({f"stage: {stage}"} if stage else set()) | ({f"lane: {f.lane}"} if f.lane else set())
        wants[f.num] = Want(
            key=f.num, kind="feature", title=f"{f.num} {f.title}", block=feature_block(f, stage, link),
            labels=feature_labels, owned=(FEATURE_LABEL, "stage: ") + (("lane: ",) if f.lane else ()),
            open=active and stage != "done", reason="completed" if active else "not_planned",
            status=STAGE_STATUS[stage] if active else None, adopt=f.source_issue,
        )
        if active and f.plan != "accepted":
            frozen.add(f.num)  # plan not accepted on main yet: don't close slice issues it may bring back
        for s in f.slices:
            prs = prs_by_slice.get((f.num, s.id), [])
            wants[f"{f.num}/{s.id}"] = Want(
                key=f"{f.num}/{s.id}", kind="slice", title=f"{f.num} {s.id} {s.title}",
                block=slice_block(f, s, statuses[s.id], prs, link), labels={SLICE_LABEL}, owned=(SLICE_LABEL,),
                open=active and statuses[s.id] != "Done", reason="completed" if active else "not_planned",
                status=statuses[s.id] if active else None, parent=f.num,
            )
    return wants, frozen


def orphan_want(key: str, frozen: set[str]) -> Want | None:
    """A managed issue whose feature or slice is gone from the repository: close it as not planned."""
    if "/" in key and key.split("/")[0] in frozen:
        return None
    kind = "slice" if "/" in key else "feature"
    return Want(key=key, kind=kind, title=None, block=None, labels=set(), owned=("stage: ",) if kind == "feature" else (),
                open=False, reason="not_planned", status=None, parent=None)


# ---------------------------------------------------------------- comparing with what GitHub has

def label_names(issue: dict) -> set[str]:
    return {(l["name"] if isinstance(l, dict) else l) for l in issue.get("labels", [])}


def merge_body(body: str | None, block: str) -> str:
    body = body or ""
    if BLOCK.search(body):
        return BLOCK.sub(lambda _: block, body, count=1)
    return f"{body.rstrip()}\n\n{block}" if body.strip() else block


def diff_issue(issue: dict, want: Want) -> dict:
    """The PATCH that makes the issue match the repository. Empty when it already does."""
    patch = {}
    if want.title and issue.get("title") != want.title:
        patch["title"] = want.title
    if want.block:
        body = merge_body(issue.get("body"), want.block)
        if body != (issue.get("body") or ""):
            patch["body"] = body
    have = label_names(issue)
    mine = {l for l in have if any(l == o or (o.endswith(" ") and l.startswith(o)) for o in want.owned)}
    labels = (have - mine) | want.labels
    if labels != have:
        patch["labels"] = sorted(labels)
    if want.open and issue.get("state") == "closed":
        patch["state"] = "open"
    elif not want.open and (issue.get("state") == "open" or issue.get("state_reason") != want.reason):
        patch["state"], patch["state_reason"] = "closed", want.reason
    return patch


def index_issues(issues: list[dict]) -> dict[str, dict]:
    """Managed issues by key, found by the marker in their body, or by title when the marker was deleted."""
    by_key, by_title = {}, {}
    for issue in sorted(issues, key=lambda i: i["number"]):
        m = BLOCK.search(issue.get("body") or "")
        labels = label_names(issue)
        if m:
            if m.group(1) in by_key:
                warn(f"#{issue['number']} and #{by_key[m.group(1)]['number']} both claim {m.group(1)}; using the older one")
                continue
            by_key[m.group(1)] = issue
            continue
        title = issue.get("title") or ""
        t = re.match(r"^(\d{3}) (S\d+) ", title) if SLICE_LABEL in labels else re.match(r"^(\d{3}) ", title) if FEATURE_LABEL in labels else None
        if t:
            by_title.setdefault("/".join(t.groups()), issue)
    for key, issue in by_title.items():
        by_key.setdefault(key, issue)
    return by_key


# ---------------------------------------------------------------- talking to GitHub

LOG: list[str] = []


def log(msg: str) -> None:
    print(msg)
    LOG.append(msg)


def warn(msg: str) -> None:
    print(f"warning: {msg}", file=sys.stderr)
    LOG.append(f"warning: {msg}")


class ApiError(Exception):
    pass


class GitHub:
    def __init__(self, repo: str, dry: bool, project_token: str | None = None):
        self.repo, self.dry, self.project_token = repo, dry, project_token

    def api(self, method: str, path: str, body=None, token: str | None = None):
        cmd = ["gh", "api", "-X", method, path, "-H", "Accept: application/vnd.github+json"]
        if body is not None:
            cmd += ["--input", "-"]
        env = dict(os.environ, **({"GH_TOKEN": token} if token else {}))
        r = subprocess.run(cmd, input=json.dumps(body) if body is not None else None,
                           capture_output=True, text=True, env=env)
        if r.returncode:
            raise ApiError(f"{method} {path}: {(r.stderr or r.stdout).strip()}")
        return json.loads(r.stdout) if r.stdout.strip() else None

    def pages(self, path: str) -> list:
        out, page, sep = [], 1, "&" if "?" in path else "?"
        while True:
            batch = self.api("GET", f"{path}{sep}per_page=100&page={page}")
            out += batch
            if len(batch) < 100:
                return out
            page += 1

    def graphql(self, query: str, **variables):
        data = self.api("POST", "graphql", {"query": query, "variables": variables}, token=self.project_token)
        if data.get("errors"):
            raise ApiError(f"GraphQL: {data['errors']}")
        return data["data"]

    def write(self, msg: str, method: str, path: str, body=None):
        log(("would " if self.dry else "") + msg)
        return None if self.dry else self.api(method, path, body)

    # issues
    def issues(self, label: str, state: str = "all", since: str | None = None) -> list[dict]:
        q = f"repos/{self.repo}/issues?state={state}&labels={quote(label)}" + (f"&since={since}" if since else "")
        return [i for i in self.pages(q) if "pull_request" not in i]

    def issue(self, number: int) -> dict | None:
        try:
            i = self.api("GET", f"repos/{self.repo}/issues/{number}")
        except ApiError as e:
            if re.search(r"HTTP (404|410)", str(e)):
                return None
            raise  # a passing failure must not lead to a duplicate issue
        return None if "pull_request" in i else i

    def ensure_labels(self, names: set[str]) -> None:
        have = {l["name"].lower() for l in self.pages(f"repos/{self.repo}/labels")}
        for name in sorted(n for n in names if n.lower() not in have):
            colour = next((c for p, c in LABEL_COLOURS.items() if name == p or name.startswith(p)), "ededed")
            self.write(f"create label '{name}'", "POST", f"repos/{self.repo}/labels", {"name": name, "color": colour})

    def create(self, want: Want) -> dict | None:
        body = {"title": want.title, "body": want.block, "labels": sorted(want.labels)}
        return self.write(f"create issue '{want.title}'", "POST", f"repos/{self.repo}/issues", body)

    def update(self, issue: dict, patch: dict) -> dict:
        self.write(f"update #{issue['number']} ({', '.join(patch)})", "PATCH", f"repos/{self.repo}/issues/{issue['number']}", patch)
        return {**issue, **patch}

    def sub_issue_ids(self, parent: dict) -> set[int]:
        return {i["id"] for i in self.pages(f"repos/{self.repo}/issues/{parent['number']}/sub_issues")}

    def link_sub_issue(self, parent: dict, child: dict) -> None:
        self.write(f"make #{child['number']} a sub-issue of #{parent['number']}", "POST",
                   f"repos/{self.repo}/issues/{parent['number']}/sub_issues",
                   {"sub_issue_id": child["id"], "replace_parent": True})


def parse_project_url(url: str) -> tuple[str, str, int]:
    m = re.match(r"^https://[^/]+/(orgs|users)/([^/]+)/projects/(\d+)", url.strip())
    if not m:
        raise SystemExit(f"PROJECT_URL '{url}' isn't a project address such as https://github.com/orgs/ORG/projects/3")
    return ("organization" if m.group(1) == "orgs" else "user"), m.group(2), int(m.group(3))


class Board:
    def __init__(self, gh: GitHub, url: str):
        kind, login, number = parse_project_url(url)
        self.gh = gh
        q = (f"query($login:String!,$number:Int!){{ {kind}(login:$login){{ projectV2(number:$number){{ id title "
             'field(name:"Status"){ ... on ProjectV2SingleSelectField { id options { id name } } } } } }')
        project = (gh.graphql(q, login=login, number=number).get(kind) or {}).get("projectV2")
        if not project:
            raise SystemExit(f"Can't open the project at {url}. Check PROJECT_URL and that PROJECT_TOKEN can write to it.")
        status = project.get("field") or {}
        self.id, self.field = project["id"], status.get("id")
        self.options = {o["name"]: o["id"] for o in status.get("options", [])}
        missing = [s for s in STATUSES if s not in self.options]
        if not self.field or missing:
            raise SystemExit(f"The project's Status field needs the options {', '.join(STATUSES)}. "
                             f"Missing: {', '.join(missing)}. Add them in the project's settings, spelled exactly.")
        self.items = self._items()

    def _items(self) -> dict[int, tuple[str, str | None]]:
        q = ("query($id:ID!,$after:String){ node(id:$id){ ... on ProjectV2 { items(first:100, after:$after){ "
             "pageInfo{ hasNextPage endCursor } nodes{ id content{ ... on Issue { number repository{ nameWithOwner } } } "
             'fieldValueByName(name:"Status"){ ... on ProjectV2ItemFieldSingleSelectValue { name } } } } } } }')
        items, after = {}, None
        while True:
            page = self.gh.graphql(q, id=self.id, after=after)["node"]["items"]
            for n in page["nodes"]:
                c = n.get("content") or {}
                if c.get("repository", {}).get("nameWithOwner", "").lower() == self.gh.repo.lower():
                    items[c["number"]] = (n["id"], (n.get("fieldValueByName") or {}).get("name"))
            if not page["pageInfo"]["hasNextPage"]:
                return items
            after = page["pageInfo"]["endCursor"]

    def set(self, issue: dict | None, status: str | None, label: str) -> None:
        number = issue.get("number") if issue else None
        current = self.items.get(number) if number else None
        verb = "would " if self.gh.dry else ""
        if status is not None and not (issue and issue.get("node_id")):
            if self.gh.dry and issue is None:
                log(f"would add {label} to the board as '{status}'")
            return  # no issue to put on the board: a closed item that was never created
        if status is None:
            if current:
                log(f"{verb}remove {label} from the board")
                if not self.gh.dry:
                    self.gh.graphql("mutation($p:ID!,$i:ID!){ deleteProjectV2Item(input:{projectId:$p,itemId:$i}){ deletedItemId } }",
                                    p=self.id, i=current[0])
            return
        if current and current[1] == status:
            return
        log(f"{verb}set {label} to '{status}' on the board")
        if self.gh.dry:
            return
        item = current[0] if current else self.gh.graphql(
            "mutation($p:ID!,$c:ID!){ addProjectV2ItemById(input:{projectId:$p,contentId:$c}){ item{ id } } }",
            p=self.id, c=issue["node_id"])["addProjectV2ItemById"]["item"]["id"]
        self.gh.graphql("mutation($p:ID!,$i:ID!,$f:ID!,$o:String!){ updateProjectV2ItemFieldValue(input:"
                        "{projectId:$p,itemId:$i,fieldId:$f,value:{singleSelectOptionId:$o}}){ projectV2Item{ id } } }",
                        p=self.id, i=item, f=self.field, o=self.options[status])


# ---------------------------------------------------------------- the run

def git(*args: str) -> str:
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def sync(dry: bool, gh: GitHub | None = None) -> int:
    repo = gh.repo if gh else os.environ.get("GITHUB_REPOSITORY") or subprocess.run(
        ["gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"],
        capture_output=True, text=True, check=True).stdout.strip()
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    specs = Path(os.environ.get("SPECS_DIR", "docs/specs"))
    project_url, project_token = os.environ.get("PROJECT_URL", "").strip(), os.environ.get("PROJECT_TOKEN", "").strip()
    gh = gh or GitHub(repo, dry, project_token or None)

    def link(path: str) -> str:  # at the last commit that changed the file, so links stay put between runs
        return f"{server}/{repo}/blob/{git('log', '-1', '--format=%H', '--', path) or 'main'}/{path}"

    features = read_features(specs, repo)
    prs = gh.pages(f"repos/{repo}/pulls?state=open")
    by_slice, by_issue = index_prs(prs)
    managed = gh.issues(FEATURE_LABEL) + gh.issues(SLICE_LABEL)
    issues = index_issues(managed)
    if not features and issues:
        raise SystemExit(f"No features found in {specs}, but {len(issues)} managed issues exist. "
                         "Refusing to close them all. Check SPECS_DIR and the checkout.")
    wants, frozen = build_wants(features, by_slice, link)
    for key in sorted(issues.keys() - wants.keys()):
        orphan = orphan_want(key, frozen)
        if orphan:
            wants[key] = orphan

    gh.ensure_labels(set().union(*(w.labels for w in wants.values())) if wants else set())
    board = None
    if project_url:
        if not project_token:
            raise SystemExit("PROJECT_URL is set but PROJECT_TOKEN is empty. See the project board setup in platforms/github.md.")
        board = Board(gh, project_url)
    else:
        log("No PROJECT_URL: updating issues only, not the board.")

    claimed = {i["number"] for i in issues.values()}
    done: dict[str, dict | None] = {}
    for want in sorted(wants.values(), key=lambda w: (w.kind != "feature", w.key)):
        issue = issues.get(want.key)
        if issue is None and want.adopt and want.adopt not in claimed:
            issue = gh.issue(want.adopt)
            if issue:
                log(f"{'would ' if dry else ''}adopt #{issue['number']} as the issue for feature {want.key}")
                claimed.add(issue["number"])
        # A finished slice of an open feature gets an issue too, so the feature's progress counts it
        parent = wants.get(want.parent or "")
        wanted = want.open or (parent is not None and parent.open)
        if issue is None and want.title and wanted:
            issue = gh.create(want)
        if issue is not None:
            patch = diff_issue(issue, want)
            if patch:
                issue = gh.update(issue, patch)
        done[want.key] = issue

    parents: dict[str, set[int]] = {}
    for want in wants.values():
        parent, child = done.get(want.parent or ""), done.get(want.key)
        if not (want.parent and parent and child):
            continue
        if want.parent not in parents:
            parents[want.parent] = gh.sub_issue_ids(parent) if parent.get("id") else set()
        if child.get("id") not in parents[want.parent]:
            gh.link_sub_issue(parent, child)

    if board:
        for want in wants.values():
            issue = done.get(want.key)
            board.set(issue, want.status, f"#{issue['number']}" if issue and issue.get("number") else f"'{want.title}'")
        since = (datetime.now(timezone.utc) - timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for issue in gh.issues(QUICK_LABEL, state="open") + gh.issues(QUICK_LABEL, state="closed", since=since):
            if label_names(issue) & {FEATURE_LABEL, SLICE_LABEL}:
                continue
            if issue["state"] == "open":
                board.set(issue, pr_state(by_issue.get(issue["number"], [])) or "To do", f"#{issue['number']}")
            elif issue["number"] in board.items:
                board.set(issue, "Done" if issue.get("state_reason") != "not_planned" else None, f"#{issue['number']}")

    changes = sum(1 for line in LOG if line.startswith(("would ", "create", "update", "make", "set", "remove", "adopt")))
    log(f"{len(features)} features, {len(issues)} managed issues before this run, {changes} changes"
        + (" planned (dry run, nothing changed)" if dry else ""))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("### Sync issues\n\n" + "\n".join(f"- {line}" for line in LOG) + "\n")
    return 0


def main(argv: list[str]) -> int:
    if "--check-pr-body" in argv:
        problems = check_pr_body(os.environ.get("PR_BODY", ""), Path(os.environ.get("SPECS_DIR", "docs/specs")))
        print("\n".join(problems) or "PR fields OK")
        return 1 if problems else 0
    try:
        return sync(dry="--dry-run" in argv)
    except ApiError as e:
        print(f"GitHub API error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
