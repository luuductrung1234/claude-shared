#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { selectWorkspaceFile, resolveWorkspaceRepos, parseArgs, safeSymlink, ensureGitignore, renderProfile, installSkills, copyWorkflowDoc, createAsk } from './workspace-utils.mjs';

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

  const allRepos = resolveWorkspaceRepos(wsFile, sharedDir);
  for (const m of allRepos.filter((r) => !r.exists)) {
    console.warn(`⚠ Missing repo folder on disk (skipped): [${m.name}] -> ${m.dir}`);
  }
  const repos = allRepos.filter((r) => r.exists && fs.statSync(r.dir).isDirectory());
  if (repos.length === 0) {
    console.error('No valid repository folders found on disk for this workspace.');
    process.exit(1);
  }

  const { ask, close } = createAsk();
  console.log('Select target project to link (existing copies of shared workflow skills are replaced):\n');
  console.log('  [0] Link ALL projects in this workspace');
  repos.forEach((r, i) => console.log(`  [${i + 1}] ${r.name} (${r.dir})`));

  const ans = (await ask('\nProject number (default 0 = ALL): ')).trim();
  close();
  const idx = ans === '' ? 0 : Number(ans);
  const targets = idx === 0 ? repos : [repos[idx - 1]].filter(Boolean);
  if (targets.length === 0) {
    console.error('Invalid project selection.');
    process.exit(1);
  }

  console.log('');
  for (const repo of targets) {
    const repoClaudeDir = path.join(repo.dir, '.claude');
    fs.mkdirSync(repoClaudeDir, { recursive: true });

    // 1. Copy the shared skills (symlink the utility ones) and the workflow document
    installSkills(repo, sharedSkillsDir);
    copyWorkflowDoc(repo, sharedDir);

    // 2. Symlink shared scripts folder
    const t = safeSymlink(path.join(repoClaudeDir, 'scripts'), scriptsDir, repo.name);
    if (t) console.log(`✓ [${repo.name}] Linked .claude/scripts -> ${t}`);

    // 3. Seed default subscription profile if settings.local.json doesn't exist yet
    const localSettings = path.join(repoClaudeDir, 'settings.local.json');
    if (!fs.lstatSync(localSettings, { throwIfNoEntry: false })) {
      fs.writeFileSync(localSettings, renderProfile(seedConfig));
      console.log(`✓ [${repo.name}] Seeded .claude/settings.local.json (SUB)`);
    }

    // 4. Ensure the local profile and its backup are gitignored
    const added = ensureGitignore(repo.dir);
    if (added.length > 0) console.log(`✓ [${repo.name}] Added ${added.join(', ')} to .gitignore`);
  }

  console.log('\nDone! Selected repos linked to claude-shared (shared skill copies were replaced).');
})().catch((e) => {
  console.error(`Error: ${e.message}`);
  process.exit(1);
});
