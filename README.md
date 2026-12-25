# Multi-Project Claude Code Workspace Boilerplate (macOS)

## What's New in v3

- **Zero-Prompt Workspace Auto-Detection:** Both VS Code tasks pass `"${workspaceFile}"` directly into `link-repos.mjs` and `switch-config.mjs`, so VS Code automatically targets whichever `.code-workspace` you currently have open without asking you to pick a workspace first.
- **CLI Fallback:** If you ever run `node scripts/switch-config.mjs` manually in a standalone terminal outside a `.code-workspace`, it gracefully falls back to prompting you to choose from `workspaces/*.code-workspace`.

## Quick Start on macOS

1. Open `workspaces/project-alpha.code-workspace` in VS Code.
2. Add your own project `.code-workspace` files inside `workspaces/` (keep `"claude-shared": { "path": ".." }` and copy the `"tasks"` block).
3. Run **Cmd+Shift+P -> Tasks: Run Task -> Claude Code: Link Shared Skills & StatusLine to Workspace Repos** (immediately links all repos in the active workspace).
4. Run **Cmd+Shift+P -> Tasks: Run Task -> Claude Code: Switch Profile (Select Repo & Config)** (immediately jumps to selecting the repo & `[SUB]` / `[OR-FREE]` / `[OR-PAID]` profile).
5. Run **Cmd+Shift+P -> Tasks: Run Task -> VS Code: Switch working directory & Reload Claude Code** (moves the chosen folder to the top of the workspace `folders` list, then reloads the window).
