// Auto-Relay engine for 256k context cross-session handoff.
// Pure Node.js standard library (zero sidecar_sdk dependency) for isolated unit testing.

import { execFile } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import {
  appendFileSync,
  closeSync,
  existsSync,
  mkdirSync,
  openSync,
  readdirSync,
  readFileSync,
  readSync,
  renameSync,
  statSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import { homedir } from 'node:os';
import { basename, delimiter, dirname, extname, join, resolve, sep } from 'node:path';

export const DEFAULT_MAX_AUTO_RELAY_HOPS = 5;
export const DEFAULT_WARN_RATIO = 0.72;
export const LARGE_WINDOW_ADAPTIVE_RATIO = 0.62;
export const DEFAULT_RELAY_MODEL_MODE = 'inherit';
export const AUTO_RELAY_PROMPT_PREFIX = '[🔗 Three-Tier Memory 自动跨窗接力';

const UUID_RE = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
const UUID_EXACT_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const UUID_GLOBAL_RE = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/gi;
const STALE_CROSS_SESSION_FAILED_SEC = 1800;
const RELAY_MODEL_MODES = new Set(['inherit', 'pinned', 'system']);
const SAFE_MODEL_ID_RE = /^[A-Za-z0-9._:/-]+$/;
const SAFE_CID_SEGMENT_RE = /^[A-Za-z0-9._-]+$/;
const TRANSCRIPT_TAIL_BYTES = 131072;
const STANDBY_READY_MARKER_RE = /<!--\s*AUTO_SYNTHESIZED\s*:\s*STANDBY_READY\s*-->/i;
const AUTO_SYNTHESIZED_MARKER_RE = /<!--\s*AUTO_SYNTHESIZED\s*:/i;
const RELAY_EVENTS_MAX_LINES = 200;
const RELAY_EVENTS_MAX_BYTES = 128 * 1024;
const RELAY_HOOK_TIMEOUT_MS = 10000;

export function expandTilde(p) {
  const s = String(p || '').trim();
  if (!s) return '';
  if (s === '~') return homedir();
  if (s.startsWith('~/') || s.startsWith('~\\')) {
    return join(homedir(), s.slice(2));
  }
  return s;
}

export function getAntigravityDir() {
  const geminiDir = (process.env.ANTIGRAVITY_GEMINI_DIR || '').trim()
    ? expandTilde(process.env.ANTIGRAVITY_GEMINI_DIR.trim())
    : join(homedir(), '.gemini');
  return join(geminiDir, 'antigravity');
}

export function getRelayStateDir() {
  const envDir = (process.env.TTM_RELAY_STATE_DIR || '').trim();
  if (envDir) {
    return resolve(expandTilde(envDir));
  }
  return join(getAntigravityDir(), 'context_relay');
}

function cleanWorkspaceInput(ws) {
  let s = String(ws || '').trim();
  if (!s) return '';
  if (s.startsWith('file:')) {
    try {
      s = decodeURIComponent(s.replace(/^file:\/\//, ''));
    } catch {
      s = s.replace(/^file:\/\//, '');
    }
    if (/^\/[A-Za-z]:/.test(s)) s = s.slice(1);
  }
  return expandTilde(s);
}

export function normWsKey(ws) {
  const cleaned = cleanWorkspaceInput(ws);
  if (!cleaned) return '';
  let abs = resolve(cleaned);
  if (process.platform === 'win32') {
    abs = abs.toLowerCase();
  }
  abs = abs.replace(/\\/g, '/').replace(/\/+$/, '');
  return abs;
}

function normalizeWarnRatio(val, fallback = DEFAULT_WARN_RATIO) {
  if (val === undefined || val === null || val === '' || typeof val === 'boolean') {
    return fallback;
  }
  const n = Number(val);
  if (!Number.isFinite(n)) return fallback;
  const clamped = Math.max(0.45, Math.min(0.85, n));
  return Math.round(clamped * 100) / 100;
}

export function normalizeRelayModelMode(val, fallback = DEFAULT_RELAY_MODEL_MODE) {
  const fbRaw = String(fallback || '').trim().toLowerCase();
  const fb = RELAY_MODEL_MODES.has(fbRaw) ? fbRaw : DEFAULT_RELAY_MODEL_MODE;
  if (val === undefined || val === null || typeof val === 'boolean') {
    return fb;
  }
  const s = String(val).trim().toLowerCase();
  return RELAY_MODEL_MODES.has(s) ? s : fb;
}

export function sanitizeRelayModelId(val) {
  if (val === undefined || val === null || typeof val === 'boolean' || typeof val === 'object') {
    return '';
  }
  const raw = String(val).trim();
  if (!raw || !SAFE_MODEL_ID_RE.test(raw)) {
    return '';
  }
  return raw.slice(0, 128);
}

function extractModelFromTranscriptRecord(obj) {
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return '';
  const candidates = [
    obj.model,
    obj.modelId,
    obj.model_id,
    obj.metadata?.model,
    obj.response?.model,
    obj.usage?.model,
  ];
  for (const cand of candidates) {
    if (typeof cand === 'string') {
      const clean = sanitizeRelayModelId(cand);
      if (clean) return clean;
    } else if (cand && typeof cand === 'object' && !Array.isArray(cand)) {
      for (const nested of [cand.id, cand.model, cand.name]) {
        if (typeof nested === 'string') {
          const clean = sanitizeRelayModelId(nested);
          if (clean) return clean;
        }
      }
    }
  }
  return '';
}

export function detectConversationModel(conversationId, antigravityDir = getAntigravityDir()) {
  const cid = String(conversationId || '').trim();
  if (!cid || !SAFE_CID_SEGMENT_RE.test(cid) || cid === '.' || cid === '..') {
    return '';
  }
  const baseDir = expandTilde(antigravityDir) || getAntigravityDir();
  const transcriptPath = join(baseDir, 'brain', cid, '.system_generated', 'logs', 'transcript.jsonl');
  if (!existsSync(transcriptPath)) return '';
  let fd = null;
  try {
    const st = statSync(transcriptPath);
    const size = Number(st.size) || 0;
    if (size <= 0) return '';
    const readLen = Math.min(size, TRANSCRIPT_TAIL_BYTES);
    const offset = size - readLen;
    fd = openSync(transcriptPath, 'r');
    const buf = Buffer.allocUnsafe(readLen);
    let totalRead = 0;
    while (totalRead < readLen) {
      const n = readSync(fd, buf, totalRead, readLen - totalRead, offset + totalRead);
      if (n <= 0) break;
      totalRead += n;
    }
    const text = buf.subarray(0, totalRead).toString('utf8');
    const lines = text.split(/\r?\n/);
    const fallbackRe = /"model"\s*:\s*"([^"]+)"/g;
    for (let i = lines.length - 1; i >= 0; i--) {
      const line = lines[i].trim();
      if (!line) continue;
      try {
        const parsed = JSON.parse(line);
        const found = extractModelFromTranscriptRecord(parsed);
        if (found) return found;
      } catch {
        let lastValid = '';
        fallbackRe.lastIndex = 0;
        let m;
        while ((m = fallbackRe.exec(line)) !== null) {
          const clean = sanitizeRelayModelId(m[1]);
          if (clean) lastValid = clean;
        }
        if (lastValid) return lastValid;
      }
    }
    return '';
  } catch {
    return '';
  } finally {
    if (fd !== null) {
      try {
        closeSync(fd);
      } catch {
        // ignore close errors
      }
    }
  }
}

export function resolveRelaySpawnModel({
  wsEntry = {},
  sourceConversationId = '',
  sourceModel = '',
  antigravityDir = getAntigravityDir(),
} = {}) {
  const entry = wsEntry && typeof wsEntry === 'object' ? wsEntry : {};
  const mode = normalizeRelayModelMode(entry.relay_model_mode, DEFAULT_RELAY_MODEL_MODE);
  const pinned = sanitizeRelayModelId(entry.relay_model || '');
  if (mode === 'pinned' && pinned) {
    return { model: pinned, source: 'pinned', mode: 'pinned' };
  }
  if (mode === 'system') {
    return { model: '', source: 'system', mode: 'system' };
  }
  const detected = detectConversationModel(sourceConversationId, antigravityDir);
  const inherited = detected || sanitizeRelayModelId(sourceModel || '');
  if (inherited) {
    return { model: inherited, source: 'inherited', mode: 'inherit' };
  }
  return { model: '', source: 'system', mode: 'inherit' };
}

function buildModelsCatalogList(rawCatalog, extraModels = []) {
  const seen = new Set();
  const items = [];
  if (Array.isArray(rawCatalog)) {
    for (const entry of rawCatalog) {
      if (!entry || typeof entry !== 'object') continue;
      const id = sanitizeRelayModelId(entry.id);
      if (!id || seen.has(id)) continue;
      const low = id.toLowerCase();
      if (low.startsWith('tab_') || low.endsWith('-image')) continue;
      const displayName = String(entry.displayName || '').trim();
      if (!displayName) continue;
      const maxTokens = Math.max(0, Number(entry.maxTokens) || 0);
      seen.add(id);
      items.push({ id, displayName, maxTokens });
    }
  } else if (rawCatalog && typeof rawCatalog === 'object') {
    for (const [rawId, entry] of Object.entries(rawCatalog)) {
      const id = sanitizeRelayModelId(rawId);
      if (!id || seen.has(id)) continue;
      const low = id.toLowerCase();
      if (low.startsWith('tab_') || low.endsWith('-image')) continue;
      if (!entry || typeof entry !== 'object' || Array.isArray(entry)) continue;
      const displayName = String(entry.displayName || '').trim();
      if (!displayName) continue;
      const maxTokens = Math.max(0, Number(entry.maxTokens) || 0);
      seen.add(id);
      items.push({ id, displayName, maxTokens });
    }
  }
  for (const extra of Array.isArray(extraModels) ? extraModels : []) {
    const isObj = extra && typeof extra === 'object' && !Array.isArray(extra);
    const id = sanitizeRelayModelId(isObj ? extra.id : extra);
    if (!id || seen.has(id)) continue;
    const displayName = (isObj ? String(extra.displayName || '').trim() : '') || id;
    const maxTokens = isObj ? Math.max(0, Number(extra.maxTokens) || 0) : 0;
    seen.add(id);
    items.push({ id, displayName, maxTokens });
  }
  items.sort((a, b) => {
    const da = a.displayName.toLowerCase();
    const db = b.displayName.toLowerCase();
    if (da !== db) return da < db ? -1 : 1;
    return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
  });
  return items;
}

export function loadAvailableModelsCatalog({
  antigravityDir = getAntigravityDir(),
  dataDir = '',
  extraModels = [],
} = {}) {
  const candidates = [];
  const cleanDataDir = expandTilde(dataDir);
  if (cleanDataDir) {
    candidates.push(join(cleanDataDir, 'model-catalog.json'));
  }
  const baseAgy = expandTilde(antigravityDir) || getAntigravityDir();
  candidates.push(join(baseAgy, 'sidecar_data', 'desktop-context', 'context', 'data', 'model-catalog.json'));

  let rawCatalog = null;
  for (const filePath of candidates) {
    if (!existsSync(filePath)) continue;
    try {
      const raw = readFileSync(filePath, 'utf8').trim();
      if (!raw) continue;
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === 'object') {
        rawCatalog = parsed;
        break;
      }
    } catch {
      continue;
    }
  }
  return buildModelsCatalogList(rawCatalog, extraModels);
}

function defaultRelayState() {
  return {
    enabled: true,
    max_auto_hops: DEFAULT_MAX_AUTO_RELAY_HOPS,
    warn_ratio: DEFAULT_WARN_RATIO,
    adaptive_large_window: true,
    on_relay_spawned_hook: '',
    workspaces: {},
    dispatched_fingerprints: [],
    jobs: [],
  };
}

export function loadRelayState(stateDir = getRelayStateDir()) {
  const base = defaultRelayState();
  const stateFile = join(stateDir, 'relay_state.json');
  if (!existsSync(stateFile)) return base;
  try {
    const raw = readFileSync(stateFile, 'utf8').trim();
    if (!raw) return base;
    const loaded = JSON.parse(raw);
    if (!loaded || typeof loaded !== 'object' || Array.isArray(loaded)) return base;
    const parsedMax = parseInt(loaded.max_auto_hops ?? DEFAULT_MAX_AUTO_RELAY_HOPS, 10);
    return {
      ...loaded,
      enabled: typeof loaded.enabled === 'boolean' ? loaded.enabled : true,
      max_auto_hops: Number.isFinite(parsedMax) && parsedMax >= 1 ? Math.min(100, parsedMax) : DEFAULT_MAX_AUTO_RELAY_HOPS,
      warn_ratio: normalizeWarnRatio(loaded.warn_ratio, DEFAULT_WARN_RATIO),
      adaptive_large_window: typeof loaded.adaptive_large_window === 'boolean' ? loaded.adaptive_large_window : true,
      on_relay_spawned_hook: typeof loaded.on_relay_spawned_hook === 'string'
        ? loaded.on_relay_spawned_hook.trim()
        : '',
      workspaces: loaded.workspaces && typeof loaded.workspaces === 'object' && !Array.isArray(loaded.workspaces)
        ? loaded.workspaces
        : {},
      dispatched_fingerprints: Array.isArray(loaded.dispatched_fingerprints)
        ? loaded.dispatched_fingerprints.map((x) => String(x))
        : [],
      jobs: Array.isArray(loaded.jobs)
        ? loaded.jobs.filter((x) => x && typeof x === 'object' && !Array.isArray(x))
        : [],
    };
  } catch {
    return base;
  }
}

function atomicWriteJson(targetPath, obj) {
  const dir = dirname(targetPath);
  mkdirSync(dir, { recursive: true });
  const payload = `${JSON.stringify(obj, null, 2)}\n`;
  const tmpPath = join(dir, `.${basename(targetPath)}.${process.pid}.${randomBytes(4).toString('hex')}.tmp`);
  try {
    writeFileSync(tmpPath, payload, 'utf8');
    try {
      renameSync(tmpPath, targetPath);
    } catch (err) {
      if (err && (err.code === 'EPERM' || err.code === 'EACCES' || err.code === 'EBUSY')) {
        writeFileSync(targetPath, payload, 'utf8');
        try { unlinkSync(tmpPath); } catch { /* ignore */ }
      } else {
        throw err;
      }
    }
  } catch (err) {
    try {
      if (existsSync(tmpPath)) unlinkSync(tmpPath);
    } catch { /* ignore */ }
    throw err;
  }
}

function atomicWriteText(targetPath, text) {
  const dir = dirname(targetPath);
  mkdirSync(dir, { recursive: true });
  const payload = String(text ?? '');
  const tmpPath = join(dir, `.${basename(targetPath)}.${process.pid}.${randomBytes(4).toString('hex')}.tmp`);
  try {
    writeFileSync(tmpPath, payload, 'utf8');
    try {
      renameSync(tmpPath, targetPath);
    } catch (err) {
      if (err && (err.code === 'EPERM' || err.code === 'EACCES' || err.code === 'EBUSY')) {
        writeFileSync(targetPath, payload, 'utf8');
        try { unlinkSync(tmpPath); } catch { /* ignore */ }
      } else {
        throw err;
      }
    }
  } catch (err) {
    try {
      if (existsSync(tmpPath)) unlinkSync(tmpPath);
    } catch { /* ignore */ }
    throw err;
  }
}

export function saveRelayState(stateObj, stateDir = getRelayStateDir()) {
  const next = { ...stateObj };
  if (Array.isArray(next.dispatched_fingerprints) && next.dispatched_fingerprints.length > 40) {
    next.dispatched_fingerprints = next.dispatched_fingerprints.slice(-40);
  }
  if (Array.isArray(next.jobs) && next.jobs.length > 40) {
    next.jobs = next.jobs.slice(-40);
  }
  atomicWriteJson(join(stateDir, 'relay_state.json'), next);
}

function expandBatVars(rawPath, batDir) {
  let s = String(rawPath || '').trim();
  if (!s) return '';
  if (batDir) {
    s = s.replace(/%~dp0[\\/]?/gi, `${batDir}${sep}`);
  }
  s = s.replace(/%([A-Za-z_][A-Za-z0-9_]*)%/g, (full, name) => process.env[name] || full);
  return resolve(s);
}

export function extractExeFromBat(batContent, batPath = '') {
  const text = String(batContent || '');
  const batDir = batPath ? dirname(batPath) : '';
  const candidates = [];
  for (const m of text.matchAll(/"([^"\r\n]+?\.exe)"/gi)) {
    candidates.push(m[1]);
  }
  for (const m of text.matchAll(/(?:^|[\s@])((?:[A-Za-z]:[\\/]|%[A-Za-z0-9_~]+%[\\/])[^\s"\r\n]*?\.exe)/gim)) {
    candidates.push(m[1]);
  }
  for (const raw of candidates) {
    const base = raw.split(/[\\/]/).pop()?.toLowerCase() || '';
    if (base === 'cmd.exe' || base === 'powershell.exe' || base === 'pwsh.exe') continue;
    const full = expandBatVars(raw, batDir);
    if (existsSync(full)) return full;
  }
  return '';
}

export function resolveAgentApiBinary() {
  const mockJs = (process.env.TTM_AGENTAPI_MOCK_JS || '').trim();
  if (mockJs) {
    return {
      file: process.execPath,
      prefixArgs: ['--no-warnings', expandTilde(mockJs), 'agentapi'],
      mode: 'mock_js',
    };
  }

  const hostExeRaw = (process.env.ANTIGRAVITY_AGENTAPI_EXE || '').trim();
  if (hostExeRaw) {
    const hostExe = expandTilde(hostExeRaw);
    if (existsSync(hostExe)) {
      return {
        file: hostExe,
        prefixArgs: ['agentapi'],
        mode: 'host_env',
      };
    }
  }

  if (process.platform === 'win32') {
    const batCandidates = [join(homedir(), '.gemini', 'antigravity', 'bin', 'agentapi.bat')];
    for (const dir of String(process.env.PATH || '').split(delimiter)) {
      const trimmed = dir.trim();
      if (trimmed) batCandidates.push(join(trimmed, 'agentapi.bat'));
    }
    const seen = new Set();
    for (const batPath of batCandidates) {
      const key = batPath.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      if (!existsSync(batPath)) continue;
      try {
        const content = readFileSync(batPath, 'utf8');
        const exe = extractExeFromBat(content, batPath);
        if (exe) {
          return {
            file: exe,
            prefixArgs: ['agentapi'],
            mode: 'windows_bat_exe',
          };
        }
      } catch { /* try next candidate */ }
    }

    const fallbackExe = join(
      process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local'),
      'Programs',
      'antigravity',
      'resources',
      'bin',
      'language_server.exe',
    );
    if (existsSync(fallbackExe)) {
      return {
        file: fallbackExe,
        prefixArgs: ['agentapi'],
        mode: 'windows_fallback_exe',
      };
    }
  }

  return {
    file: 'agentapi',
    prefixArgs: [],
    mode: 'path_binary',
  };
}

export function extractRelaySummary(relayFile) {
  const fallback = '256k 满血续跑';
  const pathStr = String(relayFile || '').trim();
  if (!pathStr || !existsSync(pathStr)) return fallback;
  let head = '';
  let fd = null;
  try {
    fd = openSync(pathStr, 'r');
    const buf = Buffer.alloc(2048);
    const bytesRead = readSync(fd, buf, 0, 2048, 0);
    head = buf.subarray(0, bytesRead).toString('utf8');
  } catch {
    return fallback;
  } finally {
    if (fd !== null) {
      try { closeSync(fd); } catch { /* ignore */ }
    }
  }

  const withoutComments = head
    .replace(/<!--[\s\S]*?-->/g, '')
    .replace(/<!--[\s\S]*$/g, '');

  for (const rawLine of withoutComments.split(/\r?\n/)) {
    const cleaned = rawLine
      .replace(/^[\s#*>\-+`]+/, '')
      .replace(/["'`\r\n\t]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    if (!cleaned) continue;
    const chars = Array.from(cleaned).slice(0, 28).join('').trim();
    if (chars) return chars;
  }
  return fallback;
}

function readRelayFileHead(relayFile, maxBytes = 2048) {
  const filePath = String(relayFile || '').trim();
  if (!filePath || !existsSync(filePath)) return '';
  let fd = null;
  try {
    fd = openSync(filePath, 'r');
    const buf = Buffer.allocUnsafe(maxBytes);
    const bytesRead = readSync(fd, buf, 0, maxBytes, 0);
    if (bytesRead <= 0) return '';
    return buf.subarray(0, bytesRead).toString('utf8');
  } catch {
    return '';
  } finally {
    if (fd !== null) {
      try { closeSync(fd); } catch { /* ignore */ }
    }
  }
}

export function detectRelayStandbyMode(relayFile) {
  const head = readRelayFileHead(relayFile, 2048);
  if (!head) return false;
  return STANDBY_READY_MARKER_RE.test(head);
}

export function buildAutoRelayPrompt({ hopIndex, maxHops, sourceConversationId, standbyReady = false }) {
  const src = String(sourceConversationId || '').trim() || 'unknown';
  if (standbyReady) {
    return [
      `${AUTO_RELAY_PROMPT_PREFIX} #${hopIndex}/${maxHops} | 前序会话: ${src}]`,
      '前序主窗口本轮任务已收尾，因上下文逼近换窗软红线由系统自动兜底预热换窗（STANDBY_READY）。**严禁重复执行前序已完成的操作或代码改动！**请仅读取 `.memory_cache/SESSION_RELAY.md` 并立即重命名为 `.memory_cache/SESSION_RELAY.consumed.md` 防止重复触发，随后简短确认已接棒就绪并等待用户或上游新指令。',
    ].join('\n');
  }
  return [
    `${AUTO_RELAY_PROMPT_PREFIX} #${hopIndex}/${maxHops} | 前序会话: ${src}]`,
    '前序主窗口因逼近上下文换窗水位已将当棒进度落盘至薄交接单 .memory_cache/SESSION_RELAY.md 并安全停机。请立即执行无损接力：',
    '1. 优先读取薄交接单 .memory_cache/SESSION_RELAY.md 恢复当棒切面与靶标，接手后立即重命名为 .memory_cache/SESSION_RELAY.consumed.md 防止后续重复触发；',
    '2. 结合 SessionStart 已注入的北极星全貌简报，强制携带当棒靶标调用 neural_wakeup 获取海马体 O(1) 外科手术切片与在途双向突触共振（仅在全局架构重构或最终同步封版时才按需读取 PROJECT_HANDOVER.md，严禁开窗盲目全量通读）；',
    '3. 严格遵守神经制导（neural_wakeup / locate_symbols）与子代理算术行号预算纪律继续推进剩余任务直至闭环；若再次逼近换窗水位仍未收尾，写入首行含 <!-- AUTO_RELAY: READY --> 且 <= 4 KB 的薄交接单 .memory_cache/SESSION_RELAY.md（历史阶段折叠单行，历史细节由 Stop 钩子自动归档双脑海马体）后结束回复即可继续自动接力。',
  ].join('\n');
}

function parseJsonLoose(raw) {
  const s = String(raw || '').trim();
  if (!s) return null;
  try {
    return JSON.parse(s);
  } catch {
    const lines = s.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    for (let i = lines.length - 1; i >= 0; i--) {
      if (lines[i].startsWith('{') && lines[i].endsWith('}')) {
        try { return JSON.parse(lines[i]); } catch { /* next */ }
      }
    }
    const first = s.indexOf('{');
    const last = s.lastIndexOf('}');
    if (first >= 0 && last > first) {
      try { return JSON.parse(s.slice(first, last + 1)); } catch { /* ignore */ }
    }
    return null;
  }
}

const CONN_REFUSED_RE = /\b(?:unavailable|econnrefused|econnreset)\b|actively refused|connectex|dial tcp|error while dialing|connection refused|socket hang up/i;
const SIDECAR_EVENT_WARN_RE = /Warning:\s*failed to record sidecar event/i;
const RECONNECT_BACKOFF_MS = 8000;

let activeLsOverride = null;
let activeDaemonOwner = null;
let reconnectBackoffUntil = 0;

export function isPidAlive(pid) {
  const n = Number(pid);
  if (!Number.isInteger(n) || n <= 0) return false;
  if (n === process.pid) return true;
  try {
    process.kill(n, 0);
    return true;
  } catch (err) {
    if (err && err.code === 'EPERM') return true;
    return false;
  }
}

export function isConnectionRefusedError(text) {
  const s = String(text || '');
  if (!s) return false;
  return CONN_REFUSED_RE.test(s);
}

export function isSidecarEventWarningOnly(stderrText) {
  const lines = String(stderrText || '')
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  if (lines.length === 0) return false;
  return lines.every((l) => SIDECAR_EVENT_WARN_RE.test(l));
}

function tcpProbeHostPort(host, port, timeoutMs) {
  return new Promise((resolvePromise) => {
    let settled = false;
    const socket = new net.Socket();
    const finish = (ok) => {
      if (settled) return;
      settled = true;
      socket.removeAllListeners();
      try { socket.destroy(); } catch { /* ignore */ }
      resolvePromise(ok);
    };
    socket.setTimeout(timeoutMs);
    socket.once('connect', () => finish(true));
    socket.once('timeout', () => finish(false));
    socket.once('error', () => finish(false));
    try {
      socket.connect({ host, port });
    } catch {
      finish(false);
    }
  });
}

export async function tcpProbePort(port, timeoutMs = 450) {
  const p = Number(port);
  if (!Number.isInteger(p) || p <= 0 || p > 65535) return null;
  const ms = Math.max(50, Number(timeoutMs) || 450);
  if (await tcpProbeHostPort('127.0.0.1', p, ms)) return '127.0.0.1';
  if (await tcpProbeHostPort('::1', p, ms)) return '::1';
  return null;
}

function extractPortFromAddress(addr) {
  const s = String(addr || '').trim();
  if (!s) return 0;
  try {
    const u = new URL(s.includes('://') ? s : `http://${s}`);
    const p = Number(u.port);
    return Number.isInteger(p) && p > 0 ? p : 0;
  } catch {
    const m = s.match(/:(\d+)(?:\/|$)/);
    return m ? Number(m[1]) : 0;
  }
}

export async function discoverLiveLsEndpoint({ excludeAddress, discoveryDir } = {}) {
  const dirRaw = String(discoveryDir || process.env.TTM_LS_DISCOVERY_DIR || '').trim();
  const dir = dirRaw ? resolve(expandTilde(dirRaw)) : join(getAntigravityDir(), 'daemon');
  if (!dir || !existsSync(dir)) return null;

  let names = [];
  try {
    names = readdirSync(dir).filter((name) => name.startsWith('hub_') && name.endsWith('.json'));
  } catch {
    return null;
  }
  if (names.length === 0) return null;

  const entries = [];
  for (const name of names) {
    const fullPath = join(dir, name);
    try {
      const st = statSync(fullPath);
      if (st.isFile()) {
        entries.push({ name, fullPath, mtimeMs: st.mtimeMs });
      }
    } catch { /* ignore vanished hub file */ }
  }
  entries.sort((a, b) => (b.mtimeMs - a.mtimeMs) || b.name.localeCompare(a.name));
  const candidates = entries.slice(0, 30);
  const excludePort = extractPortFromAddress(excludeAddress);

  for (const entry of candidates) {
    let data = null;
    try {
      data = JSON.parse(readFileSync(entry.fullPath, 'utf8'));
    } catch {
      continue;
    }
    if (!data || typeof data !== 'object') continue;
    const pid = Number(data.pid);
    if (!isPidAlive(pid)) continue;

    const httpPort = Number(data.httpPort || data.http_port || 0);
    const httpsPort = Number(data.httpsPort || data.https_port || 0);
    const csrfToken = String(data.csrfToken || data.csrf_token || '').trim();

    const portTries = [];
    if (Number.isInteger(httpPort) && httpPort > 0 && httpPort <= 65535 && httpPort !== excludePort) {
      portTries.push({ port: httpPort, protocol: 'http' });
    }
    if (
      Number.isInteger(httpsPort)
      && httpsPort > 0
      && httpsPort <= 65535
      && httpsPort !== excludePort
      && httpsPort !== httpPort
    ) {
      portTries.push({ port: httpsPort, protocol: 'https' });
    }

    for (const item of portTries) {
      const host = await tcpProbePort(item.port);
      if (host) {
        const hostFmt = host.includes(':') ? `[${host}]` : host;
        const address = `${item.protocol}://${hostFmt}:${item.port}`;
        return {
          address,
          csrfToken,
          pid,
          httpPort: item.protocol === 'http' ? item.port : (httpPort || item.port),
          httpsPort: Number.isInteger(httpsPort) && httpsPort > 0 ? httpsPort : 0,
          sourceFile: entry.fullPath,
        };
      }
    }
  }
  return null;
}

export function setActiveLsOverride(endpoint) {
  if (!endpoint || !endpoint.address) {
    activeLsOverride = null;
    return;
  }
  activeLsOverride = {
    address: String(endpoint.address).trim(),
    csrfToken: String(endpoint.csrfToken || '').trim(),
    pid: Number(endpoint.pid) || 0,
    httpPort: Number(endpoint.httpPort) || 0,
    sourceFile: String(endpoint.sourceFile || ''),
    updatedAt: Date.now() / 1000,
  };
}

export function resetLsEndpointCache() {
  activeLsOverride = null;
}

export function resetReconnectBackoff() {
  reconnectBackoffUntil = 0;
}

export function getEffectiveLsEnv(baseEnv = process.env) {
  const env = { ...(baseEnv || {}) };
  if (activeLsOverride && activeLsOverride.address) {
    env.ANTIGRAVITY_LS_ADDRESS = activeLsOverride.address;
    if (activeLsOverride.csrfToken) {
      env.ANTIGRAVITY_CSRF_TOKEN = activeLsOverride.csrfToken;
    }
    delete env.ANTIGRAVITY_SOURCE_METADATA;
  }
  return env;
}

export function isCurrentEndpointOwner(
  instanceId = activeDaemonOwner?.instanceId || '',
  stateDir = getRelayStateDir(),
) {
  const endpointFile = join(stateDir, 'sidecar_endpoint.json');
  if (!existsSync(endpointFile)) return true;
  try {
    const raw = readFileSync(endpointFile, 'utf8').trim();
    if (!raw) return true;
    const ep = JSON.parse(raw);
    if (!ep || typeof ep !== 'object' || Array.isArray(ep)) return true;
    const epPid = Number(ep.pid);
    const epInstanceId = String(ep.instance_id || ep.instanceId || '').trim();
    if (Number.isInteger(epPid) && epPid > 0 && epPid !== process.pid) {
      if (isPidAlive(epPid)) {
        return false;
      }
      return true;
    }
    if (instanceId && epInstanceId && epInstanceId !== instanceId) {
      return false;
    }
    return true;
  } catch {
    return true;
  }
}

function isValidCandidateConversationId(candidate, excludeSet) {
  const s = String(candidate || '').trim();
  if (!UUID_EXACT_RE.test(s)) return false;
  if (excludeSet && excludeSet.has(s.toLowerCase())) return false;
  return true;
}

export function extractConversationIdFromOutput(
  stdoutText,
  { excludeConversationId = '', excludeIds = [], allowTextFallback = false } = {},
) {
  const excludeSet = new Set();
  const primaryExclude = String(excludeConversationId || '').trim();
  if (primaryExclude) excludeSet.add(primaryExclude.toLowerCase());
  if (Array.isArray(excludeIds)) {
    for (const item of excludeIds) {
      const s = String(item || '').trim();
      if (s) excludeSet.add(s.toLowerCase());
    }
  }

  const parsed = parseJsonLoose(stdoutText);
  const parsedObj = parsed && typeof parsed === 'object' ? parsed : null;
  const hasError = Boolean(parsedObj && (parsedObj.error || parsedObj.response?.error));

  let cid = '';
  if (parsedObj) {
    const candidates = [
      parsedObj?.response?.conversationId,
      parsedObj?.response?.conversation_id,
      parsedObj?.response?.conversation?.conversationId,
      parsedObj?.response?.conversation?.conversation_id,
      parsedObj?.response?.conversation?.id,
      parsedObj?.response?.cascadeId,
      parsedObj?.response?.cascade_id,
      parsedObj?.response?.trajectoryId,
      parsedObj?.response?.trajectory_id,
      parsedObj?.response?.id,
      parsedObj?.conversationId,
      parsedObj?.conversation_id,
      parsedObj?.conversation?.conversationId,
      parsedObj?.conversation?.conversation_id,
      parsedObj?.conversation?.id,
      parsedObj?.cascadeId,
      parsedObj?.cascade_id,
      parsedObj?.trajectoryId,
      parsedObj?.trajectory_id,
      parsedObj?.id,
    ];
    for (const cand of candidates) {
      if (isValidCandidateConversationId(cand, excludeSet)) {
        cid = String(cand).trim();
        break;
      }
    }
  }

  if (!cid && allowTextFallback && !hasError) {
    const raw = String(stdoutText || '');
    for (const match of raw.matchAll(UUID_GLOBAL_RE)) {
      if (isValidCandidateConversationId(match[0], excludeSet)) {
        cid = match[0];
        break;
      }
    }
  }

  return {
    parsed: parsedObj,
    cid,
    hasError,
  };
}

function buildFriendlyReconnectError(detail) {
  const cleanDetail = String(detail || 'connection refused').replace(/\s+/g, ' ').trim().slice(0, 240);
  return `后台服务端口已切换或暂时不可达，自动重探重连未成功；请重载 desktop-context 侧边栏，或手动新建会话发送「继续」无损接力。（${cleanDetail}）`;
}

function execAgentApi(bin, subArgs, { timeout = 10000, extraEnv = {}, cwd, excludeConversationId = '', excludeIds = [] } = {}) {
  return new Promise((resolvePromise, rejectPromise) => {
    const args = [...(bin.prefixArgs || []), ...subArgs];
    const effectiveEnv = { ...getEffectiveLsEnv(process.env), ...extraEnv };
    const child = execFile(
      bin.file,
      args,
      {
        timeout,
        maxBuffer: 4 * 1024 * 1024,
        windowsHide: true,
        cwd: cwd && existsSync(cwd) ? cwd : undefined,
        env: effectiveEnv,
      },
      (err, stdout, stderr) => {
        const outText = String(stdout || '');
        const errText = String(stderr || '');

        if (!err) {
          if (errText && SIDECAR_EVENT_WARN_RE.test(errText)) {
            console.warn('[context] non-fatal sidecar event warning ignored:', errText.trim().slice(0, 240));
          }
          resolvePromise(outText);
          return;
        }

        const { parsed, cid, hasError } = extractConversationIdFromOutput(outText, {
          excludeConversationId,
          excludeIds,
          allowTextFallback: false,
        });
        if (cid && !hasError && isSidecarEventWarningOnly(errText)) {
          console.warn('[context] agentapi returned valid conversationId despite sidecar event warning; treating as success');
          resolvePromise(outText);
          return;
        }

        let detail = '';
        if (parsed && hasError) {
          const rawErr = parsed.error || parsed.response?.error;
          detail = typeof rawErr === 'string' ? rawErr.trim() : JSON.stringify(rawErr);
        }
        if (!detail) {
          if (isSidecarEventWarningOnly(errText) && outText.trim()) {
            detail = outText.trim();
          } else {
            detail = String(errText || outText || err.message || err).trim();
          }
        }
        const combined = `${detail}\n${errText}\n${outText}\n${err.message || ''}`;
        const wrapped = new Error(detail || 'agentapi execution failed');
        wrapped.isConnRefused = parsed && hasError
          ? isConnectionRefusedError(detail)
          : isConnectionRefusedError(combined);
        wrapped.stdout = outText;
        wrapped.stderr = errText;
        wrapped.cause = err;
        rejectPromise(wrapped);
      },
    );
    if (child.stdin) {
      try { child.stdin.end(); } catch { /* ignore */ }
    }
  });
}

export async function execAgentApiWithReconnect(bin, subArgs, opts = {}) {
  const { checkOwner, discoveryDir, ...execOpts } = opts || {};
  try {
    return await execAgentApi(bin, subArgs, execOpts);
  } catch (err) {
    if (!err || !err.isConnRefused) {
      throw err;
    }

    const ownerOk = typeof checkOwner === 'function' ? checkOwner() : isCurrentEndpointOwner();
    if (!ownerOk) {
      activeDaemonOwner?.handleSuperseded?.('conn_refused_owner_changed');
      const supErr = new Error('sidecar superseded by newer live owner');
      supErr.code = 'SIDECAR_SUPERSEDED';
      throw supErr;
    }

    const currentEnv = getEffectiveLsEnv(process.env);
    const currentAddr = String(currentEnv.ANTIGRAVITY_LS_ADDRESS || '').trim();
    const discovered = await discoverLiveLsEndpoint({
      excludeAddress: currentAddr,
      discoveryDir,
    });

    if (!discovered) {
      reconnectBackoffUntil = Date.now() + RECONNECT_BACKOFF_MS;
      const friendly = new Error(buildFriendlyReconnectError(err.message));
      friendly.isConnRefused = true;
      friendly.cause = err;
      throw friendly;
    }

    console.warn(`[context] auto-refreshed live LS endpoint -> ${discovered.address} (pid=${discovered.pid})`);
    setActiveLsOverride(discovered);

    try {
      const retryOut = await execAgentApi(bin, subArgs, execOpts);
      reconnectBackoffUntil = 0;
      return retryOut;
    } catch (retryErr) {
      if (retryErr && retryErr.isConnRefused) {
        reconnectBackoffUntil = Date.now() + RECONNECT_BACKOFF_MS;
        const friendly = new Error(buildFriendlyReconnectError(retryErr.message));
        friendly.isConnRefused = true;
        friendly.cause = retryErr;
        throw friendly;
      }
      throw retryErr;
    }
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let isProcessing = false;
let rerunRequested = false;
let activeQueuePromise = null;

function parseHookPathList(raw) {
  const text = String(raw || '').trim();
  if (!text) return [];
  const splitRe = process.platform === 'win32' ? /;/ : /[;:]/;
  return text
    .split(splitRe)
    .map((item) => item.trim().replace(/^["']|["']$/g, ''))
    .filter(Boolean);
}

function collectRelaySpawnHooks({ stateDir, hookPathFromState = '', env = process.env } = {}) {
  const rawCandidates = [
    ...parseHookPathList(env?.AGY_RELAY_ON_SPAWN_HOOK || ''),
    ...parseHookPathList(hookPathFromState || ''),
  ];
  if (stateDir) {
    const hooksDir = join(stateDir, 'hooks');
    rawCandidates.push(
      join(hooksDir, 'on_relay_spawned.py'),
      join(hooksDir, 'on_relay_spawned.mjs'),
      join(hooksDir, 'on_relay_spawned.js'),
    );
  }

  const seen = new Set();
  const resolvedHooks = [];
  for (const candidate of rawCandidates) {
    const expanded = expandTilde(candidate);
    if (!expanded) continue;
    let absPath = '';
    try {
      absPath = resolve(expanded);
    } catch {
      continue;
    }
    const dedupKey = process.platform === 'win32' ? absPath.toLowerCase() : absPath;
    if (seen.has(dedupKey)) continue;
    try {
      if (!existsSync(absPath) || !statSync(absPath).isFile()) continue;
    } catch {
      continue;
    }
    seen.add(dedupKey);
    resolvedHooks.push(absPath);
  }
  return resolvedHooks;
}

export function emitRelaySpawnedExtensions(
  eventPayload,
  { stateDir = getRelayStateDir(), hookPathFromState = '', env = process.env } = {},
) {
  const targetStateDir = stateDir || getRelayStateDir();
  const safeEnv = env && typeof env === 'object' ? env : process.env;
  const src = eventPayload && typeof eventPayload === 'object' ? eventPayload : {};
  const payload = {
    event: 'relay_spawned',
    timestamp: new Date().toISOString(),
    workspace: '',
    workspace_key: '',
    old_cid: '',
    new_cid: '',
    hop: 1,
    mode: '',
    model: '',
    auto_synthesized: false,
    ...src,
  };
  if (!payload.event) payload.event = 'relay_spawned';
  if (!payload.timestamp) payload.timestamp = new Date().toISOString();

  const lastEventPath = join(targetStateDir, 'last_relay_event.json');
  const eventsLogPath = join(targetStateDir, 'relay_events.jsonl');

  try {
    atomicWriteJson(lastEventPath, payload);
  } catch { /* fail-open */ }

  try {
    mkdirSync(targetStateDir, { recursive: true });
    const serializedLine = JSON.stringify(payload);
    const lineWithNl = `${serializedLine}\n`;
    let existingLines = [];
    let existingBytes = 0;
    if (existsSync(eventsLogPath)) {
      const rawBuf = readFileSync(eventsLogPath);
      existingBytes = rawBuf.length;
      existingLines = rawBuf.toString('utf8').split(/\r?\n/).filter((l) => l.trim().length > 0);
    }
    const nextLineCount = existingLines.length + 1;
    const nextBytes = existingBytes + Buffer.byteLength(lineWithNl, 'utf8');
    if (nextLineCount > RELAY_EVENTS_MAX_LINES || nextBytes > RELAY_EVENTS_MAX_BYTES) {
      let kept = [...existingLines, serializedLine].slice(-RELAY_EVENTS_MAX_LINES);
      let content = `${kept.join('\n')}\n`;
      while (kept.length > 1 && Buffer.byteLength(content, 'utf8') > RELAY_EVENTS_MAX_BYTES) {
        kept = kept.slice(1);
        content = `${kept.join('\n')}\n`;
      }
      atomicWriteText(eventsLogPath, content);
    } else {
      appendFileSync(eventsLogPath, lineWithNl, 'utf8');
    }
  } catch { /* fail-open */ }

  const hooksDispatched = [];
  try {
    const hookScripts = collectRelaySpawnHooks({
      stateDir: targetStateDir,
      hookPathFromState,
      env: safeEnv,
    });
    const payloadJson = JSON.stringify(payload);
    const hookEnv = {
      ...safeEnv,
      AGY_RELAY_EVENT: String(payload.event || 'relay_spawned'),
      AGY_RELAY_OLD_CID: String(payload.old_cid || ''),
      AGY_RELAY_NEW_CID: String(payload.new_cid || ''),
      AGY_RELAY_WORKSPACE: String(payload.workspace || ''),
      AGY_RELAY_WORKSPACE_KEY: String(payload.workspace_key || ''),
      AGY_RELAY_HOP: String(payload.hop ?? ''),
      AGY_RELAY_MODE: String(payload.mode || ''),
      AGY_RELAY_EVENT_FILE: lastEventPath,
    };

    for (const scriptPath of hookScripts) {
      const ext = extname(scriptPath).toLowerCase();
      let cmd = '';
      if (ext === '.py') {
        cmd = process.platform === 'win32' ? 'python' : 'python3';
      } else if (ext === '.mjs' || ext === '.js') {
        cmd = process.execPath;
      } else {
        continue;
      }
      try {
        const child = execFile(
          cmd,
          [scriptPath],
          {
            timeout: RELAY_HOOK_TIMEOUT_MS,
            windowsHide: true,
            env: hookEnv,
          },
          () => {},
        );
        hooksDispatched.push(scriptPath);
        try {
          child.on?.('error', () => {});
          child.stdin?.on?.('error', () => {});
          child.stdin?.end(payloadJson);
        } catch { /* fail-open */ }
        try {
          child.unref?.();
        } catch { /* fail-open */ }
      } catch { /* fail-open */ }
    }
  } catch { /* fail-open */ }

  return { lastEventPath, eventsLogPath, hooksDispatched };
}

async function processSingleJob(jobId, stateDir) {
  const owner = activeDaemonOwner;
  const checkOwner = () => isCurrentEndpointOwner(owner?.instanceId || '', stateDir);
  if (!checkOwner()) {
    owner?.handleSuperseded?.('job_pre_spawn_owner_changed');
    return;
  }

  const preState = loadRelayState(stateDir);
  if (preState.enabled === false) return;
  const pendingJob = preState.jobs.find((j) => j && j.id === jobId && j.status === 'pending');
  if (!pendingJob) return;

  pendingJob.status = 'spawning';
  pendingJob.spawningAt = Date.now() / 1000;
  saveRelayState(preState, stateDir);

  const delayMs = Number(process.env.TTM_RELAY_SPAWN_DELAY_MS ?? 350);
  if (Number.isFinite(delayMs) && delayMs > 0) {
    await sleep(delayMs);
  }

  try {
    if (!checkOwner()) {
      owner?.handleSuperseded?.('job_post_delay_owner_changed');
      const supErr = new Error('sidecar superseded by newer live owner');
      supErr.code = 'SIDECAR_SUPERSEDED';
      throw supErr;
    }

    const bin = resolveAgentApiBinary();
    const sourceConversationId = String(pendingJob.sourceConversationId || '').trim();
    let projectId = '';

    if (sourceConversationId) {
      try {
        const metaOut = await execAgentApiWithReconnect(
          bin,
          ['get-conversation-metadata', sourceConversationId],
          { timeout: 10000, cwd: pendingJob.workspace, checkOwner },
        );
        const resp = parseJsonLoose(metaOut);
        projectId = String(
          resp?.response?.conversationMetadata?.metadata?.projectId
          || resp?.conversationMetadata?.metadata?.projectId
          || resp?.projectId
          || '',
        ).trim();
      } catch (metaErr) {
        if (metaErr && metaErr.code === 'SIDECAR_SUPERSEDED') {
          throw metaErr;
        }
        projectId = '';
      }
    }

    const hopIndex = Math.max(1, Number(pendingJob.hopIndex) || 1);
    const maxHops = Math.max(1, Number(pendingJob.maxHops) || preState.max_auto_hops || DEFAULT_MAX_AUTO_RELAY_HOPS);
    const summary = extractRelaySummary(pendingJob.relayFile);
    const title = `🔗 [Auto-Relay #${hopIndex}] ${summary}`;
    const standbyReady = String(pendingJob.mode || '').trim().toLowerCase() === 'standby_ready'
      || detectRelayStandbyMode(pendingJob.relayFile);
    const hasAutoSynthField = typeof pendingJob.auto_synthesized === 'boolean'
      || typeof pendingJob.autoSynthesized === 'boolean';
    const autoSynthesized = hasAutoSynthField
      ? Boolean(pendingJob.auto_synthesized ?? pendingJob.autoSynthesized)
      : (standbyReady || AUTO_SYNTHESIZED_MARKER_RE.test(readRelayFileHead(pendingJob.relayFile, 2048)));
    const relayMode = String(pendingJob.mode || '').trim()
      || (standbyReady ? 'standby_ready' : (autoSynthesized ? 'in_progress' : 'ready'));
    const prompt = buildAutoRelayPrompt({ hopIndex, maxHops, sourceConversationId, standbyReady });

    const preWsKey = pendingJob.workspaceKey || normWsKey(pendingJob.workspace || '');
    const preWsEntry = preWsKey && preState.workspaces && typeof preState.workspaces[preWsKey] === 'object'
      ? preState.workspaces[preWsKey]
      : {};
    const resolvedModel = resolveRelaySpawnModel({
      wsEntry: preWsEntry,
      sourceConversationId,
      sourceModel: pendingJob.sourceModel || '',
    });

    const extraEnv = projectId ? { ANTIGRAVITY_PROJECT_ID: projectId } : {};
    const excludeIds = projectId ? [projectId] : [];
    const spawnArgs = ['new-conversation'];
    if (resolvedModel.model) {
      spawnArgs.push(`--model=${resolvedModel.model}`);
    }
    spawnArgs.push(`--title=${title}`, prompt);
    const spawnOut = await execAgentApiWithReconnect(
      bin,
      spawnArgs,
      {
        timeout: 20000,
        extraEnv,
        cwd: pendingJob.workspace,
        checkOwner,
        excludeConversationId: sourceConversationId,
        excludeIds,
      },
    );

    const { cid: newCid } = extractConversationIdFromOutput(spawnOut, {
      excludeConversationId: sourceConversationId,
      excludeIds,
      allowTextFallback: true,
    });
    if (!UUID_EXACT_RE.test(newCid)) {
      throw new Error(`new-conversation did not return a valid new UUID: ${spawnOut.trim().slice(0, 200)}`);
    }

    const postState = loadRelayState(stateDir);
    let targetJob = postState.jobs.find((j) => j && j.id === jobId);
    if (!targetJob) {
      targetJob = { ...pendingJob };
      postState.jobs.push(targetJob);
    }
    const nowSec = Date.now() / 1000;
    targetJob.status = 'spawned';
    targetJob.targetConversationId = newCid;
    targetJob.title = title;
    targetJob.projectId = projectId;
    targetJob.requestedModel = resolvedModel.model;
    targetJob.modelSource = resolvedModel.source;
    targetJob.spawnedAt = nowSec;
    delete targetJob.error;
    delete targetJob.failedAt;

    const wsKey = targetJob.workspaceKey || normWsKey(targetJob.workspace || '');
    if (wsKey) {
      const existingWsEntry = postState.workspaces[wsKey] && typeof postState.workspaces[wsKey] === 'object'
        ? postState.workspaces[wsKey]
        : {};
      const wsEntry = {
        workspace: targetJob.workspace || wsKey,
        current_hops: 0,
        paused_hop_limit: false,
        ...existingWsEntry,
      };
      if (!wsEntry.workspace) wsEntry.workspace = targetJob.workspace || wsKey;
      wsEntry.current_hops = hopIndex;
      wsEntry.paused_hop_limit = false;
      wsEntry.last_target_cid = newCid;
      wsEntry.last_source_cid = sourceConversationId;
      wsEntry.last_resolved_model = resolvedModel.model;
      wsEntry.last_model_source = resolvedModel.source;
      wsEntry.updated_at = nowSec;
      postState.workspaces[wsKey] = wsEntry;
    }
    saveRelayState(postState, stateDir);
    try {
      emitRelaySpawnedExtensions(
        {
          event: 'relay_spawned',
          timestamp: new Date(nowSec * 1000).toISOString(),
          workspace: targetJob.workspace || pendingJob.workspace || '',
          workspace_key: wsKey || '',
          old_cid: sourceConversationId,
          new_cid: newCid,
          hop: hopIndex,
          mode: relayMode,
          model: resolvedModel.model || '',
          auto_synthesized: autoSynthesized,
        },
        {
          stateDir,
          hookPathFromState: postState.on_relay_spawned_hook || '',
          env: process.env,
        },
      );
    } catch { /* fail-open: never revert spawned state */ }
  } catch (err) {
    if (err && err.code === 'SIDECAR_SUPERSEDED') {
      const revertState = loadRelayState(stateDir);
      const targetJob = revertState.jobs.find((j) => j && j.id === jobId);
      if (targetJob && targetJob.status === 'spawning') {
        targetJob.status = 'pending';
        delete targetJob.spawningAt;
        saveRelayState(revertState, stateDir);
      }
      return;
    }
    const errMsg = String(err?.message || err || 'unknown error').slice(0, 500);
    const failState = loadRelayState(stateDir);
    const targetJob = failState.jobs.find((j) => j && j.id === jobId);
    if (targetJob) {
      targetJob.status = 'failed';
      targetJob.error = errMsg;
      targetJob.failedAt = Date.now() / 1000;
      saveRelayState(failState, stateDir);
    }
  }
}

async function drainRelayQueueOnce() {
  const stateDir = getRelayStateDir();
  const owner = activeDaemonOwner;
  if (!isCurrentEndpointOwner(owner?.instanceId || '', stateDir)) {
    owner?.handleSuperseded?.('queue_owner_changed');
    return;
  }
  const snapshot = loadRelayState(stateDir);
  if (snapshot.enabled === false) return;
  const pendingIds = snapshot.jobs
    .filter((j) => j && j.status === 'pending' && j.id)
    .map((j) => j.id);
  for (const jobId of pendingIds) {
    if (!isCurrentEndpointOwner(owner?.instanceId || '', stateDir)) {
      owner?.handleSuperseded?.('queue_loop_owner_changed');
      return;
    }
    await processSingleJob(jobId, stateDir);
  }
}

export function processRelayQueue() {
  if (isProcessing && activeQueuePromise) {
    rerunRequested = true;
    return activeQueuePromise;
  }
  isProcessing = true;
  activeQueuePromise = (async () => {
    try {
      do {
        rerunRequested = false;
        await drainRelayQueueOnce();
      } while (rerunRequested);
    } finally {
      isProcessing = false;
      activeQueuePromise = null;
    }
  })();
  return activeQueuePromise;
}

function formatSpawnedJob(job, fallbackMaxHops) {
  if (!job) return null;
  return {
    id: job.id || '',
    hopIndex: Number(job.hopIndex) || 1,
    maxHops: Number(job.maxHops) || fallbackMaxHops,
    sourceConversationId: job.sourceConversationId || '',
    targetConversationId: job.targetConversationId || '',
    title: job.title || '',
    projectId: job.projectId || '',
    model: job.requestedModel || '',
    model_source: job.modelSource || '',
    spawnedAt: job.spawnedAt || null,
  };
}

function getJobEffectiveTimestamp(job) {
  if (!job || typeof job !== 'object') return 0;
  const status = String(job.status || '');
  const primary = status === 'spawned'
    ? job.spawnedAt
    : status === 'failed'
      ? job.failedAt
      : job.spawningAt;
  const candidates = [primary, job.spawnedAt, job.failedAt, job.createdAt];
  for (const val of candidates) {
    const n = Number(val);
    if (Number.isFinite(n) && n > 0) return n;
  }
  return 0;
}

function isJobNewerOrLater(candJob, candIdx, refJob, refIdx) {
  if (!candJob) return false;
  if (!refJob) return true;
  const candTs = getJobEffectiveTimestamp(candJob);
  const refTs = getJobEffectiveTimestamp(refJob);
  if (candTs > 0 && refTs > 0 && candTs !== refTs) {
    return candTs > refTs;
  }
  return candIdx > refIdx;
}

function jobMatchesWorkspace(job, wsKey) {
  if (!job || !wsKey) return false;
  const key = String(job.workspaceKey || '').trim() || normWsKey(job.workspace || '');
  return key === wsKey;
}

export function getRelayUiStatus(workspace, conversationId, opts = {}) {
  const safeOpts = opts && typeof opts === 'object' ? opts : {};
  const state = loadRelayState();
  const enabled = state.enabled !== false;
  const warn_ratio = normalizeWarnRatio(state.warn_ratio, DEFAULT_WARN_RATIO);
  const adaptive_large_window = state.adaptive_large_window !== false;
  const max_auto_hops = Math.max(1, Number(state.max_auto_hops) || DEFAULT_MAX_AUTO_RELAY_HOPS);
  const cid = String(conversationId || '').trim();
  let wsKey = normWsKey(workspace || '');
  const jobs = Array.isArray(state.jobs) ? state.jobs : [];

  if (!wsKey && cid) {
    for (let i = jobs.length - 1; i >= 0; i--) {
      const j = jobs[i];
      if (j && (j.sourceConversationId === cid || j.targetConversationId === cid)) {
        const inferred = String(j.workspaceKey || '').trim() || normWsKey(j.workspace || '');
        if (inferred) {
          wsKey = inferred;
          break;
        }
      }
    }
  }

  const wsEntry = wsKey && state.workspaces && typeof state.workspaces[wsKey] === 'object'
    ? state.workspaces[wsKey]
    : null;
  const current_hops = Math.max(0, Number(wsEntry?.current_hops) || 0);
  const paused_hop_limit = Boolean(wsEntry?.paused_hop_limit);
  const rawWsMode = normalizeRelayModelMode(wsEntry?.relay_model_mode, DEFAULT_RELAY_MODEL_MODE);
  const rawWsModel = sanitizeRelayModelId(wsEntry?.relay_model || '');
  const relay_model_mode = rawWsMode === 'pinned' && !rawWsModel ? DEFAULT_RELAY_MODEL_MODE : rawWsMode;
  const relay_model = relay_model_mode === 'pinned' ? rawWsModel : '';
  const last_resolved_model = sanitizeRelayModelId(wsEntry?.last_resolved_model || '');
  const last_model_source = String(wsEntry?.last_model_source || '').trim();

  const workspace_model_pins = [];
  if (state.workspaces && typeof state.workspaces === 'object') {
    for (const [key, entry] of Object.entries(state.workspaces)) {
      if (!entry || typeof entry !== 'object') continue;
      const m = normalizeRelayModelMode(entry.relay_model_mode, DEFAULT_RELAY_MODEL_MODE);
      const pinModel = m === 'pinned' ? sanitizeRelayModelId(entry.relay_model || '') : '';
      if ((m === 'pinned' && pinModel) || m === 'system') {
        workspace_model_pins.push({
          workspace: String(entry.workspace || key),
          relay_model_mode: m,
          relay_model: pinModel,
        });
      }
    }
  }
  workspace_model_pins.sort((a, b) => {
    const wa = a.workspace.toLowerCase();
    const wb = b.workspace.toLowerCase();
    return wa < wb ? -1 : (wa > wb ? 1 : 0);
  });

  const extraModels = [];
  if (relay_model) extraModels.push(relay_model);
  if (last_resolved_model) extraModels.push(last_resolved_model);
  for (const pin of workspace_model_pins) {
    if (pin.relay_model) extraModels.push(pin.relay_model);
  }
  const available_models = safeOpts.catalog !== undefined && safeOpts.catalog !== null
    ? buildModelsCatalogList(safeOpts.catalog, extraModels)
    : loadAvailableModelsCatalog({
        antigravityDir: safeOpts.antigravityDir || getAntigravityDir(),
        dataDir: safeOpts.dataDir || '',
        extraModels,
      });

  let outgoingEntry = null;
  let incomingEntry = null;
  let latestSpawned = null;
  let latestFailed = null;
  let cidLatestFailed = null;
  let cidLatestAny = null;

  for (let i = 0; i < jobs.length; i++) {
    const j = jobs[i];
    if (!j || typeof j !== 'object') continue;
    const matchesWs = wsKey ? jobMatchesWorkspace(j, wsKey) : false;
    const isCidSource = Boolean(cid && j.sourceConversationId === cid);
    const isCidTarget = Boolean(cid && j.targetConversationId === cid);
    const matchesScope = wsKey ? matchesWs : (isCidSource || isCidTarget);

    if (isCidSource && j.status === 'spawned') {
      if (!outgoingEntry || isJobNewerOrLater(j, i, outgoingEntry.job, outgoingEntry.idx)) {
        outgoingEntry = { job: j, idx: i };
      }
    }
    if (isCidTarget && j.sourceConversationId !== cid && j.status === 'spawned') {
      if (!incomingEntry || isJobNewerOrLater(j, i, incomingEntry.job, incomingEntry.idx)) {
        incomingEntry = { job: j, idx: i };
      }
    }
    if (isCidSource || isCidTarget) {
      if (!cidLatestAny || isJobNewerOrLater(j, i, cidLatestAny.job, cidLatestAny.idx)) {
        cidLatestAny = { job: j, idx: i };
      }
    }
    if (isCidSource && j.status === 'failed') {
      if (!cidLatestFailed || isJobNewerOrLater(j, i, cidLatestFailed.job, cidLatestFailed.idx)) {
        cidLatestFailed = { job: j, idx: i };
      }
    }
    if (matchesScope && j.status === 'spawned') {
      if (!latestSpawned || isJobNewerOrLater(j, i, latestSpawned.job, latestSpawned.idx)) {
        latestSpawned = { job: j, idx: i };
      }
    }
    if (matchesScope && j.status === 'failed') {
      if (!latestFailed || isJobNewerOrLater(j, i, latestFailed.job, latestFailed.idx)) {
        latestFailed = { job: j, idx: i };
      }
    }
  }

  const outgoingJob = outgoingEntry ? outgoingEntry.job : null;
  const incomingJob = incomingEntry ? incomingEntry.job : null;

  let failedEntry = cidLatestFailed || latestFailed;
  // Rule 1 (Auto-clear on Recovery): a newer spawned job in the workspace/scope supersedes older failures.
  if (failedEntry && latestSpawned) {
    if (isJobNewerOrLater(latestSpawned.job, latestSpawned.idx, failedEntry.job, failedEntry.idx)) {
      failedEntry = null;
    }
  }
  // Rule 2 (Conversation Scope Hygiene): suppress stale or superseded failures from unrelated sessions.
  if (failedEntry && cid) {
    const failedSrc = String(failedEntry.job.sourceConversationId || '').trim();
    if (failedSrc && failedSrc !== cid) {
      const failedTs = getJobEffectiveTimestamp(failedEntry.job);
      const isStale = failedTs > 0 && (Date.now() / 1000 - failedTs) > STALE_CROSS_SESSION_FAILED_SEC;
      const hasNewerCidJob = Boolean(
        cidLatestAny && isJobNewerOrLater(cidLatestAny.job, cidLatestAny.idx, failedEntry.job, failedEntry.idx),
      );
      if (isStale || hasNewerCidJob) {
        failedEntry = null;
      }
    }
  }
  const failedJob = failedEntry ? failedEntry.job : null;

  const recent_jobs = jobs
    .filter((j) => j && typeof j === 'object')
    .slice(-8)
    .reverse()
    .map((j) => ({
      id: j.id || '',
      workspace: j.workspace || j.workspaceKey || '',
      hopIndex: Number(j.hopIndex) || 1,
      maxHops: Number(j.maxHops) || max_auto_hops,
      status: j.status || 'pending',
      title: j.title || '',
      sourceConversationId: j.sourceConversationId || '',
      targetConversationId: j.targetConversationId || '',
      model: j.requestedModel || '',
      model_source: j.modelSource || '',
      createdAt: j.createdAt || j.spawnedAt || j.failedAt || null,
      error: j.error || '',
    }));

  return {
    enabled,
    warn_ratio,
    adaptive_large_window,
    current_hops,
    max_auto_hops,
    paused_hop_limit,
    relay_model_mode,
    relay_model,
    last_resolved_model,
    last_model_source,
    available_models,
    workspace_model_pins,
    outgoing_relay: formatSpawnedJob(outgoingJob, max_auto_hops),
    incoming_relay: formatSpawnedJob(incomingJob, max_auto_hops),
    last_failed_job: failedJob
      ? {
          id: failedJob.id || '',
          hopIndex: Number(failedJob.hopIndex) || 1,
          error: failedJob.error || '',
          failedAt: failedJob.failedAt || null,
          sourceConversationId: failedJob.sourceConversationId || '',
        }
      : null,
    recent_jobs,
  };
}

export function applyRelayConfigAction(actionPayload = {}) {
  const payload = actionPayload && typeof actionPayload === 'object' ? actionPayload : {};
  const stateDir = getRelayStateDir();
  const state = loadRelayState(stateDir);
  const action = String(payload.action || '').trim();
  const nowSec = Date.now() / 1000;
  const statusOpts = {};
  if (payload.dataDir) statusOpts.dataDir = payload.dataDir;
  if (payload.catalog !== undefined) statusOpts.catalog = payload.catalog;
  if (payload.antigravityDir) statusOpts.antigravityDir = payload.antigravityDir;

  if (action === 'toggle') {
    state.enabled = typeof payload.enabled === 'boolean' ? payload.enabled : !state.enabled;
    saveRelayState(state, stateDir);
    if (state.enabled) {
      processRelayQueue().catch(() => {});
    }
  } else if (action === 'reset_hops') {
    const wsKey = normWsKey(payload.workspace || '');
    if (wsKey) {
      const entry = state.workspaces[wsKey] && typeof state.workspaces[wsKey] === 'object'
        ? state.workspaces[wsKey]
        : { workspace: cleanWorkspaceInput(payload.workspace) || wsKey };
      entry.current_hops = 0;
      entry.paused_hop_limit = false;
      entry.updated_at = nowSec;
      state.workspaces[wsKey] = entry;
    } else if (state.workspaces && typeof state.workspaces === 'object') {
      for (const entry of Object.values(state.workspaces)) {
        if (entry && typeof entry === 'object') {
          entry.current_hops = 0;
          entry.paused_hop_limit = false;
          entry.updated_at = nowSec;
        }
      }
    }
    saveRelayState(state, stateDir);
  } else if (action === 'set_max_hops') {
    const rawMax = parseInt(payload.max_auto_hops, 10);
    const nextMax = Number.isFinite(rawMax) ? Math.max(1, Math.min(100, rawMax)) : DEFAULT_MAX_AUTO_RELAY_HOPS;
    state.max_auto_hops = nextMax;
    if (state.workspaces && typeof state.workspaces === 'object') {
      for (const entry of Object.values(state.workspaces)) {
        if (entry && typeof entry === 'object' && (Number(entry.current_hops) || 0) < nextMax) {
          entry.paused_hop_limit = false;
        }
      }
    }
    saveRelayState(state, stateDir);
  } else if (action === 'set_watermark') {
    if (
      payload.warn_ratio !== undefined
      && payload.warn_ratio !== null
      && payload.warn_ratio !== ''
      && typeof payload.warn_ratio !== 'boolean'
    ) {
      state.warn_ratio = normalizeWarnRatio(payload.warn_ratio, state.warn_ratio ?? DEFAULT_WARN_RATIO);
    }
    if (typeof payload.adaptive_large_window === 'boolean') {
      state.adaptive_large_window = payload.adaptive_large_window;
    }
    saveRelayState(state, stateDir);
  } else if (action === 'set_model_policy') {
    const mode = normalizeRelayModelMode(payload.relay_model_mode, DEFAULT_RELAY_MODEL_MODE);
    const model = sanitizeRelayModelId(payload.relay_model || '');
    if (mode === 'pinned' && !model) {
      return {
        ok: false,
        error: '锁定模式必须指定有效的模型 ID（仅允许字母、数字及 ._:/-）',
      };
    }
    const wsKey = normWsKey(payload.workspace || '');
    if (!wsKey) {
      return {
        ok: false,
        error: '缺少目标工作区路径',
      };
    }
    const existing = state.workspaces[wsKey] && typeof state.workspaces[wsKey] === 'object'
      ? state.workspaces[wsKey]
      : { workspace: cleanWorkspaceInput(payload.workspace) || wsKey, current_hops: 0, paused_hop_limit: false };
    if (!existing.workspace) {
      existing.workspace = cleanWorkspaceInput(payload.workspace) || wsKey;
    }
    existing.relay_model_mode = mode;
    existing.relay_model = mode === 'pinned' ? model : '';
    existing.updated_at = nowSec;
    state.workspaces[wsKey] = existing;
    saveRelayState(state, stateDir);
  }

  return {
    ok: true,
    ...getRelayUiStatus(payload.workspace || '', payload.conversationId || '', statusOpts),
  };
}

let activeDaemonPromise = null;

export function startRelayDaemon(opts = {}) {
  if (activeDaemonPromise) return activeDaemonPromise;
  const onPokeBackfill = opts && typeof opts.onPokeBackfill === 'function' ? opts.onPokeBackfill : null;
  const onSuperseded = opts && typeof opts.onSuperseded === 'function' ? opts.onSuperseded : null;
  const pollIntervalMsRaw = Number(process.env.TTM_RELAY_POLL_INTERVAL_MS || opts?.pollIntervalMs || 1500);
  const pollIntervalMs = Number.isFinite(pollIntervalMsRaw) && pollIntervalMsRaw >= 50 ? pollIntervalMsRaw : 1500;

  activeDaemonPromise = new Promise((resolvePromise, rejectPromise) => {
    const stateDir = getRelayStateDir();
    mkdirSync(stateDir, { recursive: true });
    const stateFile = join(stateDir, 'relay_state.json');
    const endpointFile = join(stateDir, 'sidecar_endpoint.json');
    const token = randomBytes(16).toString('hex');
    const instanceId = randomBytes(6).toString('hex');

    let timer = null;
    let closePromise = null;
    let supersededTriggered = false;
    let closeDaemon = () => Promise.resolve();

    const handleSuperseded = (reason = 'endpoint_owner_changed') => {
      if (supersededTriggered) return;
      supersededTriggered = true;
      console.error(`[context] relay daemon superseded (${reason}); stopping stale poll loop`);
      closeDaemon().catch(() => {});
      if (onSuperseded) {
        try {
          onSuperseded({ reason, instanceId, pid: process.pid });
        } catch (err) {
          console.error('[context] onSuperseded callback error:', err?.message || err);
        }
      }
    };

    const server = http.createServer((req, res) => {
      const urlPath = String(req.url || '').split('?')[0];
      if (req.method === 'POST' && urlPath === '/poke-relay') {
        const hdrToken = String(req.headers['x-relay-token'] || '');
        req.on('data', () => {});
        req.on('end', () => {
          if (hdrToken !== token) {
            res.writeHead(403, { 'Content-Type': 'application/json' });
            res.end('{"ok":false,"error":"forbidden"}');
            return;
          }
          if (!isCurrentEndpointOwner(instanceId, stateDir)) {
            handleSuperseded('poke_relay_owner_changed');
            res.writeHead(409, { 'Content-Type': 'application/json' });
            res.end('{"ok":false,"superseded":true}');
            return;
          }
          processRelayQueue().catch((err) => {
            console.error('[context] relay queue error:', err.message);
          });
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end('{"ok":true}');
        });
        return;
      }
      if (req.method === 'POST' && urlPath === '/poke-backfill') {
        const hdrToken = String(req.headers['x-relay-token'] || '');
        req.on('data', () => {});
        req.on('end', () => {
          if (hdrToken !== token) {
            res.writeHead(403, { 'Content-Type': 'application/json' });
            res.end('{"ok":false,"error":"forbidden"}');
            return;
          }
          if (onPokeBackfill) {
            try {
              const maybePromise = onPokeBackfill();
              if (maybePromise && typeof maybePromise.catch === 'function') {
                maybePromise.catch((err) => {
                  console.error('[context] auto-backfill poke error:', err?.message || err);
                });
              }
            } catch (err) {
              console.error('[context] auto-backfill poke error:', err?.message || err);
            }
          }
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end('{"ok":true,"scheduled":true}');
        });
        return;
      }
      if (req.method === 'POST' && urlPath === '/shutdown-for-upgrade') {
        const hdrToken = String(req.headers['x-relay-token'] || '');
        req.on('data', () => {});
        req.on('end', () => {
          if (hdrToken !== token) {
            res.writeHead(403, {
              'Content-Type': 'application/json; charset=utf-8',
              'Cache-Control': 'no-store',
            });
            res.end('{"ok":false,"error":"invalid_token"}');
            return;
          }
          res.writeHead(200, {
            'Content-Type': 'application/json; charset=utf-8',
            'Cache-Control': 'no-store',
            'Connection': 'close',
          });
          res.end(
            JSON.stringify({ ok: true, shutting_down: true, pid: process.pid }),
            () => {
              setTimeout(() => handleSuperseded('installer_upgrade_restart'), 25);
            },
          );
        });
        return;
      }
      req.resume();
      res.writeHead(404, { 'Content-Type': 'application/json' });
      res.end('{"ok":false,"error":"not-found"}');
    });

    closeDaemon = () => {
      if (closePromise) return closePromise;
      closePromise = new Promise((done) => {
        if (timer) {
          clearInterval(timer);
          timer = null;
        }
        if (activeDaemonOwner && activeDaemonOwner.instanceId === instanceId) {
          activeDaemonOwner = null;
        }
        activeDaemonPromise = null;
        try {
          server.close(() => done());
        } catch {
          done();
        }
        try { server.closeAllConnections?.(); } catch {}
      });
      return closePromise;
    };

    let lastSeenMtimeMs = -1;
    const pollStateFile = () => {
      try {
        if (!isCurrentEndpointOwner(instanceId, stateDir)) {
          handleSuperseded('poll_state_owner_changed');
          return;
        }
        if (Date.now() < reconnectBackoffUntil) return;
        if (!existsSync(stateFile)) return;
        const st = statSync(stateFile);
        if (st.mtimeMs === lastSeenMtimeMs) return;
        lastSeenMtimeMs = st.mtimeMs;
        const cur = loadRelayState(stateDir);
        if (cur.enabled !== false && cur.jobs.some((j) => j && j.status === 'pending')) {
          processRelayQueue().catch((err) => {
            console.error('[context] relay watch error:', err.message);
          });
        }
      } catch { /* ignore transient fs errors */ }
    };

    server.once('error', (err) => {
      activeDaemonPromise = null;
      rejectPromise(err);
    });

    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      const port = typeof addr === 'object' && addr ? addr.port : 0;
      const nowSec = Date.now() / 1000;
      const endpointInfo = {
        host: '127.0.0.1',
        port,
        token,
        pid: process.pid,
        instance_id: instanceId,
        updatedAt: nowSec,
        updated_at: nowSec,
      };
      try {
        atomicWriteJson(endpointFile, endpointInfo);
      } catch (err) {
        console.error('[context] failed to write sidecar_endpoint.json:', err.message);
      }

      activeDaemonOwner = { instanceId, stateDir, handleSuperseded };

      timer = setInterval(pollStateFile, pollIntervalMs);
      if (typeof timer.unref === 'function') timer.unref();

      processRelayQueue().catch((err) => {
        console.error('[context] initial relay scan error:', err.message);
      });

      resolvePromise({
        ...endpointInfo,
        stateDir,
        server,
        close: closeDaemon,
      });
    });
  });

  return activeDaemonPromise;
}
