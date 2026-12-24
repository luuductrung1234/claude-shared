#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { selectWorkspaceFile, resolveWorkspaceRepos, parseArgs, safeSymlink } from './workspace-utils.mjs';

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const { sharedDir, explicitWs } = parseArgs(process.argv, scriptsDir);

(async () => {
  const wsFile = await selectWorkspaceFile(sharedDir, explicitWs);
  console.log(`\nActive workspace: ${path.basename(wsFile)}\n`);

  const sharedSkillsDir = path.join(sharedDir, 'skills');
  const seedConfig = path.join(sharedDir, 'configs', 'settings.subscription.json');
  if (!fs.existsSync(sharedSkillsDir)) {
    console.error(`Shared skills folder not found: ${sharedSkillsDir}`);
    process.exit(1);
  }
  if (!fs.existsSync(seedConfig)) {
    console.error(`Seed config not found: ${seedConfig}`);
    process.exit(1);
  }

  const repos = resolveWorkspaceRepos(wsFile, sharedDir);
  const skillNames = fs
    .readdirSync(sharedSkillsDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() || (d.isSymbolicLink() && fs.statSync(path.join(sharedSkillsDir, d.name), { throwIfNoEntry: false })?.isDirectory()))
    .map((d) => d.name);

  for (const repo of repos) {
    if (!repo.exists) {
      console.warn(`⚠ Skipping [${repo.name}] — path not found on disk: ${repo.dir}`);
      continue;
    }
    if (!fs.statSync(repo.dir).isDirectory()) {
      console.warn(`⚠ Skipping [${repo.name}] — not a directory: ${repo.dir}`);
      continue;
    }

    const repoClaudeDir = path.join(repo.dir, '.claude');
    const repoSkillsDir = path.join(repoClaudeDir, 'skills');
    fs.mkdirSync(repoSkillsDir, { recursive: true });

    // 1. Symlink each shared skill folder (never deletes real files/dirs)
    for (const skill of skillNames) {
      const linkPath = path.join(repoSkillsDir, skill);
      const t = safeSymlink(linkPath, path.join(sharedSkillsDir, skill), repo.name);
      if (t) console.log(`✓ [${repo.name}] Linked .claude/skills/${skill} -> ${t}`);
    }

    // 2. Symlink shared scripts folder
    const t = safeSymlink(path.join(repoClaudeDir, 'scripts'), scriptsDir, repo.name);
    if (t) console.log(`✓ [${repo.name}] Linked .claude/scripts -> ${t}`);

    // 3. Seed default subscription profile if settings.local.json doesn't exist yet
    const localSettings = path.join(repoClaudeDir, 'settings.local.json');
    if (!fs.lstatSync(localSettings, { throwIfNoEntry: false })) {
      fs.copyFileSync(seedConfig, localSettings);
      console.log(`✓ [${repo.name}] Seeded .claude/settings.local.json (SUB)`);
    }

    // 4. Ensure .claude/settings.local.json is gitignored (exact, non-comment, non-negated line)
    const gitignorePath = path.join(repo.dir, '.gitignore');
    const ignoreEntry = '.claude/settings.local.json';
    const currentIgnore = fs.existsSync(gitignorePath) ? fs.readFileSync(gitignorePath, 'utf8') : '';
    const already = currentIgnore
      .split(/\r?\n/)
      .some((l) => ['/' + ignoreEntry, ignoreEntry].includes(l.trim()));
    if (!already) {
      const sep = currentIgnore === '' || currentIgnore.endsWith('\n') ? '' : '\n';
      fs.appendFileSync(gitignorePath, `${sep}\n# Claude Code active local profile\n${ignoreEntry}\n`);
      console.log(`✓ [${repo.name}] Added ${ignoreEntry} to .gitignore`);
    }
  }

  console.log('\nDone! Workspace repos linked to claude-shared (existing real files were left untouched).');
})().catch((e) => {
  console.error(`Error: ${e.message}`);
  process.exit(1);
});
