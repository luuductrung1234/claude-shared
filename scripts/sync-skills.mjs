#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { selectWorkspaceFile, resolveWorkspaceRepos, parseArgs, installSkills, copyWorkflowDoc, ensureGitignore, createAsk } from './workspace-utils.mjs';

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const { sharedDir, explicitWs } = parseArgs(process.argv, scriptsDir);

(async () => {
  const wsFile = await selectWorkspaceFile(sharedDir, explicitWs);
  console.log(`\nActive workspace: ${path.basename(wsFile)}`);

  const sharedSkillsDir = path.join(sharedDir, 'skills');
  if (!fs.existsSync(sharedSkillsDir)) {
    console.error(`Shared skills folder not found: ${sharedSkillsDir}`);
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
  console.log('\nSelect target project to sync shared skills to:\n');
  console.log('  [0] Sync to ALL projects in this workspace');
  repos.forEach((r, i) => console.log(`  [${i + 1}] ${r.name} (${r.dir})`));

  const ans = await ask('\nProject number (default 0 = ALL): ');
  close();
  const idx = ans.trim() === '' ? 0 : Number.parseInt(ans, 10);
  const targets = idx === 0 ? repos : [repos[idx - 1]].filter(Boolean);
  if (targets.length === 0) {
    console.error('Invalid project selection.');
    process.exit(1);
  }

  console.log('');
  for (const repo of targets) {
    installSkills(repo, sharedSkillsDir);
    copyWorkflowDoc(repo, sharedDir);
    const added = ensureGitignore(repo.dir);
    if (added.length > 0) console.log(`✓ [${repo.name}] Added ${added.join(', ')} to .gitignore`);
  }
  console.log('\nDone! Shared skills synced (shared skill copies were replaced; non-shared skills were left untouched).');
})().catch((e) => {
  console.error(`Error: ${e.message}`);
  process.exit(1);
});
