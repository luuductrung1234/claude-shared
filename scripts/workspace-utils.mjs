import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';

export function expandTilde(p) {
  if (!p) return p;
  if (p === '~') return os.homedir();
  if (p.startsWith('~/') || p.startsWith('~\\')) {
    return path.join(os.homedir(), p.slice(2));
  }
  return p;
}

export function stripJsonCommentsAndTrailingCommas(raw) {
  let out = '';
  let inStr = false;
  let inLineComment = false;
  let inBlockComment = false;

  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i];
    const next = raw[i + 1];

    if (inLineComment) {
      if (ch === '\n') {
        inLineComment = false;
        out += ch;
      }
      continue;
    }
    if (inBlockComment) {
      if (ch === '*' && next === '/') {
        inBlockComment = false;
        i++;
        out += ' ';
      }
      continue;
    }
    if (inStr) {
      out += ch;
      if (ch === '\\') {
        out += next || '';
        i++;
      } else if (ch === '"') {
        inStr = false;
      }
      continue;
    }
    if (ch === '"') {
      inStr = true;
      out += ch;
      continue;
    }
    if (ch === '/' && next === '/') {
      inLineComment = true;
      i++;
      continue;
    }
    if (ch === '/' && next === '*') {
      inBlockComment = true;
      i++;
      continue;
    }
    if (ch === '}' || ch === ']') {
      // Drop a trailing comma (comments are already removed from `out`); never touches string contents.
      out = out.replace(/,(\s*)$/, '$1');
    }
    out += ch;
  }

  return out;
}

/**
 * Parse CLI args: [sharedDir] [workspaceFile]. Unexpanded VS Code placeholders
 * such as "${workspaceFile}" are treated as "not provided".
 */
export function parseArgs(argv, scriptsDir) {
  const args = argv.slice(2).filter((a) => !a.includes('${'));
  const explicitWs = args.find((a) => a.endsWith('.code-workspace'));
  const dirArg = args.find((a) => !a.endsWith('.code-workspace'));
  const sharedDir = dirArg ? path.resolve(expandTilde(dirArg)) : path.resolve(scriptsDir, '..');
  if (!fs.existsSync(sharedDir) || !fs.statSync(sharedDir).isDirectory()) {
    console.error(`Shared directory not found: ${sharedDir}`);
    process.exit(1);
  }
  return { sharedDir, explicitWs };
}

/**
 * Create/replace a symlink at linkPath pointing to target (relative, computed from real paths).
 * Only replaces an existing symlink; never deletes a real file/directory.
 * Returns the link target string, or null if skipped.
 */
export function safeSymlink(linkPath, target, label) {
  const realParent = fs.realpathSync(path.dirname(linkPath));
  const realTarget = fs.realpathSync(target);

  // Parent dir is itself a symlink into the target's location (e.g. .claude/skills -> shared/skills)
  if (path.join(realParent, path.basename(linkPath)) === realTarget) {
    console.warn(`⚠ [${label}] Skipped ${linkPath}: it already resolves to the shared source`);
    return null;
  }

  const st = fs.lstatSync(linkPath, { throwIfNoEntry: false });
  if (st) {
    if (!st.isSymbolicLink()) {
      console.warn(`⚠ [${label}] Skipped ${linkPath}: a real ${st.isDirectory() ? 'directory' : 'file'} exists (not deleted; move it away to link)`);
      return null;
    }
    fs.unlinkSync(linkPath);
  }

  const isWin = process.platform === 'win32';
  const linkTarget = isWin ? realTarget : path.relative(realParent, realTarget);
  fs.symlinkSync(linkTarget, linkPath, isWin ? 'junction' : 'dir');
  return linkTarget;
}

export function findWorkspaceFiles(sharedDir) {
  const candidates = [sharedDir, path.join(sharedDir, 'workspaces')];
  const found = [];
  for (const dir of candidates) {
    if (!fs.existsSync(dir)) continue;
    for (const entry of fs.readdirSync(dir)) {
      if (entry.endsWith('.code-workspace')) {
        found.push(path.join(dir, entry));
      }
    }
  }
  return found.sort();
}

export async function selectWorkspaceFile(sharedDir, explicitArg) {
  // 1. Explicit workspace file (from VS Code ${workspaceFile} or CLI). If given, it must exist.
  if (explicitArg) {
    const resolved = path.resolve(expandTilde(explicitArg));
    if (!fs.existsSync(resolved)) {
      console.error(`Workspace file not found: ${resolved}`);
      process.exit(1);
    }
    return resolved;
  }

  // 2. Fallback when run manually outside a .code-workspace
  const files = findWorkspaceFiles(sharedDir);
  if (files.length === 0) {
    console.error(`No .code-workspace files found in ${sharedDir} or ${path.join(sharedDir, 'workspaces')}.`);
    process.exit(1);
  }
  if (files.length === 1) {
    return files[0];
  }

  console.log('\nSelect project workspace:\n');
  files.forEach((f, idx) => {
    console.log(`  [${idx + 1}] ${path.relative(sharedDir, f)}`);
  });

  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  const ans = await new Promise((res) => rl.question('\nWorkspace number (default 1): ', res));
  rl.close();

  const choice = ans.trim() === '' ? 0 : Number.parseInt(ans, 10) - 1;
  if (!files[choice]) {
    console.error('Invalid workspace selection.');
    process.exit(1);
  }
  return files[choice];
}

export function resolveWorkspaceRepos(workspaceFilePath, sharedDir) {
  const wsDir = path.dirname(workspaceFilePath);
  const raw = fs.readFileSync(workspaceFilePath, 'utf8');
  const parsed = JSON.parse(stripJsonCommentsAndTrailingCommas(raw));
  const realShared = fs.realpathSync(sharedDir);

  const repos = [];
  for (const folder of parsed.folders || []) {
    if (!folder.path) continue;
    const expanded = expandTilde(folder.path);
    const absPath = path.isAbsolute(expanded)
      ? path.normalize(expanded)
      : path.resolve(wsDir, expanded);

    const exists = fs.existsSync(absPath);
    const isShared = exists && fs.realpathSync(absPath) === realShared;
    if (isShared) continue;

    repos.push({
      name: folder.name || path.basename(absPath),
      dir: absPath,
      exists,
    });
  }
  return repos;
}

/**
 * Ensure the local Claude profile, its backup and the utility skill links are gitignored in repoDir.
 * Matches exact, non-comment, non-negated lines. Returns the entries that were added.
 */
export function ensureGitignore(repoDir) {
  const gitignorePath = path.join(repoDir, '.gitignore');
  const entries = [
    '.claude/settings.local.json',
    '.claude/settings.local.json.bak',
    // No trailing slash: a symlink is not matched by a directory-only pattern.
    ...[...LINKED_SKILLS].map((skill) => `.claude/skills/${skill}`),
  ];
  const current = fs.existsSync(gitignorePath) ? fs.readFileSync(gitignorePath, 'utf8') : '';
  const lines = current.split(/\r?\n/).map((l) => l.trim());
  const missing = entries.filter((e) => !lines.includes(e) && !lines.includes('/' + e));
  if (missing.length > 0) {
    const sep = current === '' || current.endsWith('\n') ? '' : '\n';
    fs.appendFileSync(gitignorePath, `${sep}\n# Claude Code local files\n${missing.join('\n')}\n`);
  }
  return missing;
}

// ---- Claude Code auto-compact window (project-specific) ----
export const AUTO_COMPACT_WINDOW = 400000;

// Anthropic model IDs used when running on a subscription (kept in sync with ~/.claude/settings.json modelSettings).
const KNOWN_MODEL_IDS = [
  'claude-opus-5-6', 'claude-opus-5-5', 'claude-opus-5', 'claude-opus-4-8', 'claude-opus-4-7',
  'claude-sonnet-5-6', 'claude-sonnet-5-5', 'claude-sonnet-5',
  'claude-fable-5-2', 'claude-fable-5-1', 'claude-fable-5',
  'claude-haiku-5-5',
];

/**
 * Return a copy of a settings object with modelSettings.<model>.autoCompactWindow
 * forced to AUTO_COMPACT_WINDOW for the known Claude models and every model named in env.
 * Other existing modelSettings keys are preserved.
 */
export function withAutoCompact(settings) {
  const out = { ...settings, modelSettings: { ...(settings.modelSettings || {}) } };
  const env = settings.env || {};
  const envModels = Object.entries(env)
    .filter(([k, v]) => v && (k === 'ANTHROPIC_MODEL' || /^ANTHROPIC_DEFAULT_.+_MODEL$/.test(k) || k === 'CLAUDE_CODE_SUBAGENT_MODEL'))
    .map(([, v]) => String(v));
  for (const id of new Set([...KNOWN_MODEL_IDS, ...envModels])) {
    out.modelSettings[id] = { ...(out.modelSettings[id] || {}), autoCompactWindow: AUTO_COMPACT_WINDOW };
  }
  return out;
}

/** Serialize a profile JSON file's content with the auto-compact window applied. */
export function renderProfile(srcPath) {
  const parsed = JSON.parse(fs.readFileSync(srcPath, 'utf8'));
  return JSON.stringify(withAutoCompact(parsed), null, 2) + '\n';
}

/** Names of skill folders (real dirs or symlinks to dirs) in the shared skills directory. */
export function listSharedSkills(sharedSkillsDir) {
  return fs
    .readdirSync(sharedSkillsDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() || (d.isSymbolicLink() && fs.statSync(path.join(sharedSkillsDir, d.name), { throwIfNoEntry: false })?.isDirectory()))
    .map((d) => d.name);
}

// Utility skills are symlinked, because they resolve their own link to write into claude-shared.
// Every other skill is copied, so the repository owns it and teammates and CI get it from Git.
const LINKED_SKILLS = new Set(['sync-openrouter-models', 'sync-openrouter-models-v2']);

/**
 * Install every shared skill into <repo>/.claude/skills: utility skills as symlinks, the rest as copies.
 * An existing copy of a shared workflow skill is replaced, so local edits to it are lost.
 * Skills that are not in the shared folder are never touched.
 */
export function installSkills(repo, sharedSkillsDir) {
  const repoSkillsDir = path.join(repo.dir, '.claude', 'skills');
  fs.mkdirSync(repoSkillsDir, { recursive: true });
  for (const skill of listSharedSkills(sharedSkillsDir)) {
    const dest = path.join(repoSkillsDir, skill);
    const source = path.join(sharedSkillsDir, skill);
    const st = fs.lstatSync(dest, { throwIfNoEntry: false });

    if (LINKED_SKILLS.has(skill)) {
      if (st?.isSymbolicLink() && fs.existsSync(dest) && fs.realpathSync(dest) === fs.realpathSync(source)) {
        console.log(`= [${repo.name}] .claude/skills/${skill} already linked`);
        continue;
      }
      const t = safeSymlink(dest, source, repo.name);
      if (t) console.log(`✓ [${repo.name}] Linked .claude/skills/${skill} -> ${t}`);
      continue;
    }

    // Never delete the source: .claude or .claude/skills may itself be a link into claude-shared.
    const resolved = path.join(fs.realpathSync(repoSkillsDir), skill);
    if (resolved === fs.realpathSync(source)) {
      console.warn(`⚠ [${repo.name}] Skipped .claude/skills/${skill}: it already resolves to the shared source`);
      continue;
    }
    if (st?.isSymbolicLink()) fs.unlinkSync(dest);
    else if (st) fs.rmSync(dest, { recursive: true });
    fs.cpSync(fs.realpathSync(source), dest, { recursive: true, filter: (f) => path.basename(f) !== '.DS_Store' });
    console.log(`✓ [${repo.name}] ${st ? 'Replaced' : 'Copied'} .claude/skills/${skill}`);
  }
}

/** Copy the workflow document into <repo>/docs, keeping the repository's own copy if it has one. */
export function copyWorkflowDoc(repo, sharedDir) {
  const rel = path.join('docs', 'AI-NATIVE-SDLC.md');
  const dest = path.join(repo.dir, rel);
  if (fs.lstatSync(dest, { throwIfNoEntry: false })) {
    console.log(`= [${repo.name}] ${rel} already exists (kept)`);
    return;
  }
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.copyFileSync(path.join(sharedDir, rel), dest);
  console.log(`✓ [${repo.name}] Copied ${rel}`);
}

/** readline helper: ask(question) resolves with the answer, or exits if input closes first. */
export function createAsk() {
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
  return { ask, close: () => rl.close() };
}
