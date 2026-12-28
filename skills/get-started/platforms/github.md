# Connect GitHub

Used by `/get-started` when the code host is GitHub. It connects Claude to GitHub Issues, Projects, pull requests and Actions through the GitHub MCP server, and checks the `gh` CLI that the other skills use.

Another platform gets a file of its own beside this one, such as `bitbucket.md`, `azure-devops.md` or `jira.md`, with the same sections. The rest of the workflow reads the platform from the "Tools" table in the profile.

## 1. Check what is there

- The `origin` remote points to `github.com`. For GitHub Enterprise Server, the hosted MCP server doesn't work. Use the local server instead (step 4), with `GITHUB_HOST` set.
- `gh` is installed (`brew install gh`, or see cli.github.com), and `gh auth status` succeeds. If not, the person runs `gh auth login` in their own terminal.
- `claude mcp list` shows whether a `github` server already exists, and at which scope. Don't add a second one with a different address.

## 2. The token

The MCP server needs a personal access token. **The person creates and stores it. It never appears in the chat, a file or a commit.**

1. They create a token at GitHub → Settings → Developer settings → Personal access tokens:

   | Projects owned by | Token | Access |
   |---|---|---|
   | An organisation | Fine-grained, limited to this repository | Repository: Contents read, Issues read and write, Pull requests read and write, Actions read, Metadata read. Organisation: Projects read, or read and write if CI won't manage the board (step 5) |
   | A personal account | Classic | `repo`, `project`, `read:org` |

   No file-writing access is needed. Claude changes files through git and pull requests, which the hooks and CI check.
2. They make it available as **`GITHUB_PAT`** in the shell that starts Claude Code. For example, they add `export GITHUB_PAT=...` to their shell profile, or load it from their password manager's CLI.
3. **Use exactly that name.** Claude Code reads some credential variables as empty in a remote server's headers, which turns the header into `Bearer ` with nothing after it. GitHub then answers with an authorisation error. Keep `GITHUB_TOKEN` and `GH_TOKEN` for `gh` and CI.

## 3. Add the server for the whole team

1. Merge [github.mcp.json](github.mcp.json) into `.mcp.json` at the repository root, and keep any other servers. Commit it, since it holds no secret. Each person sets their own `GITHUB_PAT`.
2. `X-MCP-Toolsets` turns on repositories, issues, pull requests, Actions, Projects and labels. Remove what the project won't use. Fewer tools means less noise for Claude.
3. The guardrail settings deny the tools that write straight to a branch or merge (`push_files`, `create_or_update_file`, `delete_file`, `merge_pull_request`), because those skip every local check. A hook blocks approving a PR. Claude changes code through git and a PR. Comments and issues are allowed. So are project items, unless CI manages the board (step 5). Then Claude only reads it.

## 4. Turn it on and prove it works

1. The person restarts Claude Code in the repository root, and approves the project's `github` server when asked. `/mcp` shows it as connected.
2. Call one read tool, such as the one that returns the signed-in user, and one that lists open issues. Show the result.
3. If it fails:
   - `Bearer` with nothing after it, or a "badly formatted" error: `GITHUB_PAT` isn't set in the shell that started Claude Code
   - 401 or 403: the token has expired or lacks an access listed above
   - Enterprise Server, or a policy that forbids the hosted server: run the local server instead:

     ```bash
     claude mcp add github --scope project -e GITHUB_PERSONAL_ACCESS_TOKEN='${GITHUB_PAT}' -e GITHUB_TOOLSETS=context,repos,issues,pull_requests,actions,projects,labels -- docker run -i --rm -e GITHUB_PERSONAL_ACCESS_TOKEN -e GITHUB_TOOLSETS ghcr.io/github/github-mcp-server
     ```

## 5. Issues and the project board

Ask before each step. Labels, boards and issues are visible to others and send notifications.

### 5.1 Decide who owns what

Each item has **one** official copy. Status lives in the repository (`Status:` lines in `intent.md`, `spec.md` and `plan.md`) and in the PRs. GitHub Issues and the board **show** that status, written by CI. Nobody moves a card or edits a stage label by hand. The next run would undo it. Never remove an `sdlc:` label: the sync finds its issues by them, and would create a second issue.

| Item | Official copy | Shown in GitHub as |
|---|---|---|
| Intent, spec, plan | Repository, `docs/specs/NNN-name/` | Links in the feature issue, at a commit |
| Feature stage | The three `Status:` lines | `stage:` label, card Status |
| Slice status | `plan.md` on main, and the slice's PR (draft or ready) | Sub-issue open or closed, card Status |
| Ideas and bug reports, before an intent | GitHub Issues | |
| Quick-lane fixes | The issue, closed by its PR | Card Status |
| Discussion, assignee, priority, milestone | GitHub Issues | |

If GitHub Issues must be the official record instead (some clients require it), skip the sync. Note "Tracker is official" in the profile, and use `/link-issue` by hand.

### 5.2 Labels

Offer `lane: quick`, `lane: standard` and `lane: high-risk`, for triage. Create them with `gh label create`. The sync creates its own labels on its first run: `sdlc: feature`, `sdlc: slice` and `stage: plan` to `stage: done`.

### 5.3 The project board

Claude can run the commands. The person does the steps in the GitHub web page, because `gh` has no simple command for them.

1. **Give `gh` access to projects.** The person runs `gh auth refresh -s project` in their own terminal. It opens a browser.
2. **Create the board and link it to the repository.** Claude runs these after the person agrees:
   ```bash
   gh project create --owner <org, or @me> --title "<product> delivery"   # prints the number and URL
   gh project link <number> --owner <org, or @me> --repo <owner>/<repo>
   ```
   Use an existing board if the team has one. Record its URL in the profile.
3. **Status options (person, web page).** In the board, open the `Status` field's settings. Make its options **exactly**: `Plan`, `Design`, `To do`, `In progress`, `In review`, `Done`. Delete the others. The sync stops with a clear message if one is missing or misspelled.

   | Status | A feature card | A slice or quick-fix card |
   |---|---|---|
   | Plan | A draft intent is on main | |
   | Design | Intent accepted, spec being written | |
   | To do | | Not started |
   | In progress | Spec approved, slices being built | Draft PR open |
   | In review | Every open slice is in review | PR ready for review |
   | Done | Spec implemented, or every slice done | Merged and `Done` in `plan.md` |

   The board shows what is merged to main, plus open slice and quick-fix PRs. An intent, spec or plan still in its own PR doesn't move the feature card until it merges.

4. **Views (person, web page).** Add the built-in fields `Parent issue` and `Sub-issues progress` to the board. Then make three views:
   - **Features:** board layout, filter `label:"sdlc: feature"`, columns by Status. Show `Sub-issues progress`, so each card shows how many slices are done.
   - **Slices:** table layout, filter `label:"sdlc: slice"`, group by `Parent issue`.
   - **Quick fixes:** board layout, filter `label:"lane: quick"`.
5. **Built-in workflows (person, web page).** Under the board's Workflows, turn off every one that is on. New boards start with two: closed items and merged PRs move to Done. The sync adds every card and sets every status, and a second writer would disagree with it. "Auto-close issue" matters most, because it lets a card change close an issue.
6. **Access (person, web page).** Under the board's Settings → Manage access, set the **Base role** to Read for an organisation's board. A personal account's board has no base role, so invite each person with Read. CI is then the only everyday writer. Admins can still change cards, and the next run corrects them.

### 5.4 A token CI can use for the board

The workflow's own `GITHUB_TOKEN` can update issues but **can't write to projects**. The person creates one of these and stores it. **It never appears in the chat, a file or a commit.** It is separate from the `GITHUB_PAT` in step 2, which belongs to one person's Claude Code.

| Board owned by | Use | Store in the repository's Actions settings |
|---|---|---|
| An organisation (recommended) | A GitHub App: not tied to one person, and no token to renew | Variable `PROJECT_APP_CLIENT_ID`, secret `PROJECT_APP_PRIVATE_KEY` |
| A personal account | A classic token. Fine-grained tokens can't reach a personal account's projects | Secret `PROJECT_TOKEN` |

**GitHub App, for an organisation:**
1. Organisation settings → Developer settings → GitHub Apps → New GitHub App. Any name and homepage URL. Clear "Webhook → Active".
2. Permissions: **Organization → Projects: Read and write**. **Repository → Issues: Read-only**. The repository permission for projects is not enough.
3. Create it, note the **Client ID**, and generate a **private key** (a `.pem` file downloads).
4. Install the app on the organisation, for **only this repository**.
5. Store both. The person runs these in their own terminal. The key goes straight from the file and never through the chat:
   ```bash
   gh variable set PROJECT_APP_CLIENT_ID --body <client id>
   gh secret set PROJECT_APP_PRIVATE_KEY < path/to/key.pem
   ```
   Then delete the `.pem`, or keep it in the password manager.

**Classic token, for a personal account:**
1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic). Scopes: `project`, plus `repo` if the repository is private. Set an expiry date and a reminder to renew it.
2. The person runs `gh secret set PROJECT_TOKEN` and pastes the token at its prompt.

**Both:** Claude runs `gh variable set PROJECT_URL --body <board URL>` once the person agrees.

### 5.5 Install the sync

Copy these from the `link-issue` skill's `assets/` folder:

| From | To |
|---|---|
| `sync-issues.yml`, `pr-fields.yml` | `.github/workflows/` |
| `sync_issues.py`, `test_sync_issues.py` | `scripts/issues/` |

Then:
1. Run `cd scripts/issues && python3 -m unittest test_sync_issues`. Every test must pass.
2. Check that the PR template (from `set-up-pr-review`) has the `Spec:` and `Slice:` lines. The sync uses them to find a PR's slice.
3. Add `/scripts/issues/ @OWNER` to `CODEOWNERS`. The script runs with a token that can write to the board.
4. If specs aren't in `docs/specs/`, set `SPECS_DIR` in the workflow's `env`.

What the two workflows do:

| When | Workflow | What it does |
|---|---|---|
| A PR is opened or edited | `pr-fields` | Fails if `Spec:` or `Slice:` is empty. It holds no secrets |
| A merge to main changes `docs/specs/` | `sync` | Creates and updates the feature issue and slice sub-issues, labels and cards |
| A PR is opened, made draft, made ready or closed | `sync` | Moves the slice card to In progress or In review, or back |
| Someone closes or reopens a managed issue | `sync` | Puts it back as the repository says |
| An issue gets the `lane: quick` label | `sync` | Adds its card to the board |
| Every night, or by hand | `sync` | Catches up on anything missed |

At Standard and Controlled, add `pr-fields` to the required checks in `.github/rulesets/main.json`, but only after the setup PR is merged. Never require `sync`: it doesn't check the PR.

`sync-issues.yml` uses `pull_request_target`, so it runs main's copy of the workflow and works for PRs from forks too. It checks out main and never the PR's code. Keep it that way: running a PR's code with these tokens would let any PR write to the board and issues.

### 5.6 Prove it works

1. **Dry run, locally, before the setup PR merges.** It reads the real issues and board, changes nothing, and prints what it would do:
   ```bash
   PROJECT_URL=<board URL> PROJECT_TOKEN=$(gh auth token) python3 scripts/issues/sync_issues.py --dry-run
   ```
   On a new project it reports 0 features. That is fine. A Status option error means step 5.3.3 is unfinished.
2. **First real run, after the setup PR merges.** The workflow can be started by hand only once it is on main:
   ```bash
   gh workflow run sync-issues.yml && sleep 5 && gh run watch "$(gh run list --workflow sync-issues.yml --limit 1 --json databaseId --jq '.[0].databaseId')"
   ```
   Show the run summary. Once there is a feature, open its issue and the board, and check that the stage, sub-issues and card Status match the files.

### 5.7 How the team works with it

Tell the person these, and add the first two to `CLAUDE.md`:

- Fill in `Spec:` and `Slice:` in every PR. Open a **draft PR** as soon as a slice starts, so the board shows it in progress.
- Never change status in GitHub. Change the `Status:` line in the file, through a PR. `/change-requirement` handles scope changes.
- Write notes and discussion in an issue **above** its managed block, or in comments. Assignees, priority and milestones are yours to set.
- **An idea or bug report** starts as a plain issue. `/capture-intent <issue link>` writes the intent with that link in `Source:`. Once the intent is merged, the sync turns that same issue into the feature issue, without a duplicate.
- **A quick fix:** label the issue `lane: quick`, and write `Spec: none` and `Fixes #N` in the PR.

## 6. What a free plan can't enforce

GitHub offers rulesets and branch protection on public repositories with every plan, but on private repositories only with a paid plan (Pro, Team or Enterprise). On a private repository with a free plan:

- The `guardrails` and CI checks still run and show a red cross, but nothing on the server stops a merge.
- The git hooks, the Claude Code hooks and the habit of merging only green PRs carry the rules.
- Note it under "Assumptions to confirm" in the profile, and recommend a paid plan or a public repository once the project matters.

## 7. Record it

Fill in the "Tools" table in `docs/sdlc-profile.md`: code host, CI, tracker, board, issue sync, how Claude reaches each, and the date it was proven to work. Fill in "System of record" from step 5.1.
