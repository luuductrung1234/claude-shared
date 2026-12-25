#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';
import { selectWorkspaceFile, resolveWorkspaceRepos, parseArgs, ensureGitignore, renderProfile, AUTO_COMPACT_WINDOW } from './workspace-utils.mjs';

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const { sharedDir, explicitWs } = parseArgs(process.argv, scriptsDir);
const configsDir = path.join(sharedDir, 'configs');

(async () => {
  const wsFile = await selectWorkspaceFile(sharedDir, explicitWs);
  console.log(`\nActive workspace: ${path.basename(wsFile)}`);

  const allRepos = resolveWorkspaceRepos(wsFile, sharedDir);
  const repos = allRepos.filter((r) => r.exists);
  const missing = allRepos.filter((r) => !r.exists);

  for (const m of missing) {
    console.warn(`⚠ Missing repo folder on disk (skipped): [${m.name}] -> ${m.dir}`);
  }

  if (repos.length === 0) {
    console.error('No valid repository folders found on disk for this workspace.');
    process.exit(1);
  }

  if (!fs.existsSync(configsDir)) {
    console.error(`Configs folder not found: ${configsDir}`);
    process.exit(1);
  }
  const configs = fs
    .readdirSync(configsDir)
    .filter((f) => /^settings\..+\.json$/.test(f))
    .sort()
    .reverse();

  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  let closed = false;
  rl.on('close', () => { closed = true; });
  const ask = (q) => new Promise((res) => {
    if (closed) { console.error('\nInput closed before selection was made.'); process.exit(1); }
    rl.once('close', () => res(null));
    rl.question(q, (a) => res(a));
  }).then((a) => {
    if (a === null) { console.error('\nInput closed before selection was made.'); process.exit(1); }
    return a;
  });

  console.log('\n1. Select target repository:\n');
  console.log('  [0] ALL repositories in this workspace');
  repos.forEach((r, i) => console.log(`  [${i + 1}] ${r.name} (${r.dir})`));

  const repoAns = await ask('\nRepo number (default 0 = ALL): ');
  const repoIdx = repoAns.trim() === '' ? 0 : Number.parseInt(repoAns, 10);
  const targets = repoIdx === 0 ? repos : [repos[repoIdx - 1]].filter(Boolean);

  if (targets.length === 0) {
    console.error('Invalid repository selection.');
    rl.close();
    process.exit(1);
  }

  console.log('\n2. Select Claude Code profile:\n');
  configs.forEach((c, i) => console.log(`  [${i + 1}] ${c}`));

  const cfgAns = await ask('\nProfile number (default 1): ');
  const cfgIdx = cfgAns.trim() === '' ? 0 : Number.parseInt(cfgAns, 10) - 1;
  const selectedConfig = configs[cfgIdx];

  if (!selectedConfig) {
    console.error('Invalid profile selection.');
    rl.close();
    process.exit(1);
  }

  const src = path.join(configsDir, selectedConfig);
  let content;
  try {
    content = renderProfile(src);
  } catch (e) {
    console.error(`Cannot read profile ${selectedConfig}: ${e.message}`);
    process.exit(1);
  }
  for (const repo of targets) {
    const destDir = path.join(repo.dir, '.claude');
    fs.mkdirSync(destDir, { recursive: true });
    const dest = path.join(destDir, 'settings.local.json');
    const st = fs.lstatSync(dest, { throwIfNoEntry: false });
    if (st?.isSymbolicLink()) {
      fs.unlinkSync(dest); // replace the link itself, never write through it
    } else if (st && fs.readFileSync(dest, 'utf8') !== content) {
      fs.copyFileSync(dest, `${dest}.bak`);
      console.log(`  (previous settings saved to settings.local.json.bak)`);
    }
    fs.writeFileSync(dest, content);
    console.log(`✓ [${repo.name}] -> ${selectedConfig} (autoCompactWindow=${AUTO_COMPACT_WINDOW})`);
    const added = ensureGitignore(repo.dir);
    if (added.length > 0) console.log(`  (added ${added.join(', ')} to .gitignore)`);
  }

  rl.close();
})().catch((e) => {
  console.error(`Error: ${e.message}`);
  process.exit(1);
});
