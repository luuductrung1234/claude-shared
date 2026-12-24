#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';

let raw = '';
try {
  raw = fs.readFileSync(0, 'utf8');
} catch {
  process.exit(0);
}

let data = {};
try {
  data = JSON.parse(raw || '{}');
} catch {
  data = {};
}

const currentDir = data?.workspace?.current_dir || process.cwd();
const projectDir = data?.workspace?.project_dir || currentDir;
const dirName = path.basename(currentDir);
const modelName = data?.model?.display_name || data?.model?.id || 'Claude';
const usedPct = Math.floor(Number(data?.context_window?.used_percentage)) || 0;

const localSettingsPath = path.join(projectDir, '.claude', 'settings.local.json');
let badge = '\x1b[32m[SUB]\x1b[0m';

if (fs.existsSync(localSettingsPath)) {
  try {
    const cfg = JSON.parse(fs.readFileSync(localSettingsPath, 'utf8'));
    const env = cfg?.env || {};
    const baseUrl = String(env.ANTHROPIC_BASE_URL || '');
    const models = [
      env.ANTHROPIC_MODEL,
      env.ANTHROPIC_DEFAULT_OPUS_MODEL,
      env.ANTHROPIC_DEFAULT_SONNET_MODEL,
      env.ANTHROPIC_DEFAULT_HAIKU_MODEL,
    ]
      .filter(Boolean)
      .map(String);

    if (baseUrl.includes('openrouter.ai')) {
      const isFree =
        models.length > 0 &&
        models.every((m) => m.endsWith(':free') || m === 'openrouter/free');
      badge = isFree ? '\x1b[36m[OR-FREE]\x1b[0m' : '\x1b[33m[OR-PAID]\x1b[0m';
    }
  } catch {
    badge = '\x1b[31m[CFG-ERR]\x1b[0m';
  }
}

process.stdout.write(`${badge} ${modelName} | ${dirName} | ${usedPct}% ctx`);
