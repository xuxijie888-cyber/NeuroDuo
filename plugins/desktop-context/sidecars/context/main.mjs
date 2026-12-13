// Sidecar backend for the Context Usage panel.
//
// Serves the panel and a /api/report endpoint that runs context_report.py (the
// same parser as the /context skill) on the open conversation's database. The
// model's context window and display name come from the app's live model
// catalog (GetAvailableModels), like the agy CLI.

import { execFile } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import https from 'node:https';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Response, SidecarApp } from 'sidecar_sdk';
import {
  applyRelayConfigAction,
  discoverLiveLsEndpoint,
  getEffectiveLsEnv,
  getRelayUiStatus,
  isConnectionRefusedError,
  setActiveLsOverride,
  startRelayDaemon,
} from './relay_engine.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const SCRIPT = join(HERE, 'context_report.py');
const GEMINI_DIR = process.env.ANTIGRAVITY_GEMINI_DIR || join(homedir(), '.gemini');
const PRIMARY_DASHBOARD_SCRIPT = join(GEMINI_DIR, 'config', 'skills', 'three-tier-memory', 'scripts', 'memory_dashboard.py');
const FALLBACK_DASHBOARD_SCRIPT = join(HERE, '..', '..', '..', '..', 'tools', 'memory_dashboard.py');
const DASHBOARD_SCRIPT = existsSync(PRIMARY_DASHBOARD_SCRIPT) ? PRIMARY_DASHBOARD_SCRIPT : FALLBACK_DASHBOARD_SCRIPT;

function resolveDashboardScript() {
  if (existsSync(PRIMARY_DASHBOARD_SCRIPT)) return PRIMARY_DASHBOARD_SCRIPT;
  if (existsSync(FALLBACK_DASHBOARD_SCRIPT)) return FALLBACK_DASHBOARD_SCRIPT;
  return DASHBOARD_SCRIPT;
}
const CONVERSATIONS = join(GEMINI_DIR, 'antigravity', 'conversations');
const DATA_DIR = process.env.ANTIGRAVITY_EXECUTABLE_DATA_DIR || join(HERE, '.data');
const CATALOG_PATH = join(DATA_DIR, 'model-catalog.json');
const CATALOG_TTL_MS = 10 * 60 * 1000;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const app = new SidecarApp();

// --- python -------------------------------------------------------------------

const PYTHON_CANDIDATES = process.platform === 'win32'
  ? [['python', []], ['py', ['-3']], ['python3', []]]
  : [['python3', []], ['python', []]];
let python = null;

function run(cmd, args, timeout = 20000) {
  return new Promise((resolve, reject) => {
    execFile(cmd, args, {
      timeout,
      maxBuffer: 16 * 1024 * 1024,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
      windowsHide: true,
    }, (err, stdout, stderr) => {
      if (!err) return resolve(stdout);
      const stderrText = String(stderr || '').trim();
      const stderrSummary = stderrText.length > 400 ? `${stderrText.slice(0, 400)}…` : stderrText;
      const isTimeout = Boolean(err.killed && err.code !== 'ERR_CHILD_PROCESS_STDIO_MAXBUFFER');
      if (isTimeout) {
        const msg = stderrSummary
          ? `${stderrSummary} (timeout after ${timeout}ms)`
          : `Subprocess timeout after ${timeout}ms`;
        return reject(new Error(msg));
      }
      if (stderrSummary) {
        return reject(new Error(stderrSummary));
      }
      const firstLine = String(err.message || 'Subprocess failed').split(/\r?\n/)[0].trim();
      const shortMsg = firstLine.length > 200 ? `${firstLine.slice(0, 200)}…` : firstLine;
      return reject(new Error(err.code ? `${shortMsg} (code ${err.code})` : shortMsg));
    });
  });
}

async function findPython() {
  if (python) return python;
  for (const [cmd, pre] of PYTHON_CANDIDATES) {
    try {
      const out = await run(cmd, [...pre, '--version'], 5000);
      if (/^Python 3\./.test(out.trim())) {
        python = { cmd, pre };
        return python;
      }
    } catch { /* try the next candidate */ }
  }
  throw new Error('Python 3 not found. Install it from python.org and restart Antigravity.');
}

// --- live model catalog -------------------------------------------------------

let catalogFetchedAt = 0;

function lsRequestOnce(addr, csrf, method, body) {
  if (!addr || !csrf) return Promise.reject(new Error('no language server address'));
  const base = new URL(addr.startsWith('http') ? addr : `http://${addr}`);
  const data = JSON.stringify(body);
  const transport = base.protocol === 'https:' ? https : http;
  return new Promise((resolve, reject) => {
    const req = transport.request({
      hostname: base.hostname,
      port: base.port,
      path: `/exa.language_server_pb.LanguageServerService/${method}`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Connect-Protocol-Version': '1',
        'x-codeium-csrf-token': csrf,
        'Content-Length': Buffer.byteLength(data),
      },
      timeout: 5000,
      rejectUnauthorized: false,
    }, (res) => {
      let text = '';
      res.on('data', (chunk) => { text += chunk; });
      res.on('end', () => {
        if (res.statusCode < 200 || res.statusCode >= 300) {
          reject(new Error(`${method}: HTTP ${res.statusCode}`));
          return;
        }
        try { resolve(JSON.parse(text)); } catch (e) { reject(e); }
      });
    });
    req.on('timeout', () => req.destroy(new Error(`${method}: timeout`)));
    req.on('error', reject);
    req.end(data);
  });
}

async function lsRequest(method, body) {
  const env = getEffectiveLsEnv(process.env);
  const addr = (env.ANTIGRAVITY_LS_ADDRESS || '').trim();
  const csrf = (env.ANTIGRAVITY_CSRF_TOKEN || '').trim();
  try {
    return await lsRequestOnce(addr, csrf, method, body);
  } catch (err) {
    const innerText = Array.isArray(err?.errors)
      ? err.errors.map((e) => `${e?.code || ''} ${e?.message || ''}`).join(' ')
      : '';
    const errText = `${err?.code || ''} ${err?.message || ''} ${innerText}`;
    if (!isConnectionRefusedError(errText)) {
      throw err;
    }
    const discovered = await discoverLiveLsEndpoint({ excludeAddress: addr });
    if (!discovered || !discovered.address) {
      throw err;
    }
    setActiveLsOverride(discovered);
    const nextEnv = getEffectiveLsEnv(process.env);
    return lsRequestOnce(
      (nextEnv.ANTIGRAVITY_LS_ADDRESS || '').trim(),
      (nextEnv.ANTIGRAVITY_CSRF_TOKEN || '').trim(),
      method,
      body,
    );
  }
}

async function refreshCatalog() {
  if (Date.now() - catalogFetchedAt < CATALOG_TTL_MS && existsSync(CATALOG_PATH)) return;
  catalogFetchedAt = Date.now();
  try {
    const resp = await lsRequest('GetAvailableModels', { metadata: { ideName: 'antigravity', extensionName: 'antigravity' } });
    const models = resp?.response?.models || resp?.models || {};
    const catalog = {};
    for (const [id, m] of Object.entries(models)) {
      const maxTokens = Number(m?.maxTokens) || 0;
      if (maxTokens > 0) catalog[id] = { maxTokens, displayName: m.displayName || '' };
    }
    if (Object.keys(catalog).length) {
      mkdirSync(DATA_DIR, { recursive: true });
      writeFileSync(CATALOG_PATH, JSON.stringify(catalog));
    }
  } catch (err) {
    console.error('[context] model catalog unavailable, using built-in limits:', err.message);
  }
}

// --- report -------------------------------------------------------------------

const cache = new Map(); // conversationId -> { key, report, subagentIds, hasRunning, cachedAt }

function workspacePath(uri) {
  if (!uri || !uri.startsWith('file:')) return '';
  let p = decodeURIComponent(uri.replace(/^file:\/\//, ''));
  if (/^\/[A-Za-z]:/.test(p)) p = p.slice(1);
  return p;
}

function fileStamp(path) {
  try {
    const s = statSync(path);
    return `${s.mtimeMs}:${s.size}`;
  } catch {
    return '-';
  }
}

function fileAgeMs(path, now) {
  try {
    return Math.max(0, now - statSync(path).mtimeMs);
  } catch {
    return Infinity;
  }
}

function buildCacheKey(db, workspace, subagentIds) {
  const subStamps = (subagentIds || [])
    .map((id) => `${id}:${fileStamp(join(CONVERSATIONS, `${id}.db`))}:${fileStamp(join(CONVERSATIONS, `${id}.db-wal`))}`)
    .join(',');
  return [fileStamp(db), fileStamp(`${db}-wal`), workspace, fileStamp(CATALOG_PATH), fileStamp(SCRIPT), subStamps].join('|');
}

async function report(conversationId, workspaceUri) {
  if (!UUID.test(conversationId || '')) {
    return { error: 'no-conversation' };
  }
  const db = join(CONVERSATIONS, `${conversationId}.db`);
  if (!existsSync(db)) {
    return { error: 'no-database' };
  }
  await refreshCatalog();
  const workspace = workspacePath(workspaceUri);
  const now = Date.now();
  const cached = cache.get(conversationId);
  const knownSubagentIds = cached?.subagentIds || [];
  const key = buildCacheKey(db, workspace, knownSubagentIds);
  if (cached && cached.key === key) {
    const ageMs = now - (cached.cachedAt || 0);
    const runningRefresh = Boolean(cached.hasRunning && ageMs > 4000);
    const walRecentlyActive = Boolean(!knownSubagentIds.length && ageMs > 3000 && fileAgeMs(`${db}-wal`, now) < 5000);
    if (!runningRefresh && !walRecentlyActive) return cached.report;
  }

  const { cmd, pre } = await findPython();
  const args = [...pre, SCRIPT, '--db', db, '--json'];
  if (existsSync(CATALOG_PATH)) args.push('--model-catalog', CATALOG_PATH);
  if (workspace) args.push('--workspace', workspace);
  const out = await run(cmd, args);
  const result = { ...JSON.parse(out), updatedAt: new Date().toISOString() };
  const subagentIds = (result.subagents || []).map((s) => s.id).filter(Boolean);
  const hasRunning = (result.subagents || []).some((s) => s.status === 'running');
  const nextKey = buildCacheKey(db, workspace, subagentIds);
  cache.set(conversationId, {
    key: nextKey,
    report: result,
    subagentIds,
    hasRunning,
    cachedAt: Date.now(),
  });
  return result;
}

app.page('/', () => new Response(readFileSync(join(HERE, 'index.html'), 'utf8'), {
  contentType: 'text/html; charset=utf-8',
  headers: {
    'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
    'Pragma': 'no-cache',
    'Expires': '0',
    'X-TTM-UI-Version': '3.1.5',
  },
}));

app.api('/api/report', async (data) => {
  try {
    const id = data?.conversationId || '';
    const ws = workspacePath(data?.workspace);
    const res = await report(id, data?.workspace);
    if (res && !res.error) {
      return { ...res, auto_relay: getRelayUiStatus(ws, id, { dataDir: DATA_DIR }) };
    }
    return res;
  } catch (err) {
    return { error: 'failed', message: err.message };
  }
}, 'GET');

app.api('/api/relay-config', async (data) => {
  try {
    const payload = data && typeof data === 'object' ? data : {};
    return applyRelayConfigAction({
      ...payload,
      workspace: workspacePath(payload.workspace) || payload.workspace || '',
      dataDir: DATA_DIR,
    });
  } catch (err) {
    return { ok: false, error: err.message };
  }
}, 'POST');

const LONG_HUB_ACTIONS = new Set(['embed_backfill', 'embed_backfill_all', 'doc_reindex', 'left_reindex', 'left_audit']);

// --- silent right-brain auto-backfill sleep-consolidation daemon -------------

const BACKFILL_BACKOFF_STEPS_MS = [
  5 * 60 * 1000,
  15 * 60 * 1000,
  30 * 60 * 1000,
  60 * 60 * 1000,
];
const BACKFILL_INITIAL_DELAY_MS = Math.max(
  1000,
  Number(process.env.TTM_AUTO_BACKFILL_INITIAL_DELAY_MS) || 15 * 1000,
);
const BACKFILL_INTERVAL_MS = Math.max(
  5000,
  Number(process.env.TTM_AUTO_BACKFILL_INTERVAL_MS) || 5 * 60 * 1000,
);
const BACKFILL_DEBOUNCE_MS = Math.max(
  500,
  Number(process.env.TTM_AUTO_BACKFILL_DEBOUNCE_MS) || 15 * 1000,
);

let backfillRunning = false;
let backfillFailStreak = 0;
let backfillNextAllowedAt = 0;
let backfillDebounceTimer = null;
let backfillDaemonStarted = false;

function resetBackfillBackoff() {
  backfillFailStreak = 0;
  backfillNextAllowedAt = 0;
}

function noteBackfillBackoff(reason) {
  const idx = Math.min(backfillFailStreak, BACKFILL_BACKOFF_STEPS_MS.length - 1);
  const delayMs = BACKFILL_BACKOFF_STEPS_MS[idx];
  backfillFailStreak = Math.min(backfillFailStreak + 1, BACKFILL_BACKOFF_STEPS_MS.length - 1);
  backfillNextAllowedAt = Date.now() + delayMs;
  console.error(
    `[context] auto-backfill backoff (${Math.round(delayMs / 60000)}m, streak=${backfillFailStreak}): ${reason}`,
  );
}

async function runAutoBackfillOnce(trigger) {
  if (backfillRunning) return;
  if (Date.now() < backfillNextAllowedAt) return;
  const scriptPath = resolveDashboardScript();
  if (!existsSync(scriptPath)) return;

  backfillRunning = true;
  try {
    const { cmd, pre } = await findPython();
    const reqJson = JSON.stringify({
      action: 'embed_backfill_all',
      payload: { limit: 150, respect_toggle: true },
    });
    const args = [...pre, scriptPath, '--cli-api', '--request-json', reqJson];
    const out = await run(cmd, args, 120000);
    const res = JSON.parse(out);
    if (!res || !res.ok) {
      noteBackfillBackoff(res?.error || `unhealthy response (${trigger})`);
      return;
    }
    if (res.skipped_reason) {
      return;
    }
    const updated = Number(res.updated_sections || 0) + Number(res.updated_nodes || 0);
    const remaining = Number(res.remaining_pending || 0);
    if (remaining > 0 && updated === 0) {
      noteBackfillBackoff(`zero progress with ${remaining} pending (${trigger})`);
      return;
    }
    if (updated > 0 || remaining === 0) {
      resetBackfillBackoff();
    }
  } catch (err) {
    noteBackfillBackoff(err?.message || String(err));
  } finally {
    backfillRunning = false;
  }
}

function scheduleDebouncedBackfill() {
  if (backfillDebounceTimer) {
    clearTimeout(backfillDebounceTimer);
    backfillDebounceTimer = null;
  }
  backfillDebounceTimer = setTimeout(() => {
    backfillDebounceTimer = null;
    runAutoBackfillOnce('poke').catch(() => {});
  }, BACKFILL_DEBOUNCE_MS);
  if (typeof backfillDebounceTimer.unref === 'function') backfillDebounceTimer.unref();
}

let backfillInitTimer = null;
let backfillLoopTimer = null;

function stopAutoBackfillDaemon() {
  if (backfillInitTimer) {
    clearTimeout(backfillInitTimer);
    backfillInitTimer = null;
  }
  if (backfillLoopTimer) {
    clearInterval(backfillLoopTimer);
    backfillLoopTimer = null;
  }
  backfillDaemonStarted = false;
}

function startAutoBackfillDaemon() {
  if (backfillDaemonStarted) return;
  backfillDaemonStarted = true;

  backfillInitTimer = setTimeout(() => {
    runAutoBackfillOnce('startup').catch(() => {});
  }, BACKFILL_INITIAL_DELAY_MS);
  if (typeof backfillInitTimer.unref === 'function') backfillInitTimer.unref();

  backfillLoopTimer = setInterval(() => {
    runAutoBackfillOnce('interval').catch(() => {});
  }, BACKFILL_INTERVAL_MS);
  if (typeof backfillLoopTimer.unref === 'function') backfillLoopTimer.unref();
}

function buildHubCliRequest(data) {
  const raw = data && typeof data === 'object' ? data : {};
  const action = String(raw.action || '').trim();
  const inner = raw.payload && typeof raw.payload === 'object' ? raw.payload : {};
  const mergedPayload = { ...raw, ...inner };
  delete mergedPayload.action;
  delete mergedPayload.payload;
  if (mergedPayload.workspace) {
    mergedPayload.workspace = workspacePath(mergedPayload.workspace) || mergedPayload.workspace;
  }
  const reqJson = JSON.stringify({ action, payload: mergedPayload });
  const hasSecretField = typeof mergedPayload.api_key === 'string' && mergedPayload.api_key.length > 0;
  return {
    action,
    payload: mergedPayload,
    reqJson,
    useRequestFile: reqJson.length > 8000 || hasSecretField,
  };
}

app.api('/api/hub', async (data) => {
  let reqFile = '';
  try {
    const { action, reqJson, useRequestFile } = buildHubCliRequest(data);
    if (action === 'embed_save' || action === 'embed_ping' || action === 'embed_backfill') {
      resetBackfillBackoff();
    }

    const scriptPath = resolveDashboardScript();
    if (!existsSync(scriptPath)) {
      return { ok: false, error: `memory_dashboard.py not found: ${scriptPath}` };
    }
    const { cmd, pre } = await findPython();

    let args;
    if (useRequestFile) {
      mkdirSync(DATA_DIR, { recursive: true });
      reqFile = join(DATA_DIR, `hub-req-${Date.now()}-${Math.random().toString(16).slice(2, 8)}.json`);
      writeFileSync(reqFile, reqJson, { encoding: 'utf8', mode: 0o600 });
      args = [...pre, scriptPath, '--cli-api', '--request-file', reqFile];
    } else {
      args = [...pre, scriptPath, '--cli-api', '--request-json', reqJson];
    }

    const hubTimeoutMs = LONG_HUB_ACTIONS.has(action)
      ? 120000
      : (action === 'embed_ping' ? 35000 : 25000);
    const out = await run(cmd, args, hubTimeoutMs);
    return JSON.parse(out);
  } catch (err) {
    return { ok: false, error: err.message };
  } finally {
    if (reqFile && existsSync(reqFile)) {
      try { unlinkSync(reqFile); } catch { /* ignore cleanup errors */ }
    }
  }
}, 'POST');

app.run();
refreshCatalog();
startAutoBackfillDaemon();
startRelayDaemon({
  onPokeBackfill: () => scheduleDebouncedBackfill(),
  onSuperseded: ({ reason } = {}) => {
    console.error(`[context] sidecar superseded (${reason || 'owner_changed'}); clearing backfill timers and exiting`);
    stopAutoBackfillDaemon();
    setTimeout(() => process.exit(0), 50);
  },
}).catch((err) => {
  console.error('[context] relay daemon unavailable:', err.message);
});
