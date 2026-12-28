"""Run with: python3 -m unittest test_sync_issues"""
import os
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

import sync_issues as s

INTENT = """# 003 Team invites: intent
Status: {intent}
Source: {source}
Lane: standard, because it touches accounts
"""
SPEC = "# 003 Team invites: spec\nStatus: {spec}\n"
PLAN = """# 003 Team invites: plan
Status: {plan}

## Order of work

### S1 Invite by email
- Files: `src/invites/`
- Status: {s1}

### S2 Accept an invite
- Files: `src/accept.ts`
- Status: {s2}

## Risks
"""


def write_feature(root, intent="accepted", spec="Approved", plan="Accepted by Kai on 2026-12-01",
                  s1="Done (#41)", s2="To do", source="idea", folder="003-team-invites"):
    d = Path(root) / folder
    d.mkdir(parents=True, exist_ok=True)
    (d / "intent.md").write_text(INTENT.format(intent=intent, source=source))
    if spec:
        (d / "spec.md").write_text(SPEC.format(spec=spec))
    if plan:
        (d / "plan.md").write_text(PLAN.format(plan=plan, s1=s1, s2=s2))
    return d


class ParseTest(unittest.TestCase):
    def test_feature(self):
        with tempfile.TemporaryDirectory() as root:
            f = s.parse_feature(write_feature(root, source="https://github.com/acme/app/issues/12"), "acme/app")
        self.assertEqual((f.num, f.title, f.intent, f.spec, f.plan, f.lane, f.source_issue),
                         ("003", "Team invites", "accepted", "approved", "accepted", "standard", 12))
        self.assertEqual([(x.id, x.title, x.status, x.pr) for x in f.slices],
                         [("S1", "Invite by email", "done", 41), ("S2", "Accept an invite", "to do", None)])

    def test_source_in_another_repository_is_ignored(self):
        self.assertIsNone(s.source_issue("Source: https://github.com/other/app/issues/12", "acme/app"))
        self.assertEqual(s.source_issue("Source: #7, from the triage call", "acme/app"), 7)
        self.assertIsNone(s.source_issue("Source: idea / issue link / incident link", "acme/app"))

    def test_no_slices_until_the_plan_is_accepted(self):
        with tempfile.TemporaryDirectory() as root:
            f = s.parse_feature(write_feature(root, plan="Draft / Accepted by ... on ..."), "acme/app")
        self.assertEqual((f.plan, f.slices), ("draft", []))

    def test_pr_fields_on_one_line_or_separate_lines(self):
        one = s.parse_pr("## What and why\nSpec: docs/specs/003-team-invites   Slice: S1, S2   Lane: standard")
        self.assertEqual((one.feature, one.slices), ("003", ["S1", "S2"]))
        many = s.parse_pr("Spec: 003-team-invites <!-- such as 001-x -->\nSlice: S2\nFixes #9")
        self.assertEqual((many.feature, many.slices, many.fixes), ("003", ["S2"], [9]))

    def test_template_hints_are_not_read_as_values(self):
        ref = s.parse_pr("Spec: <!-- feature folder, such as 003-team-invites -->\nSlice: <!-- such as S2 -->")
        self.assertEqual((ref.has_spec, ref.feature, ref.slices), (False, None, []))

    def test_windows_line_endings_from_the_web_editor(self):
        ref = s.parse_pr("Spec: 003-team-invites\r\nSlice: none\r\nLane: standard\r\n")
        self.assertEqual((ref.feature, ref.slice_none), ("003", True))
        self.assertFalse(s.parse_pr("Spec:\r\nSlice:\r\n").has_spec)

    def test_quick_fix(self):
        ref = s.parse_pr("Spec: none\nSlice:\nCloses #15 and resolves #16")
        self.assertEqual((ref.none, ref.feature, ref.fixes), (True, None, [15, 16]))


class CheckPrBodyTest(unittest.TestCase):
    def check(self, body):
        with tempfile.TemporaryDirectory() as root:
            write_feature(root)
            return s.check_pr_body(body, Path(root))

    def test_ok(self):
        self.assertEqual(self.check("Spec: 003-team-invites\nSlice: S2"), [])
        self.assertEqual(self.check("Spec: none\nFixes #4"), [])
        self.assertEqual(self.check("Spec: 003-team-invites\nSlice: none"), [])

    def test_problems(self):
        self.assertIn("Fill in 'Spec:'", self.check("Spec:\nSlice: S2")[0])
        self.assertIn("Fill in 'Slice:'", self.check("Spec: 003-team-invites\nSlice:")[0])
        self.assertIn("doesn't have", self.check("Spec: 003\nSlice: S9")[0])
        self.assertIn("no ", self.check("Spec: 004-other\nSlice: S1")[0])


class StatusTest(unittest.TestCase):
    def feature(self, **kw):
        base = dict(num="003", folder="docs/specs/003-x", title="X", intent="accepted", spec="approved", plan="accepted")
        return s.Feature(**{**base, **kw})

    def test_slice_status(self):
        todo, wip, done = (s.Slice("S1", "t", x) for x in ("to do", "in progress", "done"))
        draft, ready = [{"number": 5, "draft": True}], [{"number": 5, "draft": False}]
        self.assertEqual([s.slice_status(todo, []), s.slice_status(wip, []), s.slice_status(todo, draft),
                          s.slice_status(todo, ready), s.slice_status(done, ready)],
                         ["To do", "In progress", "In progress", "In review", "Done"])

    def test_feature_stage(self):
        self.assertEqual(s.feature_stage(self.feature(intent="draft", spec="", plan=""), []), "plan")
        self.assertEqual(s.feature_stage(self.feature(spec="draft", plan=""), []), "design")
        self.assertEqual(s.feature_stage(self.feature(plan="draft"), []), "build")
        self.assertEqual(s.feature_stage(self.feature(), ["Done", "To do"]), "build")
        self.assertEqual(s.feature_stage(self.feature(), ["Done", "In review"]), "review")
        self.assertEqual(s.feature_stage(self.feature(), ["Done", "Done"]), "done")
        self.assertEqual(s.feature_stage(self.feature(spec="implemented"), []), "done")
        self.assertIsNone(s.feature_stage(self.feature(intent="rejected"), []))


class DiffTest(unittest.TestCase):
    def want(self, **kw):
        base = dict(key="003", kind="feature", title="003 X", block="<!-- sdlc:start id=003 -->\nnew\n<!-- sdlc:end -->",
                    labels={"sdlc: feature", "stage: build"}, owned=("sdlc: feature", "stage: "), open=True)
        return s.Want(**{**base, **kw})

    def test_keeps_human_text_and_labels(self):
        issue = {"number": 1, "title": "003 X", "state": "open", "labels": [{"name": "stage: design"}, {"name": "priority: high"}],
                 "body": "My notes\n\n<!-- sdlc:start id=003 -->\nold\n<!-- sdlc:end -->"}
        patch = s.diff_issue(issue, self.want())
        self.assertEqual(patch["body"], "My notes\n\n<!-- sdlc:start id=003 -->\nnew\n<!-- sdlc:end -->")
        self.assertEqual(patch["labels"], ["priority: high", "sdlc: feature", "stage: build"])
        self.assertNotIn("state", patch)

    def test_nothing_to_do(self):
        w = self.want()
        issue = {"number": 1, "title": w.title, "state": "open", "body": w.block, "labels": sorted(w.labels)}
        self.assertEqual(s.diff_issue(issue, w), {})

    def test_reopens_and_closes(self):
        w = self.want()
        closed = {"number": 1, "title": w.title, "state": "closed", "state_reason": "completed", "body": w.block, "labels": list(w.labels)}
        self.assertEqual(s.diff_issue(closed, w), {"state": "open"})
        self.assertEqual(s.diff_issue({**closed, "state": "open"}, self.want(open=False, reason="not_planned")),
                         {"state": "closed", "state_reason": "not_planned"})

    def test_index_by_marker_then_title(self):
        issues = [{"number": 9, "title": "003 X", "body": "", "labels": [{"name": "sdlc: feature"}]},
                  {"number": 4, "title": "renamed", "body": "<!-- sdlc:start id=003/S1 -->x<!-- sdlc:end -->", "labels": []},
                  {"number": 5, "title": "003 S2 Accept", "body": "", "labels": [{"name": "sdlc: slice"}]}]
        with redirect_stdout(StringIO()):
            index = s.index_issues(issues)
        self.assertEqual({k: v["number"] for k, v in index.items()}, {"003": 9, "003/S1": 4, "003/S2": 5})


class FakeGitHub(s.GitHub):
    """Just enough of the REST API to run a whole sync without the network."""

    def __init__(self, issues=(), prs=(), dry=False):
        super().__init__("acme/app", dry)
        self.store = {i["number"]: {"id": 1000 + i["number"], "node_id": f"N{i['number']}", "state": "open",
                                    "state_reason": None, "labels": [], "body": "", **i} for i in issues}
        self.prs, self.labels, self.subs, self.calls = list(prs), set(), {}, []

    def api(self, method, path, body=None, token=None):
        self.calls.append((method, path))
        path, _, query = path.partition("?")
        if method == "GET" and path.endswith("/pulls"):
            return self.prs if "page=1" in query else []
        if method == "GET" and path.endswith("/labels"):
            return [{"name": n} for n in self.labels] if "page=1" in query else []
        if method == "POST" and path.endswith("/labels"):
            self.labels.add(body["name"])
            return body
        if method == "GET" and path.endswith("/issues"):
            label = re.search(r"labels=([^&]+)", query).group(1).replace("%3A", ":").replace("%20", " ")
            return [i for i in self.store.values() if label in s.label_names(i)] if "page=1" in query else []
        if method == "POST" and path.endswith("/issues"):
            n = max(self.store, default=0) + 1
            self.store[n] = {"number": n, "id": 1000 + n, "node_id": f"N{n}", "state": "open", "state_reason": None, **body}
            return self.store[n]
        m = re.search(r"/issues/(\d+)(/sub_issues)?$", path)
        if m and m.group(2):
            parent = int(m.group(1))
            if method == "POST":
                self.subs.setdefault(parent, set()).add(body["sub_issue_id"])
                return {}
            return [{"id": i} for i in self.subs.get(parent, ())] if "page=1" in query else []
        if m and method == "GET":
            return self.store[int(m.group(1))]
        if m and method == "PATCH":
            self.store[int(m.group(1))].update(body)
            return self.store[int(m.group(1))]
        raise AssertionError(f"unexpected call {method} {path}")


class SyncBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_sync(self, gh, **feature):
        write_feature(self.tmp.name, **feature)
        env = {"SPECS_DIR": self.tmp.name, "PROJECT_URL": "", "GITHUB_STEP_SUMMARY": ""}
        with mock.patch.dict(os.environ, env), redirect_stdout(StringIO()) as out:
            s.LOG.clear()
            s.sync(dry=gh.dry, gh=gh)
        return out.getvalue()


class SyncTest(SyncBase):
    def by_title(self, gh):
        return {i["title"]: i for i in gh.store.values()}

    def test_first_run_creates_feature_and_slices(self):
        gh = FakeGitHub(prs=[{"number": 50, "draft": True, "body": "Spec: 003-team-invites\nSlice: S2"}])
        self.run_sync(gh)
        issues = self.by_title(gh)
        self.assertEqual(sorted(issues), ["003 S1 Invite by email", "003 S2 Accept an invite", "003 Team invites"])
        feature, s1, s2 = issues["003 Team invites"], issues["003 S1 Invite by email"], issues["003 S2 Accept an invite"]
        self.assertEqual((s1["state"], s2["state"]), ("closed", "open"))  # S1 was finished before the sync existed
        self.assertEqual(set(feature["labels"]), {"sdlc: feature", "stage: build", "lane: standard"})
        self.assertIn("**Pull requests:** #50 (draft)", s2["body"])
        self.assertEqual(gh.subs[feature["number"]], {s1["id"], s2["id"]})

    def test_adopts_the_intake_issue(self):
        gh = FakeGitHub(issues=[{"number": 12, "title": "Please add team invites", "body": "Reported by sales.", "labels": [{"name": "lane: quick"}]}])
        self.run_sync(gh, source="#12")
        adopted = gh.store[12]
        self.assertEqual(adopted["title"], "003 Team invites")
        self.assertTrue(adopted["body"].startswith("Reported by sales.\n\n<!-- sdlc:start id=003 -->"))
        self.assertEqual(set(adopted["labels"]), {"sdlc: feature", "stage: build", "lane: standard"})

    def test_api_failure_during_adoption_creates_no_duplicate(self):
        gh = FakeGitHub()
        real = gh.api
        def flaky(method, path, *a, **k):
            if path.endswith("/issues/12"):
                raise s.ApiError("GET: gh: Server Error (HTTP 502)")
            return real(method, path, *a, **k)
        gh.api = flaky
        with self.assertRaises(s.ApiError):
            self.run_sync(gh, source="#12")
        self.assertEqual(gh.store, {})

    def test_second_run_changes_nothing(self):
        gh = FakeGitHub()
        self.run_sync(gh)
        writes = len([c for c in gh.calls if c[0] != "GET"])
        self.run_sync(gh)
        self.assertEqual(len([c for c in gh.calls if c[0] != "GET"]), writes)

    def test_done_closes_and_manual_close_is_undone(self):
        gh = FakeGitHub()
        self.run_sync(gh)
        s2 = self.by_title(gh)["003 S2 Accept an invite"]
        s2["state"], s2["state_reason"] = "closed", "completed"  # someone closed it by hand
        self.run_sync(gh)
        self.assertEqual(s2["state"], "open")
        self.run_sync(gh, s2="Done (#52)", spec="Implemented")
        self.assertEqual((s2["state"], self.by_title(gh)["003 Team invites"]["state"]), ("closed", "closed"))

    def test_removed_slice_is_closed_as_not_planned(self):
        gh = FakeGitHub()
        self.run_sync(gh)
        gh.store[99] = {"number": 99, "id": 1099, "node_id": "N99", "title": "003 S7 Old idea", "state": "open",
                        "state_reason": None, "labels": [{"name": "sdlc: slice"}], "body": ""}
        self.run_sync(gh)
        self.assertEqual((gh.store[99]["state"], gh.store[99]["state_reason"]), ("closed", "not_planned"))

    def test_slice_whose_feature_is_gone_does_not_stop_the_run(self):
        gh = FakeGitHub(issues=[{"number": 9, "title": "008 S7 Old idea", "labels": [{"name": "sdlc: slice"}]}])
        self.run_sync(gh)
        self.assertEqual((gh.store[9]["state"], gh.store[9]["state_reason"]), ("closed", "not_planned"))
        self.assertIn("003 Team invites", self.by_title(gh))

    def test_dry_run_writes_nothing(self):
        gh = FakeGitHub(dry=True)
        out = self.run_sync(gh)
        self.assertEqual([c for c in gh.calls if c[0] != "GET"], [])
        self.assertIn("would create issue '003 Team invites'", out)

    def test_refuses_to_close_everything_when_no_features_are_found(self):
        gh = FakeGitHub(issues=[{"number": 1, "title": "003 X", "labels": [{"name": "sdlc: feature"}]}])
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {"SPECS_DIR": empty, "PROJECT_URL": ""}):
            with redirect_stdout(StringIO()), self.assertRaises(SystemExit):
                s.sync(dry=False, gh=gh)
        self.assertEqual(gh.store[1]["state"], "open")


class FakeBoardGitHub(FakeGitHub):
    """Adds a project board: cards by issue number, and the GraphQL calls made."""

    def __init__(self, options=s.STATUSES, **kw):
        super().__init__(**kw)
        self.options, self.cards, self.mutations = list(options), {}, []

    def graphql(self, query, **v):
        if "projectV2(number" in query:
            opts = [{"id": f"opt-{o}", "name": o} for o in self.options]
            return {"organization": {"projectV2": {"id": "P1", "title": "Board", "field": {"id": "F1", "options": opts}}}}
        if "items(first" in query:
            nodes = [{"id": f"item-{n}", "content": {"number": n, "repository": {"nameWithOwner": "acme/app"}},
                      "fieldValueByName": {"name": st}} for n, st in self.cards.items()]
            return {"node": {"items": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}}}
        self.mutations.append(query)
        number = int(re.sub(r"\D", "", v.get("c") or v["i"]))
        if "addProjectV2ItemById" in query:
            self.cards.setdefault(number, None)
            return {"addProjectV2ItemById": {"item": {"id": f"item-{number}"}}}
        if "updateProjectV2ItemFieldValue" in query:
            self.cards[number] = v["o"][len("opt-"):]
            return {}
        if "deleteProjectV2Item" in query:
            self.cards.pop(number, None)
            return {}
        raise AssertionError(query)


class BoardTest(SyncBase):
    def run_board(self, gh, **feature):
        write_feature(self.tmp.name, **feature)
        env = {"SPECS_DIR": self.tmp.name, "PROJECT_URL": "https://github.com/orgs/acme/projects/3",
               "PROJECT_TOKEN": "t", "GITHUB_STEP_SUMMARY": ""}
        with mock.patch.dict(os.environ, env), redirect_stdout(StringIO()):
            s.LOG.clear()
            s.sync(dry=gh.dry, gh=gh)

    def test_cards_follow_the_repository_and_prs(self):
        gh = FakeBoardGitHub(prs=[{"number": 50, "draft": False, "body": "Spec: 003\nSlice: S2"},
                                  {"number": 51, "draft": True, "body": "Spec: none\nFixes #30"}],
                             issues=[{"number": 30, "title": "Typo on login", "labels": [{"name": "lane: quick"}]},
                                     {"number": 31, "title": "Crash on save", "labels": [{"name": "lane: quick"}]}])
        self.run_board(gh)
        titles = {i["title"]: n for n, i in gh.store.items()}
        self.assertEqual(gh.cards, {titles["003 Team invites"]: "In review", titles["003 S1 Invite by email"]: "Done",
                                    titles["003 S2 Accept an invite"]: "In review",
                                    30: "In progress", 31: "To do"})
        gh.mutations.clear()
        self.run_board(gh)
        self.assertEqual(gh.mutations, [])  # nothing changes on a second run

    def test_withdrawn_feature_leaves_the_board(self):
        gh = FakeBoardGitHub()
        self.run_board(gh)
        self.assertEqual(len(gh.cards), 3)
        self.run_board(gh, intent="rejected")
        self.assertEqual(gh.cards, {})
        self.assertTrue(all(i["state_reason"] == "not_planned" for i in gh.store.values()))

    def test_missing_status_options_stop_the_run(self):
        gh = FakeBoardGitHub(options=["Todo", "In Progress", "Done"])
        with self.assertRaises(SystemExit) as stop:
            self.run_board(gh)
        self.assertIn("Missing: Plan, Design, To do, In progress, In review", str(stop.exception))


if __name__ == "__main__":
    unittest.main()
