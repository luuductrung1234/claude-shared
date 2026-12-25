#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';
import { selectWorkspaceFile, parseArgs, stripJsonCommentsAndTrailingCommas, expandTilde } from './workspace-utils.mjs';

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const { sharedDir, explicitWs } = parseArgs(process.argv, scriptsDir);

/** [start, end) offsets of each object in the top-level "folders" array. */
function folderSpans(raw) {
  // Strings and comments are matched as whole tokens so brackets inside them are ignored.
  const tokens = /"(?:\\.|[^"\\])*"|\/\/[^\n]*|\/\*[\s\S]*?\*\/|[{}[\]]/g;
  const spans = [];
  let depth = 0;
  let lastKey = null;
  let inFolders = false;
  let start = 0;
  for (const { 0: tok, index } of raw.matchAll(tokens)) {
    if (tok[0] === '"') {
      if (depth === 1) lastKey = tok;
    } else if (tok === '{' || tok === '[') {
      if (depth === 1 && tok === '[' && lastKey === '"folders"') inFolders = true;
      if (depth === 2 && inFolders && tok === '{') start = index;
      depth++;
    } else if (tok === '}' || tok === ']') {
      depth--;
      if (depth === 2 && inFolders && tok === '}') spans.push([start, index + 1]);
      if (depth === 1 && inFolders) return spans;
    }
  }
  return spans;
}

/** Move folder `idx` to the top; separators and comments between entries stay where they are. */
function moveToTop(raw, spans, idx) {
  const blocks = spans.map(([s, e]) => raw.slice(s, e));
  blocks.unshift(...blocks.splice(idx, 1));
  let out = '';
  let pos = 0;
  spans.forEach(([s, e], i) => {
    out += raw.slice(pos, s) + blocks[i];
    pos = e;
  });
  return out + raw.slice(pos);
}

(async () => {
  const wsFile = await selectWorkspaceFile(sharedDir, explicitWs);
  const raw = fs.readFileSync(wsFile, 'utf8');
  const folders = JSON.parse(stripJsonCommentsAndTrailingCommas(raw)).folders || [];
  const spans = folderSpans(raw);
  if (folders.length === 0 || spans.length !== folders.length) {
    throw new Error(`Cannot read the "folders" list in ${wsFile}`);
  }

  console.log(`\nActive workspace: ${path.basename(wsFile)}\n`);
  folders.forEach((f, i) => {
    const dir = path.resolve(path.dirname(wsFile), expandTilde(f.path || ''));
    const name = f.name || path.basename(dir);
    console.log(`  [${i + 1}] ${name} (${dir})${i === 0 ? '  <- current' : ''}`);
  });

  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  const ans = await new Promise((res) => {
    rl.once('close', () => res(''));
    rl.question('\nSwitch to folder number: ', res);
  });
  rl.close();

  // A non-zero exit stops the task sequence, so the window is not reloaded.
  const idx = Number(ans.trim()) - 1;
  if (!folders[idx]) throw new Error('No valid folder selected; nothing changed.');

  if (idx === 0) {
    console.log('\nAlready the working directory; workspace file unchanged.');
    return;
  }
  fs.writeFileSync(wsFile, moveToTop(raw, spans, idx));
  console.log(`\n✓ Moved folder ${idx + 1} to the top of ${path.basename(wsFile)}`);
})().catch((e) => {
  console.error(`Error: ${e.message}`);
  process.exit(1);
});
