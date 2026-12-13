#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
memory_dashboard.py — 左右脑双核统一治理后端与独立浏览器 HTTP 仪表盘服务
==============================================================================
零第三方依赖（100% Python 3.8+ 标准库）。支持双模式运行：
1. Sidecar CLI 桥接模式：
   `python memory_dashboard.py --cli-api --request-json '{"action":"overview","payload":{...}}'`
   供 `desktop-context` Sidecar (`POST /api/hub`) 无状态安全调用；
2. 独立浏览器服务模式（兼容 Cursor / Claude Code / Codex / Windsurf 等非 AGY 环境）：
   `python memory_dashboard.py serve --port 8765 [--workspace <dir>] [--open]`
   基于 `ThreadingHTTPServer` 托管 `index.html`、`/api/hub`、`/api/relay-config` 与 `/api/report`。

核心能力：
- 同级兄弟工作区一层自动嗅探 (`os.scandir` 上限 35) + 注册表 + 联邦历史库聚合发现；
- 跨工作区右脑联邦项目群枚举、一键绑定 (`federation_bind`) 与解绑 (`federation_unbind`)；
- Embedding 多源引擎配置脱敏读写（空密码自动保留已有 API Key）、实时延迟 Ping 与待补齐向量回填；
- 右脑语义结晶录入（含废案 `supersedes_ids` 演进覆盖）与混合检索；
- 左脑海马体索引强制重建 (`left_reindex`)、双核物理门禁体检 (`left_audit`) 与新目录一键脚手架 (`left_init`)。
==============================================================================
"""

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import right_brain  # noqa: E402

MAX_SIBLING_WORKSPACES = 35
DEFAULT_MAX_AUTO_RELAY_HOPS = 5
GROUP_META_FILENAME = "group_meta.json"
SUBPROCESS_TIMEOUT_SEC = 15

FALLBACK_DASHBOARD_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>3-Tier Memory Governance Hub v3.1.5</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --ok: #34d399;
      --warn: #fbbf24;
      --err: #f87171;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 24px 20px 36px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .wrap { max-width: 960px; margin: 0 auto; }
    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--border);
    }
    .title-group { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    h1 { margin: 0; font-size: 20px; font-weight: 700; letter-spacing: 0.01em; }
    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      background: rgba(56, 189, 248, 0.16);
      color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.35);
    }
    .actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    button {
      cursor: pointer;
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      border-radius: 8px;
      padding: 6px 12px;
      font-size: 13px;
      font-weight: 600;
    }
    button:hover { border-color: var(--accent); color: var(--accent); }
    .banner {
      margin-top: 16px;
      padding: 12px 14px;
      border-radius: 10px;
      background: rgba(30, 41, 59, 0.85);
      border: 1px solid var(--border);
      font-size: 13px;
      color: var(--muted);
    }
    .banner strong { color: var(--text); }
    code {
      padding: 1px 6px;
      border-radius: 5px;
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid var(--border);
      color: var(--accent);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-top: 18px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }
    .card h2 { margin: 0 0 6px; font-size: 15px; color: var(--text); }
    .card p { margin: 0 0 10px; font-size: 13px; color: var(--muted); }
    .metric {
      font-size: 12px;
      color: var(--accent);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      word-break: break-word;
    }
    .status-line {
      margin-top: 16px;
      padding: 10px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: rgba(15, 23, 42, 0.7);
      font-size: 13px;
      min-height: 42px;
      white-space: pre-wrap;
      word-break: break-word;
    }
    .status-ok { border-color: rgba(52, 211, 153, 0.45); color: var(--ok); }
    .status-warn { border-color: rgba(251, 191, 36, 0.45); color: var(--warn); }
    .status-err { border-color: rgba(248, 113, 113, 0.45); color: var(--err); }
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <div class="title-group">
        <h1 id="fb-title">3-Tier Memory Governance Hub</h1>
        <span class="badge">v3.1.5</span>
      </div>
      <div class="actions">
        <button type="button" id="fb-refresh-btn">Refresh</button>
        <button type="button" id="fb-ping-btn">Ping Vector</button>
        <button type="button" id="ttm-lang-toggle" aria-label="Switch Language">🌐 EN | 中文</button>
      </div>
    </header>

    <section class="banner" id="fb-banner"></section>

    <main class="grid">
      <article class="card">
        <h2 id="fb-c1-title">Waterline</h2>
        <p id="fb-c1-desc"></p>
        <div class="metric" id="fb-c1-meta">—</div>
      </article>
      <article class="card">
        <h2 id="fb-c2-title">Federation</h2>
        <p id="fb-c2-desc"></p>
        <div class="metric" id="fb-c2-meta">—</div>
      </article>
      <article class="card">
        <h2 id="fb-c3-title">Dual-Brain</h2>
        <p id="fb-c3-desc"></p>
        <div class="metric" id="fb-c3-meta">—</div>
      </article>
      <article class="card">
        <h2 id="fb-c4-title">Vector &amp; Settings</h2>
        <p id="fb-c4-desc"></p>
        <div class="metric" id="fb-c4-meta">—</div>
      </article>
    </main>

    <div class="status-line" id="fb-status"></div>
  </div>

  <script>
    (function () {
      const LANG_STORAGE_KEY = 'ttm_ui_lang';

      function detectInitialLang() {
        try {
          const saved = String(localStorage.getItem(LANG_STORAGE_KEY) || '').trim().toLowerCase();
          if (saved === 'zh' || saved === 'en') return saved;
        } catch (_) {}
        return (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en';
      }

      let uiLang = detectInitialLang();
      let cachedOverview = null;
      let lastPingResult = null;

      function bi(zh, en) {
        return uiLang === 'en' ? en : zh;
      }

      function setStatus(text, tone) {
        const el = document.getElementById('fb-status');
        if (!el) return;
        el.textContent = text;
        el.className = 'status-line' + (tone ? (' status-' + tone) : '');
      }

      function renderStaticText() {
        document.documentElement.lang = uiLang === 'en' ? 'en' : 'zh-CN';
        document.title = bi('三级记忆治理总控台 v3.1.5', '3-Tier Memory Governance Hub v3.1.5');
        const byId = (id) => document.getElementById(id);
        byId('fb-title').textContent = bi('三级记忆治理总控台', '3-Tier Memory Governance Hub');
        byId('fb-refresh-btn').textContent = bi('刷新总览', 'Refresh Overview');
        byId('fb-ping-btn').textContent = bi('向量验活', 'Ping Vector');
        const langBtn = byId('ttm-lang-toggle');
        langBtn.textContent = '🌐 EN | 中文';
        langBtn.setAttribute('data-lang', uiLang);
        langBtn.setAttribute('title', bi('切换为英文界面', 'Switch to Chinese UI'));

        const banner = byId('fb-banner');
        banner.textContent = '';
        const strong = document.createElement('strong');
        strong.textContent = bi('轻量回退控制台已就绪：', 'Lightweight fallback console ready: ');
        const mid = document.createTextNode(
          bi(
            '独立治理 API 服务在线于 ',
            'Standalone API server is online at '
          )
        );
        const code = document.createElement('code');
        code.textContent = 'POST /api/hub';
        const tail = document.createTextNode(
          bi(
            '（未定位到完整版 index.html 时自动启用本轻量视图）。',
            ' (shown automatically when the full graphical index.html is unavailable).'
          )
        );
        banner.appendChild(strong);
        banner.appendChild(mid);
        banner.appendChild(code);
        banner.appendChild(tail);

        byId('fb-c1-title').textContent = bi('水位监控 (Waterline)', 'Waterline & Relay');
        byId('fb-c1-desc').textContent = bi(
          '256k 上下文水位治理、自动接力与阈值配置接口。',
          '256k context waterline governance, auto-relay & threshold APIs.'
        );
        byId('fb-c2-title').textContent = bi('星型联邦 (Federation)', 'Star Federation');
        byId('fb-c2-desc').textContent = bi(
          '跨仓联邦群组拓扑、纳管工作区与 Hub 广播槽位管理。',
          'Cross-repo federation groups, managed workspaces & hub broadcast slots.'
        );
        byId('fb-c3-title').textContent = bi('左右双脑 (Dual-Brain)', 'Dual-Brain Memory');
        byId('fb-c3-desc').textContent = bi(
          '左脑海马体符号索引与右脑语义文档切片 / 结晶记忆检索。',
          'Left-brain hippocampus symbol index & right-brain semantic memory recall.'
        );
        byId('fb-c4-title').textContent = bi('向量与设置 (Vector & Settings)', 'Vector & Settings');
        byId('fb-c4-desc').textContent = bi(
          '离线本地向量 / 远程 Embedding 驱动配置、实时免保存验活与全库补算。',
          'Local/remote embedding provider settings, live ping diagnostics & backfill.'
        );

        renderMetrics();
      }

      function renderMetrics() {
        const byId = (id) => document.getElementById(id);
        if (!cachedOverview) {
          byId('fb-c1-meta').textContent = bi('接口: GET /api/report · /api/relay-config', 'API: GET /api/report · /api/relay-config');
          byId('fb-c2-meta').textContent = bi('点击「刷新总览」加载实时拓扑', 'Click "Refresh Overview" to load live topology');
          byId('fb-c3-meta').textContent = bi('点击「刷新总览」加载双脑统计', 'Click "Refresh Overview" to load dual-brain stats');
          byId('fb-c4-meta').textContent = bi('点击「向量验活」实测当前驱动', 'Click "Ping Vector" to test active provider');
          return;
        }
        const ov = cachedOverview;
        const fed = ov.federation || {};
        const groups = Array.isArray(fed.groups) ? fed.groups : [];
        const wsList = Array.isArray(fed.workspaces) ? fed.workspaces : [];
        const left = ov.left_brain || {};
        const right = ov.right_brain || {};
        const emb = ov.embedding || {};

        byId('fb-c1-meta').textContent = bi(
          '当前工作区: ' + (ov.active_workspace || '—'),
          'Active workspace: ' + (ov.active_workspace || '—')
        );
        byId('fb-c2-meta').textContent = bi(
          '联邦群组: ' + groups.length + ' · 纳管工作区: ' + wsList.length,
          'Groups: ' + groups.length + ' · Managed workspaces: ' + wsList.length
        );
        byId('fb-c3-meta').textContent = bi(
          '左脑符号: ' + (left.symbol_count || 0) + ' · 右脑节点: ' + (right.node_count || 0) + ' · 切片: ' + (right.section_count || 0),
          'Symbols: ' + (left.symbol_count || 0) + ' · Nodes: ' + (right.node_count || 0) + ' · Sections: ' + (right.section_count || 0)
        );
        byId('fb-c4-meta').textContent = bi(
          '生效驱动: ' + (emb.active_provider || 'local_idf') + (emb.model ? (' (' + emb.model + ')') : ''),
          'Active provider: ' + (emb.active_provider || 'local_idf') + (emb.model ? (' (' + emb.model + ')') : '')
        );
      }

      async function callHub(action, extra) {
        const resp = await fetch('/api/hub', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(Object.assign({ action: action, lang: uiLang }, extra || {}))
        });
        return resp.json();
      }

      async function loadOverview() {
        setStatus(bi('正在连接 /api/hub 获取总览数据…', 'Fetching live overview from /api/hub...'), '');
        try {
          const data = await callHub('overview');
          if (data && data.ok) {
            cachedOverview = data;
            renderMetrics();
            setStatus(
              bi('✅ 独立治理总控台已就绪（API 在线）。', '✅ Standalone Governance Hub is ready (API online).'),
              'ok'
            );
          } else {
            setStatus(
              (data && (data.error || data.message)) || bi('⚠️ 获取总览失败', '⚠️ Failed to load overview'),
              'warn'
            );
          }
        } catch (err) {
          setStatus(
            bi('⚠️ 无法访问 /api/hub：', '⚠️ Unable to reach /api/hub: ') + String(err && err.message ? err.message : err),
            'err'
          );
        }
      }

      async function runPing() {
        setStatus(bi('正在执行向量引擎连通性验活…', 'Running embedding connectivity ping...'), '');
        try {
          const data = await callHub('embed_ping');
          lastPingResult = data;
          const msg = (data && (data.message || data.error)) || bi('验活未返回消息', 'Ping returned no message');
          setStatus(msg, data && data.ok ? 'ok' : 'warn');
        } catch (err) {
          setStatus(
            bi('⚠️ 验活请求失败：', '⚠️ Ping request failed: ') + String(err && err.message ? err.message : err),
            'err'
          );
        }
      }

      document.getElementById('ttm-lang-toggle').addEventListener('click', function () {
        uiLang = uiLang === 'en' ? 'zh' : 'en';
        try { localStorage.setItem(LANG_STORAGE_KEY, uiLang); } catch (_) {}
        renderStaticText();
        if (lastPingResult) {
          runPing();
        } else if (cachedOverview) {
          setStatus(
            bi('✅ 界面已切换为中文（v3.1.5）。', '✅ Interface switched to English (v3.1.5).'),
            'ok'
          );
        }
      });
      document.getElementById('fb-refresh-btn').addEventListener('click', loadOverview);
      document.getElementById('fb-ping-btn').addEventListener('click', runPing);

      renderStaticText();
      loadOverview();
    })();
  </script>
</body>
</html>
"""


# ==============================================================================
# Path Normalization & Workspace Registry (`ttm_known_workspaces.json`)
# ==============================================================================

def _expand_path(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if s.startswith("file:"):
        parsed = urllib.parse.urlparse(s)
        p = urllib.parse.unquote(parsed.path or s[len("file:"):])
        if re.match(r"^/[A-Za-z]:", p):
            p = p[1:]
        s = p
    return os.path.abspath(os.path.expanduser(s))


def _canonical_path(path: str) -> str:
    expanded = _expand_path(path)
    if not expanded:
        return os.path.abspath(os.getcwd())
    if os.path.exists(expanded):
        try:
            return os.path.realpath(expanded)
        except OSError:
            pass
    return expanded


def _clean_ws_input(ws: Optional[str], fallback: Optional[str] = None) -> str:
    s = (ws or "").strip()
    if s:
        return _canonical_path(s)
    if fallback and fallback.strip():
        return _canonical_path(fallback)
    return _canonical_path(os.getcwd())


def _ws_dedup_key(path: str) -> str:
    return right_brain._norm_ws_key(path)


def get_registry_path() -> str:
    env_p = (os.environ.get("TTM_DASHBOARD_REGISTRY_PATH") or "").strip()
    if env_p:
        return os.path.abspath(os.path.expanduser(env_p))
    return os.path.join(os.path.expanduser("~"), ".gemini", "config", "ttm_known_workspaces.json")


def load_workspace_registry(registry_path: Optional[str] = None) -> List[str]:
    path = registry_path or get_registry_path()
    if not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            raw = json.load(f)
        items: List[Any] = []
        if isinstance(raw, list):
            items = raw
        elif isinstance(raw, dict) and isinstance(raw.get("workspaces"), list):
            items = raw["workspaces"]
        out: List[str] = []
        seen: Set[str] = set()
        for item in items:
            s = str(item or "").strip()
            if not s:
                continue
            norm = _canonical_path(s)
            key = _ws_dedup_key(norm)
            if key not in seen:
                seen.add(key)
                out.append(norm)
        return out
    except (OSError, ValueError, json.JSONDecodeError):
        return []


def _save_workspace_registry(workspaces: Sequence[str], registry_path: Optional[str] = None) -> List[str]:
    path = registry_path or get_registry_path()
    cleaned: List[str] = []
    seen: Set[str] = set()
    for w in workspaces:
        s = str(w or "").strip()
        if not s:
            continue
        norm = _canonical_path(s)
        key = _ws_dedup_key(norm)
        if key not in seen:
            seen.add(key)
            cleaned.append(norm)
    payload = {
        "workspaces": cleaned,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    right_brain._atomic_write_json(path, payload, mode_0600=False)
    return cleaned


def add_workspace_to_registry(ws_path: str, registry_path: Optional[str] = None) -> List[str]:
    current = load_workspace_registry(registry_path)
    norm = _canonical_path(ws_path)
    key = _ws_dedup_key(norm)
    if all(_ws_dedup_key(p) != key for p in current):
        current.append(norm)
    return _save_workspace_registry(current, registry_path)


def remove_workspace_from_registry(ws_path: str, registry_path: Optional[str] = None) -> List[str]:
    current = load_workspace_registry(registry_path)
    target_key = _ws_dedup_key(_canonical_path(ws_path))
    filtered = [p for p in current if _ws_dedup_key(p) != target_key]
    return _save_workspace_registry(filtered, registry_path)


# ==============================================================================
# Workspace Discovery & Federation Group Enumeration
# ==============================================================================

def _has_left_brain_markers(ws_path: str) -> bool:
    if not os.path.isdir(ws_path):
        return False
    return (
        os.path.isfile(os.path.join(ws_path, "PROJECT_HANDOVER.md"))
        or os.path.isfile(os.path.join(ws_path, "docs", "PROJECT_NEURONS.json"))
        or os.path.isfile(os.path.join(ws_path, ".memory_cache", "hippocampus.db"))
    )


def _has_right_brain_markers(ws_path: str, mode: str = "local", fed_proj: str = "") -> bool:
    if mode in ("federated", "federation") and bool(fed_proj):
        return True
    if not os.path.isdir(ws_path):
        return False
    return os.path.isfile(os.path.join(ws_path, ".memory_cache", "right_brain.db"))


def _describe_workspace_entry(ws_path: str) -> Dict[str, Any]:
    norm = _canonical_path(ws_path)
    exists = os.path.isdir(norm)
    name = os.path.basename(norm.rstrip("\\/")) or norm
    if exists:
        scope = right_brain.resolve_right_brain_scope(norm)
        fed_proj = str(scope.get("federation_project_id") or "")
        dept_id = str(scope.get("dept_id") or "local")
        mode = str(scope.get("mode") or "local")
        role = str(scope.get("role") or ("local" if mode == "local" else "mesh"))
    else:
        fed_proj = ""
        dept_id = "local"
        mode = "local"
        role = "local"
    return {
        "path": norm,
        "name": name,
        "exists": exists,
        "has_left_brain": _has_left_brain_markers(norm),
        "has_right_brain": _has_right_brain_markers(norm, mode=mode, fed_proj=fed_proj),
        "federation_project_id": fed_proj,
        "dept_id": dept_id,
        "mode": mode,
        "role": role,
    }


def _scan_federation_recorded_workspaces() -> List[str]:
    fed_root = right_brain.get_federation_root()
    if not os.path.isdir(fed_root):
        return []
    recorded: List[str] = []
    seen: Set[str] = set()

    def _add(raw_p: str) -> None:
        s = (raw_p or "").strip()
        if not s:
            return
        cand = _canonical_path(s.replace("/", os.sep))
        k = _ws_dedup_key(cand)
        if k not in seen and os.path.isdir(cand):
            seen.add(k)
            recorded.append(cand)

    try:
        sub_entries = sorted(os.scandir(fed_root), key=lambda e: e.name.lower())
    except OSError:
        return []

    for entry in sub_entries:
        try:
            if not entry.is_dir(follow_symlinks=False):
                continue
        except OSError:
            continue

        meta_path = os.path.join(entry.path, GROUP_META_FILENAME)
        if os.path.isfile(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8", errors="replace") as f:
                    meta = json.load(f)
                if isinstance(meta, dict):
                    for bp in meta.get("workspaces") or []:
                        _add(str(bp))
            except (OSError, ValueError, json.JSONDecodeError):
                pass

        db_path = os.path.join(entry.path, "right_brain.db")
        if not os.path.isfile(db_path):
            continue
        try:
            conn = sqlite3.connect(db_path, timeout=3.0)
            try:
                for tbl in ("doc_files", "doc_sections", "memory_nodes"):
                    try:
                        rows = conn.execute(
                            f"SELECT DISTINCT workspace_key FROM {tbl} WHERE workspace_key != ''"
                        ).fetchall()
                        for r in rows:
                            _add(str(r[0] or ""))
                    except sqlite3.Error:
                        continue
            finally:
                conn.close()
        except sqlite3.Error:
            continue

    return recorded


def _sniff_sibling_workspaces(active_ws: str, limit: int = MAX_SIBLING_WORKSPACES) -> List[str]:
    parent_dir = os.path.dirname(active_ws.rstrip("\\/"))
    if not parent_dir or not os.path.isdir(parent_dir) or parent_dir == active_ws:
        return []

    siblings: List[str] = []
    skip_names = {"node_modules", "__pycache__", "dist", "build", "target", "vendor"}
    markers = (".git", ".agents", "PROJECT_HANDOVER.md")

    try:
        with os.scandir(parent_dir) as it:
            entries = sorted(list(it), key=lambda e: e.name.lower())
    except OSError:
        return []

    for entry in entries:
        if len(siblings) >= limit:
            break
        name = entry.name
        if not name or name.startswith(".") or name.startswith("$") or name.lower() in skip_names:
            continue
        try:
            if not entry.is_dir(follow_symlinks=False):
                continue
            has_marker = any(os.path.exists(os.path.join(entry.path, m)) for m in markers)
            if has_marker:
                siblings.append(_canonical_path(entry.path))
        except OSError:
            continue

    return siblings


def discover_managed_workspaces(active_ws: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Aggregate managed & candidate workspaces from:
      1. `active_ws` (defaults to `os.getcwd()`)
      2. User-registered paths in `ttm_known_workspaces.json`
      3. Workspaces recorded in `<federation_root>/<proj_id>/right_brain.db`
      4. Sibling project folders under `dirname(active_ws)` (1-level `os.scandir`, max 35)
    """
    norm_active = _clean_ws_input(active_ws)
    candidates: List[str] = [norm_active]
    candidates.extend(load_workspace_registry())
    candidates.extend(_scan_federation_recorded_workspaces())
    candidates.extend(_sniff_sibling_workspaces(norm_active, limit=MAX_SIBLING_WORKSPACES))

    results: List[Dict[str, Any]] = []
    seen: Set[str] = set()
    for cand in candidates:
        norm = _canonical_path(cand)
        key = _ws_dedup_key(norm)
        if key in seen:
            continue
        seen.add(key)
        results.append(_describe_workspace_entry(norm))
    return results


def _update_group_meta(
    safe_proj_id: str,
    raw_project_id: str,
    ws_path: Optional[str] = None,
    dept_id: Optional[str] = None,
    role: Optional[str] = None,
) -> None:
    fed_root = right_brain.get_federation_root()
    group_dir = os.path.join(fed_root, safe_proj_id)
    os.makedirs(group_dir, exist_ok=True)
    meta_path = os.path.join(group_dir, GROUP_META_FILENAME)
    meta: Dict[str, Any] = {"project_id": raw_project_id, "workspaces": [], "dept_roles": {}}
    if os.path.isfile(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8", errors="replace") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                meta.update(loaded)
        except (OSError, ValueError, json.JSONDecodeError):
            pass
    if raw_project_id:
        meta["project_id"] = raw_project_id
    ws_list = [str(p) for p in (meta.get("workspaces") or []) if str(p).strip()]
    if ws_path:
        norm_ws = _canonical_path(ws_path)
        ws_key = _ws_dedup_key(norm_ws)
        if all(_ws_dedup_key(p) != ws_key for p in ws_list):
            ws_list.append(norm_ws)
    meta["workspaces"] = ws_list
    raw_dept_roles = meta.get("dept_roles")
    dept_roles: Dict[str, str] = {}
    if isinstance(raw_dept_roles, dict):
        for k, v in raw_dept_roles.items():
            dk = str(k or "").strip()
            if dk and dk != "local":
                dept_roles[dk] = right_brain._normalize_federation_role(str(v or ""), default="mesh")
    clean_dept = str(dept_id or "").strip()
    if clean_dept and clean_dept != "local":
        dept_roles[clean_dept] = right_brain._normalize_federation_role(role, default="mesh")
    meta["dept_roles"] = dept_roles
    meta["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    right_brain._atomic_write_json(meta_path, meta, mode_0600=False)


def list_federation_groups(
    active_ws: Optional[str] = None,
    managed_workspaces: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Scan `<federation_root>/<proj_id>/right_brain.db` and return summary stats per group:
    `{ project_id, db_size_kb, semantic_count, episodic_count, section_count, depts: [...], dept_roles: {...} }`.
    """
    fed_root = right_brain.get_federation_root()
    if not os.path.isdir(fed_root):
        return []

    ws_items = list(managed_workspaces) if managed_workspaces is not None else discover_managed_workspaces(active_ws)
    bound_by_safe: Dict[str, Tuple[str, Set[str], Dict[str, str]]] = {}
    for w in ws_items:
        raw_pid = str(w.get("federation_project_id") or "").strip()
        if w.get("mode") == "federated" and raw_pid:
            safe_id = right_brain._sanitize_scope_id(raw_pid)
            prev_raw, depts_set, live_roles = bound_by_safe.get(safe_id, (raw_pid, set(), {}))
            dept = str(w.get("dept_id") or "").strip()
            if dept and dept != "local":
                depts_set.add(dept)
                live_roles[dept] = right_brain._normalize_federation_role(w.get("role"), default="mesh")
            bound_by_safe[safe_id] = (prev_raw or raw_pid, depts_set, live_roles)

    try:
        sub_entries = sorted(os.scandir(fed_root), key=lambda e: e.name.lower())
    except OSError:
        return []

    groups: List[Dict[str, Any]] = []
    for entry in sub_entries:
        try:
            if not entry.is_dir(follow_symlinks=False):
                continue
        except OSError:
            continue

        safe_id = entry.name
        db_path = os.path.join(entry.path, "right_brain.db")
        if not os.path.isfile(db_path):
            continue

        try:
            db_size_kb = round(os.path.getsize(db_path) / 1024.0, 2)
        except OSError:
            db_size_kb = 0.0

        project_id = safe_id
        merged_roles: Dict[str, str] = {}
        meta_path = os.path.join(entry.path, GROUP_META_FILENAME)
        if os.path.isfile(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8", errors="replace") as f:
                    meta = json.load(f)
                if isinstance(meta, dict):
                    if str(meta.get("project_id") or "").strip():
                        project_id = str(meta["project_id"]).strip()
                    meta_roles = meta.get("dept_roles")
                    if isinstance(meta_roles, dict):
                        for dk, dv in meta_roles.items():
                            clean_dk = str(dk or "").strip()
                            if clean_dk and clean_dk != "local":
                                merged_roles[clean_dk] = right_brain._normalize_federation_role(
                                    str(dv or ""), default="mesh"
                                )
            except (OSError, ValueError, json.JSONDecodeError):
                pass

        depts: Set[str] = set()
        if safe_id in bound_by_safe:
            raw_pid, bound_depts, live_roles = bound_by_safe[safe_id]
            if raw_pid:
                project_id = raw_pid
            depts.update(bound_depts)
            merged_roles.update(live_roles)

        semantic_count = 0
        episodic_count = 0
        section_count = 0

        try:
            conn = sqlite3.connect(db_path, timeout=5.0)
            try:
                row_sem = conn.execute(
                    "SELECT COUNT(*) FROM memory_nodes WHERE node_kind = 'semantic' AND superseded_by IS NULL"
                ).fetchone()
                semantic_count = int(row_sem[0]) if row_sem else 0

                row_epi = conn.execute(
                    "SELECT COUNT(*) FROM memory_nodes WHERE node_kind = 'episodic' AND superseded_by IS NULL"
                ).fetchone()
                episodic_count = int(row_epi[0]) if row_epi else 0

                row_sec = conn.execute("SELECT COUNT(*) FROM doc_sections").fetchone()
                section_count = int(row_sec[0]) if row_sec else 0

                for tbl in ("memory_nodes", "doc_files", "doc_sections"):
                    try:
                        d_rows = conn.execute(
                            f"SELECT DISTINCT dept_id FROM {tbl} WHERE dept_id != '' AND dept_id != 'local'"
                        ).fetchall()
                        for dr in d_rows:
                            val = str(dr[0] or "").strip()
                            if val:
                                depts.add(val)
                    except sqlite3.Error:
                        continue
            finally:
                conn.close()
        except sqlite3.Error:
            pass

        sorted_depts = sorted(depts)
        dept_roles = {d: merged_roles.get(d, "mesh") for d in sorted_depts}
        groups.append(
            {
                "project_id": project_id,
                "safe_project_id": safe_id,
                "db_size_kb": db_size_kb,
                "semantic_count": semantic_count,
                "episodic_count": episodic_count,
                "section_count": section_count,
                "depts": sorted_depts,
                "dept_roles": dept_roles,
            }
        )

    return groups


# ==============================================================================
# Left Brain & Right Brain Inspection Helpers
# ==============================================================================

def _build_embedding_overview() -> Dict[str, Any]:
    """Build masked embedding config summary. NEVER exposes plaintext `api_key`."""
    cfg_path = right_brain.get_right_brain_config_path()
    raw_cfg = right_brain.load_right_brain_config(cfg_path)
    adapter = right_brain.EmbeddingAdapter(config_path=cfg_path)
    desc = adapter.describe()

    saved_key = str(raw_cfg.get("api_key") or "").strip()
    effective_key = adapter.api_key or saved_key

    return {
        "configured_provider": str(raw_cfg.get("provider") or "auto"),
        "effective_provider": str(desc.get("active_provider") or "local_idf"),
        "model": str(desc.get("model") or raw_cfg.get("model") or ""),
        "configured_model": str(raw_cfg.get("model") or ""),
        "base_url": str(desc.get("base_url") or raw_cfg.get("base_url") or ""),
        "configured_base_url": str(raw_cfg.get("base_url") or ""),
        "keep_alive": str(adapter.keep_alive if adapter.keep_alive != "" else (raw_cfg.get("keep_alive") or "")),
        "configured_keep_alive": str(raw_cfg.get("keep_alive") or ""),
        "auto_backfill": bool(raw_cfg.get("auto_backfill", True)),
        "has_key": bool(effective_key),
        "has_saved_key": bool(saved_key),
        "masked_key": right_brain._mask_secret(effective_key),
        "config_path": cfg_path,
    }


def _count_pending_embeddings_in_db(db_path: str, model_tag: str) -> int:
    """Pure-local <2ms SQLite pending count across doc_sections and active memory_nodes."""
    if not db_path or not os.path.isfile(db_path):
        return 0
    try:
        conn = sqlite3.connect(db_path, timeout=2.0)
        try:
            sec_row = conn.execute(
                """
                SELECT COUNT(*) FROM doc_sections
                WHERE embed_pending = 1 OR embed_vec IS NULL OR embed_dim <= 0 OR embed_model != ?
                """,
                (model_tag,),
            ).fetchone()
            node_row = conn.execute(
                """
                SELECT COUNT(*) FROM memory_nodes
                WHERE superseded_by IS NULL
                  AND (embed_pending = 1 OR embed_vec IS NULL OR embed_dim <= 0 OR embed_model != ?)
                """,
                (model_tag,),
            ).fetchone()
            return int(sec_row[0] if sec_row else 0) + int(node_row[0] if node_row else 0)
        finally:
            conn.close()
    except sqlite3.Error:
        return 0


def _norm_db_dedup_key(db_path: str) -> str:
    return os.path.normcase(os.path.realpath(os.path.abspath(db_path)))


def _inspect_left_brain(ws: str) -> Dict[str, Any]:
    handover_path = os.path.join(ws, "PROJECT_HANDOVER.md")
    neurons_path = os.path.join(ws, "docs", "PROJECT_NEURONS.json")
    hippo_path = os.path.join(ws, ".memory_cache", "hippocampus.db")

    has_handover = os.path.isfile(handover_path)
    has_neurons = os.path.isfile(neurons_path)
    has_hippo = os.path.isfile(hippo_path)

    version = ""
    neuron_count = 0
    guard_count = 0
    synaptic_edge_count = 0

    if has_neurons:
        try:
            with open(neurons_path, "r", encoding="utf-8", errors="replace") as f:
                ndata = json.load(f)
            if isinstance(ndata, dict):
                raw_ver = str(ndata.get("version") or "").strip()
                if raw_ver:
                    version = raw_ver if raw_ver.startswith("v") else f"v{raw_ver}"
                neurons_map = ndata.get("neurons")
                if isinstance(neurons_map, dict):
                    neuron_count = len(neurons_map)
                    for n_obj in neurons_map.values():
                        if not isinstance(n_obj, dict):
                            continue
                        for s_link in n_obj.get("synaptic_links") or []:
                            if isinstance(s_link, dict):
                                guard_count += len(s_link.get("code_guards") or [])
                if isinstance(ndata.get("synaptic_edges"), list):
                    synaptic_edge_count = len(ndata["synaptic_edges"])
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    if not version and has_handover:
        try:
            with open(handover_path, "r", encoding="utf-8", errors="replace") as f:
                head = f.read(4096)
            m = re.search(r"\bv?\d+\.\d+(?:\.\d+)?\b", head)
            if m:
                raw_v = m.group(0)
                version = raw_v if raw_v.startswith("v") else f"v{raw_v}"
        except OSError:
            pass

    hippo_size_kb = 0.0
    symbol_count = 0
    rules_count = 0
    last_indexed_at = ""
    last_indexed_ts: Optional[float] = None

    if has_hippo:
        try:
            st = os.stat(hippo_path)
            hippo_size_kb = round(st.st_size / 1024.0, 2)
            last_indexed_ts = float(st.st_mtime)
            last_indexed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime))
        except OSError:
            pass
        try:
            conn = sqlite3.connect(hippo_path, timeout=3.0)
            try:
                r_sym = conn.execute("SELECT COUNT(*) FROM code_symbols").fetchone()
                symbol_count = int(r_sym[0]) if r_sym else 0
                r_rul = conn.execute("SELECT COUNT(*) FROM rules_catalog").fetchone()
                rules_count = int(r_rul[0]) if r_rul else 0
            finally:
                conn.close()
        except sqlite3.Error:
            pass

    return {
        "initialized": bool(has_handover or has_neurons),
        "has_handover": has_handover,
        "has_neurons_json": has_neurons,
        "has_hippocampus_db": has_hippo,
        "version": version,
        "neuron_count": neuron_count,
        "guard_count": guard_count,
        "synaptic_edge_count": synaptic_edge_count,
        "hippocampus_size_kb": hippo_size_kb,
        "symbol_count": symbol_count,
        "rules_count": rules_count,
        "last_indexed_at": last_indexed_at,
        "last_indexed_ts": last_indexed_ts,
    }


def _parse_json_list_safe(raw: Any) -> List[str]:
    if isinstance(raw, list):
        return [str(x) for x in raw if str(x).strip()]
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(x) for x in parsed if str(x).strip()]
        except (ValueError, json.JSONDecodeError):
            pass
    return []


def _format_node_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "node_kind": str(row["node_kind"] or "semantic"),
        "dept_id": str(row["dept_id"] or "local"),
        "title": str(row["title"] or ""),
        "summary": str(row["summary"] or ""),
        "tags": _parse_json_list_safe(row["tags_json"]),
        "superseded_by": int(row["superseded_by"]) if row["superseded_by"] is not None else None,
        "created_at": float(row["created_at"] or 0.0),
    }


def _format_section_row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": int(row["id"]),
        "dept_id": str(row["dept_id"] or "local"),
        "rel_path": str(row["rel_path"] or ""),
        "section_title": str(row["section_title"] or ""),
        "heading_path": str(row["heading_path"] or ""),
        "start_line": int(row["start_line"] or 1),
        "end_line": int(row["end_line"] or 1),
        "summary": str(row["summary"] or ""),
        "embed_model": str(row["embed_model"] or ""),
        "embed_pending": int(row["embed_pending"] or 0),
        "updated_at": float(row["updated_at"] or 0.0),
    }


def _inspect_right_brain(ws: str) -> Dict[str, Any]:
    status = right_brain.get_right_brain_status(ws, ping=False)
    scope = status["scope"]
    db_path = scope["db_path"]
    recent_nodes: List[Dict[str, Any]] = []
    recent_sections: List[Dict[str, Any]] = []
    db_size_kb = 0.0

    if os.path.isfile(db_path):
        try:
            db_size_kb = round(os.path.getsize(db_path) / 1024.0, 2)
        except OSError:
            db_size_kb = 0.0
        try:
            with right_brain._open_db(db_path) as conn:
                n_rows = conn.execute(
                    """
                    SELECT id, node_kind, dept_id, title, summary, tags_json, superseded_by, created_at
                    FROM memory_nodes
                    ORDER BY created_at DESC, id DESC
                    LIMIT 20
                    """
                ).fetchall()
                recent_nodes = [_format_node_row(r) for r in n_rows]

                s_rows = conn.execute(
                    """
                    SELECT id, dept_id, rel_path, section_title, heading_path,
                           start_line, end_line, summary, embed_model, embed_pending, updated_at
                    FROM doc_sections
                    ORDER BY updated_at DESC, id ASC
                    LIMIT 15
                    """
                ).fetchall()
                recent_sections = [_format_section_row(r) for r in s_rows]
        except sqlite3.Error:
            pass

    return {
        **status,
        "db_size_kb": db_size_kb,
        "recent_nodes": recent_nodes,
        "recent_sections": recent_sections,
    }


def _locate_tool_script(ws: str, candidates_in_ws: Sequence[str], sibling_names: Sequence[str]) -> Optional[str]:
    for rel in candidates_in_ws:
        cand = os.path.join(ws, rel)
        if os.path.isfile(cand):
            return cand
    for name in sibling_names:
        cand = os.path.join(SCRIPT_DIR, name)
        if os.path.isfile(cand):
            return cand
    hub_scripts = os.path.abspath(
        os.path.join(SCRIPT_DIR, "..", "installer", "payload", "skills", "three-tier-memory", "scripts")
    )
    for name in sibling_names:
        cand = os.path.join(hub_scripts, name)
        if os.path.isfile(cand):
            return cand
    global_scripts = os.path.join(
        os.path.expanduser("~"), ".gemini", "config", "skills", "three-tier-memory", "scripts"
    )
    for name in sibling_names:
        cand = os.path.join(global_scripts, name)
        if os.path.isfile(cand):
            return cand
    return None


def _run_tool_subprocess(args: Sequence[str], cwd: str, timeout: int = SUBPROCESS_TIMEOUT_SEC) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        list(args),
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def _parse_tags_input(raw: Any) -> List[str]:
    if isinstance(raw, (list, tuple)):
        return [str(x).strip() for x in raw if str(x).strip()]
    if isinstance(raw, str) and raw.strip():
        return [p.strip() for p in re.split(r"[,，;；]+", raw) if p.strip()]
    return []


def _parse_int_ids_input(raw: Any) -> List[int]:
    items: List[Any] = []
    if isinstance(raw, (list, tuple)):
        items = list(raw)
    elif isinstance(raw, str) and raw.strip():
        items = [p.strip() for p in re.split(r"[,，\s]+", raw) if p.strip()]
    elif isinstance(raw, int):
        items = [raw]
    out: List[int] = []
    for x in items:
        s = str(x).strip().lstrip("#")
        if s.isdigit():
            out.append(int(s))
    return out


# ==============================================================================
# Unified Hub Action Dispatcher (`dispatch_hub_action`)
# ==============================================================================

def dispatch_hub_action(action: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    act = (action or "").strip()
    data = payload if isinstance(payload, dict) else {}
    is_en = str(data.get("lang") or "").strip().lower().startswith("en")

    def _m(zh: str, en: str) -> str:
        return en if is_en else zh

    if act == "overview":
        ws = _clean_ws_input(data.get("workspace"))
        workspaces = discover_managed_workspaces(ws)
        groups = list_federation_groups(active_ws=ws, managed_workspaces=workspaces)
        return {
            "ok": True,
            "action": act,
            "active_workspace": ws,
            "federation": {
                "current_scope": right_brain.resolve_right_brain_scope(ws),
                "groups": groups,
                "workspaces": workspaces,
            },
            "embedding": _build_embedding_overview(),
            "left_brain": _inspect_left_brain(ws),
            "right_brain": _inspect_right_brain(ws),
        }

    if act == "federation_bind":
        raw_ws = str(data.get("workspace") or "").strip()
        ws = _clean_ws_input(raw_ws)
        if not os.path.isdir(ws):
            raise ValueError(_m(f"工作区路径不存在: {ws}", f"Workspace path does not exist: {ws}"))
        project_id = str(data.get("project_id") or "").strip()
        if not project_id:
            raise ValueError(_m("project_id 不能为空", "project_id cannot be empty"))
        dept_id = str(data.get("dept_id") or "").strip()
        raw_role = data.get("role")
        role_arg: Optional[str] = str(raw_role).strip() if raw_role is not None and str(raw_role).strip() else None
        scope = right_brain.bind_federation(ws, project_id, dept_id=dept_id, role=role_arg)
        with right_brain._open_db(scope["db_path"]):
            pass
        _update_group_meta(
            scope["safe_project_id"],
            scope["federation_project_id"],
            ws,
            dept_id=scope.get("dept_id"),
            role=scope.get("role"),
        )
        add_workspace_to_registry(ws)
        workspaces = discover_managed_workspaces(ws)
        fed_id = scope.get("federation_project_id") or project_id
        return {
            "ok": True,
            "action": act,
            "scope": scope,
            "groups": list_federation_groups(active_ws=ws, managed_workspaces=workspaces),
            "workspaces": workspaces,
            "message": _m(
                f"已将工作区绑定至联邦群组 {fed_id}",
                f"Bound workspace to federation group {fed_id}",
            ),
        }

    if act == "federation_unbind":
        ws = _clean_ws_input(data.get("workspace"))
        scope = right_brain.unbind_federation(ws)
        workspaces = discover_managed_workspaces(ws)
        return {
            "ok": True,
            "action": act,
            "scope": scope,
            "groups": list_federation_groups(active_ws=ws, managed_workspaces=workspaces),
            "workspaces": workspaces,
            "message": _m(
                "已解绑工作区联邦归属，恢复独立隔离模式",
                "Unbound workspace from federation; restored isolated mode",
            ),
        }

    if act == "workspace_add":
        raw_ws = str(data.get("workspace") or "").strip()
        if not raw_ws:
            raise ValueError(_m("workspace 路径不能为空", "Workspace path cannot be empty"))
        ws = _clean_ws_input(raw_ws)
        if not os.path.isdir(ws) and not data.get("allow_missing"):
            raise ValueError(_m(f"目录不存在: {ws}", f"Directory does not exist: {ws}"))
        reg = add_workspace_to_registry(ws)
        active = _clean_ws_input(data.get("active_workspace"), fallback=ws)
        return {
            "ok": True,
            "action": act,
            "workspace": ws,
            "registry": reg,
            "workspaces": discover_managed_workspaces(active),
            "message": _m(f"已登记纳管工作区: {ws}", f"Registered managed workspace: {ws}"),
        }

    if act == "workspace_remove":
        raw_ws = str(data.get("workspace") or "").strip()
        if not raw_ws:
            raise ValueError(_m("workspace 路径不能为空", "Workspace path cannot be empty"))
        ws = _clean_ws_input(raw_ws)
        reg = remove_workspace_from_registry(ws)
        active = _clean_ws_input(data.get("active_workspace"))
        return {
            "ok": True,
            "action": act,
            "workspace": ws,
            "registry": reg,
            "workspaces": discover_managed_workspaces(active),
            "message": _m(f"已移出纳管工作区: {ws}", f"Removed managed workspace: {ws}"),
        }

    if act == "embed_save":
        cfg_path = right_brain.get_right_brain_config_path()
        existing = right_brain.load_right_brain_config(cfg_path)
        existing_key = str(existing.get("api_key") or "").strip()
        clear_key = bool(data.get("clear_key"))
        raw_key = data.get("api_key")

        if clear_key:
            key_to_save: Optional[str] = ""
        elif raw_key is None or str(raw_key).strip() == "":
            key_to_save = None if existing_key else ""
        else:
            key_to_save = str(raw_key).strip()

        provider_arg = str(data["provider"]).strip() if data.get("provider") is not None else None
        base_url_arg = str(data["base_url"]).strip() if data.get("base_url") is not None else None
        model_arg = str(data["model"]).strip() if data.get("model") is not None else None
        keep_alive_arg: Optional[str] = (
            str(data["keep_alive"]).strip()
            if "keep_alive" in data and data.get("keep_alive") is not None
            else None
        )
        auto_backfill_arg: Optional[bool] = (
            bool(data["auto_backfill"])
            if "auto_backfill" in data and data.get("auto_backfill") is not None
            else None
        )

        right_brain.save_right_brain_config(
            provider=provider_arg,
            api_key=key_to_save,
            base_url=base_url_arg,
            model=model_arg,
            config_path=cfg_path,
            auto_backfill=auto_backfill_arg,
            keep_alive=keep_alive_arg,
        )
        emb_ov = _build_embedding_overview()
        active_prov = str(emb_ov.get("active_provider") or "local_idf")
        return {
            "ok": True,
            "action": act,
            "embedding": emb_ov,
            "message": _m(
                f"向量引擎配置已保存（当前生效驱动: {active_prov}）",
                f"Embedding configuration saved (active provider: {active_prov})",
            ),
        }

    if act == "embed_ping":
        cfg_path = right_brain.get_right_brain_config_path()
        existing = right_brain.load_right_brain_config(cfg_path)
        temp_cfg = dict(existing)

        live_form_used = (
            any(
                k in data and data.get(k) is not None
                for k in ("provider", "model", "base_url", "api_key", "keep_alive")
            )
            or bool(data.get("clear_key"))
        )

        if "provider" in data and data["provider"] is not None:
            temp_cfg["provider"] = str(data["provider"]).strip().lower() or "auto"
        if "model" in data and data["model"] is not None:
            temp_cfg["model"] = str(data["model"]).strip()
        if "base_url" in data and data["base_url"] is not None:
            temp_cfg["base_url"] = str(data["base_url"]).strip()
        if "keep_alive" in data and data["keep_alive"] is not None:
            temp_cfg["keep_alive"] = str(data["keep_alive"]).strip()

        form_raw_key = "" if data.get("api_key") is None else str(data.get("api_key")).strip()
        if bool(data.get("clear_key")):
            temp_cfg["api_key"] = ""
        elif form_raw_key != "":
            temp_cfg["api_key"] = form_raw_key

        adapter = right_brain.EmbeddingAdapter(config=temp_cfg, config_path=cfg_path)
        ping_res = adapter.ping(
            sample_text=_m(
                "右脑向量可视化仪表盘连通性实测",
                "Right-brain vector dashboard connectivity probe",
            )
        )

        eff_provider = str(ping_res.get("effective_provider") or adapter.provider or "local_idf")
        eff_model = str(ping_res.get("model") or adapter.model or "")
        eff_model_tag = str(ping_res.get("model_tag") or adapter.model_tag or "")
        eff_base = str(ping_res.get("base_url") or "")
        eff_ka = str(
            ping_res.get("keep_alive")
            if ping_res.get("keep_alive") is not None
            else adapter.keep_alive
        )
        dim = int(ping_res.get("dim") or 0)
        latency_ms = float(ping_res.get("latency_ms") or 0.0)
        error_kind = str(ping_res.get("error_kind") or "")
        http_status = int(ping_res.get("http_status") or 0)
        configured = str(temp_cfg.get("provider") or "auto").strip().lower()

        secrets_to_scrub = [
            adapter.api_key,
            form_raw_key,
            str(existing.get("api_key") or "").strip(),
        ]

        def _scrub_all(text: str) -> str:
            cleaned = str(text or "")
            for sec in secrets_to_scrub:
                cleaned = right_brain._sanitize_error_text(cleaned, sec)
            return cleaned

        def _extract_en_detail(raw_text: str) -> str:
            cleaned = _scrub_all(raw_text).strip()
            if not cleaned:
                return ""
            candidate = cleaned.split("：", 1)[1].strip() if "：" in cleaned else cleaned
            if not candidate or re.search(r"[\u4e00-\u9fff]", candidate):
                return ""
            return _scrub_all(candidate[:240]).strip()

        def _build_en_ping_failure_reason(raw_text: str) -> str:
            detail = _extract_en_detail(raw_text)
            if error_kind == "service_unreachable":
                if eff_provider == "ollama":
                    base = (
                        f"Local Ollama service is not running or port is unreachable ({eff_base}); "
                        "please start it with 'ollama serve'"
                    )
                else:
                    base = f"Target embedding service is unreachable or connection refused ({eff_base})"
            elif error_kind == "auth_error":
                prefix = f"HTTP {http_status} authentication failed" if http_status else "Authentication failed"
                base = f"{prefix} (invalid or unauthorized API key)"
            elif error_kind == "model_not_found":
                prefix = f"HTTP {http_status} model or endpoint not found" if http_status else "Model or endpoint not found"
                base = f"{prefix} ({eff_model})" if eff_model else prefix
            elif error_kind == "rate_limited":
                prefix = f"HTTP {http_status} rate limited or quota exceeded" if http_status else "Rate limited or quota exceeded"
                base = prefix
            elif error_kind == "timeout":
                base = f"Request timed out ({latency_ms} ms elapsed without response)"
            elif error_kind == "local_only":
                base = "Running in local_idf mode (no remote or local embedding service configured)"
            elif error_kind == "http_error":
                base = f"HTTP {http_status} endpoint returned an error" if http_status else "Endpoint returned an HTTP error"
            elif error_kind == "connection_error":
                base = f"Network connection failed ({eff_base})"
            elif error_kind == "invalid_response":
                if eff_provider == "ollama":
                    base = (
                        f"Ollama responded without a valid embedding vector; "
                        f"verify that model '{eff_model}' is pulled"
                    )
                else:
                    base = "Endpoint responded without a valid embedding vector"
            else:
                base = "Unexpected embedding connectivity error"
            return f"{base}: {detail}" if detail else base

        eff_base = _scrub_all(right_brain._strip_url_query(eff_base))

        if adapter.is_vector_enabled:
            if bool(ping_res.get("ok")) and dim > 0:
                ok = True
                ka_part = f" | keep_alive={eff_ka}" if eff_provider == "ollama" and eff_ka else ""
                msg = _m(
                    (
                        f"✅ 连通成功：{eff_provider} | 模型 {eff_model} | 接口 {eff_base}"
                        f" | {dim} 维 | 耗时 {latency_ms} ms{ka_part}"
                    ),
                    (
                        f"✅ Connected: {eff_provider} | model {eff_model} | endpoint {eff_base}"
                        f" | {dim}d | {latency_ms} ms{ka_part}"
                    ),
                )
            else:
                ok = False
                raw_ping_msg = str(ping_res.get("message") or "")
                if is_en:
                    reason_en = _build_en_ping_failure_reason(raw_ping_msg)
                    msg = (
                        f"⚠️ Embedding ping failed [{eff_provider} | model {eff_model} | endpoint {eff_base}]: "
                        f"{reason_en}"
                    )
                else:
                    reason = _scrub_all(raw_ping_msg) or "未返回有效向量"
                    msg = f"⚠️ 远程向量连通失败 [{eff_provider} | 模型 {eff_model} | 接口 {eff_base}]：{reason}"
        else:
            if configured in ("gemini", "openai") and not adapter.api_key:
                ok = False
                error_kind = "auth_error"
                fallback_model = (
                    right_brain.DEFAULT_GEMINI_MODEL
                    if configured == "gemini"
                    else right_brain.DEFAULT_OPENAI_MODEL
                )
                fallback_base = (
                    right_brain.DEFAULT_GEMINI_BASE_URL
                    if configured == "gemini"
                    else right_brain.DEFAULT_OPENAI_BASE_URL
                )
                disp_model = str(temp_cfg.get("model") or fallback_model)
                disp_base = _scrub_all(right_brain._strip_url_query(str(temp_cfg.get("base_url") or fallback_base)))
                msg = _m(
                    (
                        f"⚠️ 远程向量连通失败 [{configured} | 模型 {disp_model} | 接口 {disp_base}]："
                        "缺少有效 API Key，当前已降级为本地 local_idf 模式"
                    ),
                    (
                        f"⚠️ Embedding ping failed [{configured} | model {disp_model} | endpoint {disp_base}]: "
                        "Missing valid API key; currently downgraded to local_idf mode"
                    ),
                )
            else:
                ok = True
                error_kind = "local_only"
                msg = _m(
                    "纯本地零依赖 local_idf 词频锚点模式已就绪（离线零网络开销）",
                    "Zero-dependency local_idf lexical anchor mode is ready (offline, zero network overhead)",
                )

        return {
            "ok": ok,
            "action": act,
            "effective_provider": eff_provider,
            "model": eff_model,
            "model_tag": eff_model_tag,
            "base_url": eff_base,
            "keep_alive": eff_ka,
            "dim": dim,
            "latency_ms": latency_ms,
            "error_kind": error_kind,
            "http_status": http_status,
            "live_form_used": live_form_used,
            "message": _scrub_all(msg),
        }

    if act == "embed_backfill":
        ws = _clean_ws_input(data.get("workspace"))
        limit = max(1, int(data.get("limit") or 500))
        res = right_brain.backfill_embeddings(ws, limit=limit)
        u_sec = int(res.get("updated_sections") or 0)
        u_nod = int(res.get("updated_nodes") or 0)
        rem_p = int(res.get("remaining_pending") or 0)
        return {
            "ok": True,
            "action": act,
            **res,
            "message": _m(
                f"向量补算完成：更新文档片段 {u_sec} 条、记忆节点 {u_nod} 条，剩余待补算 {rem_p} 条",
                f"Embedding backfill completed: updated {u_sec} doc sections and {u_nod} memory nodes ({rem_p} remaining)",
            ),
        }

    if act == "embed_backfill_all":
        respect_toggle = bool(data.get("respect_toggle", True))
        cfg_path = right_brain.get_right_brain_config_path()
        raw_cfg = right_brain.load_right_brain_config(cfg_path)
        if respect_toggle and not bool(raw_cfg.get("auto_backfill", True)):
            return {
                "ok": True,
                "action": act,
                "updated_sections": 0,
                "updated_nodes": 0,
                "remaining_pending": 0,
                "scanned_dbs": 0,
                "touched_dbs": 0,
                "active_provider": str(raw_cfg.get("provider") or "auto"),
                "skipped_reason": "auto_backfill_disabled",
                "message": _m(
                    "全局自动补算开关已关闭，已跳过本次全库扫描",
                    "Global auto-backfill toggle is disabled; skipped scan",
                ),
            }

        embedder = right_brain.EmbeddingAdapter()
        if not embedder.is_vector_enabled:
            return {
                "ok": True,
                "action": act,
                "updated_sections": 0,
                "updated_nodes": 0,
                "remaining_pending": 0,
                "scanned_dbs": 0,
                "touched_dbs": 0,
                "active_provider": str(embedder.provider or "local_idf"),
                "skipped_reason": "vector_disabled",
                "message": _m(
                    "当前未启用远程/本地向量驱动（local_idf 模式），已跳过补算",
                    "Vector embedding is disabled (local_idf mode); skipped backfill",
                ),
            }

        raw_ws = str(data.get("workspace") or "").strip()
        active_ws = _clean_ws_input(raw_ws) if raw_ws else None
        workspaces = discover_managed_workspaces(active_ws)
        groups = list_federation_groups(active_ws=active_ws, managed_workspaces=workspaces)

        # Deduplicate all existing right_brain.db files by normalized path
        db_targets: Dict[str, Tuple[str, Optional[str], str]] = {}
        for item in workspaces:
            ws_path = str(item.get("path") or "").strip()
            if not ws_path or not os.path.isdir(ws_path):
                continue
            try:
                scope = right_brain.resolve_right_brain_scope(ws_path)
                db_path = str(scope.get("db_path") or "").strip()
            except Exception:
                continue
            if db_path and os.path.isfile(db_path):
                key = _norm_db_dedup_key(db_path)
                if key not in db_targets:
                    db_targets[key] = (os.path.abspath(db_path), ws_path, "")

        fed_root = right_brain.get_federation_root()
        for grp in groups:
            safe_id = str(grp.get("safe_project_id") or "").strip()
            project_id = str(grp.get("project_id") or safe_id).strip()
            if not safe_id:
                continue
            fed_dir = os.path.join(fed_root, safe_id)
            fed_db = os.path.join(fed_dir, "right_brain.db")
            if not os.path.isfile(fed_db):
                continue
            key = _norm_db_dedup_key(fed_db)
            if key in db_targets:
                continue
            rep_ws: Optional[str] = None
            meta_file = os.path.join(fed_dir, "group_meta.json")
            if os.path.isfile(meta_file):
                try:
                    with open(meta_file, "r", encoding="utf-8", errors="replace") as f:
                        meta_obj = json.load(f)
                    for cand in (meta_obj.get("workspaces") or []) if isinstance(meta_obj, dict) else []:
                        cand_s = str(cand or "").strip()
                        if cand_s and os.path.isdir(cand_s):
                            sc = right_brain.resolve_right_brain_scope(cand_s)
                            if _norm_db_dedup_key(str(sc.get("db_path") or "")) == key:
                                rep_ws = cand_s
                                break
                except (OSError, ValueError, json.JSONDecodeError):
                    pass
            db_targets[key] = (os.path.abspath(fed_db), rep_ws, project_id)

        budget_limit = max(1, int(data.get("limit") or 150))
        rem = budget_limit
        scanned_dbs = 0
        touched_dbs = 0
        total_updated_sections = 0
        total_updated_nodes = 0
        total_remaining_pending = 0
        model_tag = str(getattr(embedder, "model_tag", "") or "")

        for db_path, rep_ws, orphan_pid in db_targets.values():
            scanned_dbs += 1
            pending = _count_pending_embeddings_in_db(db_path, model_tag)
            if pending <= 0:
                continue
            if rem <= 0:
                total_remaining_pending += pending
                continue

            if rep_ws is not None:
                res = right_brain.backfill_embeddings(rep_ws, limit=rem, adapter=embedder)
            else:
                import tempfile

                with tempfile.TemporaryDirectory(prefix="ttm_fed_bf_") as tmp_ws:
                    agents_dir = os.path.join(tmp_ws, ".agents")
                    os.makedirs(agents_dir, exist_ok=True)
                    with open(
                        os.path.join(agents_dir, "memory_federation.json"),
                        "w",
                        encoding="utf-8",
                    ) as f:
                        json.dump({"project_id": orphan_pid}, f, ensure_ascii=False)
                    res = right_brain.backfill_embeddings(tmp_ws, limit=rem, adapter=embedder)

            touched_dbs += 1
            u_sec = int(res.get("updated_sections") or 0)
            u_nod = int(res.get("updated_nodes") or 0)
            rem_pending = int(res.get("remaining_pending") or 0)
            total_updated_sections += u_sec
            total_updated_nodes += u_nod
            total_remaining_pending += rem_pending
            if (u_sec + u_nod) == 0 and rem_pending > 0:
                rem = 0
            else:
                rem = max(0, rem - (u_sec + u_nod))

        return {
            "ok": True,
            "action": act,
            "updated_sections": total_updated_sections,
            "updated_nodes": total_updated_nodes,
            "remaining_pending": total_remaining_pending,
            "scanned_dbs": scanned_dbs,
            "touched_dbs": touched_dbs,
            "active_provider": str(embedder.provider or "local_idf"),
            "message": _m(
                (
                    f"全库补算完成：扫描 {scanned_dbs} 库、更新 {touched_dbs} 库"
                    f"（文档片段 +{total_updated_sections}、节点 +{total_updated_nodes}，"
                    f"剩余待补算 {total_remaining_pending}）"
                ),
                (
                    f"Global backfill completed: scanned {scanned_dbs} DBs, updated {touched_dbs} DBs "
                    f"(+{total_updated_sections} sections, +{total_updated_nodes} nodes, "
                    f"{total_remaining_pending} remaining)"
                ),
            ),
        }

    if act == "doc_reindex":
        ws = _clean_ws_input(data.get("workspace"))
        force = bool(data.get("force", True))
        res = right_brain.index_documents(ws, force=force)
        scanned = int(res.get("scanned_files") or 0)
        written = int(res.get("sections_written") or 0)
        total_sec = int(res.get("total_sections") or 0)
        return {
            "ok": True,
            "action": act,
            **res,
            "message": _m(
                f"文档库索引完成：扫描 {scanned} 个文件，写入 {written} 个切片（总计 {total_sec} 条）",
                f"Document reindex completed: scanned {scanned} files, wrote {written} sections ({total_sec} total)",
            ),
        }

    if act == "memory_search":
        ws = _clean_ws_input(data.get("workspace"))
        query = str(data.get("query") or "").strip()
        include_superseded = bool(data.get("include_superseded", False))
        scope = right_brain.resolve_right_brain_scope(ws)
        db_path = scope["db_path"]

        if not os.path.isfile(db_path):
            return {
                "ok": True,
                "action": act,
                "query": query,
                "nodes": [],
                "sections": [],
                "hits": [],
                "scope": scope,
                "message": _m(
                    "当前工作区尚未生成右脑记忆库，暂无可检索记录",
                    "Right-brain memory database has not been initialized yet; no records found",
                ),
            }

        if not query:
            with right_brain._open_db(db_path) as conn:
                where_sql = "" if include_superseded else "WHERE superseded_by IS NULL"
                n_rows = conn.execute(
                    f"""
                    SELECT id, node_kind, dept_id, title, summary, tags_json, superseded_by, created_at
                    FROM memory_nodes
                    {where_sql}
                    ORDER BY created_at DESC, id DESC
                    LIMIT 25
                    """
                ).fetchall()
                s_rows = conn.execute(
                    """
                    SELECT id, dept_id, rel_path, section_title, heading_path,
                           start_line, end_line, summary, embed_model, embed_pending, updated_at
                    FROM doc_sections
                    ORDER BY updated_at DESC, id ASC
                    LIMIT 15
                    """
                ).fetchall()
            return {
                "ok": True,
                "action": act,
                "query": "",
                "nodes": [_format_node_row(r) for r in n_rows],
                "sections": [_format_section_row(r) for r in s_rows],
                "hits": [],
                "scope": scope,
                "message": _m(
                    f"已加载最近 {len(n_rows)} 条记忆节点与 {len(s_rows)} 条文档片段",
                    f"Loaded {len(n_rows)} recent memory nodes and {len(s_rows)} document sections",
                ),
            }

        recall = right_brain.recall_right_brain(ws, intent=query, max_tokens=1600, top_k=15)
        node_scores: Dict[int, float] = {}
        sec_scores: Dict[int, float] = {}
        for h in recall.get("hits") or []:
            hid = int(h.get("id") or 0)
            raw_sc = h.get("final_score")
            sc = float(raw_sc if raw_sc is not None else (h.get("score") or 0.0))
            hit_kind = h.get("source_type") or h.get("kind")
            if hit_kind == "doc_section":
                sec_scores[hid] = max(sec_scores.get(hid, 0.0), sc)
            else:
                node_scores[hid] = max(node_scores.get(hid, 0.0), sc)

        like_pat = f"%{query}%"
        nodes_map: Dict[int, Dict[str, Any]] = {}
        sections_map: Dict[int, Dict[str, Any]] = {}

        with right_brain._open_db(db_path) as conn:
            sup_clause = "" if include_superseded else "AND superseded_by IS NULL"
            if node_scores:
                placeholders = ",".join("?" for _ in node_scores)
                n_hit_rows = conn.execute(
                    f"""
                    SELECT id, node_kind, dept_id, title, summary, tags_json, superseded_by, created_at
                    FROM memory_nodes
                    WHERE id IN ({placeholders}) {sup_clause}
                    """,
                    tuple(node_scores.keys()),
                ).fetchall()
                for r in n_hit_rows:
                    item = _format_node_row(r)
                    item["score"] = round(node_scores.get(item["id"], 0.0), 4)
                    nodes_map[item["id"]] = item

            n_kw_rows = conn.execute(
                f"""
                SELECT id, node_kind, dept_id, title, summary, tags_json, superseded_by, created_at
                FROM memory_nodes
                WHERE (title LIKE ? OR summary LIKE ? OR tags_json LIKE ?) {sup_clause}
                ORDER BY created_at DESC, id DESC
                LIMIT 25
                """,
                (like_pat, like_pat, like_pat),
            ).fetchall()
            for r in n_kw_rows:
                nid = int(r["id"])
                if nid not in nodes_map:
                    item = _format_node_row(r)
                    item["score"] = round(node_scores.get(nid, 0.35), 4)
                    nodes_map[nid] = item

            if sec_scores:
                s_placeholders = ",".join("?" for _ in sec_scores)
                s_hit_rows = conn.execute(
                    f"""
                    SELECT id, dept_id, rel_path, section_title, heading_path,
                           start_line, end_line, summary, embed_model, embed_pending, updated_at
                    FROM doc_sections
                    WHERE id IN ({s_placeholders})
                    """,
                    tuple(sec_scores.keys()),
                ).fetchall()
                for r in s_hit_rows:
                    s_item = _format_section_row(r)
                    s_item["score"] = round(sec_scores.get(s_item["id"], 0.0), 4)
                    sections_map[s_item["id"]] = s_item

            s_kw_rows = conn.execute(
                """
                SELECT id, dept_id, rel_path, section_title, heading_path,
                       start_line, end_line, summary, embed_model, embed_pending, updated_at
                FROM doc_sections
                WHERE section_title LIKE ? OR heading_path LIKE ? OR summary LIKE ? OR rel_path LIKE ?
                ORDER BY updated_at DESC, id ASC
                LIMIT 20
                """,
                (like_pat, like_pat, like_pat, like_pat),
            ).fetchall()
            for r in s_kw_rows:
                sid = int(r["id"])
                if sid not in sections_map:
                    s_item = _format_section_row(r)
                    s_item["score"] = round(sec_scores.get(sid, 0.35), 4)
                    sections_map[sid] = s_item

        sorted_nodes = sorted(
            nodes_map.values(),
            key=lambda x: (float(x.get("score") or 0.0), float(x.get("created_at") or 0.0)),
            reverse=True,
        )[:25]
        sorted_sections = sorted(
            sections_map.values(),
            key=lambda x: (float(x.get("score") or 0.0), float(x.get("updated_at") or 0.0)),
            reverse=True,
        )[:20]

        return {
            "ok": True,
            "action": act,
            "query": query,
            "nodes": sorted_nodes,
            "sections": sorted_sections,
            "hits": recall.get("hits") or [],
            "formatted": recall.get("formatted") or "",
            "scope": scope,
            "message": _m(
                f"检索完成：命中 {len(sorted_nodes)} 条记忆节点与 {len(sorted_sections)} 条文档片段",
                f"Search completed: found {len(sorted_nodes)} memory nodes and {len(sorted_sections)} document sections",
            ),
        }

    if act == "memory_create":
        ws = _clean_ws_input(data.get("workspace"))
        title = str(data.get("title") or "").strip()
        summary = str(data.get("summary") or "").strip()
        if not title or not summary:
            raise ValueError(_m("记忆标题与摘要均不能为空", "Memory title and summary cannot be empty"))
        tags = _parse_tags_input(data.get("tags"))
        dept_id = str(data.get("dept_id") or "").strip()
        supersedes_ids = _parse_int_ids_input(data.get("supersedes_ids"))
        res = right_brain.memorize_node(
            ws,
            title=title,
            summary=summary,
            tags=tags,
            dept_id=dept_id,
            supersedes_ids=supersedes_ids,
        )
        node_id = res.get("id") or res.get("node_id") or ""
        return {
            "ok": True,
            "action": act,
            **res,
            "message": _m(
                f"已写入右脑记忆节点 #{node_id}：{title}" if node_id else f"已写入右脑记忆节点：{title}",
                f"Saved right-brain memory node #{node_id}: {title}" if node_id else f"Saved right-brain memory node: {title}",
            ),
        }

    if act == "left_reindex":
        ws = _clean_ws_input(data.get("workspace"))
        if not os.path.isdir(ws):
            raise ValueError(_m(f"工作区路径不存在: {ws}", f"Workspace path does not exist: {ws}"))
        indexer = _locate_tool_script(
            ws,
            candidates_in_ws=[os.path.join("tools", "neural_indexer.py")],
            sibling_names=["neural_indexer.py"],
        )
        if not indexer:
            raise RuntimeError(_m("未找到 neural_indexer.py 索引引擎脚本", "Could not locate neural_indexer.py indexer script"))
        proc = _run_tool_subprocess(
            [sys.executable, indexer, "--project-root", ws, "--force"],
            cwd=ws,
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )
        out_txt = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        return {
            "ok": proc.returncode == 0,
            "action": act,
            "returncode": proc.returncode,
            "summary_text": out_txt[-1600:],
            "left_brain": _inspect_left_brain(ws),
            "message": (
                _m("左脑海马体索引已全量重建完成", "Left-brain hippocampus index rebuilt successfully")
                if proc.returncode == 0
                else _m(
                    f"左脑海马体索引重建失败（退出码 {proc.returncode}）",
                    f"Left-brain hippocampus reindex failed (exit code {proc.returncode})",
                )
            ),
        }

    if act == "left_audit":
        ws = _clean_ws_input(data.get("workspace"))
        if not os.path.isdir(ws):
            raise ValueError(_m(f"工作区路径不存在: {ws}", f"Workspace path does not exist: {ws}"))
        neuron_script = _locate_tool_script(
            ws,
            candidates_in_ws=[os.path.join("tools", "neuron_audit.py")],
            sibling_names=["neuron_audit.py"],
        )
        memory_script = _locate_tool_script(
            ws,
            candidates_in_ws=[os.path.join("tools", "memory_audit.py")],
            sibling_names=["memory_audit.py", "verify_memory_health.py"],
        )
        if not neuron_script or not memory_script:
            raise RuntimeError(
                _m(
                    "未找到 neuron_audit.py 或 memory_audit.py 门禁脚本",
                    "Could not locate neuron_audit.py or memory_audit.py audit scripts",
                )
            )

        p_neuron = _run_tool_subprocess(
            [sys.executable, neuron_script, "--project-root", ws, "--preflight"],
            cwd=ws,
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )
        p_mem = _run_tool_subprocess(
            [sys.executable, memory_script, "--project-root", ws],
            cwd=ws,
            timeout=SUBPROCESS_TIMEOUT_SEC,
        )
        n_out = ((p_neuron.stdout or "") + "\n" + (p_neuron.stderr or "")).strip()
        m_out = ((p_mem.stdout or "") + "\n" + (p_mem.stderr or "")).strip()
        combined = f"[Neuron Audit rc={p_neuron.returncode}]\n{n_out}\n\n[Memory Audit rc={p_mem.returncode}]\n{m_out}".strip()
        audit_ok = p_neuron.returncode == 0 and p_mem.returncode == 0
        return {
            "ok": audit_ok,
            "action": act,
            "neuron_rc": p_neuron.returncode,
            "memory_rc": p_mem.returncode,
            "summary_text": combined[-2400:],
            "message": (
                _m("左脑双核物理门禁审计全部通过", "Left-brain dual physical audit gates passed")
                if audit_ok
                else _m(
                    f"左脑门禁审计未通过（neuron_rc={p_neuron.returncode}, memory_rc={p_mem.returncode}）",
                    f"Left-brain audit failed (neuron_rc={p_neuron.returncode}, memory_rc={p_mem.returncode})",
                )
            ),
        }

    if act == "left_init":
        ws = _clean_ws_input(data.get("workspace"))
        os.makedirs(ws, exist_ok=True)
        scaffold = _locate_tool_script(
            ws,
            candidates_in_ws=[],
            sibling_names=["scaffold_memory.py"],
        )
        if not scaffold:
            raise RuntimeError(_m("未找到 scaffold_memory.py 脚手架脚本", "Could not locate scaffold_memory.py scaffold script"))
        cmd = [sys.executable, scaffold, "--target-dir", ws]
        proj_name = str(data.get("project_name") or "").strip()
        if proj_name:
            cmd.extend(["--project-name", proj_name])
        proc = _run_tool_subprocess(cmd, cwd=ws, timeout=SUBPROCESS_TIMEOUT_SEC)
        out_txt = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()

        hippo_db = os.path.join(ws, ".memory_cache", "hippocampus.db")
        if proc.returncode == 0 and not os.path.isfile(hippo_db):
            indexer = _locate_tool_script(
                ws,
                candidates_in_ws=[os.path.join("tools", "neural_indexer.py")],
                sibling_names=["neural_indexer.py"],
            )
            if indexer:
                _run_tool_subprocess(
                    [sys.executable, indexer, "--project-root", ws, "--force", "-q"],
                    cwd=ws,
                    timeout=SUBPROCESS_TIMEOUT_SEC,
                )

        if proc.returncode == 0:
            add_workspace_to_registry(ws)

        return {
            "ok": proc.returncode == 0,
            "action": act,
            "returncode": proc.returncode,
            "summary_text": out_txt[-2000:],
            "left_brain": _inspect_left_brain(ws),
            "message": (
                _m("三级记忆体系初始化与海马体索引构建完成", "3-Tier Memory workspace initialized and hippocampus indexed")
                if proc.returncode == 0
                else _m(
                    f"三级记忆体系初始化失败（退出码 {proc.returncode}）",
                    f"3-Tier Memory workspace initialization failed (exit code {proc.returncode})",
                )
            ),
        }

    raise ValueError(_m(f"未知的 Hub Action: {act!r}", f"Unknown Hub Action: {act!r}"))


def execute_hub_request(req_obj: Dict[str, Any], default_workspace: Optional[str] = None) -> Dict[str, Any]:
    try:
        if not isinstance(req_obj, dict):
            return {"ok": False, "error": "Request body must be a JSON object"}
        action = str(req_obj.get("action") or "").strip()
        if not action:
            return {"ok": False, "error": "Missing 'action' field"}

        inner = req_obj.get("payload")
        if isinstance(inner, dict):
            merged = {k: v for k, v in req_obj.items() if k not in ("action", "payload")}
            merged.update(inner)
        else:
            merged = {k: v for k, v in req_obj.items() if k != "action"}

        if default_workspace and not str(merged.get("workspace") or "").strip():
            merged["workspace"] = default_workspace

        return dispatch_hub_action(action, merged)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


# ==============================================================================
# Standalone Browser Relay State Compatibility (`/api/relay-config` & `/api/report`)
# ==============================================================================

DEFAULT_WARN_RATIO = 0.72
DEFAULT_RELAY_MODEL_MODE = "inherit"
RELAY_MODEL_MODES = frozenset({"inherit", "pinned", "system"})
_SAFE_MODEL_ID_RE = re.compile(r"\A[A-Za-z0-9._:/-]+\Z")


def _normalize_warn_ratio(val: Any, fallback: float = DEFAULT_WARN_RATIO) -> float:
    if val is None or val == "" or isinstance(val, bool):
        return fallback
    try:
        n = float(val)
    except (TypeError, ValueError):
        return fallback
    if n != n or n in (float("inf"), float("-inf")):
        return fallback
    clamped = max(0.45, min(0.85, n))
    return round(int(clamped * 100.0 + 0.5) / 100.0, 2)


def _normalize_relay_model_mode(val: Any, fallback: str = DEFAULT_RELAY_MODEL_MODE) -> str:
    fb_raw = str(fallback or "").strip().lower()
    fb = fb_raw if fb_raw in RELAY_MODEL_MODES else DEFAULT_RELAY_MODEL_MODE
    if val is None or isinstance(val, bool):
        return fb
    s = str(val).strip().lower()
    return s if s in RELAY_MODEL_MODES else fb


def _sanitize_relay_model_id(val: Any) -> str:
    if val is None or isinstance(val, (bool, dict, list, tuple, set)):
        return ""
    raw = str(val).strip()
    if not raw or not _SAFE_MODEL_ID_RE.match(raw):
        return ""
    return raw[:128]


def _get_antigravity_dir() -> str:
    gemini_dir = (os.environ.get("ANTIGRAVITY_GEMINI_DIR") or "").strip()
    base_gemini = (
        os.path.abspath(os.path.expanduser(gemini_dir))
        if gemini_dir
        else os.path.join(os.path.expanduser("~"), ".gemini")
    )
    return os.path.join(base_gemini, "antigravity")


def _load_available_models_catalog(
    antigravity_dir: Optional[str] = None,
    data_dir: str = "",
    extra_models: Optional[Sequence[Any]] = None,
) -> List[Dict[str, Any]]:
    base_agy = (
        os.path.abspath(os.path.expanduser(antigravity_dir))
        if antigravity_dir
        else _get_antigravity_dir()
    )
    candidates: List[str] = []
    clean_data_dir = str(data_dir or "").strip()
    if clean_data_dir:
        candidates.append(
            os.path.join(os.path.abspath(os.path.expanduser(clean_data_dir)), "model-catalog.json")
        )
    candidates.append(
        os.path.join(base_agy, "sidecar_data", "desktop-context", "context", "data", "model-catalog.json")
    )

    raw_catalog: Dict[str, Any] = {}
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                raw_catalog = loaded
                break
        except (OSError, ValueError, json.JSONDecodeError):
            continue

    seen: Set[str] = set()
    items: List[Dict[str, Any]] = []
    for raw_id, entry in raw_catalog.items():
        model_id = _sanitize_relay_model_id(raw_id)
        if not model_id or model_id in seen:
            continue
        low_id = model_id.lower()
        if low_id.startswith("tab_") or low_id.endswith("-image"):
            continue
        if not isinstance(entry, dict):
            continue
        display_name = str(entry.get("displayName") or "").strip()
        if not display_name:
            continue
        try:
            max_tokens = max(0, int(entry.get("maxTokens") or 0))
        except (TypeError, ValueError):
            max_tokens = 0
        seen.add(model_id)
        items.append({"id": model_id, "displayName": display_name, "maxTokens": max_tokens})

    for extra in (extra_models or []):
        if isinstance(extra, dict):
            raw_id = extra.get("id")
            extra_dn = str(extra.get("displayName") or "").strip()
            try:
                extra_mt = max(0, int(extra.get("maxTokens") or 0))
            except (TypeError, ValueError):
                extra_mt = 0
        else:
            raw_id = extra
            extra_dn = ""
            extra_mt = 0
        model_id = _sanitize_relay_model_id(raw_id)
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        items.append(
            {
                "id": model_id,
                "displayName": extra_dn or model_id,
                "maxTokens": extra_mt,
            }
        )

    items.sort(key=lambda x: (x["displayName"].lower(), x["id"]))
    return items


def get_relay_state_file_path() -> str:
    env_dir = (os.environ.get("TTM_RELAY_STATE_DIR") or "").strip()
    if env_dir:
        state_dir = os.path.abspath(os.path.expanduser(env_dir))
    else:
        gemini_dir = (os.environ.get("ANTIGRAVITY_GEMINI_DIR") or "").strip()
        base_gemini = (
            os.path.abspath(os.path.expanduser(gemini_dir))
            if gemini_dir
            else os.path.join(os.path.expanduser("~"), ".gemini")
        )
        state_dir = os.path.join(base_gemini, "antigravity", "context_relay")
    return os.path.join(state_dir, "relay_state.json")


def _load_relay_state_dict() -> Dict[str, Any]:
    base: Dict[str, Any] = {
        "enabled": True,
        "max_auto_hops": DEFAULT_MAX_AUTO_RELAY_HOPS,
        "warn_ratio": DEFAULT_WARN_RATIO,
        "adaptive_large_window": True,
        "workspaces": {},
        "dispatched_fingerprints": [],
        "jobs": [],
    }
    state_file = get_relay_state_file_path()
    if not os.path.isfile(state_file):
        return base
    try:
        with open(state_file, "r", encoding="utf-8", errors="replace") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            for k, v in loaded.items():
                if k not in base:
                    base[k] = v
            if isinstance(loaded.get("enabled"), bool):
                base["enabled"] = loaded["enabled"]
            if loaded.get("max_auto_hops") is not None:
                try:
                    base["max_auto_hops"] = max(1, min(100, int(loaded["max_auto_hops"])))
                except (TypeError, ValueError):
                    pass
            base["warn_ratio"] = _normalize_warn_ratio(loaded.get("warn_ratio"), DEFAULT_WARN_RATIO)
            if isinstance(loaded.get("adaptive_large_window"), bool):
                base["adaptive_large_window"] = loaded["adaptive_large_window"]
            if isinstance(loaded.get("workspaces"), dict):
                base["workspaces"] = loaded["workspaces"]
            if isinstance(loaded.get("dispatched_fingerprints"), list):
                base["dispatched_fingerprints"] = loaded["dispatched_fingerprints"]
            if isinstance(loaded.get("jobs"), list):
                base["jobs"] = loaded["jobs"]
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    return base


def _get_standalone_relay_status(workspace: str = "", conversation_id: str = "") -> Dict[str, Any]:
    state = _load_relay_state_dict()
    enabled = state.get("enabled") is not False
    warn_ratio = _normalize_warn_ratio(state.get("warn_ratio"), DEFAULT_WARN_RATIO)
    adaptive_large_window = state.get("adaptive_large_window") is not False
    max_auto_hops = max(1, int(state.get("max_auto_hops") or DEFAULT_MAX_AUTO_RELAY_HOPS))
    ws_key = _ws_dedup_key(workspace) if workspace else ""
    ws_map = state.get("workspaces") if isinstance(state.get("workspaces"), dict) else {}
    ws_entry = ws_map.get(ws_key) if (ws_key and isinstance(ws_map.get(ws_key), dict)) else None

    current_hops = max(0, int((ws_entry or {}).get("current_hops") or 0))
    paused_hop_limit = bool((ws_entry or {}).get("paused_hop_limit"))
    raw_ws_mode = _normalize_relay_model_mode((ws_entry or {}).get("relay_model_mode"), DEFAULT_RELAY_MODEL_MODE)
    raw_ws_model = _sanitize_relay_model_id((ws_entry or {}).get("relay_model") or "")
    relay_model_mode = DEFAULT_RELAY_MODEL_MODE if (raw_ws_mode == "pinned" and not raw_ws_model) else raw_ws_mode
    relay_model = raw_ws_model if relay_model_mode == "pinned" else ""
    last_resolved_model = _sanitize_relay_model_id((ws_entry or {}).get("last_resolved_model") or "")
    last_model_source = str((ws_entry or {}).get("last_model_source") or "").strip()

    workspace_model_pins: List[Dict[str, str]] = []
    for key, entry in ws_map.items():
        if not isinstance(entry, dict):
            continue
        m = _normalize_relay_model_mode(entry.get("relay_model_mode"), DEFAULT_RELAY_MODEL_MODE)
        pin_model = _sanitize_relay_model_id(entry.get("relay_model") or "") if m == "pinned" else ""
        if (m == "pinned" and pin_model) or m == "system":
            workspace_model_pins.append(
                {
                    "workspace": str(entry.get("workspace") or key),
                    "relay_model_mode": m,
                    "relay_model": pin_model,
                }
            )
    workspace_model_pins.sort(key=lambda x: x["workspace"].lower())

    extra_models: List[str] = []
    if relay_model:
        extra_models.append(relay_model)
    if last_resolved_model:
        extra_models.append(last_resolved_model)
    for pin in workspace_model_pins:
        if pin["relay_model"]:
            extra_models.append(pin["relay_model"])
    available_models = _load_available_models_catalog(extra_models=extra_models)

    raw_jobs = [j for j in (state.get("jobs") or []) if isinstance(j, dict)]
    recent_jobs = [
        {
            "id": str(j.get("id") or ""),
            "workspace": str(j.get("workspace") or j.get("workspaceKey") or ""),
            "hopIndex": int(j.get("hopIndex") or 1),
            "maxHops": int(j.get("maxHops") or max_auto_hops),
            "status": str(j.get("status") or "pending"),
            "title": str(j.get("title") or ""),
            "sourceConversationId": str(j.get("sourceConversationId") or ""),
            "targetConversationId": str(j.get("targetConversationId") or ""),
            "model": str(j.get("requestedModel") or ""),
            "model_source": str(j.get("modelSource") or ""),
            "createdAt": j.get("createdAt") or j.get("spawnedAt") or j.get("failedAt") or None,
            "error": str(j.get("error") or ""),
        }
        for j in reversed(raw_jobs[-8:])
    ]

    failed_job = None
    for j in reversed(raw_jobs):
        if j.get("status") == "failed" and (not ws_key or j.get("workspaceKey") == ws_key):
            failed_job = {
                "id": str(j.get("id") or ""),
                "hopIndex": int(j.get("hopIndex") or 1),
                "error": str(j.get("error") or ""),
                "failedAt": j.get("failedAt"),
                "sourceConversationId": str(j.get("sourceConversationId") or ""),
            }
            break

    _ = conversation_id
    return {
        "enabled": enabled,
        "warn_ratio": warn_ratio,
        "adaptive_large_window": adaptive_large_window,
        "current_hops": current_hops,
        "max_auto_hops": max_auto_hops,
        "paused_hop_limit": paused_hop_limit,
        "relay_model_mode": relay_model_mode,
        "relay_model": relay_model,
        "last_resolved_model": last_resolved_model,
        "last_model_source": last_model_source,
        "available_models": available_models,
        "workspace_model_pins": workspace_model_pins,
        "outgoing_relay": None,
        "incoming_relay": None,
        "last_failed_job": failed_job,
        "recent_jobs": recent_jobs,
    }


def apply_standalone_relay_config(payload: Dict[str, Any]) -> Dict[str, Any]:
    state = _load_relay_state_dict()
    state_file = get_relay_state_file_path()
    action = str(payload.get("action") or "").strip()
    ws_raw = str(payload.get("workspace") or "").strip()
    ws_norm = _clean_ws_input(ws_raw) if ws_raw else ""
    ws_key = _ws_dedup_key(ws_norm) if ws_norm else ""
    now_sec = time.time()

    if action == "toggle":
        if isinstance(payload.get("enabled"), bool):
            state["enabled"] = payload["enabled"]
        else:
            state["enabled"] = not bool(state.get("enabled", True))
        right_brain._atomic_write_json(state_file, state, mode_0600=False)
    elif action == "reset_hops":
        if ws_key:
            entry = state["workspaces"].get(ws_key)
            if not isinstance(entry, dict):
                entry = {"workspace": ws_norm}
            entry["current_hops"] = 0
            entry["paused_hop_limit"] = False
            entry["updated_at"] = now_sec
            state["workspaces"][ws_key] = entry
        else:
            for entry in state["workspaces"].values():
                if isinstance(entry, dict):
                    entry["current_hops"] = 0
                    entry["paused_hop_limit"] = False
                    entry["updated_at"] = now_sec
        right_brain._atomic_write_json(state_file, state, mode_0600=False)
    elif action == "set_max_hops":
        try:
            raw_max = int(payload.get("max_auto_hops") or DEFAULT_MAX_AUTO_RELAY_HOPS)
            next_max = max(1, min(100, raw_max))
        except (TypeError, ValueError):
            next_max = DEFAULT_MAX_AUTO_RELAY_HOPS
        state["max_auto_hops"] = next_max
        for entry in state["workspaces"].values():
            if isinstance(entry, dict) and int(entry.get("current_hops") or 0) < next_max:
                entry["paused_hop_limit"] = False
        right_brain._atomic_write_json(state_file, state, mode_0600=False)
    elif action == "set_watermark":
        raw_wr = payload.get("warn_ratio")
        if raw_wr is not None and raw_wr != "" and not isinstance(raw_wr, bool):
            state["warn_ratio"] = _normalize_warn_ratio(
                raw_wr,
                _normalize_warn_ratio(state.get("warn_ratio"), DEFAULT_WARN_RATIO),
            )
        if isinstance(payload.get("adaptive_large_window"), bool):
            state["adaptive_large_window"] = payload["adaptive_large_window"]
        right_brain._atomic_write_json(state_file, state, mode_0600=False)
    elif action == "set_model_policy":
        mode = _normalize_relay_model_mode(payload.get("relay_model_mode"), DEFAULT_RELAY_MODEL_MODE)
        model = _sanitize_relay_model_id(payload.get("relay_model") or "")
        if mode == "pinned" and not model:
            return {
                "ok": False,
                "error": "锁定模式必须指定有效的模型 ID（仅允许字母、数字及 ._:/-）",
            }
        if not ws_key:
            return {
                "ok": False,
                "error": "缺少目标工作区路径",
            }
        entry = state["workspaces"].get(ws_key)
        if not isinstance(entry, dict):
            entry = {"workspace": ws_norm or ws_key, "current_hops": 0, "paused_hop_limit": False}
        if not entry.get("workspace"):
            entry["workspace"] = ws_norm or ws_key
        entry["relay_model_mode"] = mode
        entry["relay_model"] = model if mode == "pinned" else ""
        entry["updated_at"] = now_sec
        state["workspaces"][ws_key] = entry
        right_brain._atomic_write_json(state_file, state, mode_0600=False)

    return {
        "ok": True,
        **_get_standalone_relay_status(ws_norm, str(payload.get("conversationId") or "")),
    }


# ==============================================================================
# Standalone HTTP Dashboard Server (`serve`)
# ==============================================================================

def locate_dashboard_html(explicit_path: Optional[str] = None) -> Optional[str]:
    candidates: List[str] = []
    if explicit_path and explicit_path.strip():
        candidates.append(os.path.abspath(os.path.expanduser(explicit_path.strip())))
    env_html = (os.environ.get("TTM_DASHBOARD_HTML_PATH") or "").strip()
    if env_html:
        candidates.append(os.path.abspath(os.path.expanduser(env_html)))

    gemini_dir = (os.environ.get("ANTIGRAVITY_GEMINI_DIR") or "").strip()
    base_gemini = (
        os.path.abspath(os.path.expanduser(gemini_dir))
        if gemini_dir
        else os.path.join(os.path.expanduser("~"), ".gemini")
    )
    candidates.extend(
        [
            os.path.join(
                base_gemini, "config", "plugins", "desktop-context", "sidecars", "context", "index.html"
            ),
            os.path.abspath(
                os.path.join(SCRIPT_DIR, "..", "plugins", "desktop-context", "sidecars", "context", "index.html")
            ),
            os.path.abspath(
                os.path.join(
                    SCRIPT_DIR,
                    "..",
                    "..",
                    "..",
                    "..",
                    "..",
                    "plugins",
                    "desktop-context",
                    "sidecars",
                    "context",
                    "index.html",
                )
            ),
        ]
    )
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


class DashboardHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        server_address: Tuple[str, int],
        default_workspace: Optional[str] = None,
        html_path: Optional[str] = None,
    ):
        self.default_workspace = _clean_ws_input(default_workspace)
        self.html_path = html_path
        super().__init__(server_address, DashboardHTTPRequestHandler)


class DashboardHTTPRequestHandler(BaseHTTPRequestHandler):
    server: DashboardHTTPServer

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, status_code: int, obj: Dict[str, Any]) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, status_code: int, html_text: str) -> None:
        raw = html_text.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("X-TTM-UI-Version", "3.1.5")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 8 * 1024 * 1024)).decode("utf-8", errors="replace")
        if not raw.strip():
            return {}
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path or "/"
        qs = urllib.parse.parse_qs(parsed.query or "")

        if route in ("/", "/index.html"):
            resolved_html = locate_dashboard_html(self.server.html_path)
            if resolved_html and os.path.isfile(resolved_html):
                try:
                    with open(resolved_html, "r", encoding="utf-8", errors="replace") as f:
                        body = f.read()
                    self._send_html(200, body)
                    return
                except OSError:
                    pass
            self._send_html(200, FALLBACK_DASHBOARD_HTML)
            return

        if route == "/api/report":
            q_ws = (qs.get("workspace") or [""])[0]
            q_cid = (qs.get("conversationId") or [""])[0]
            eff_ws = _clean_ws_input(q_ws, fallback=self.server.default_workspace)
            self._send_json(
                200,
                {
                    "standalone_browser": True,
                    "workspace": eff_ws,
                    "model": {
                        "id": "standalone-browser",
                        "displayName": "Standalone Browser Mode",
                        "maxTokens": 262144,
                    },
                    "context_limit": 262144,
                    "request_budget": 262144,
                    "effective_limit": 262144,
                    "used_tokens": 0,
                    "usable_free": 262144,
                    "categories": [],
                    "subagents": [],
                    "auto_relay": _get_standalone_relay_status(eff_ws, q_cid),
                    "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                },
            )
            return

        self._send_json(404, {"ok": False, "error": f"Not found: {route}"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path or "/"

        try:
            body = self._read_json_body()
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"ok": False, "error": f"Invalid JSON: {exc}"})
            return

        if route == "/api/hub":
            res = execute_hub_request(body, default_workspace=self.server.default_workspace)
            self._send_json(200, res)
            return

        if route in ("/api/relay-config", "/api/relay"):
            try:
                if not str(body.get("workspace") or "").strip():
                    body["workspace"] = self.server.default_workspace
                res = apply_standalone_relay_config(body)
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(200, {"ok": False, "error": str(exc)})
            return

        self._send_json(404, {"ok": False, "error": f"Not found: {route}"})


def create_dashboard_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    default_workspace: Optional[str] = None,
    html_path: Optional[str] = None,
) -> DashboardHTTPServer:
    return DashboardHTTPServer((host, port), default_workspace=default_workspace, html_path=html_path)


# ==============================================================================
# CLI Entrypoint (`--cli-api` & `serve`)
# ==============================================================================

def main(argv: Optional[Sequence[str]] = None) -> int:
    raw_args = list(argv) if argv is not None else sys.argv[1:]

    if raw_args and raw_args[0] == "serve":
        serve_parser = argparse.ArgumentParser(
            prog="memory_dashboard.py serve",
            description="启动 3-Tier Memory 独立网页治理仪表盘 HTTP 服务",
        )
        serve_parser.add_argument("--host", default="127.0.0.1", help="监听地址 (默认 127.0.0.1)")
        serve_parser.add_argument("--port", type=int, default=8765, help="监听端口 (默认 8765)")
        serve_parser.add_argument("--workspace", default="", help="默认管理工作区路径")
        serve_parser.add_argument("--html", default="", help="显式指定 index.html 路径")
        serve_parser.add_argument("--open", action="store_true", help="启动后非阻塞自动打开浏览器")
        ns = serve_parser.parse_args(raw_args[1:])

        ws = _clean_ws_input(ns.workspace)
        srv = create_dashboard_server(
            host=ns.host,
            port=ns.port,
            default_workspace=ws,
            html_path=ns.html or None,
        )
        actual_host, actual_port = srv.server_address[:2]
        url = f"http://{actual_host}:{actual_port}/"
        print(f"🧠 3-Tier Memory Dashboard running at {url} (workspace: {ws})", flush=True)

        if ns.open:
            opener = threading.Timer(0.25, lambda: webbrowser.open(url))
            opener.daemon = True
            opener.start()

        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            srv.server_close()
        return 0

    cli_parser = argparse.ArgumentParser(
        description="3-Tier Memory 左右脑双核统一治理引擎 CLI / HTTP 服务"
    )
    cli_parser.add_argument("--cli-api", action="store_true", help="以单次 JSON API 桥接模式运行")
    cli_parser.add_argument("--request-json", default="", help="请求 JSON 字符串 ({action, payload})")
    cli_parser.add_argument("--request-file", default="", help="请求 JSON 临时文件路径")
    cli_parser.add_argument("--workspace", default="", help="默认工作区路径")
    ns = cli_parser.parse_args(raw_args)

    if ns.cli_api or ns.request_json or ns.request_file:
        raw_json = ns.request_json
        if ns.request_file:
            try:
                with open(ns.request_file, "r", encoding="utf-8", errors="replace") as f:
                    raw_json = f.read()
            except OSError as exc:
                print(json.dumps({"ok": False, "error": f"Failed to read request file: {exc}"}, ensure_ascii=False))
                return 0
        if not raw_json.strip():
            print(json.dumps({"ok": False, "error": "Empty request payload"}, ensure_ascii=False))
            return 0
        try:
            req_obj = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            print(json.dumps({"ok": False, "error": f"Invalid request JSON: {exc}"}, ensure_ascii=False))
            return 0

        res = execute_hub_request(req_obj, default_workspace=ns.workspace or None)
        print(json.dumps(res, ensure_ascii=False))
        return 0

    cli_parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
