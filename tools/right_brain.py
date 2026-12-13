#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Right Brain Engine (Associative Semantic, Document AST & Episodic Memory)
=========================================================================
Pure-stdlib sidecar engine complementing Left Brain (`neural_indexer.py` / `neural_router.py`).
Provides:
  1. Single-repo default isolation + same-project cross-department federation (`resolve_right_brain_scope`)
  2. Multi-provider Embedding Adapter (`gemini` / `openai` / `ollama` / `local_idf` zero-config fallback)
  3. Cortex A: Business `.md` / `.txt` AST section tree & rare-anchor cross-document synapses (`index_documents`)
  4. Cortex B: Incremental JSONL transcript episodic capture & semantic crystallization with `supersedes` chains
  5. Hybrid anti-crosstalk wakeup engine (`wakeup_right_brain`) with IDF exponential suppression,
     department affinity weighting, Ebbinghaus smooth decay, 1-hop synaptic diffusion & strict token budget cap.
"""

import argparse
import contextlib
import hashlib
import json
import math
import operator
import os
import re
import socket
import sqlite3
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Set, Tuple

try:
    import numpy as _np  # type: ignore
except Exception:
    _np = None

FEDERATION_REL_PATH = ".agents/memory_federation.json"
LOCAL_DB_REL_PATH = ".memory_cache/right_brain.db"

DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_GEMINI_MODEL = "gemini-embedding-001"
DEFAULT_GEMINI_DIM = 768

DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
DEFAULT_OPENAI_MODEL = "text-embedding-3-small"

DEFAULT_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "nomic-embed-text"
DEFAULT_OLLAMA_KEEP_ALIVE = "3m"

HTTP_EMBED_TIMEOUT_SEC = 4.5
HTTP_EMBED_BATCH_TIMEOUT_SEC = 30.0
OLLAMA_EMBED_TIMEOUT_SEC = 15.0
OLLAMA_EMBED_BATCH_TIMEOUT_SEC = 120.0
OLLAMA_CONNECT_PROBE_TIMEOUT_SEC = 0.35

# P2 Episodic Auto-Compaction & Full-Scan / Ultra-Scale Vector Prefilter Constants (monkeypatchable)
EPISODIC_KEEP_RECENT = 80
EPISODIC_ARCHIVE_DAYS = 30
EPISODIC_MAX_ACTIVE = 200
EPISODIC_AUTO_COMPACT_TRIGGER = 220

VECTOR_PREFILTER_THRESHOLD = 20000
VECTOR_RERANK_TOP_K = 20000
VECTOR_RERANK_LEX_SLOTS = 12000
VECTOR_RERANK_ANCHOR_SLOTS = 8000

# Directories and Left-Brain system files strictly excluded from Cortex A business doc indexing
EXCLUDED_DIR_NAMES: Set[str] = {
    ".git",
    "node_modules",
    "dist",
    "build",
    ".memory_cache",
    ".agents",
    "__pycache__",
    ".venv",
    "venv",
    "target",
    "python_embed",
    "python_libs",
    "temp_scratch",
    "releases",
    "chat_archive",
}

EXCLUDED_REL_PREFIXES: Tuple[str, ...] = (
    "installer/payload/",
    "docs/rules/",
    "docs/changelogs/",
    "docs/chat_archive/",
)

EXCLUDED_LEFT_BRAIN_FILENAMES: Set[str] = {
    "project_handover.md",
    "rules_radar_index.md",
    "critical_rules_archive.md",
    "changelog_archive.md",
}

INDEXABLE_DOC_EXTS: Set[str] = {".md", ".txt"}

# Tokenization & Polysemous Generic Carrier Suppression
ASCII_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*|\d+(?:\.\d+)?")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
PARTICLE_STOP_RE = re.compile(
    r"怎么|什么|为什么|如何|哪里|哪个|一下|请问|是否|能否|可以|[的了吗呢吧啊呀哦嘛着过之和与及或把被将让请帮我你他她它这那]"
)

# Polysemous UI / workflow carrier nouns that cause cross-domain crosstalk if matched alone
GENERIC_CARRIER_TERMS: Set[str] = {
    "弹窗", "窗口", "浮层", "方案", "设计", "问题", "优化", "功能", "系统", "模块",
    "页面", "按钮", "接口", "配置", "处理", "修改", "逻辑", "情况", "结果", "提示",
    "说明", "内容", "方式", "流程", "机制", "策略", "规则", "标准", "文档", "版本",
    "建议", "调整", "更新", "实现", "使用", "支持", "相关", "目前", "当前", "需要",
}

# Pillar 2B: Zero-dependency offline bilingual & project-graph synonym bridge
OFFLINE_SYNONYM_DAMPING: float = 0.55
MAX_SYNONYMS_PER_NEURON: int = 12
MAX_OFFLINE_SYNONYMS_TOTAL: int = 64

# 30 domain-agnostic general engineering / product / management / security / ops / data clusters
BUILTIN_BILINGUAL_SYNONYM_CLUSTERS: Tuple[Tuple[str, ...], ...] = (
    ("认证", "登录", "令牌", "auth", "oauth", "login", "sso", "jwt", "signin"),
    ("定价", "价格", "收费", "套餐", "权益", "计费", "账单", "pricing", "price", "tier", "billing", "subscription"),
    ("缓存", "暂存", "命中率", "cache", "caching", "memoize", "lru", "ttl"),
    ("回滚", "回退", "撤销", "还原", "rollback", "revert", "undo", "restore"),
    ("路由", "分发", "转发", "导流", "route", "routing", "router", "dispatch"),
    ("并发", "竞态", "互斥", "加锁", "并发锁", "concurrency", "concurrent", "mutex", "lock", "atomic"),
    ("延迟", "耗时", "性能", "提速", "吞吐", "压测", "基准", "latency", "perf", "performance", "speedup", "benchmark", "throughput"),
    ("监控", "告警", "报警", "遥测", "巡检", "monitor", "monitoring", "telemetry", "alert", "metrics", "observability"),
    ("部署", "发布", "发版", "上线", "打包", "交付", "deploy", "deployment", "release", "pack", "rollout"),
    ("权限", "鉴权", "授权", "角色", "访问控制", "安全", "rbac", "permission", "acl", "authorize", "security"),
    ("加密", "解密", "脱敏", "掩码", "密文", "密钥", "encrypt", "decrypt", "redact", "mask", "cipher", "secret"),
    ("测试", "单测", "回归", "退化", "冒烟", "test", "unittest", "regression", "degrade", "smoke"),
    ("归档", "折叠", "分卷", "释压", "冷存", "archive", "compact", "collapse", "split", "volume"),
    ("配置", "环境变量", "设置", "config", "configuration", "env", "dotenv", "settings"),
    ("数据库", "索引", "表结构", "建表", "迁移", "database", "sqlite", "index", "schema", "migration", "sql"),
    ("日志", "审计", "追踪", "链路", "留痕", "log", "logging", "audit", "trace", "tracing"),
    ("同步", "镜像", "对账", "sync", "mirror", "replicate", "parity"),
    ("超时", "挂死", "卡死", "挂起", "死锁", "阻塞", "timeout", "hang", "freeze", "deadlock", "stall"),
    ("内存", "泄漏", "爆仓", "溢出", "水位", "memory", "oom", "leak", "heap", "ram"),
    ("队列", "异步", "后台", "批处理", "任务队列", "queue", "async", "worker", "job", "background", "batch"),
    ("接口", "契约", "协议", "端点", "api", "contract", "interface", "protocol", "endpoint", "spec"),
    ("校验", "门禁", "守卫", "断言", "预检", "拦截", "validate", "validation", "guard", "gate", "preflight", "lint"),
    ("推广", "营销", "增长", "获客", "拉新", "投放", "marketing", "growth", "campaign", "acquisition", "funnel"),
    ("预算", "配额", "阈值", "上限", "限流", "限额", "budget", "quota", "threshold", "cap", "ratelimit"),
    ("模板", "脚手架", "骨架", "样板", "初始化", "template", "scaffold", "boilerplate", "init"),
    ("视觉", "像素", "截图", "渲染", "画面", "图像", "visual", "pixel", "screenshot", "render", "image"),
    ("广播", "公告", "通知", "置顶", "播报", "broadcast", "announce", "announcement", "notify", "bulletin"),
    ("压缩", "摘要", "精简", "提炼", "截断", "compress", "compaction", "summary", "summarize", "truncate", "digest"),
    ("接力", "交接", "换窗", "断点", "检查点", "续跑", "relay", "handover", "handoff", "checkpoint", "resume"),
    ("崩溃", "闪退", "报错", "异常", "故障", "排障", "crash", "exception", "error", "fault", "panic", "troubleshoot"),
)

# Markdown & TXT AST Section Patterns
FENCE_OPEN_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
MD_HEADING_RE = re.compile(r"^\s{0,3}(#{1,4})\s+(.+?)\s*#*\s*$")
TXT_CN_NUM_HEADING_RE = re.compile(
    r"^\s*(?:[一二三四五六七八九十百千]+[、.．]|[（(][一二三四五六七八九十]+[)）])\s*(.+?)\s*$"
)
TXT_CHAPTER_HEADING_RE = re.compile(
    r"^\s*(第[一二三四五六七八九十百千万0-9]+\s*[章节部分篇条][\s:：、.\-]*.*)$"
)
TXT_BRACKET_HEADING_RE = re.compile(
    r"^\s*(【[^】\r\n]{1,40}】(?:\s*[^\s，。；！？,.!?;:：]{1,24})?)\s*$"
)

# High-discriminative Business Anchor Patterns
PRICE_PREFIX_RE = re.compile(r"(?:([¥￥$＄])\s*(\d+(?:\.\d+)?)\s*([万亿]?))")
PRICE_SUFFIX_RE = re.compile(r"(?<![A-Za-z0-9.])(\d+(?:\.\d+)?)\s*([万亿]?)\s*(元|美元|美金|块)(?![A-Za-z0-9])")
DURATION_RE = re.compile(
    r"(?<![A-Za-z0-9.])(\d+(?:\.\d+)?)\s*(小时|hr|hrs|h|分钟|min|mins|天|日|工作日|秒)(?![A-Za-z0-9])",
    re.IGNORECASE,
)
BRACKET_TAG_RE = re.compile(r"【([^】\r\n]{2,24})】")
BOOK_QUOTE_RE = re.compile(r"《([^》\r\n]{2,28})》|「([^」\r\n]{2,24})」|『([^』\r\n]{2,24})』|“([^”\r\n]{2,24})”")

# Transcript noise filters
USER_REQ_WRAPPER_RE = re.compile(r"</?USER_REQUEST>", re.IGNORECASE)
CODE_FENCE_BLOCK_RE = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~")
TRIVIAL_USER_RE = re.compile(
    r"^[\s.,!?;:，。！？；：、\"'‘’“”()（）\[\]【】\-_]*"
    r"(?:继续|好的|好|行|可以|收到|明白|知道了|确认|没问题|谢谢|多谢|辛苦了|"
    r"提交\s*git|提交代码|git\s*commit|git\s*push|push|ok|okay|yes|y|go\s*on|continue|next|1)"
    r"[\s.,!?;:，。！？；：、\"'‘’“”()（）\[\]【】\-_]*$",
    re.IGNORECASE,
)
SUBSTANTIVE_DECISION_RE = re.compile(
    r"(?:决定|定为|改为|采用|定价|方案|结论|策略|修复|根因|原因|规则|替代|升级|\d+\s*(?:元|小时|天|h|%))"
)


# ==============================================================================
# Utilities: Workspace Normalization & Atomic File Operations
# ==============================================================================

def _norm_ws_key(ws_path: str) -> str:
    return os.path.normcase(os.path.abspath(os.path.expanduser(ws_path))).replace("\\", "/").rstrip("/")


def _norm_project_root(project_root: Optional[str] = None) -> str:
    raw = (project_root or "").strip() or os.getcwd()
    return os.path.abspath(os.path.expanduser(raw))


def _sanitize_scope_id(raw_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._\-\u4e00-\u9fff]+", "_", (raw_id or "").strip())
    cleaned = cleaned.replace("..", "_").strip("._-")
    if not cleaned:
        raise ValueError(f"Invalid federation_project_id: {raw_id!r}")
    return cleaned


def _atomic_write_json(target_path: str, data: Dict[str, Any], mode_0600: bool = False) -> None:
    parent = os.path.dirname(os.path.abspath(target_path))
    os.makedirs(parent, exist_ok=True)
    tmp_path = os.path.join(parent, f".{os.path.basename(target_path)}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        if mode_0600:
            try:
                os.chmod(tmp_path, 0o600)
            except OSError:
                pass
        os.replace(tmp_path, target_path)
        if mode_0600:
            try:
                os.chmod(target_path, 0o600)
            except OSError:
                pass
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


def _estimate_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = len(CJK_RUN_RE.findall(text))
    cjk_chars = sum(len(m.group(0)) for m in CJK_RUN_RE.finditer(text))
    non_cjk = max(0, len(text) - cjk_chars)
    _ = cjk
    return int(math.ceil(cjk_chars * 0.85 + non_cjk * 0.32)) + 2


# ==============================================================================
# Module 1: Scope Isolation & Same-Project Cross-Dept Federation
# ==============================================================================

FEDERATION_ROLES: Tuple[str, ...] = ("spoke", "hub", "mesh")


def _normalize_federation_role(raw: Any, default: str = "mesh") -> str:
    val = str(raw or "").strip().lower()
    if val in FEDERATION_ROLES:
        return val
    fallback = str(default or "mesh").strip().lower()
    return fallback if fallback in FEDERATION_ROLES else "mesh"


def get_federation_root() -> str:
    env_dir = (os.environ.get("TTM_FEDERATION_ROOT") or "").strip()
    if env_dir:
        return os.path.abspath(os.path.expanduser(env_dir))
    return os.path.join(os.path.expanduser("~"), ".gemini", "memory_federation")


def resolve_right_brain_scope(project_root: Optional[str] = None) -> Dict[str, Any]:
    """
    Resolve storage scope for Right Brain:
      - Unbound (default): `<project_root>/.memory_cache/right_brain.db` (`dept_id="local"`, `role="local"`)
      - Bound via `.agents/memory_federation.json`: `<fed_root>/<safe_proj_id>/right_brain.db`
        Physically isolates distinct `federation_project_id`s while enforcing 3-tier federation roles:
        - `spoke`: upward-only reporting (SQL hard-locked to own `dept_id` on all reads & 1-hop synapses)
        - `hub`: executive oversight (all-dept reads & optional `filter_dept`; writes never leak back to spokes)
        - `mesh`: peer bidirectional sharing (default when `role` is omitted for backward compatibility)
    """
    norm_root = _norm_project_root(project_root)
    ws_key = _norm_ws_key(norm_root)
    fed_file = os.path.join(norm_root, FEDERATION_REL_PATH)

    if os.path.isfile(fed_file):
        try:
            with open(fed_file, "r", encoding="utf-8", errors="replace") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                raw_proj = str(cfg.get("federation_project_id") or "").strip()
                if raw_proj:
                    safe_proj = _sanitize_scope_id(raw_proj)
                    raw_dept = str(cfg.get("dept_id") or "").strip()
                    dept_id = raw_dept or os.path.basename(norm_root) or "default"
                    role = _normalize_federation_role(cfg.get("role"), default="mesh")
                    fed_root = get_federation_root()
                    db_path = os.path.join(fed_root, safe_proj, "right_brain.db")
                    return {
                        "mode": "federated",
                        "federated": True,
                        "role": role,
                        "project_root": norm_root,
                        "workspace_key": ws_key,
                        "federation_project_id": raw_proj,
                        "safe_project_id": safe_proj,
                        "dept_id": dept_id,
                        "db_path": db_path,
                        "federation_file": fed_file,
                    }
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    return {
        "mode": "local",
        "federated": False,
        "role": "local",
        "project_root": norm_root,
        "workspace_key": ws_key,
        "federation_project_id": "",
        "safe_project_id": "",
        "dept_id": "local",
        "db_path": os.path.join(norm_root, LOCAL_DB_REL_PATH),
        "federation_file": fed_file,
    }


def bind_federation(
    project_root: Optional[str],
    federation_project_id: str,
    dept_id: str = "",
    role: Optional[str] = None,
) -> Dict[str, Any]:
    norm_root = _norm_project_root(project_root)
    safe_proj = _sanitize_scope_id(federation_project_id)
    _ = safe_proj
    effective_dept = (dept_id or "").strip() or os.path.basename(norm_root) or "default"
    effective_role = _normalize_federation_role(role, default="mesh")
    fed_file = os.path.join(norm_root, FEDERATION_REL_PATH)
    payload = {
        "federation_project_id": federation_project_id.strip(),
        "dept_id": effective_dept,
        "role": effective_role,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    _atomic_write_json(fed_file, payload, mode_0600=False)
    return resolve_right_brain_scope(norm_root)


def unbind_federation(project_root: Optional[str]) -> Dict[str, Any]:
    norm_root = _norm_project_root(project_root)
    fed_file = os.path.join(norm_root, FEDERATION_REL_PATH)
    if os.path.isfile(fed_file):
        try:
            os.remove(fed_file)
        except OSError:
            pass
    return resolve_right_brain_scope(norm_root)


# ==============================================================================
# SQLite Connection & Schema Lifecycle
# ==============================================================================

def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS doc_files (
            workspace_key TEXT NOT NULL,
            rel_path      TEXT NOT NULL,
            dept_id       TEXT NOT NULL DEFAULT 'local',
            mtime_ns      INTEGER NOT NULL,
            file_size     INTEGER NOT NULL,
            sha1          TEXT NOT NULL,
            indexed_at    REAL NOT NULL,
            PRIMARY KEY (workspace_key, rel_path)
        );

        CREATE TABLE IF NOT EXISTS doc_sections (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace_key TEXT NOT NULL,
            dept_id       TEXT NOT NULL DEFAULT 'local',
            rel_path      TEXT NOT NULL,
            section_title TEXT NOT NULL,
            heading_path  TEXT NOT NULL,
            heading_level INTEGER NOT NULL DEFAULT 1,
            start_line    INTEGER NOT NULL,
            end_line      INTEGER NOT NULL,
            byte_offset   INTEGER NOT NULL,
            summary       TEXT NOT NULL,
            anchors_json  TEXT NOT NULL DEFAULT '[]',
            tokens_json   TEXT NOT NULL DEFAULT '[]',
            embed_vec     BLOB,
            embed_model   TEXT NOT NULL DEFAULT '',
            embed_dim     INTEGER NOT NULL DEFAULT 0,
            embed_pending INTEGER NOT NULL DEFAULT 0,
            updated_at    REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_doc_sections_ws_rel
            ON doc_sections(workspace_key, rel_path);
        CREATE INDEX IF NOT EXISTS idx_doc_sections_dept
            ON doc_sections(dept_id);
        CREATE INDEX IF NOT EXISTS idx_doc_sections_meta_cover
            ON doc_sections(dept_id, id, embed_model, embed_dim, updated_at);

        CREATE TABLE IF NOT EXISTS doc_synapses (
            src_section_id      INTEGER NOT NULL,
            dst_section_id      INTEGER NOT NULL,
            shared_anchors_json TEXT NOT NULL,
            weight              REAL NOT NULL,
            PRIMARY KEY (src_section_id, dst_section_id)
        );
        CREATE INDEX IF NOT EXISTS idx_doc_synapses_src
            ON doc_synapses(src_section_id, weight DESC);

        CREATE TABLE IF NOT EXISTS session_cursors (
            conversation_id   TEXT PRIMARY KEY,
            transcript_path   TEXT NOT NULL,
            last_byte_offset  INTEGER NOT NULL DEFAULT 0,
            pending_user_json TEXT NOT NULL DEFAULT '',
            updated_at        REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS memory_nodes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            node_kind       TEXT NOT NULL,
            dept_id         TEXT NOT NULL DEFAULT 'local',
            workspace_key   TEXT NOT NULL DEFAULT '',
            conversation_id TEXT NOT NULL DEFAULT '',
            title           TEXT NOT NULL,
            summary         TEXT NOT NULL,
            tags_json       TEXT NOT NULL DEFAULT '[]',
            anchors_json    TEXT NOT NULL DEFAULT '[]',
            tokens_json     TEXT NOT NULL DEFAULT '[]',
            dedup_hash      TEXT UNIQUE,
            superseded_by   INTEGER,
            embed_vec       BLOB,
            embed_model     TEXT NOT NULL DEFAULT '',
            embed_dim       INTEGER NOT NULL DEFAULT 0,
            embed_pending   INTEGER NOT NULL DEFAULT 0,
            created_at      REAL NOT NULL,
            updated_at      REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_memory_nodes_active
            ON memory_nodes(superseded_by, node_kind);
        CREATE INDEX IF NOT EXISTS idx_memory_nodes_dept
            ON memory_nodes(dept_id);
        CREATE INDEX IF NOT EXISTS idx_memory_nodes_meta_cover
            ON memory_nodes(superseded_by, dept_id, node_kind, id, embed_model, embed_dim, created_at, updated_at);

        CREATE TABLE IF NOT EXISTS memory_edges (
            src_node_id INTEGER NOT NULL,
            dst_node_id INTEGER NOT NULL,
            edge_type   TEXT NOT NULL,
            weight      REAL NOT NULL DEFAULT 1.0,
            created_at  REAL NOT NULL,
            PRIMARY KEY (src_node_id, dst_node_id, edge_type)
        );
        CREATE INDEX IF NOT EXISTS idx_memory_edges_src
            ON memory_edges(src_node_id, edge_type);
        """
    )


@contextlib.contextmanager
def _open_db(db_path: str) -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        _ensure_schema(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ==============================================================================
# Module 2: Multi-Provider Cloud Embedding Adapter + Zero-Config Local IDF
# ==============================================================================

def get_right_brain_config_path() -> str:
    env_cfg = (os.environ.get("TTM_RIGHT_BRAIN_CONFIG") or "").strip()
    if env_cfg:
        return os.path.abspath(os.path.expanduser(env_cfg))
    return os.path.join(os.path.expanduser("~"), ".gemini", "config", "right_brain_config.json")


def load_right_brain_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    path = config_path or get_right_brain_config_path()
    default_cfg: Dict[str, Any] = {
        "provider": "auto",
        "api_key": "",
        "base_url": "",
        "model": "",
        "keep_alive": "",
        "auto_backfill": True,
    }
    if not os.path.isfile(path):
        return default_cfg
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            out = dict(default_cfg)
            out.update(loaded)
            raw_ka = out.get("keep_alive")
            out["keep_alive"] = "" if raw_ka is None else str(raw_ka).strip()
            out["auto_backfill"] = bool(out.get("auto_backfill", True))
            return out
    except (OSError, json.JSONDecodeError):
        pass
    return default_cfg


def save_right_brain_config(
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    config_path: Optional[str] = None,
    auto_backfill: Optional[bool] = None,
    keep_alive: Optional[str] = None,
) -> Dict[str, Any]:
    path = config_path or get_right_brain_config_path()
    cfg = load_right_brain_config(path)
    valid_providers = {"auto", "gemini", "openai", "ollama", "local_idf"}
    if provider is not None:
        p = provider.strip().lower()
        if p not in valid_providers:
            raise ValueError(f"Unsupported provider {provider!r}; expected one of {sorted(valid_providers)}")
        cfg["provider"] = p
    if api_key is not None:
        cfg["api_key"] = api_key.strip()
    if base_url is not None:
        cfg["base_url"] = base_url.strip()
    if model is not None:
        cfg["model"] = model.strip()
    if keep_alive is not None:
        cfg["keep_alive"] = str(keep_alive).strip()
    else:
        raw_ka = cfg.get("keep_alive")
        cfg["keep_alive"] = "" if raw_ka is None else str(raw_ka).strip()
    if auto_backfill is not None:
        cfg["auto_backfill"] = bool(auto_backfill)
    else:
        cfg["auto_backfill"] = bool(cfg.get("auto_backfill", True))
    cfg["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    _atomic_write_json(path, cfg, mode_0600=True)
    return cfg


def _mask_secret(secret: str) -> str:
    s = (secret or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:3]}****{s[-4:]}"


def pack_embedding(vec: Sequence[float]) -> Tuple[bytes, int, Tuple[float, ...]]:
    dim = len(vec)
    if dim == 0:
        return b"", 0, ()
    norm_sq = sum(float(x) * float(x) for x in vec)
    if norm_sq <= 1e-20:
        return b"", 0, ()
    inv_norm = 1.0 / math.sqrt(norm_sq)
    unit = tuple(float(x) * inv_norm for x in vec)
    blob = struct.pack(f"<{dim}f", *unit)
    return blob, dim, unit


def unpack_embedding(blob: Optional[bytes], dim: int) -> Optional[Tuple[float, ...]]:
    if not blob or dim <= 0 or len(blob) != dim * 4:
        return None
    try:
        return struct.unpack(f"<{dim}f", blob)
    except struct.error:
        return None


def dot_cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    if vec_a is None or vec_b is None:
        return 0.0
    n = len(vec_a)
    if n == 0 or n != len(vec_b):
        return 0.0
    return float(sum(map(operator.mul, vec_a, vec_b)))


def _dot_blob_with_query(
    blob: Optional[bytes],
    q_vec: Optional[Sequence[float]],
    q_np: Any = None,
) -> float:
    """Zero-copy numpy dot product on packed float32 BLOB, with pure-Python fallback."""
    if not blob:
        return 0.0
    if _np is not None and (q_np is not None or q_vec is not None):
        try:
            q_arr = q_np if q_np is not None else _np.asarray(q_vec, dtype="<f4")
            dim = int(q_arr.shape[0]) if hasattr(q_arr, "shape") and q_arr.ndim == 1 else 0
            if dim <= 0 or len(blob) != dim * 4:
                return 0.0
            c_arr = _np.frombuffer(blob, dtype="<f4", count=dim)
            return float(_np.dot(q_arr, c_arr))
        except Exception:
            pass
    if q_vec is None:
        return 0.0
    dim = len(q_vec)
    if dim <= 0 or len(blob) != dim * 4:
        return 0.0
    c_vec = unpack_embedding(blob, dim)
    if c_vec is None:
        return 0.0
    return dot_cosine_similarity(q_vec, c_vec)


def _batch_dot_blobs_with_query(
    id_blob_pairs: Sequence[Tuple[int, Any]],
    q_vec: Optional[Sequence[float]],
    q_dim: int,
    q_np: Any = None,
) -> Dict[int, float]:
    """Vectorized NumPy matrix-vector dot product over a batch of packed float32 BLOBs.

    Falls back item-by-item to `_dot_blob_with_query` for abnormal BLOB lengths or
    pure-Python environments where NumPy (`_np`) is unavailable.
    """
    results: Dict[int, float] = {}
    if not id_blob_pairs:
        return results

    dim = int(q_dim) if q_dim else 0
    expected_bytes = dim * 4 if dim > 0 else 0
    if _np is not None and expected_bytes > 0 and (q_np is not None or q_vec is not None):
        q_arr = None
        try:
            q_arr = q_np if q_np is not None else _np.asarray(q_vec, dtype="<f4")
            if not (hasattr(q_arr, "shape") and q_arr.ndim == 1 and int(q_arr.shape[0]) == dim):
                q_arr = None
        except Exception:
            q_arr = None

        if q_arr is not None:
            valid_ids: List[int] = []
            valid_blobs: List[Any] = []
            fallback_pairs: List[Tuple[int, Any]] = []
            for row_id, blob in id_blob_pairs:
                if not blob:
                    continue
                if isinstance(blob, (bytes, bytearray, memoryview)) and len(blob) == expected_bytes:
                    valid_ids.append(int(row_id))
                    valid_blobs.append(blob)
                else:
                    fallback_pairs.append((int(row_id), blob))

            if valid_blobs:
                try:
                    buf = b"".join(valid_blobs)
                    mat = _np.frombuffer(buf, dtype="<f4").reshape(len(valid_ids), dim)
                    scores = (mat @ q_arr).tolist()
                    for rid, sc in zip(valid_ids, scores):
                        results[rid] = float(sc)
                except Exception:
                    for rid, blob in zip(valid_ids, valid_blobs):
                        results[rid] = _dot_blob_with_query(blob, q_vec, q_np=q_arr)

            for rid, blob in fallback_pairs:
                results[rid] = _dot_blob_with_query(blob, q_vec, q_np=q_arr)
            return results

    for row_id, blob in id_blob_pairs:
        if not blob:
            continue
        results[int(row_id)] = _dot_blob_with_query(blob, q_vec, q_np=q_np)
    return results


_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_LOOPBACK_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _is_loopback_http_url(url: str) -> bool:
    """Return True iff `url` is an HTTP(S) URL targeting a local loopback host."""
    raw_url = str(url or "").strip()
    if not raw_url:
        return False
    try:
        parsed = urllib.parse.urlparse(raw_url)
        scheme = (parsed.scheme or "").strip().lower()
        if scheme not in {"http", "https"}:
            return False
        host = (parsed.hostname or "").strip().lower().strip("[]")
    except Exception:
        return False
    return host in _LOOPBACK_HOSTS


def _probe_local_tcp_reachable(
    base_url: str,
    timeout_sec: float = OLLAMA_CONNECT_PROBE_TIMEOUT_SEC,
) -> bool:
    """
    Lightweight TCP pre-probe for loopback endpoints (`127.0.0.1` / `localhost` / `::1`).
    Returns True directly for non-loopback hosts. For `localhost`, probes IPv4 first and
    falls back to IPv6 only within the remaining wall-clock budget so Windows dual-stack
    resolution never doubles failure latency.
    """
    raw_url = (base_url or "").strip()
    if not raw_url:
        return False
    try:
        parsed = urllib.parse.urlparse(raw_url)
        host = (parsed.hostname or "").strip().lower().strip("[]")
        if host not in _LOOPBACK_HOSTS:
            return True
        port = parsed.port or (443 if (parsed.scheme or "").lower() == "https" else 80)
    except ValueError:
        return False

    budget = max(0.05, float(timeout_sec))
    if host == "localhost":
        deadline = time.monotonic() + budget
        candidates: Tuple[Tuple[str, Optional[float]], ...] = (
            ("127.0.0.1", min(budget * 0.62, 0.22)),
            ("::1", None),
        )
        for cand_host, fixed_t in candidates:
            remaining = deadline - time.monotonic()
            if remaining <= 0.01:
                break
            step_timeout = min(remaining, fixed_t) if fixed_t is not None else remaining
            try:
                with socket.create_connection((cand_host, port), timeout=step_timeout):
                    return True
            except (OSError, ValueError):
                continue
        return False

    try:
        with socket.create_connection((host, port), timeout=budget):
            return True
    except (OSError, ValueError):
        return False


def _parse_url_host_port(url: str) -> Tuple[str, Optional[int]]:
    """Extract normalized `(hostname, port)` from an HTTP(S) or host:port URL."""
    raw = str(url or "").strip()
    if not raw:
        return "", None
    candidate = raw if "://" in raw else f"http://{raw}"
    try:
        parsed = urllib.parse.urlparse(candidate)
        host = (parsed.hostname or "").strip().lower().strip("[]")
        port = parsed.port
        return host, port
    except ValueError:
        return "", None


def _host_matches_domain(host: str, domain: str) -> bool:
    h = (host or "").strip().lower()
    d = (domain or "").strip().lower()
    if not h or not d:
        return False
    return h == d or h.endswith("." + d)


def _strip_url_query(url: str) -> str:
    """Strip query string and fragment from URL so secrets like `?key=...` are never exposed."""
    raw = str(url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urllib.parse.urlsplit(raw)
        if parsed.scheme and parsed.netloc:
            return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))
    except ValueError:
        pass
    return raw.split("?", 1)[0].split("#", 1)[0]


def _is_ollama_default_base_url(url: str) -> bool:
    """Return True only when URL explicitly targets Ollama's default port 11434."""
    _host, port = _parse_url_host_port(url)
    return port == 11434


def _is_known_foreign_cloud_url(url: str, target_provider: str) -> bool:
    """Detect cross-provider residual Base URL contamination without blocking ephemeral test ports."""
    target = str(target_provider or "").strip().lower()
    host, port = _parse_url_host_port(url)
    if not host and port is None:
        return False
    if target == "gemini":
        return (
            port == 11434
            or _host_matches_domain(host, "api.openai.com")
            or _host_matches_domain(host, "siliconflow.cn")
        )
    if target == "ollama":
        return (
            _host_matches_domain(host, "googleapis.com")
            or _host_matches_domain(host, "siliconflow.cn")
            or _host_matches_domain(host, "api.openai.com")
        )
    if target == "openai":
        return port == 11434 or _host_matches_domain(host, "googleapis.com")
    return False


def _is_foreign_model_for_provider(model: str, target_provider: str) -> bool:
    """Detect residual model names that clearly belong to an incompatible embedding provider."""
    m = str(model or "").strip()
    if not m:
        return False
    ml = m.lower()
    target = str(target_provider or "").strip().lower()
    if target == "gemini":
        if ":" in ml:
            return True
        foreign_tokens = (
            "bge-m3",
            "nomic-embed",
            "mxbai-embed",
            "text-embedding-3",
            "text-embedding-ada",
            "baai/",
        )
        return any(tok in ml for tok in foreign_tokens)
    if target == "ollama":
        return ml.startswith(
            ("gemini-", "models/gemini-", "baai/", "text-embedding-3", "text-embedding-ada")
        )
    if target == "openai":
        return (":" in ml) or ml.startswith(("gemini-", "models/gemini-"))
    return False


def _sanitize_error_text(text: str, api_key: str = "") -> str:
    """Redact plaintext API keys, `?key=...` query params, and Bearer tokens from diagnostic text."""
    out = str(text or "")
    secret = str(api_key or "").strip()
    if len(secret) >= 4:
        out = out.replace(secret, "***")
        encoded = urllib.parse.quote(secret, safe="")
        if encoded and len(encoded) >= 4 and encoded != secret:
            out = out.replace(encoded, "***")
    out = re.sub(r"([?&]key=)[^&\s\"'<>]+", r"\1***", out, flags=re.IGNORECASE)
    out = re.sub(r"(Bearer\s+)[^\s\"'<>]+", r"\1***", out, flags=re.IGNORECASE)
    return out


class EmbeddingAdapter:
    """
    Multi-provider embedding adapter (`auto` / `gemini` / `openai` / `ollama` / `local_idf`)
    with provider-aware timeouts, loopback TCP pre-probe for Ollama, and seamless non-blocking
    fallback to `local_idf`.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        config_path: Optional[str] = None,
        custom_embed_fn: Optional[Callable[[str], List[float]]] = None,
        custom_model_name: str = "custom-mock-v1",
        keep_alive: Optional[str] = None,
    ) -> None:
        self.config_path = config_path or get_right_brain_config_path()
        self.raw_config = dict(config) if isinstance(config, dict) else load_right_brain_config(self.config_path)
        self.custom_embed_fn = custom_embed_fn
        self.custom_model_name = custom_model_name
        self.provider, self.model, self.base_url, self.api_key = self._resolve_active_backend()
        if keep_alive is not None:
            resolved_ka = str(keep_alive).strip()
        else:
            raw_ka = self.raw_config.get("keep_alive")
            resolved_ka = "" if raw_ka is None else str(raw_ka).strip()
        if self.provider == "ollama":
            self.keep_alive = resolved_ka if resolved_ka != "" else DEFAULT_OLLAMA_KEEP_ALIVE
        else:
            self.keep_alive = resolved_ka

    def _resolve_active_backend(self) -> Tuple[str, str, str, str]:
        if self.custom_embed_fn is not None:
            return "custom", self.custom_model_name, "", ""

        cfg = self.raw_config
        req_provider = str(cfg.get("provider") or "auto").strip().lower()
        cfg_enabled = cfg.get("enabled", True) is not False
        cfg_key = str(cfg.get("api_key") or "").strip()
        cfg_base = str(cfg.get("base_url") or "").strip()
        cfg_model = str(cfg.get("model") or "").strip()

        env_gemini_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
        env_openai_key = (os.environ.get("TTM_OPENAI_EMBED_KEY") or "").strip()
        env_openai_base = (os.environ.get("TTM_OPENAI_EMBED_BASE_URL") or "").strip()
        env_openai_model = (os.environ.get("TTM_OPENAI_EMBED_MODEL") or "").strip()

        if req_provider == "local_idf" or not cfg_enabled:
            return "local_idf", "", "", ""

        def _clean_base(raw_base: str, target: str, default_base: str) -> str:
            if not raw_base or _is_known_foreign_cloud_url(raw_base, target):
                return default_base
            return raw_base

        def _clean_model(raw_model: str, target: str, default_model: str) -> str:
            if not raw_model or _is_foreign_model_for_provider(raw_model, target):
                return default_model
            return raw_model

        if req_provider == "gemini":
            key = cfg_key or env_gemini_key
            if key:
                return (
                    "gemini",
                    _clean_model(cfg_model, "gemini", DEFAULT_GEMINI_MODEL),
                    _clean_base(cfg_base, "gemini", DEFAULT_GEMINI_BASE_URL),
                    key,
                )
            return "local_idf", "", "", ""

        if req_provider == "openai":
            key = cfg_key or env_openai_key
            if key:
                eff_cfg_model = "" if _is_foreign_model_for_provider(cfg_model, "openai") else cfg_model
                eff_cfg_base = "" if _is_known_foreign_cloud_url(cfg_base, "openai") else cfg_base
                return (
                    "openai",
                    _clean_model(eff_cfg_model or env_openai_model, "openai", DEFAULT_OPENAI_MODEL),
                    _clean_base(eff_cfg_base or env_openai_base, "openai", DEFAULT_OPENAI_BASE_URL),
                    key,
                )
            return "local_idf", "", "", ""

        if req_provider == "ollama":
            return (
                "ollama",
                _clean_model(cfg_model, "ollama", DEFAULT_OLLAMA_MODEL),
                _clean_base(cfg_base, "ollama", DEFAULT_OLLAMA_BASE_URL),
                cfg_key,
            )

        # `auto` detection cascade (with cross-provider residual sanitization):
        # 1. Explicit key in config file (never overridden by env vars)
        if cfg_key:
            base_host, _base_port = _parse_url_host_port(cfg_base)
            is_googleapis = _host_matches_domain(base_host, "googleapis.com")
            is_ollama_default = _is_ollama_default_base_url(cfg_base)

            if not cfg_base or is_ollama_default or is_googleapis:
                if not cfg_key.startswith("sk-"):
                    return (
                        "gemini",
                        _clean_model(cfg_model, "gemini", DEFAULT_GEMINI_MODEL),
                        _clean_base(cfg_base, "gemini", DEFAULT_GEMINI_BASE_URL),
                        cfg_key,
                    )
                eff_cfg_model = "" if _is_foreign_model_for_provider(cfg_model, "openai") else cfg_model
                eff_cfg_base = "" if _is_known_foreign_cloud_url(cfg_base, "openai") else cfg_base
                return (
                    "openai",
                    _clean_model(eff_cfg_model or env_openai_model, "openai", DEFAULT_OPENAI_MODEL),
                    _clean_base(eff_cfg_base or env_openai_base, "openai", DEFAULT_OPENAI_BASE_URL),
                    cfg_key,
                )

            # Valid custom non-:11434, non-googleapis Base URL (e.g. OpenAI-compatible gateway)
            eff_cfg_model = "" if _is_foreign_model_for_provider(cfg_model, "openai") else cfg_model
            return (
                "openai",
                _clean_model(eff_cfg_model or env_openai_model, "openai", DEFAULT_OPENAI_MODEL),
                cfg_base,
                cfg_key,
            )

        # 2. GEMINI_API_KEY env var (reject obvious `sk-` non-Google keys in `auto` mode)
        if env_gemini_key and not env_gemini_key.startswith("sk-"):
            return (
                "gemini",
                _clean_model(cfg_model, "gemini", DEFAULT_GEMINI_MODEL),
                _clean_base(cfg_base, "gemini", DEFAULT_GEMINI_BASE_URL),
                env_gemini_key,
            )

        # 3. TTM_OPENAI_EMBED_KEY env var
        if env_openai_key:
            eff_cfg_model = "" if _is_foreign_model_for_provider(cfg_model, "openai") else cfg_model
            eff_cfg_base = "" if _is_known_foreign_cloud_url(cfg_base, "openai") else cfg_base
            return (
                "openai",
                _clean_model(eff_cfg_model or env_openai_model, "openai", DEFAULT_OPENAI_MODEL),
                _clean_base(eff_cfg_base or env_openai_base, "openai", DEFAULT_OPENAI_BASE_URL),
                env_openai_key,
            )

        # 4. Zero-config pure local IDF fallback
        return "local_idf", "", "", ""

    @property
    def is_vector_enabled(self) -> bool:
        return self.provider in {"gemini", "openai", "ollama", "custom"}

    @property
    def model_tag(self) -> str:
        if not self.is_vector_enabled:
            return ""
        return f"{self.provider}:{self.model}"

    def describe(self) -> Dict[str, Any]:
        info: Dict[str, Any] = {
            "configured_provider": str(self.raw_config.get("provider") or "auto"),
            "active_provider": self.provider,
            "model": self.model,
            "model_tag": self.model_tag,
            "base_url": self.base_url,
            "api_key_masked": _mask_secret(self.api_key),
            "config_path": self.config_path,
        }
        if self.provider == "ollama" or self.keep_alive != "":
            info["keep_alive"] = self.keep_alive
        return info

    def _http_post_json(
        self,
        url: str,
        headers: Dict[str, str],
        payload: Dict[str, Any],
        timeout: float = HTTP_EMBED_TIMEOUT_SEC,
    ) -> Dict[str, Any]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        if _is_loopback_http_url(url):
            resp_cm = _LOOPBACK_NO_PROXY_OPENER.open(req, timeout=timeout)
        else:
            resp_cm = urllib.request.urlopen(req, timeout=timeout)
        with resp_cm as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("Non-object JSON response from embedding endpoint")
        return parsed

    def ping(self, sample_text: str = "ping") -> Dict[str, Any]:
        """
        Execute a live single-item connectivity diagnostic against the active backend
        and return structured, secret-sanitized status/error metadata.
        """
        t0 = time.perf_counter()
        safe_base_url = _sanitize_error_text(_strip_url_query(self.base_url), self.api_key)

        def _finish(
            *,
            ok: bool,
            dim: int = 0,
            error_kind: str = "",
            http_status: int = 0,
            message: str = "",
            base_url_override: Optional[str] = None,
        ) -> Dict[str, Any]:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            disp_base = safe_base_url if base_url_override is None else base_url_override
            return {
                "ok": bool(ok),
                "effective_provider": self.provider,
                "model": self.model,
                "model_tag": self.model_tag,
                "base_url": _sanitize_error_text(_strip_url_query(disp_base), self.api_key),
                "keep_alive": self.keep_alive,
                "dim": int(dim),
                "latency_ms": latency_ms,
                "error_kind": str(error_kind or ""),
                "http_status": int(http_status or 0),
                "message": _sanitize_error_text(message, self.api_key),
            }

        snippet = (sample_text or "ping").strip()[:6000] or "ping"

        if self.provider == "local_idf":
            return _finish(
                ok=False,
                dim=0,
                error_kind="local_only",
                http_status=0,
                base_url_override="",
                message="当前为纯本地 IDF 模式（未配置远程或本地向量服务）",
            )

        if self.custom_embed_fn is not None:
            try:
                raw_vec = self.custom_embed_fn(snippet)
                _blob, dim, _unit = pack_embedding(raw_vec)
                if dim > 0:
                    return _finish(
                        ok=True,
                        dim=dim,
                        error_kind="",
                        http_status=200,
                        message=f"自定义向量函数连通成功（{dim} 维）",
                    )
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="invalid_response",
                    http_status=0,
                    message="自定义向量函数未返回有效向量",
                )
            except Exception as exc:
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="unknown_error",
                    http_status=0,
                    message=f"自定义向量函数异常：{type(exc).__name__}: {exc}",
                )

        used_timeout = OLLAMA_EMBED_TIMEOUT_SEC if self.provider == "ollama" else HTTP_EMBED_TIMEOUT_SEC
        try:
            if self.provider == "ollama":
                if not _probe_local_tcp_reachable(self.base_url, OLLAMA_CONNECT_PROBE_TIMEOUT_SEC):
                    return _finish(
                        ok=False,
                        dim=0,
                        error_kind="service_unreachable",
                        http_status=0,
                        message=f"本地 Ollama 服务未启动或端口不可达（{safe_base_url}），请先运行 ollama serve",
                    )
                base = self.base_url.rstrip("/")
                url = base if base.endswith("/api/embed") else f"{base}/api/embed"
                headers = {"Content-Type": "application/json"}
                if self.api_key:
                    headers["Authorization"] = f"Bearer {self.api_key}"
                payload: Dict[str, Any] = {"model": self.model, "input": snippet}
                if self.keep_alive != "":
                    payload["keep_alive"] = self.keep_alive
                res = self._http_post_json(url, headers, payload, timeout=OLLAMA_EMBED_TIMEOUT_SEC)
                values = None
                if isinstance(res.get("embeddings"), list) and res["embeddings"]:
                    values = res["embeddings"][0]
                elif isinstance(res.get("embedding"), list):
                    values = res["embedding"]
                if isinstance(values, list) and values:
                    _blob, dim, _unit = pack_embedding([float(v) for v in values])
                    if dim > 0:
                        return _finish(
                            ok=True,
                            dim=dim,
                            error_kind="",
                            http_status=200,
                            message=f"Ollama 本地向量服务连通成功（{self.model}, {dim} 维）",
                        )
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="invalid_response",
                    http_status=200,
                    message="Ollama 服务已响应但未返回有效向量数组，请核查模型名称是否已拉取",
                )

            if self.provider == "gemini":
                bare_model = self.model[len("models/"):] if self.model.startswith("models/") else self.model
                base = self.base_url.rstrip("/")
                url = f"{base}/models/{bare_model}:embedContent"
                headers = {
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.api_key,
                }
                payload = {
                    "model": f"models/{bare_model}",
                    "content": {"parts": [{"text": snippet}]},
                    "outputDimensionality": DEFAULT_GEMINI_DIM,
                }
                res = self._http_post_json(url, headers, payload, timeout=HTTP_EMBED_TIMEOUT_SEC)
                values = (res.get("embedding") or {}).get("values")
                if isinstance(values, list) and values:
                    _blob, dim, _unit = pack_embedding([float(v) for v in values])
                    if dim > 0:
                        return _finish(
                            ok=True,
                            dim=dim,
                            error_kind="",
                            http_status=200,
                            message=f"Gemini 向量接口连通成功（{self.model}, {dim} 维）",
                        )
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="invalid_response",
                    http_status=200,
                    message="Gemini 接口已响应但未返回有效向量数组",
                )

            if self.provider == "openai":
                base = self.base_url.rstrip("/")
                url = base if base.endswith("/embeddings") else f"{base}/embeddings"
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                }
                payload = {"model": self.model, "input": snippet}
                res = self._http_post_json(url, headers, payload, timeout=HTTP_EMBED_TIMEOUT_SEC)
                data_list = res.get("data")
                if isinstance(data_list, list) and data_list and isinstance(data_list[0], dict):
                    values = data_list[0].get("embedding")
                    if isinstance(values, list) and values:
                        _blob, dim, _unit = pack_embedding([float(v) for v in values])
                        if dim > 0:
                            return _finish(
                                ok=True,
                                dim=dim,
                                error_kind="",
                                http_status=200,
                                message=f"OpenAI 兼容向量接口连通成功（{self.model}, {dim} 维）",
                            )
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="invalid_response",
                    http_status=200,
                    message="OpenAI 兼容接口已响应但未返回有效向量数组",
                )

            return _finish(
                ok=False,
                dim=0,
                error_kind="unknown_error",
                http_status=0,
                message=f"不支持的向量驱动类型：{self.provider}",
            )

        except urllib.error.HTTPError as exc:
            status = int(getattr(exc, "code", 0) or 0)
            raw_body = ""
            try:
                if getattr(exc, "fp", None) is not None:
                    raw_bytes = exc.read(1024)
                    raw_body = (
                        raw_bytes.decode("utf-8", errors="replace")
                        if isinstance(raw_bytes, (bytes, bytearray))
                        else str(raw_bytes)
                    )
            except Exception:
                raw_body = ""

            detail = ""
            if raw_body.strip():
                try:
                    err_obj = json.loads(raw_body)
                    if isinstance(err_obj, dict):
                        err_field = err_obj.get("error")
                        if isinstance(err_field, dict):
                            parts = [
                                str(err_field.get("status") or "").strip(),
                                str(err_field.get("message") or "").strip(),
                            ]
                            detail = " - ".join(p for p in parts if p)
                        elif isinstance(err_field, str) and err_field.strip():
                            detail = err_field.strip()
                        elif isinstance(err_obj.get("message"), str) and err_obj["message"].strip():
                            detail = err_obj["message"].strip()
                except Exception:
                    pass
                if not detail:
                    detail = raw_body.strip()[:240]
            if not detail:
                detail = str(getattr(exc, "reason", "") or exc)
            detail_clean = _sanitize_error_text(detail, self.api_key).strip()
            combined_lower = (detail + " " + raw_body).lower()
            auth_markers = ("api_key_invalid", "invalid", "key", "unauthorized", "forbidden")

            if status in (401, 403) or (status == 400 and any(tok in combined_lower for tok in auth_markers)):
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="auth_error",
                    http_status=status,
                    message=f"HTTP {status} 鉴权失败（API Key 无效或无权限）：{detail_clean}",
                )
            if status == 404:
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="model_not_found",
                    http_status=status,
                    message=f"HTTP 404 模型或接口路径不存在：{detail_clean}",
                )
            if status == 429:
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="rate_limited",
                    http_status=status,
                    message=f"HTTP 429 触发限流或配额不足：{detail_clean}",
                )
            return _finish(
                ok=False,
                dim=0,
                error_kind="http_error",
                http_status=status,
                message=f"HTTP {status} 接口返回错误：{detail_clean}",
            )

        except (TimeoutError, socket.timeout):
            return _finish(
                ok=False,
                dim=0,
                error_kind="timeout",
                http_status=0,
                message=f"请求超时（超过 {used_timeout:.1f} 秒未收到响应）",
            )

        except ConnectionRefusedError as exc:
            return _finish(
                ok=False,
                dim=0,
                error_kind="service_unreachable",
                http_status=0,
                message=f"服务连接被拒绝（{safe_base_url}）：{exc}",
            )

        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", None)
            reason_text = str(reason or exc)
            if isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in reason_text.lower():
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="timeout",
                    http_status=0,
                    message=f"请求超时（超过 {used_timeout:.1f} 秒未收到响应）",
                )
            if isinstance(reason, ConnectionRefusedError) or "refused" in reason_text.lower():
                return _finish(
                    ok=False,
                    dim=0,
                    error_kind="service_unreachable",
                    http_status=0,
                    message=f"目标服务不可达或连接被拒绝（{safe_base_url}）：{reason_text}",
                )
            return _finish(
                ok=False,
                dim=0,
                error_kind="connection_error",
                http_status=0,
                message=f"网络连接失败（{safe_base_url}）：{reason_text}",
            )

        except Exception as exc:
            return _finish(
                ok=False,
                dim=0,
                error_kind="unknown_error",
                http_status=0,
                message=f"连通性探测异常（{type(exc).__name__}）：{exc}",
            )

    def embed_text(
        self,
        text: str,
        allow_remote: bool = True,
    ) -> Tuple[Optional[bytes], str, int, int, Optional[Tuple[float, ...]]]:
        """
        Compute L2-normalized embedding for `text`.
        Returns `(blob, model_tag, dim, embed_pending, unit_tuple)`.
        Never raises on network errors; marks `embed_pending=1` on skip/failure.
        """
        cleaned = (text or "").strip()
        if not cleaned or not self.is_vector_enabled:
            return None, "", 0, 0, None

        if self.custom_embed_fn is not None:
            try:
                raw_vec = self.custom_embed_fn(cleaned[:6000])
                blob, dim, unit = pack_embedding(raw_vec)
                if dim > 0:
                    return blob, self.model_tag, dim, 0, unit
            except Exception:
                return None, "", 0, 1, None
            return None, "", 0, 1, None

        if not allow_remote:
            return None, "", 0, 1, None

        snippet = cleaned[:6000]
        try:
            if self.provider == "gemini":
                bare_model = self.model[len("models/"):] if self.model.startswith("models/") else self.model
                base = self.base_url.rstrip("/")
                url = f"{base}/models/{bare_model}:embedContent"
                headers = {
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.api_key,
                }
                payload = {
                    "model": f"models/{bare_model}",
                    "content": {"parts": [{"text": snippet}]},
                    "outputDimensionality": DEFAULT_GEMINI_DIM,
                }
                res = self._http_post_json(url, headers, payload, timeout=HTTP_EMBED_TIMEOUT_SEC)
                values = (res.get("embedding") or {}).get("values")
                if isinstance(values, list) and values:
                    blob, dim, unit = pack_embedding([float(v) for v in values])
                    if dim > 0:
                        return blob, self.model_tag, dim, 0, unit

            elif self.provider == "openai":
                base = self.base_url.rstrip("/")
                url = base if base.endswith("/embeddings") else f"{base}/embeddings"
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}",
                }
                payload = {"model": self.model, "input": snippet}
                res = self._http_post_json(url, headers, payload, timeout=HTTP_EMBED_TIMEOUT_SEC)
                data_list = res.get("data")
                if isinstance(data_list, list) and data_list and isinstance(data_list[0], dict):
                    values = data_list[0].get("embedding")
                    if isinstance(values, list) and values:
                        blob, dim, unit = pack_embedding([float(v) for v in values])
                        if dim > 0:
                            return blob, self.model_tag, dim, 0, unit

            elif self.provider == "ollama":
                if not _probe_local_tcp_reachable(self.base_url, OLLAMA_CONNECT_PROBE_TIMEOUT_SEC):
                    return None, "", 0, 1, None
                base = self.base_url.rstrip("/")
                url = base if base.endswith("/api/embed") else f"{base}/api/embed"
                headers = {"Content-Type": "application/json"}
                if self.api_key:
                    headers["Authorization"] = f"Bearer {self.api_key}"
                payload = {"model": self.model, "input": snippet}
                if self.keep_alive != "":
                    payload["keep_alive"] = self.keep_alive
                res = self._http_post_json(url, headers, payload, timeout=OLLAMA_EMBED_TIMEOUT_SEC)
                values = None
                if isinstance(res.get("embeddings"), list) and res["embeddings"]:
                    values = res["embeddings"][0]
                elif isinstance(res.get("embedding"), list):
                    values = res["embedding"]
                if isinstance(values, list) and values:
                    blob, dim, unit = pack_embedding([float(v) for v in values])
                    if dim > 0:
                        return blob, self.model_tag, dim, 0, unit
        except Exception:
            return None, "", 0, 1, None

        return None, "", 0, 1, None

    def embed_texts_batch(
        self,
        texts: Sequence[str],
        allow_remote: bool = True,
        batch_size: int = 32,
    ) -> List[Tuple[Optional[bytes], str, int, int, Optional[Tuple[float, ...]]]]:
        """
        Compute L2-normalized embeddings in batches (`gemini:batchEmbedContents`,
        OpenAI `/embeddings` list input, Ollama `/api/embed` list input).
        Automatically degrades any failed/mismatched chunk to per-item `embed_text`.
        """
        if not texts:
            return []

        results: List[Tuple[Optional[bytes], str, int, int, Optional[Tuple[float, ...]]]] = [
            (None, "", 0, 0, None)
        ] * len(texts)
        if not self.is_vector_enabled:
            return results

        active_items: List[Tuple[int, str]] = []
        for idx, raw_text in enumerate(texts):
            cleaned = (raw_text or "").strip()
            if cleaned:
                active_items.append((idx, cleaned[:6000]))

        if not active_items:
            return results

        if self.custom_embed_fn is not None:
            for orig_idx, snippet in active_items:
                results[orig_idx] = self.embed_text(snippet, allow_remote=allow_remote)
            return results

        if not allow_remote:
            for orig_idx, _ in active_items:
                results[orig_idx] = (None, "", 0, 1, None)
            return results

        if self.provider == "ollama" and not _probe_local_tcp_reachable(
            self.base_url, OLLAMA_CONNECT_PROBE_TIMEOUT_SEC
        ):
            for orig_idx, _ in active_items:
                results[orig_idx] = (None, "", 0, 1, None)
            return results

        provider_cap = 50 if self.provider == "gemini" else 32
        eff_batch = max(1, min(int(batch_size or provider_cap), provider_cap))

        for start in range(0, len(active_items), eff_batch):
            chunk = active_items[start : start + eff_batch]
            chunk_snippets = [snip for _, snip in chunk]
            parsed_vecs: Optional[List[List[float]]] = None

            try:
                if self.provider == "gemini":
                    bare_model = self.model[len("models/"):] if self.model.startswith("models/") else self.model
                    base = self.base_url.rstrip("/")
                    url = f"{base}/models/{bare_model}:batchEmbedContents"
                    headers = {
                        "Content-Type": "application/json",
                        "x-goog-api-key": self.api_key,
                    }
                    payload = {
                        "requests": [
                            {
                                "model": f"models/{bare_model}",
                                "content": {"parts": [{"text": snip}]},
                                "outputDimensionality": DEFAULT_GEMINI_DIM,
                            }
                            for snip in chunk_snippets
                        ]
                    }
                    res = self._http_post_json(url, headers, payload, timeout=HTTP_EMBED_BATCH_TIMEOUT_SEC)
                    embs = res.get("embeddings")
                    if isinstance(embs, list) and len(embs) == len(chunk):
                        vecs: List[List[float]] = []
                        valid = True
                        for item in embs:
                            values = item.get("values") if isinstance(item, dict) else None
                            if not isinstance(values, list) or not values:
                                valid = False
                                break
                            vecs.append([float(v) for v in values])
                        if valid:
                            parsed_vecs = vecs

                elif self.provider == "openai":
                    base = self.base_url.rstrip("/")
                    url = base if base.endswith("/embeddings") else f"{base}/embeddings"
                    headers = {
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {self.api_key}",
                    }
                    payload = {"model": self.model, "input": chunk_snippets}
                    res = self._http_post_json(url, headers, payload, timeout=HTTP_EMBED_BATCH_TIMEOUT_SEC)
                    data_list = res.get("data")
                    if isinstance(data_list, list) and len(data_list) == len(chunk):
                        indexed: List[Tuple[int, int, Dict[str, Any]]] = []
                        valid = True
                        for pos, item in enumerate(data_list):
                            if not isinstance(item, dict):
                                valid = False
                                break
                            raw_idx = item.get("index")
                            sort_idx = int(raw_idx) if isinstance(raw_idx, int) else pos
                            indexed.append((sort_idx, pos, item))
                        if valid:
                            indexed.sort(key=lambda entry: (entry[0], entry[1]))
                            vecs = []
                            for _, _, item in indexed:
                                values = item.get("embedding")
                                if not isinstance(values, list) or not values:
                                    valid = False
                                    break
                                vecs.append([float(v) for v in values])
                            if valid:
                                parsed_vecs = vecs

                elif self.provider == "ollama":
                    base = self.base_url.rstrip("/")
                    url = base if base.endswith("/api/embed") else f"{base}/api/embed"
                    headers = {"Content-Type": "application/json"}
                    if self.api_key:
                        headers["Authorization"] = f"Bearer {self.api_key}"
                    payload = {"model": self.model, "input": chunk_snippets}
                    if self.keep_alive != "":
                        payload["keep_alive"] = self.keep_alive
                    res = self._http_post_json(
                        url, headers, payload, timeout=OLLAMA_EMBED_BATCH_TIMEOUT_SEC
                    )
                    embs = res.get("embeddings")
                    if isinstance(embs, list) and len(embs) == len(chunk):
                        vecs = []
                        valid = True
                        for values in embs:
                            if not isinstance(values, list) or not values:
                                valid = False
                                break
                            vecs.append([float(v) for v in values])
                        if valid:
                            parsed_vecs = vecs
            except Exception:
                parsed_vecs = None

            if parsed_vecs is not None and len(parsed_vecs) == len(chunk):
                for (orig_idx, snippet), raw_vec in zip(chunk, parsed_vecs):
                    blob, dim, unit = pack_embedding(raw_vec)
                    if dim > 0:
                        results[orig_idx] = (blob, self.model_tag, dim, 0, unit)
                    else:
                        results[orig_idx] = self.embed_text(snippet, allow_remote=allow_remote)
            else:
                # Fail-safe automatic degradation: never drop the whole batch
                if self.provider == "ollama" and not _probe_local_tcp_reachable(
                    self.base_url, OLLAMA_CONNECT_PROBE_TIMEOUT_SEC
                ):
                    for orig_idx, _ in chunk:
                        results[orig_idx] = (None, "", 0, 1, None)
                    continue
                for orig_idx, snippet in chunk:
                    results[orig_idx] = self.embed_text(snippet, allow_remote=allow_remote)

        return results


# ==============================================================================
# Tokenization & Business Anchor Extraction (Shared across Cortex A & B)
# ==============================================================================

def _normalize_number_str(num_str: str) -> str:
    if "." in num_str:
        stripped = num_str.rstrip("0").rstrip(".")
        return stripped or "0"
    return num_str.lstrip("0") or "0"


def extract_business_anchors(text: str) -> List[Dict[str, str]]:
    """
    Extract high-discriminative business anchors:
      - Currency/price amounts (`¥299`, `299元`, `$19`, etc.)
      - Quantitative SLA/duration metrics (`168小时`, `72h`, `7天`, etc.)
      - Bracketed proprietary tags (`【...】`)
      - Book/quote core terms (`《...》`, `「...」`, `“...”`)
    Returns deduplicated list of `{"key": canonical_key, "label": display_label}`.
    """
    if not text:
        return []
    prose = CODE_FENCE_BLOCK_RE.sub("\n", text)
    anchors: List[Dict[str, str]] = []
    seen_keys: Set[str] = set()

    def _add(key: str, label: str) -> None:
        if key and key not in seen_keys:
            seen_keys.add(key)
            anchors.append({"key": key, "label": label})

    for m in PRICE_PREFIX_RE.finditer(prose):
        sym, num_raw, mag = m.group(1), m.group(2), m.group(3) or ""
        num = _normalize_number_str(num_raw)
        curr = "usd" if sym in ("$", "＄") else "rmb"
        label = f"${num}{mag}" if curr == "usd" else f"{num}{mag}元"
        _add(f"price:{curr}:{num}{mag}", label)

    for m in PRICE_SUFFIX_RE.finditer(prose):
        num_raw, mag, unit = m.group(1), m.group(2) or "", m.group(3)
        num = _normalize_number_str(num_raw)
        curr = "usd" if unit in ("美元", "美金") else "rmb"
        label = f"${num}{mag}" if curr == "usd" else f"{num}{mag}元"
        _add(f"price:{curr}:{num}{mag}", label)

    for m in DURATION_RE.finditer(prose):
        num_raw, unit_raw = m.group(1), m.group(2).lower()
        num = _normalize_number_str(num_raw)
        if unit_raw in ("小时", "hr", "hrs", "h"):
            u_norm, u_disp = "hour", "小时"
        elif unit_raw in ("分钟", "min", "mins"):
            u_norm, u_disp = "min", "分钟"
        elif unit_raw in ("天", "日", "工作日"):
            u_norm, u_disp = "day", unit_raw
        else:
            u_norm, u_disp = "sec", "秒"
        _add(f"dur:{u_norm}:{num}", f"{num}{u_disp}")

    for m in BRACKET_TAG_RE.finditer(prose):
        tag = m.group(1).strip()
        if tag and tag not in {"核心结论", "语境诉求", "注意", "提示", "说明", "备注"}:
            _add(f"tag:{tag.lower()}", f"【{tag}】")

    for m in BOOK_QUOTE_RE.finditer(prose):
        term = next((g.strip() for g in m.groups() if g and g.strip()), "")
        if len(term) >= 2 and term not in GENERIC_CARRIER_TERMS:
            _add(f"term:{term.lower()}", f"《{term}》")

    return anchors


def tokenize_right_brain(text: str, is_query: bool = False) -> List[str]:
    """
    Generate semantic tokens combining ASCII identifiers, canonical business anchors,
    and CJK 2-grams + 3-grams (with particle stop-splitting to prevent boundary noise).
    """
    if not text:
        return []
    tokens: List[str] = []
    seen: Set[str] = set()

    def _add(tok: str) -> None:
        if tok and tok not in seen:
            seen.add(tok)
            tokens.append(tok)

    for anc in extract_business_anchors(text):
        _add(anc["key"])

    for m in ASCII_TOKEN_RE.finditer(text):
        raw = m.group(0).strip("._-").lower()
        if len(raw) >= 2 or raw.isdigit():
            _add(raw)
            for part in re.split(r"[._\-]+", raw):
                if len(part) >= 2:
                    _add(part)

    for m in CJK_RUN_RE.finditer(text):
        full_run = m.group(0)
        sub_runs = PARTICLE_STOP_RE.split(full_run)
        for run in sub_runs:
            L = len(run)
            if L < 2:
                continue
            for i in range(L - 1):
                bg = run[i : i + 2]
                _add(bg)
            if L >= 3:
                for i in range(L - 2):
                    tg = run[i : i + 3]
                    _add(tg)

    if not is_query:
        # Also include raw contiguous 2-grams across non-query text so compound phrases never miss
        for m in CJK_RUN_RE.finditer(text):
            raw_run = m.group(0)
            for i in range(len(raw_run) - 1):
                bg = raw_run[i : i + 2]
                if not PARTICLE_STOP_RE.search(bg):
                    _add(bg)

    return tokens


_SYN_ASCII_IDENT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def _normalize_synonym_term(raw_term: str) -> Tuple[Optional[str], Optional[Tuple[str, ...]], List[str]]:
    """
    Normalize a synonym cluster term into:
      (exact_key, required_ngram_tuple, emit_tokens)
    aligned with `tokenize_right_brain` (ASCII stripped lower identifiers, CJK 2/3-grams).
    """
    s = str(raw_term or "").strip()
    if not s:
        return None, None, []

    if _SYN_ASCII_IDENT_RE.fullmatch(s):
        norm = s.strip("._-").lower()
        if len(norm) < 2:
            return None, None, []
        return norm, None, [norm]

    if CJK_RUN_RE.fullmatch(s):
        L = len(s)
        if L < 2:
            return None, None, []
        if L <= 3:
            return s, None, [s]
        trigrams = tuple(s[i : i + 3] for i in range(L - 2))
        emit = [s] + [tg for tg in trigrams if tg != s]
        return s, trigrams, emit

    # Mixed / multi-word phrase (e.g. from PROJECT_NEURONS.json or MEMORY_SYNONYMS.json)
    low = s.lower()
    sub_toks = [
        t for t in tokenize_right_brain(s, is_query=True)
        if t not in GENERIC_CARRIER_TERMS and len(t) >= 2
    ]
    if not sub_toks:
        return None, None, []
    if len(sub_toks) == 1:
        return sub_toks[0], None, [sub_toks[0]]
    # Prefer ASCII identifiers and 3-char CJK tokens over noisy 2-char fragments
    compact = [t for t in sub_toks if (not CJK_RUN_RE.fullmatch(t)) or len(t) >= 3]
    req = tuple((compact or sub_toks)[:4])
    emit = [low] if len(low) <= 32 else []
    for t in (compact or sub_toks)[:4]:
        if t not in emit:
            emit.append(t)
    return (low if len(low) <= 32 else None), req, emit


def _compile_synonym_cluster(
    terms: Sequence[str],
    skip_generic_trigger: bool = False,
) -> List[Tuple[Optional[str], Optional[Tuple[str, ...]], List[str]]]:
    compiled: List[Tuple[Optional[str], Optional[Tuple[str, ...]], List[str]]] = []
    seen_exact: Set[str] = set()
    for raw in terms:
        exact_key, req_tuple, emit_toks = _normalize_synonym_term(raw)
        if not emit_toks:
            continue
        if skip_generic_trigger and exact_key and exact_key in GENERIC_CARRIER_TERMS:
            continue
        dedup_k = exact_key or "|".join(req_tuple or ())
        if dedup_k in seen_exact:
            continue
        seen_exact.add(dedup_k)
        compiled.append((exact_key, req_tuple, emit_toks))
    return compiled


_COMPILED_BUILTIN_SYNONYM_CLUSTERS: List[
    List[Tuple[Optional[str], Optional[Tuple[str, ...]], List[str]]]
] = [_compile_synonym_cluster(c, skip_generic_trigger=False) for c in BUILTIN_BILINGUAL_SYNONYM_CLUSTERS]


def _cluster_matches_tokens(
    compiled_cluster: Sequence[Tuple[Optional[str], Optional[Tuple[str, ...]], List[str]]],
    orig_match_set: Set[str],
) -> bool:
    for exact_key, req_tuple, _ in compiled_cluster:
        if exact_key and exact_key in orig_match_set:
            return True
        if req_tuple and all(rt in orig_match_set for rt in req_tuple):
            return True
    return False


def _load_project_neuron_synonym_clusters(project_root: str) -> List[List[str]]:
    """
    Parse `<project_root>/docs/PROJECT_NEURONS.json` (if present and valid) and build
    interleaved `keywords` <-> `anchor_symbols` concept clusters per neuron.
    """
    path = os.path.join(project_root, "docs", "PROJECT_NEURONS.json")
    if not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(data, dict):
        return []
    raw_neurons = data.get("neurons")
    neuron_objs: List[Dict[str, Any]] = []
    if isinstance(raw_neurons, dict):
        neuron_objs = [v for v in raw_neurons.values() if isinstance(v, dict)]
    elif isinstance(raw_neurons, list):
        neuron_objs = [v for v in raw_neurons if isinstance(v, dict)]
    else:
        return []

    clusters: List[List[str]] = []
    for nobj in neuron_objs:
        kws = [str(x).strip() for x in (nobj.get("keywords") or []) if isinstance(x, str) and x.strip()]
        syms = [str(x).strip() for x in (nobj.get("anchor_symbols") or []) if isinstance(x, str) and x.strip()]
        if len(kws) + len(syms) < 2:
            continue
        # Interleave keywords and anchor_symbols so hitting either side bridges both within cap
        interleaved: List[str] = []
        max_len = max(len(kws), len(syms))
        for i in range(max_len):
            if i < len(kws):
                interleaved.append(kws[i])
            if i < len(syms):
                interleaved.append(syms[i])
        clusters.append(interleaved)
    return clusters


def _load_custom_synonym_clusters(project_root: str) -> List[List[str]]:
    """
    Parse optional `<project_root>/docs/MEMORY_SYNONYMS.json` supporting:
      1) `{"clusters": [[...], ...]}`
      2) `{"term": [...]}`
      3) `[[...], ...]`
    """
    path = os.path.join(project_root, "docs", "MEMORY_SYNONYMS.json")
    if not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError, TypeError):
        return []

    clusters: List[List[str]] = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, list):
                terms = [str(x).strip() for x in item if isinstance(x, str) and x.strip()]
                if len(terms) >= 2:
                    clusters.append(terms)
    elif isinstance(data, dict):
        raw_clusters = data.get("clusters")
        if isinstance(raw_clusters, list):
            for item in raw_clusters:
                if isinstance(item, list):
                    terms = [str(x).strip() for x in item if isinstance(x, str) and x.strip()]
                    if len(terms) >= 2:
                        clusters.append(terms)
        meta_keys = {"$schema", "clusters", "version", "title", "description", "updated_at"}
        for k, v in data.items():
            if not isinstance(k, str) or k in meta_keys or k.startswith("$"):
                continue
            k_clean = k.strip()
            if not k_clean:
                continue
            if isinstance(v, list):
                terms = [k_clean] + [str(x).strip() for x in v if isinstance(x, str) and x.strip()]
                if len(terms) >= 2:
                    clusters.append(terms)
            elif isinstance(v, str) and v.strip():
                clusters.append([k_clean, v.strip()])
    return clusters


def expand_offline_synonyms(
    tokens: Sequence[str],
    project_root: Optional[str] = None,
    damping: float = OFFLINE_SYNONYM_DAMPING,
) -> Dict[str, float]:
    """
    Zero-dependency, zero-network bilingual and project-graph synonym expander.
    Returns `{expanded_token: damping}` containing ONLY tokens absent from original `tokens`.
      1. Bidirectional match against `BUILTIN_BILINGUAL_SYNONYM_CLUSTERS` (30 domain-agnostic clusters).
      2. Adaptive bridge across `<project_root>/docs/PROJECT_NEURONS.json` (`keywords` <-> `anchor_symbols`,
         capped at `MAX_SYNONYMS_PER_NEURON` per matched neuron to prevent noise).
      3. Optional `<project_root>/docs/MEMORY_SYNONYMS.json` (`{"clusters":[...]}`, `{"term":[...]}`, `[[...]]`).
    """
    eff_damp = float(damping)
    if not tokens or eff_damp <= 0.0:
        return {}

    orig_excluded: Set[str] = set()
    orig_match_set: Set[str] = set()
    for raw_t in tokens:
        s = str(raw_t or "").strip()
        if not s:
            continue
        low = s.lower()
        orig_excluded.add(low)
        orig_match_set.add(low)
        stripped = low.strip("._-")
        if stripped:
            orig_excluded.add(stripped)
            orig_match_set.add(stripped)
        if CJK_RUN_RE.fullmatch(s) and len(s) >= 4:
            for i in range(len(s) - 2):
                tg = s[i : i + 3]
                orig_excluded.add(tg)
                orig_match_set.add(tg)

    if not orig_match_set:
        return {}

    expanded: Dict[str, float] = {}

    def _emit_from_cluster(
        compiled_cluster: Sequence[Tuple[Optional[str], Optional[Tuple[str, ...]], List[str]]],
        per_cluster_cap: Optional[int] = None,
        skip_generic_emit: bool = False,
    ) -> None:
        added_here = 0
        for _, _, emit_toks in compiled_cluster:
            for tok in emit_toks:
                if len(expanded) >= MAX_OFFLINE_SYNONYMS_TOTAL:
                    return
                if per_cluster_cap is not None and added_here >= per_cluster_cap:
                    return
                if tok in orig_excluded or tok in expanded:
                    continue
                if skip_generic_emit and tok in GENERIC_CARRIER_TERMS:
                    continue
                expanded[tok] = eff_damp
                added_here += 1

    # 1. Built-in domain-agnostic bilingual clusters
    for compiled in _COMPILED_BUILTIN_SYNONYM_CLUSTERS:
        if len(expanded) >= MAX_OFFLINE_SYNONYMS_TOTAL:
            break
        if _cluster_matches_tokens(compiled, orig_match_set):
            _emit_from_cluster(compiled, per_cluster_cap=None, skip_generic_emit=False)

    # 2 & 3. Project-local graph & custom synonym bridges (if project_root is provided)
    norm_root = (project_root or "").strip()
    if norm_root and len(expanded) < MAX_OFFLINE_SYNONYMS_TOTAL:
        abs_root = os.path.abspath(os.path.expanduser(norm_root))

        # 2. Adaptive PROJECT_NEURONS.json concept bridge (capped <= 12 per neuron)
        for neuron_terms in _load_project_neuron_synonym_clusters(abs_root):
            if len(expanded) >= MAX_OFFLINE_SYNONYMS_TOTAL:
                break
            compiled_n = _compile_synonym_cluster(neuron_terms, skip_generic_trigger=True)
            if compiled_n and _cluster_matches_tokens(compiled_n, orig_match_set):
                _emit_from_cluster(
                    compiled_n,
                    per_cluster_cap=MAX_SYNONYMS_PER_NEURON,
                    skip_generic_emit=True,
                )

        # 3. Optional docs/MEMORY_SYNONYMS.json custom clusters
        for custom_terms in _load_custom_synonym_clusters(abs_root):
            if len(expanded) >= MAX_OFFLINE_SYNONYMS_TOTAL:
                break
            compiled_c = _compile_synonym_cluster(custom_terms, skip_generic_trigger=True)
            if compiled_c and _cluster_matches_tokens(compiled_c, orig_match_set):
                _emit_from_cluster(
                    compiled_c,
                    per_cluster_cap=MAX_SYNONYMS_PER_NEURON,
                    skip_generic_emit=False,
                )

    return expanded


# ==============================================================================
# Module 3: Cortex A — Business Document AST & Cross-Doc Coupling Synapses
# ==============================================================================

def _is_excluded_doc_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").lstrip("/")
    lower = norm.lower()
    base = os.path.basename(lower)
    if base in EXCLUDED_LEFT_BRAIN_FILENAMES:
        return True
    for prefix in EXCLUDED_REL_PREFIXES:
        if lower.startswith(prefix):
            return True
    parts = lower.split("/")
    for part in parts[:-1]:
        if part in EXCLUDED_DIR_NAMES:
            return True
    return False


def discover_business_documents(project_root: str) -> List[str]:
    norm_root = _norm_project_root(project_root)
    discovered: List[str] = []
    for root, dirs, files in os.walk(norm_root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIR_NAMES)
        for fname in sorted(files):
            _, ext = os.path.splitext(fname)
            if ext.lower() not in INDEXABLE_DOC_EXTS:
                continue
            full_path = os.path.join(root, fname)
            rel = os.path.relpath(full_path, norm_root).replace("\\", "/")
            if _is_excluded_doc_path(rel):
                continue
            discovered.append(rel)
    return sorted(set(discovered))


def _summarize_section_lines(lines: List[str], in_fence_flags: List[bool], max_chars: int = 320) -> str:
    prose_parts: List[str] = []
    for ln, fenced in zip(lines, in_fence_flags):
        if fenced:
            continue
        s = ln.strip()
        if not s:
            continue
        s = re.sub(r"^\s{0,3}#{1,6}\s+", "", s)
        prose_parts.append(s)
        if sum(len(x) for x in prose_parts) >= max_chars:
            break
    joined = " ".join(prose_parts).strip()
    if not joined:
        joined = " ".join(ln.strip() for ln in lines if ln.strip())
    if len(joined) > max_chars:
        return joined[: max_chars - 1].rstrip() + "…"
    return joined


def parse_document_sections(raw_bytes: bytes, rel_path: str) -> List[Dict[str, Any]]:
    """
    Parse `.md` or `.txt` into exact 1-based `[start_line..end_line]` & UTF-8 `byte_offset` sections.
    Strictly tracks ``` and ~~~ code fences so `#` comments inside code blocks are never misread.
    Headingless short documents become a single root section `L1..L_end`.
    """
    raw_lines = raw_bytes.splitlines(keepends=True)
    total_lines = len(raw_lines)
    if total_lines == 0:
        return []

    _, ext = os.path.splitext(rel_path)
    is_md = ext.lower() == ".md"
    doc_stem = os.path.splitext(os.path.basename(rel_path))[0]

    line_texts: List[str] = []
    line_offsets: List[int] = []
    in_fence_flags: List[bool] = []
    headings: List[Tuple[int, int, str]] = []  # (1-based line_no, level, title)

    cum_bytes = 0
    in_fence = False
    fence_char = ""
    fence_len = 0

    for idx, raw_ln in enumerate(raw_lines):
        line_no = idx + 1
        line_offsets.append(cum_bytes)
        cum_bytes += len(raw_ln)
        txt = raw_ln.decode("utf-8", errors="replace").rstrip("\r\n")
        line_texts.append(txt)

        if is_md:
            if not in_fence:
                m_open = FENCE_OPEN_RE.match(txt)
                if m_open:
                    in_fence = True
                    fence_char = m_open.group(1)[0]
                    fence_len = len(m_open.group(1))
                    in_fence_flags.append(True)
                    continue
                in_fence_flags.append(False)
                m_h = MD_HEADING_RE.match(txt)
                if m_h:
                    headings.append((line_no, len(m_h.group(1)), m_h.group(2).strip()))
            else:
                in_fence_flags.append(True)
                close_re = re.compile(rf"^\s{{0,3}}{re.escape(fence_char)}{{{fence_len},}}\s*$")
                if close_re.match(txt):
                    in_fence = False
                    fence_char = ""
                    fence_len = 0
        else:
            in_fence_flags.append(False)
            m_ch = TXT_CHAPTER_HEADING_RE.match(txt)
            if m_ch:
                headings.append((line_no, 1, m_ch.group(1).strip()))
                continue
            m_num = TXT_CN_NUM_HEADING_RE.match(txt)
            if m_num:
                headings.append((line_no, 2, txt.strip()))
                continue
            m_brk = TXT_BRACKET_HEADING_RE.match(txt)
            if m_brk:
                headings.append((line_no, 2, m_brk.group(1).strip()))

    if not headings:
        if not any(ln.strip() for ln in line_texts):
            return []
        prose_text = "\n".join(line_texts)
        summary = _summarize_section_lines(line_texts, in_fence_flags)
        anchors = extract_business_anchors(prose_text)
        tokens = tokenize_right_brain(f"{doc_stem}\n{prose_text}", is_query=False)
        return [
            {
                "section_title": doc_stem,
                "heading_path": doc_stem,
                "heading_level": 1,
                "start_line": 1,
                "end_line": total_lines,
                "byte_offset": 0,
                "summary": summary,
                "anchors": anchors,
                "tokens": tokens,
            }
        ]

    sections: List[Dict[str, Any]] = []
    first_h_line = headings[0][0]
    if first_h_line > 1 and any(ln.strip() for ln in line_texts[: first_h_line - 1]):
        pre_lines = line_texts[: first_h_line - 1]
        pre_fences = in_fence_flags[: first_h_line - 1]
        pre_prose = "\n".join(ln for ln, f in zip(pre_lines, pre_fences) if not f)
        sections.append(
            {
                "section_title": f"{doc_stem} (导言)",
                "heading_path": f"{doc_stem} > 导言",
                "heading_level": 1,
                "start_line": 1,
                "end_line": first_h_line - 1,
                "byte_offset": 0,
                "summary": _summarize_section_lines(pre_lines, pre_fences),
                "anchors": extract_business_anchors(pre_prose),
                "tokens": tokenize_right_brain(f"{doc_stem}\n{pre_prose}", is_query=False),
            }
        )

    ancestor_stack: List[Tuple[int, str]] = []
    for i, (h_line, h_level, h_title) in enumerate(headings):
        while ancestor_stack and ancestor_stack[-1][0] >= h_level:
            ancestor_stack.pop()
        ancestor_stack.append((h_level, h_title))
        heading_path = " > ".join(t for _, t in ancestor_stack)

        end_line = headings[i + 1][0] - 1 if i + 1 < len(headings) else total_lines
        if end_line < h_line:
            end_line = h_line

        sec_lines = line_texts[h_line - 1 : end_line]
        sec_fences = in_fence_flags[h_line - 1 : end_line]
        prose_only = "\n".join(ln for ln, f in zip(sec_lines, sec_fences) if not f)

        sections.append(
            {
                "section_title": h_title,
                "heading_path": heading_path,
                "heading_level": h_level,
                "start_line": h_line,
                "end_line": end_line,
                "byte_offset": line_offsets[h_line - 1],
                "summary": _summarize_section_lines(sec_lines, sec_fences),
                "anchors": extract_business_anchors(prose_only),
                "tokens": tokenize_right_brain(f"{heading_path}\n{prose_only}", is_query=False),
            }
        )

    return sections


def _rebuild_doc_synapses(conn: sqlite3.Connection) -> int:
    """
    Rebuild cross-document coupling synapses (`doc_synapses`) from rare business anchors.
    Corpus-wide IDF filter: any anchor appearing in >25% of sections AND >3 sections is suppressed.
    """
    rows = conn.execute(
        "SELECT id, workspace_key, rel_path, anchors_json FROM doc_sections"
    ).fetchall()
    conn.execute("DELETE FROM doc_synapses")

    total_sections = len(rows)
    if total_sections < 2:
        return 0

    anchor_postings: Dict[str, List[Tuple[int, str, str, str]]] = {}
    anchor_labels: Dict[str, str] = {}

    for r in rows:
        sec_id = int(r["id"])
        ws_key = str(r["workspace_key"])
        rel_path = str(r["rel_path"])
        try:
            anc_list = json.loads(r["anchors_json"] or "[]")
        except json.JSONDecodeError:
            anc_list = []
        seen_in_sec: Set[str] = set()
        for anc in anc_list:
            if not isinstance(anc, dict):
                continue
            k = str(anc.get("key") or "")
            lbl = str(anc.get("label") or k)
            if not k or k in seen_in_sec:
                continue
            seen_in_sec.add(k)
            anchor_labels[k] = lbl
            anchor_postings.setdefault(k, []).append((sec_id, ws_key, rel_path, lbl))

    pair_shared: Dict[Tuple[int, int], List[Tuple[str, float]]] = {}

    for k, postings in anchor_postings.items():
        df = len(postings)
        if df < 2:
            continue
        # Corpus-wide high-frequency suppression: >25% of sections AND >3 sections -> eliminate!
        if df > 3 and (df / float(total_sections)) > 0.25:
            continue

        idf_w = math.log(1.0 + total_sections / (1.0 + df))
        if k.startswith(("price:", "dur:")):
            idf_w *= 1.4
        elif k.startswith("tag:"):
            idf_w *= 1.2

        lbl = anchor_labels.get(k, k)
        for i in range(df):
            id_a, ws_a, path_a, _ = postings[i]
            for j in range(i + 1, df):
                id_b, ws_b, path_b, _ = postings[j]
                if ws_a == ws_b and path_a == path_b:
                    continue
                pair_key = (id_a, id_b) if id_a < id_b else (id_b, id_a)
                pair_shared.setdefault(pair_key, []).append((lbl, idf_w))

    edge_rows: List[Tuple[int, int, str, float]] = []
    for (id_a, id_b), shared in pair_shared.items():
        labels = [lbl for lbl, _ in shared]
        weight = round(sum(w for _, w in shared), 4)
        shared_json = json.dumps(labels, ensure_ascii=False)
        edge_rows.append((id_a, id_b, shared_json, weight))
        edge_rows.append((id_b, id_a, shared_json, weight))

    if edge_rows:
        conn.executemany(
            "INSERT INTO doc_synapses (src_section_id, dst_section_id, shared_anchors_json, weight) VALUES (?, ?, ?, ?)",
            edge_rows,
        )
    return len(edge_rows)


def index_documents(
    project_root: Optional[str] = None,
    force: bool = False,
    allow_remote_embed: bool = True,
    adapter: Optional[EmbeddingAdapter] = None,
) -> Dict[str, Any]:
    """
    Incrementally scan business `.md` and `.txt` documents in `project_root`,
    update `doc_sections`, and rebuild cross-document `doc_synapses`.
    """
    scope = resolve_right_brain_scope(project_root)
    norm_root = scope["project_root"]
    ws_key = scope["workspace_key"]
    dept_id = scope["dept_id"]
    embedder = adapter or EmbeddingAdapter()

    rel_files = discover_business_documents(norm_root)
    now = time.time()
    updated_files = 0
    unchanged_files = 0
    deleted_files = 0
    sections_written = 0

    with _open_db(scope["db_path"]) as conn:
        existing_rows = conn.execute(
            "SELECT rel_path, mtime_ns, file_size, sha1 FROM doc_files WHERE workspace_key = ?",
            (ws_key,),
        ).fetchall()
        existing_map = {str(r["rel_path"]): r for r in existing_rows}
        current_set = set(rel_files)

        for old_rel in list(existing_map.keys()):
            if old_rel not in current_set:
                conn.execute(
                    "DELETE FROM doc_sections WHERE workspace_key = ? AND rel_path = ?",
                    (ws_key, old_rel),
                )
                conn.execute(
                    "DELETE FROM doc_files WHERE workspace_key = ? AND rel_path = ?",
                    (ws_key, old_rel),
                )
                deleted_files += 1

        for rel in rel_files:
            full_path = os.path.join(norm_root, rel)
            try:
                st = os.stat(full_path)
                with open(full_path, "rb") as fh:
                    raw_bytes = fh.read()
            except OSError:
                continue

            sha1 = hashlib.sha1(raw_bytes).hexdigest()
            prev = existing_map.get(rel)
            if (
                not force
                and prev is not None
                and int(prev["mtime_ns"]) == st.st_mtime_ns
                and int(prev["file_size"]) == st.st_size
            ):
                unchanged_files += 1
                continue
            if not force and prev is not None and str(prev["sha1"]) == sha1:
                conn.execute(
                    "UPDATE doc_files SET mtime_ns = ?, file_size = ?, dept_id = ?, indexed_at = ? "
                    "WHERE workspace_key = ? AND rel_path = ?",
                    (st.st_mtime_ns, st.st_size, dept_id, now, ws_key, rel),
                )
                unchanged_files += 1
                continue

            parsed_sections = parse_document_sections(raw_bytes, rel)
            conn.execute(
                "DELETE FROM doc_sections WHERE workspace_key = ? AND rel_path = ?",
                (ws_key, rel),
            )

            for sec in parsed_sections:
                embed_input = f"{rel} | {sec['heading_path']}\n{sec['summary']}"
                blob, model_tag, dim, pending, _ = embedder.embed_text(
                    embed_input, allow_remote=allow_remote_embed
                )
                conn.execute(
                    """
                    INSERT INTO doc_sections (
                        workspace_key, dept_id, rel_path, section_title, heading_path,
                        heading_level, start_line, end_line, byte_offset, summary,
                        anchors_json, tokens_json, embed_vec, embed_model, embed_dim,
                        embed_pending, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ws_key,
                        dept_id,
                        rel,
                        sec["section_title"],
                        sec["heading_path"],
                        sec["heading_level"],
                        sec["start_line"],
                        sec["end_line"],
                        sec["byte_offset"],
                        sec["summary"],
                        json.dumps(sec["anchors"], ensure_ascii=False),
                        json.dumps(sec["tokens"], ensure_ascii=False),
                        blob,
                        model_tag,
                        dim,
                        pending,
                        now,
                    ),
                )
                sections_written += 1

            conn.execute(
                """
                INSERT INTO doc_files (workspace_key, rel_path, dept_id, mtime_ns, file_size, sha1, indexed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(workspace_key, rel_path) DO UPDATE SET
                    dept_id = excluded.dept_id,
                    mtime_ns = excluded.mtime_ns,
                    file_size = excluded.file_size,
                    sha1 = excluded.sha1,
                    indexed_at = excluded.indexed_at
                """,
                (ws_key, rel, dept_id, st.st_mtime_ns, st.st_size, sha1, now),
            )
            updated_files += 1

        synapse_count = (
            _rebuild_doc_synapses(conn)
            if (updated_files > 0 or deleted_files > 0 or force)
            else conn.execute("SELECT COUNT(*) FROM doc_synapses").fetchone()[0]
        )
        total_sec = conn.execute("SELECT COUNT(*) FROM doc_sections").fetchone()[0]

    return {
        "scope": scope,
        "scanned_files": len(rel_files),
        "updated_files": updated_files,
        "unchanged_files": unchanged_files,
        "deleted_files": deleted_files,
        "sections_written": sections_written,
        "total_sections": int(total_sec),
        "total_synapses": int(synapse_count),
    }


# ==============================================================================
# Module 4: Cortex B — Incremental Transcript Capture & Semantic Crystallization
# ==============================================================================

def _clean_transcript_text(raw: Any, max_chars: int = 280) -> str:
    if isinstance(raw, list):
        parts: List[str] = []
        for item in raw:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text") or ""))
        text = "\n".join(parts)
    elif isinstance(raw, str):
        text = raw
    else:
        return ""

    text = USER_REQ_WRAPPER_RE.sub("", text)
    text = CODE_FENCE_BLOCK_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip() + "…"
    return text


def _classify_transcript_step(obj: Dict[str, Any]) -> Tuple[str, str, bool]:
    """
    Classify a single JSONL step into `('user' | 'planner' | 'ignore', clean_text, has_tool_calls)`.
    Strictly strips tool outputs, system logs, and thinking traces.
    """
    step_type = str(obj.get("type") or "").upper()
    role = str(obj.get("role") or "").lower()

    if step_type in ("USER_INPUT", "CORTEX_STEP_TYPE_USER_INPUT") or (not step_type and role == "user"):
        # Skip tool_result user wrappers in Anthropic-style logs
        raw_content = obj.get("content")
        if isinstance(raw_content, list) and all(
            isinstance(x, dict) and x.get("type") != "text" for x in raw_content
        ):
            return "ignore", "", False
        return "user", _clean_transcript_text(raw_content, max_chars=220), False

    if step_type in ("PLANNER_RESPONSE", "CORTEX_STEP_TYPE_PLANNER_RESPONSE") or (
        not step_type and role == "assistant"
    ):
        tool_calls = obj.get("tool_calls")
        has_tools = bool(isinstance(tool_calls, list) and len(tool_calls) > 0)
        raw_content = obj.get("content")
        if isinstance(raw_content, list):
            if any(isinstance(x, dict) and x.get("type") == "tool_use" for x in raw_content):
                has_tools = True
        return "planner", _clean_transcript_text(raw_content, max_chars=300), has_tools

    return "ignore", "", False


def _is_trivial_turn(user_text: str, resp_text: str) -> bool:
    if not user_text or not resp_text:
        return True
    if len(user_text) < 2 and len(resp_text) < 15:
        return True
    if TRIVIAL_USER_RE.match(user_text):
        if len(resp_text) < 80 and not SUBSTANTIVE_DECISION_RE.search(resp_text):
            return True
    return False


def _match_ws_rel_to_neuron_entry(rel_path: str, pattern: str, fanout: int = 1) -> bool:
    rel = (rel_path or "").replace("\\", "/").strip().lstrip("./")
    raw_pat = (pattern or "").replace("\\", "/").strip().lstrip("./")
    if not rel or not raw_pat:
        return False
    is_dir_pat = raw_pat.endswith("/")
    pat = raw_pat.rstrip("/")
    if not pat:
        return False
    if rel == pat or rel.startswith(pat + "/"):
        return True
    if not is_dir_pat and "/" in pat and ("/" + rel).endswith("/" + pat):
        return True
    if "/" not in rel and fanout == 1 and pat.endswith("/" + rel):
        return True
    mirror_prefix = "installer/payload/skills/three-tier-memory/scripts/"
    if pat.startswith(mirror_prefix):
        sname = pat[len(mirror_prefix):]
        if "/" not in sname and rel == f"tools/{sname}":
            return True
    elif pat.startswith("tools/"):
        sname = pat[len("tools/"):]
        if "/" not in sname and rel == f"{mirror_prefix}{sname}":
            return True
    return False


def _infer_workspace_neuron_anchors(
    workspace: str,
    touched_paths: Optional[Sequence[str]] = None,
) -> List[Dict[str, str]]:
    """
    Read `<workspace>/docs/PROJECT_NEURONS.json` (if present) and map `touched_paths`
    (or up to 20 current Git dirty files when `touched_paths is None`) against each
    neuron's `owned_files` / `source_files` into `[{"key": "neuron:NEURON_X", "label": "NEURON_X"}]`.
    """
    if not workspace:
        return []
    try:
        ws_root = _norm_project_root(workspace)
        neurons_file = os.path.join(ws_root, "docs", "PROJECT_NEURONS.json")
        if not os.path.isfile(neurons_file):
            return []
        with open(neurons_file, "r", encoding="utf-8", errors="replace") as f:
            graph = json.load(f)
        if not isinstance(graph, dict):
            return []
        neurons = graph.get("neurons", {})
        if not isinstance(neurons, dict) or not neurons:
            return []

        cand_paths: List[str] = []
        seen_p: Set[str] = set()

        def _push_path(raw_p: str) -> None:
            if len(cand_paths) >= 20:
                return
            p_clean = (raw_p or "").strip().strip('"').strip("`")
            if not p_clean:
                return
            if os.path.isabs(p_clean):
                try:
                    p_clean = os.path.relpath(p_clean, ws_root)
                except ValueError:
                    pass
            rel = p_clean.replace("\\", "/").lstrip("./")
            padded = f"/{rel}/"
            if (
                not rel
                or rel.startswith("../")
                or "/.memory_cache/" in padded
                or "/__pycache__/" in padded
                or "/.git/" in padded
                or rel.endswith((".pyc", ".pyo", ".tmp"))
            ):
                return
            if rel not in seen_p:
                seen_p.add(rel)
                cand_paths.append(rel)

        if touched_paths is not None:
            for tp in touched_paths:
                _push_path(str(tp))
        else:
            st_proc = subprocess.run(
                ["git", "status", "--porcelain", "-uall"],
                cwd=ws_root,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2.0,
            )
            if st_proc.returncode == 0:
                for raw_ln in st_proc.stdout.splitlines():
                    if len(raw_ln) < 4:
                        continue
                    part = raw_ln[3:].strip()
                    if " -> " in part:
                        part = part.split(" -> ", 1)[1].strip()
                    _push_path(part)
                    if len(cand_paths) >= 20:
                        break

        if not cand_paths:
            return []

        basename_fanout: Dict[str, int] = {}
        for ninfo in neurons.values():
            if not isinstance(ninfo, dict):
                continue
            pats = list(ninfo.get("owned_files") or []) + list(ninfo.get("source_files") or [])
            seen_b: Set[str] = set()
            for pat in pats:
                bn = os.path.basename(str(pat).replace("\\", "/").rstrip("/"))
                if bn and bn not in seen_b:
                    seen_b.add(bn)
                    basename_fanout[bn] = basename_fanout.get(bn, 0) + 1

        out_anchors: List[Dict[str, str]] = []
        seen_nids: Set[str] = set()
        for nid, ninfo in neurons.items():
            if not isinstance(ninfo, dict):
                continue
            pats = list(ninfo.get("owned_files") or []) + list(ninfo.get("source_files") or [])
            if not pats:
                continue
            for rel_p in cand_paths:
                bn = os.path.basename(rel_p)
                fanout = basename_fanout.get(bn, 1)
                if any(_match_ws_rel_to_neuron_entry(rel_p, str(pat), fanout=fanout) for pat in pats):
                    nid_str = str(nid).strip()
                    if nid_str and nid_str not in seen_nids:
                        seen_nids.add(nid_str)
                        out_anchors.append({"key": f"neuron:{nid_str}", "label": nid_str})
                    break
        return out_anchors
    except Exception:
        return []


_RELAY_PATH_MENTION_RE = re.compile(
    r"(?:[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]+\.(?:py|js|ts|tsx|jsx|mjs|cjs|rb|go|rs|java|cs|cpp|c|h|hpp|json|sql|sh|ps1|html|css|md)"
    r"|\b[A-Za-z0-9_-]+\.(?:py|js|ts|tsx|jsx|mjs|cjs|rb|go|rs|java|cs|cpp|c|h|hpp|sql|sh|ps1)\b"
)
_RELAY_SYM_BACKTICK_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_]{2,})(?:\([^`\n]*\))?`")
_RELAY_NEURON_ID_RE = re.compile(r"\b(NEURON_[A-Z0-9_]{2,})\b")


def _merge_anchor_lists(*anchor_groups: Sequence[Dict[str, str]]) -> List[Dict[str, str]]:
    merged: List[Dict[str, str]] = []
    seen_keys: Set[str] = set()
    for grp in anchor_groups:
        for anc in grp:
            if not isinstance(anc, dict):
                continue
            k = str(anc.get("key") or "").strip()
            lbl = str(anc.get("label") or k).strip()
            if k and k not in seen_keys:
                seen_keys.add(k)
                merged.append({"key": k, "label": lbl})
    return merged


def ingest_transcript_incremental(
    project_root: Optional[str],
    conversation_id: str,
    transcript_path: str,
    allow_remote_embed: bool = False,
    adapter: Optional[EmbeddingAdapter] = None,
) -> Dict[str, Any]:
    """
    Incrementally ingest new JSONL turns from `transcript_path` via `session_cursors(conversation_id, last_byte_offset)`.
    Packs adjacent `(USER_INPUT + final PLANNER_RESPONSE)` into inseparable micro-episodic cards.
    `Stop` hook passes `allow_remote_embed=False` to guarantee < 60ms pure-local commit.
    """
    scope = resolve_right_brain_scope(project_root)
    cid = (conversation_id or "").strip() or "unknown"
    t_path = os.path.abspath(os.path.expanduser(transcript_path))
    if not os.path.isfile(t_path):
        return {"ingested": 0, "skipped_noise": 0, "new_offset": 0, "compacted_episodic": 0, "scope": scope}

    embedder = adapter or EmbeddingAdapter()
    now = time.time()
    ingested = 0
    skipped_noise = 0

    with _open_db(scope["db_path"]) as conn:
        cur_row = conn.execute(
            "SELECT last_byte_offset, pending_user_json FROM session_cursors WHERE conversation_id = ?",
            (cid,),
        ).fetchone()
        last_offset = int(cur_row["last_byte_offset"]) if cur_row else 0
        pending_state: Optional[Dict[str, Any]] = None
        if cur_row and cur_row["pending_user_json"]:
            try:
                loaded_p = json.loads(cur_row["pending_user_json"])
                if isinstance(loaded_p, dict):
                    pending_state = loaded_p
            except json.JSONDecodeError:
                pending_state = None

        file_size = os.path.getsize(t_path)
        if file_size < last_offset:
            last_offset = 0
            pending_state = None

        if file_size == last_offset:
            return {"ingested": 0, "skipped_noise": 0, "new_offset": last_offset, "compacted_episodic": 0, "scope": scope}

        with open(t_path, "rb") as f:
            f.seek(last_offset)
            chunk = f.read()

        raw_lines = chunk.splitlines(keepends=True)
        consumed_bytes = 0
        turns_to_commit: List[Tuple[int, str, str]] = []  # (turn_offset, user_text, resp_text)

        def _flush_pending(st: Optional[Dict[str, Any]]) -> None:
            if not st:
                return
            u_txt = str(st.get("user") or "").strip()
            r_txt = str(st.get("final_resp") or st.get("fallback_resp") or "").strip()
            t_off = int(st.get("offset") or 0)
            if u_txt and r_txt:
                turns_to_commit.append((t_off, u_txt, r_txt))

        for raw_ln in raw_lines:
            is_newline_terminated = raw_ln.endswith((b"\n", b"\r"))
            stripped = raw_ln.strip()
            if not stripped:
                consumed_bytes += len(raw_ln)
                continue
            try:
                obj = json.loads(stripped.decode("utf-8", errors="replace"))
            except json.JSONDecodeError:
                if not is_newline_terminated:
                    # Incomplete trailing line still being flushed by writer; hold offset
                    break
                consumed_bytes += len(raw_ln)
                continue

            line_start_offset = last_offset + consumed_bytes
            consumed_bytes += len(raw_ln)
            if not isinstance(obj, dict):
                continue

            kind, clean_txt, has_tools = _classify_transcript_step(obj)
            if kind == "user" and clean_txt:
                _flush_pending(pending_state)
                pending_state = {
                    "offset": line_start_offset,
                    "user": clean_txt,
                    "final_resp": "",
                    "fallback_resp": "",
                }
            elif kind == "planner" and pending_state is not None and clean_txt:
                if not has_tools:
                    pending_state["final_resp"] = clean_txt
                else:
                    pending_state["fallback_resp"] = clean_txt

        # If pending_state already has a planner conclusion at EOF, flush it immediately
        if pending_state and (pending_state.get("final_resp") or pending_state.get("fallback_resp")):
            _flush_pending(pending_state)
            pending_state = None

        ws_dirty_neuron_anchors = (
            _infer_workspace_neuron_anchors(scope["project_root"], None) if turns_to_commit else []
        )

        for turn_off, u_txt, r_txt in turns_to_commit:
            if _is_trivial_turn(u_txt, r_txt):
                skipped_noise += 1
                continue

            title_snippet = u_txt[:46].rstrip() + ("…" if len(u_txt) > 46 else "")
            title = f"[情景] {title_snippet}"
            card_summary = f"【语境诉求】{u_txt}\n【核心结论】{r_txt}"
            dedup_hash = hashlib.sha1(
                f"{cid}:{turn_off}:{u_txt}:{r_txt}".encode("utf-8", errors="replace")
            ).hexdigest()

            mentioned_paths = [m.group(0) for m in _RELAY_PATH_MENTION_RE.finditer(card_summary)][:12]
            turn_path_neurons = (
                _infer_workspace_neuron_anchors(scope["project_root"], mentioned_paths)
                if mentioned_paths
                else []
            )
            direct_nid_anchors = [
                {"key": f"neuron:{m.group(1)}", "label": m.group(1)}
                for m in _RELAY_NEURON_ID_RE.finditer(card_summary)
            ]
            anchors = _merge_anchor_lists(
                extract_business_anchors(card_summary),
                turn_path_neurons,
                direct_nid_anchors,
                ws_dirty_neuron_anchors,
            )
            tokens = tokenize_right_brain(f"{title}\n{card_summary}", is_query=False)
            seen_tok = set(tokens)
            for anc in anchors:
                if anc["key"].startswith("neuron:"):
                    for extra_t in (anc["label"].lower(), anc["key"].lower()):
                        if extra_t and extra_t not in seen_tok:
                            seen_tok.add(extra_t)
                            tokens.append(extra_t)

            blob, model_tag, dim, pending, _ = embedder.embed_text(
                card_summary, allow_remote=allow_remote_embed
            )

            prev_recent = conn.execute(
                """
                SELECT id FROM memory_nodes
                WHERE workspace_key = ?
                  AND dept_id = ?
                  AND superseded_by IS NULL
                  AND created_at >= ?
                  AND (node_kind = 'episodic' OR tags_json LIKE '%"relay_checkpoint"%')
                ORDER BY created_at DESC, id DESC
                LIMIT 1
                """,
                (scope["workspace_key"], scope["dept_id"], now - 43200.0),
            ).fetchone()

            cur = conn.execute(
                """
                INSERT OR IGNORE INTO memory_nodes (
                    node_kind, dept_id, workspace_key, conversation_id, title, summary,
                    tags_json, anchors_json, tokens_json, dedup_hash, superseded_by,
                    embed_vec, embed_model, embed_dim, embed_pending, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, '[]', ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "episodic",
                    scope["dept_id"],
                    scope["workspace_key"],
                    cid,
                    title,
                    card_summary,
                    json.dumps(anchors, ensure_ascii=False),
                    json.dumps(tokens, ensure_ascii=False),
                    dedup_hash,
                    blob,
                    model_tag,
                    dim,
                    pending,
                    now,
                    now,
                ),
            )
            if cur.rowcount > 0:
                ingested += 1
                new_ep_id = int(cur.lastrowid)
                if prev_recent and int(prev_recent["id"]) != new_ep_id:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                        VALUES (?, ?, 'related', 0.78, ?)
                        """,
                        (new_ep_id, int(prev_recent["id"]), now),
                    )

        new_offset = last_offset + consumed_bytes
        pending_json = json.dumps(pending_state, ensure_ascii=False) if pending_state else ""
        conn.execute(
            """
            INSERT INTO session_cursors (conversation_id, transcript_path, last_byte_offset, pending_user_json, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(conversation_id) DO UPDATE SET
                transcript_path = excluded.transcript_path,
                last_byte_offset = excluded.last_byte_offset,
                pending_user_json = excluded.pending_user_json,
                updated_at = excluded.updated_at
            """,
            (cid, t_path, new_offset, pending_json, now),
        )

        compacted_episodic = 0
        if ingested > 0:
            active_ep_cnt = int(
                conn.execute(
                    """
                    SELECT COUNT(*) FROM memory_nodes
                    WHERE node_kind = 'episodic'
                      AND superseded_by IS NULL
                      AND workspace_key = ?
                      AND dept_id = ?
                    """,
                    (scope["workspace_key"], scope["dept_id"]),
                ).fetchone()[0]
            )
            if active_ep_cnt > int(EPISODIC_AUTO_COMPACT_TRIGGER):
                cmp_res = _compact_episodic_in_conn(
                    conn,
                    workspace_key=scope["workspace_key"],
                    dept_id=scope["dept_id"],
                    now_ts=now,
                )
                compacted_episodic = int(cmp_res.get("archived", 0))

    return {
        "ingested": ingested,
        "skipped_noise": skipped_noise,
        "new_offset": new_offset,
        "compacted_episodic": compacted_episodic,
        "scope": scope,
    }


def record_relay_checkpoint(
    workspace: str,
    relay_markdown: str,
    conversation_id: str = "",
    hop_index: int = 0,
    allow_remote_embed: bool = False,
) -> Dict[str, Any]:
    """
    Idempotently crystallize a `SESSION_RELAY.md` handoff slice (HTML comments stripped,
    clamped <= 1,600 chars) into `right_brain.db` `memory_nodes`:
      - SHA1 deduplicated by content so repeated Stop/SessionStart hooks never duplicate;
      - Extracts touched file paths, function symbols, and in-flight sensitized neurons into
        `anchors` (`neuron:...`, `relay:checkpoint`) and `tags` (`relay_checkpoint`, `hop:<N>`);
      - Links `memory_edges(edge_type='related', weight=0.90)` to the prior `relay_checkpoint`;
      - Rolling active governance: retains only the 3 latest active `relay_checkpoint`s per
        workspace while tagging older ones `"relay_archived"` to prevent 30-hop recall bloat.
    """
    scope = resolve_right_brain_scope(workspace)
    raw_md = str(relay_markdown or "")
    no_comments = re.sub(r"<!--[\s\S]*?-->", "", raw_md)
    cleaned = re.sub(r"\n{3,}", "\n\n", no_comments).strip()
    if not cleaned:
        return {
            "recorded": False,
            "deduplicated": False,
            "node_id": 0,
            "scope": scope,
            "anchors": [],
            "tags": [],
        }

    if len(cleaned) > 1600:
        cleaned = cleaned[:1597].rstrip() + "…"

    hop_num = max(0, int(hop_index or 0))
    cid = (conversation_id or "").strip()
    dedup_hash = hashlib.sha1(
        f"relay_checkpoint:{scope['workspace_key']}:{cleaned}".encode("utf-8", errors="replace")
    ).hexdigest()

    mentioned_files: List[str] = []
    for m_fp in _RELAY_PATH_MENTION_RE.finditer(cleaned):
        fp = m_fp.group(0).replace("\\", "/").lstrip("./")
        if fp and fp not in mentioned_files:
            mentioned_files.append(fp)
        if len(mentioned_files) >= 16:
            break

    mentioned_syms: List[str] = []
    for m_sym in _RELAY_SYM_BACKTICK_RE.finditer(cleaned):
        sym = m_sym.group(1).strip()
        if sym and not sym.isupper() and sym not in mentioned_syms:
            mentioned_syms.append(sym)
        if len(mentioned_syms) >= 12:
            break

    direct_neuron_anchors = [
        {"key": f"neuron:{m_n.group(1)}", "label": m_n.group(1)}
        for m_n in _RELAY_NEURON_ID_RE.finditer(cleaned)
    ]
    path_neuron_anchors = (
        _infer_workspace_neuron_anchors(scope["project_root"], mentioned_files)
        if mentioned_files
        else []
    )
    dirty_neuron_anchors = _infer_workspace_neuron_anchors(scope["project_root"], None)

    file_anchors = [{"key": f"file:{fp}", "label": fp} for fp in mentioned_files[:8]]
    sym_anchors = [{"key": f"sym:{sym}", "label": sym} for sym in mentioned_syms[:8]]

    anchors = _merge_anchor_lists(
        [{"key": "relay:checkpoint", "label": "跨窗接力检查点"}],
        direct_neuron_anchors,
        path_neuron_anchors,
        dirty_neuron_anchors,
        file_anchors,
        sym_anchors,
        extract_business_anchors(cleaned),
    )

    neuron_tags = [a["key"] for a in anchors if a["key"].startswith("neuron:")]
    tags = ["relay_checkpoint", f"hop:{hop_num}"] + neuron_tags

    first_heading = next(
        (re.sub(r"^[#>*\-\s]+", "", ln).strip() for ln in cleaned.splitlines() if ln.strip()),
        "跨窗断点交接",
    )
    hop_badge = f"[接力检查点·Hop{hop_num}]" if hop_num > 0 else "[接力检查点]"
    title = f"{hop_badge} {first_heading[:46].rstrip()}"

    full_text = f"{title}\n{' '.join(tags)}\n{cleaned}"
    tokens = tokenize_right_brain(full_text, is_query=False)
    seen_tok = set(tokens)
    for extra in (
        [a["label"].lower() for a in anchors if a["key"].startswith(("neuron:", "sym:", "file:"))]
        + [t.lower() for t in neuron_tags]
    ):
        if extra and extra not in seen_tok:
            seen_tok.add(extra)
            tokens.append(extra)

    embedder = EmbeddingAdapter()
    blob, model_tag, dim, pending, _ = embedder.embed_text(full_text, allow_remote=allow_remote_embed)
    now = time.time()

    with _open_db(scope["db_path"]) as conn:
        existing = conn.execute(
            "SELECT id, tags_json, anchors_json FROM memory_nodes WHERE dedup_hash = ?",
            (dedup_hash,),
        ).fetchone()
        if existing:
            return {
                "recorded": False,
                "deduplicated": True,
                "node_id": int(existing["id"]),
                "dedup_hash": dedup_hash,
                "scope": scope,
                "anchors": anchors,
                "tags": tags,
            }

        prior_relays = conn.execute(
            """
            SELECT id, tags_json FROM memory_nodes
            WHERE workspace_key = ?
              AND dept_id = ?
              AND superseded_by IS NULL
              AND tags_json LIKE '%"relay_checkpoint"%'
            ORDER BY created_at DESC, id DESC
            """,
            (scope["workspace_key"], scope["dept_id"]),
        ).fetchall()

        cur = conn.execute(
            """
            INSERT INTO memory_nodes (
                node_kind, dept_id, workspace_key, conversation_id, title, summary,
                tags_json, anchors_json, tokens_json, dedup_hash, superseded_by,
                embed_vec, embed_model, embed_dim, embed_pending, created_at, updated_at
            ) VALUES ('semantic', ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?)
            """,
            (
                scope["dept_id"],
                scope["workspace_key"],
                cid,
                title,
                cleaned,
                json.dumps(tags, ensure_ascii=False),
                json.dumps(anchors, ensure_ascii=False),
                json.dumps(tokens, ensure_ascii=False),
                dedup_hash,
                blob,
                model_tag,
                dim,
                pending,
                now,
                now,
            ),
        )
        new_id = int(cur.lastrowid)

        linked_prev_id = 0
        if prior_relays:
            linked_prev_id = int(prior_relays[0]["id"])
            if linked_prev_id != new_id:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                    VALUES (?, ?, 'related', 0.90, ?)
                    """,
                    (new_id, linked_prev_id, now),
                )

        # Keep only the 3 latest `relay_checkpoint`s active (`new_id` + `prior_relays[:2]`);
        # fold older ones via `"relay_archived"` tag + `superseded_by = new_id` + `embed_pending = 0`
        # so 30-hop sessions never flood active recall or burn embedding quota.
        archived_ids: List[int] = []
        folded_seen: Set[int] = set()
        for old_row in prior_relays[2:]:
            old_rid = int(old_row["id"])
            if old_rid == new_id or old_rid in folded_seen:
                continue
            folded_seen.add(old_rid)
            try:
                old_tags = json.loads(old_row["tags_json"] or "[]")
                if not isinstance(old_tags, list):
                    old_tags = []
            except json.JSONDecodeError:
                old_tags = []
            if "relay_archived" not in old_tags:
                old_tags.append("relay_archived")
            upd = conn.execute(
                """
                UPDATE memory_nodes
                SET tags_json = ?, superseded_by = ?, embed_pending = 0, updated_at = ?
                WHERE id = ? AND superseded_by IS NULL
                """,
                (json.dumps(old_tags, ensure_ascii=False), new_id, now, old_rid),
            )
            if upd.rowcount > 0:
                archived_ids.append(old_rid)

        # Sweep any pre-v3.1.0 checkpoints that already carried `"relay_archived"` with `superseded_by IS NULL`
        for old_row in prior_relays[:2]:
            old_rid = int(old_row["id"])
            if old_rid == new_id or old_rid in folded_seen:
                continue
            try:
                old_tags = json.loads(old_row["tags_json"] or "[]")
                if not isinstance(old_tags, list):
                    old_tags = []
            except json.JSONDecodeError:
                old_tags = []
            if "relay_archived" in old_tags:
                folded_seen.add(old_rid)
                upd = conn.execute(
                    """
                    UPDATE memory_nodes
                    SET superseded_by = ?, embed_pending = 0, updated_at = ?
                    WHERE id = ? AND superseded_by IS NULL
                    """,
                    (new_id, now, old_rid),
                )
                if upd.rowcount > 0:
                    archived_ids.append(old_rid)

    return {
        "recorded": True,
        "deduplicated": False,
        "node_id": new_id,
        "linked_prev_id": linked_prev_id,
        "archived_ids": archived_ids,
        "dedup_hash": dedup_hash,
        "scope": scope,
        "anchors": anchors,
        "tags": tags,
    }


def _collapse_dept_relays_in_conn(
    conn: sqlite3.Connection,
    workspace_key: str,
    dept_id: str,
    superseded_by_id: int,
    now_ts: float,
    *,
    federated: bool = False,
) -> int:
    """
    Fold all active in-flight `relay_checkpoint` nodes belonging to `(workspace_key, dept_id)`
    (or same `dept_id` in a federated DB) into `superseded_by = superseded_by_id`,
    clearing `embed_pending = 0` and idempotently appending `"relay_collapsed"` tag.
    Returns the number of folded checkpoints.
    """
    if federated or not (workspace_key or "").strip():
        rows = conn.execute(
            """
            SELECT id, tags_json FROM memory_nodes
            WHERE dept_id = ?
              AND id != ?
              AND superseded_by IS NULL
              AND tags_json LIKE '%"relay_checkpoint"%'
            """,
            (dept_id, int(superseded_by_id)),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT id, tags_json FROM memory_nodes
            WHERE workspace_key = ?
              AND dept_id = ?
              AND id != ?
              AND superseded_by IS NULL
              AND tags_json LIKE '%"relay_checkpoint"%'
            """,
            (workspace_key, dept_id, int(superseded_by_id)),
        ).fetchall()

    collapsed = 0
    for row in rows:
        rid = int(row["id"])
        try:
            old_tags = json.loads(row["tags_json"] or "[]")
            if not isinstance(old_tags, list):
                old_tags = []
        except json.JSONDecodeError:
            old_tags = []
        if "relay_checkpoint" not in old_tags:
            continue
        if "relay_collapsed" not in old_tags:
            old_tags.append("relay_collapsed")
        upd = conn.execute(
            """
            UPDATE memory_nodes
            SET tags_json = ?, superseded_by = ?, embed_pending = 0, updated_at = ?
            WHERE id = ? AND superseded_by IS NULL
            """,
            (json.dumps(old_tags, ensure_ascii=False), int(superseded_by_id), float(now_ts), rid),
        )
        if upd.rowcount > 0:
            collapsed += 1
    return collapsed


def memorize_node(
    project_root: Optional[str],
    title: str,
    summary: str,
    tags: Optional[Sequence[str]] = None,
    dept_id: str = "",
    supersedes_ids: Optional[Sequence[int]] = None,
    related_ids: Optional[Sequence[int]] = None,
    allow_remote_embed: bool = True,
    adapter: Optional[EmbeddingAdapter] = None,
    created_at: Optional[float] = None,
    collapse_relays: bool = False,
    broadcast: bool = False,
    slot: str = "",
) -> Dict[str, Any]:
    """
    Write a high-weight `node_kind='semantic'` long-term semantic crystallization node.
    If `supersedes_ids` is given, marks obsolete nodes `superseded_by = new_id` and records
    `'supersedes'` lineage edges in `memory_edges`.
    If `collapse_relays=True`, folds all active in-flight `relay_checkpoint` nodes for the
    department into `superseded_by = new_id` with `embed_pending = 0`.
    If `broadcast=True`, publishes a federated `hub_broadcast` pinned status slot (hub/mesh only;
    strictly forbidden for `spoke` role) and auto-supersedes prior active broadcasts in the same slot.
    """
    scope = resolve_right_brain_scope(project_root)
    scope_role = str(scope.get("role") or ("mesh" if scope["federated"] else "local"))
    is_spoke = bool(scope["federated"] and scope_role == "spoke")
    effective_dept = (dept_id or "").strip() or scope["dept_id"]
    clean_title = (title or "").strip()
    clean_summary = (summary or "").strip()
    if not clean_title or not clean_summary:
        raise ValueError("memorize_node requires non-empty title and summary")

    tag_list = [str(t).strip() for t in (tags or []) if str(t).strip()]
    is_broadcast = bool(broadcast)
    has_broadcast_tag = any(t.lower() == "hub_broadcast" for t in tag_list)

    # Hard permission wall: `spoke` role is strictly forbidden from publishing `hub_broadcast`
    if scope["federated"] and (is_broadcast or has_broadcast_tag) and scope_role not in ("hub", "mesh"):
        raise PermissionError(
            f"spoke role is forbidden from publishing hub_broadcast (dept={scope['dept_id']}, role={scope_role})"
        )

    slot_key = ""
    if is_broadcast:
        raw_slot = (slot or "").strip()
        if raw_slot:
            try:
                slot_key = _sanitize_scope_id(raw_slot)
            except ValueError as exc:
                raise ValueError(f"Invalid broadcast slot: {slot!r}") from exc
        else:
            slot_key = "default"
        if "hub_broadcast" not in tag_list:
            tag_list.append("hub_broadcast")
        slot_tag = f"slot:{slot_key}"
        if slot_tag not in tag_list:
            tag_list.append(slot_tag)

    full_text = f"{clean_title}\n{' '.join(tag_list)}\n{clean_summary}"
    anchors = extract_business_anchors(full_text)
    tokens = tokenize_right_brain(full_text, is_query=False)

    embedder = adapter or EmbeddingAdapter()
    blob, model_tag, dim, pending, _ = embedder.embed_text(full_text, allow_remote=allow_remote_embed)
    now = float(created_at) if created_at is not None else time.time()

    sup_ids = [int(x) for x in (supersedes_ids or []) if str(x).strip()]
    rel_ids = [int(x) for x in (related_ids or []) if str(x).strip()]

    with _open_db(scope["db_path"]) as conn:
        cur = conn.execute(
            """
            INSERT INTO memory_nodes (
                node_kind, dept_id, workspace_key, conversation_id, title, summary,
                tags_json, anchors_json, tokens_json, dedup_hash, superseded_by,
                embed_vec, embed_model, embed_dim, embed_pending, created_at, updated_at
            ) VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, ?, ?, ?)
            """,
            (
                "semantic",
                effective_dept,
                scope["workspace_key"],
                clean_title,
                clean_summary,
                json.dumps(tag_list, ensure_ascii=False),
                json.dumps(anchors, ensure_ascii=False),
                json.dumps(tokens, ensure_ascii=False),
                blob,
                model_tag,
                dim,
                pending,
                now,
                now,
            ),
        )
        new_id = int(cur.lastrowid)

        actual_superseded: List[int] = []
        for old_id in sup_ids:
            if old_id == new_id:
                continue
            upd = conn.execute(
                "UPDATE memory_nodes SET superseded_by = ?, updated_at = ? WHERE id = ?",
                (new_id, now, old_id),
            )
            if upd.rowcount > 0:
                actual_superseded.append(old_id)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                    VALUES (?, ?, 'supersedes', 1.0, ?)
                    """,
                    (new_id, old_id, now),
                )

        actual_related: List[int] = []
        for rid in rel_ids:
            if rid == new_id:
                continue
            exists = conn.execute("SELECT 1 FROM memory_nodes WHERE id = ?", (rid,)).fetchone()
            if exists:
                actual_related.append(rid)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                    VALUES (?, ?, 'related', 0.85, ?)
                    """,
                    (new_id, rid, now),
                )
                conn.execute(
                    """
                    INSERT OR REPLACE INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                    VALUES (?, ?, 'related', 0.85, ?)
                    """,
                    (rid, new_id, now),
                )

        collapsed_relays = 0
        if collapse_relays:
            collapse_dept = scope["dept_id"] if is_spoke else effective_dept
            collapsed_relays = _collapse_dept_relays_in_conn(
                conn,
                scope["workspace_key"],
                collapse_dept,
                new_id,
                now,
                federated=bool(scope["federated"]),
            )

        superseded_broadcasts = 0
        if is_broadcast:
            slot_tag = f"slot:{slot_key}"
            prior_bcasts = conn.execute(
                """
                SELECT id, tags_json FROM memory_nodes
                WHERE id != ?
                  AND superseded_by IS NULL
                  AND tags_json LIKE '%"hub_broadcast"%'
                """,
                (new_id,),
            ).fetchall()
            for old_b in prior_bcasts:
                old_bid = int(old_b["id"])
                try:
                    old_btags = json.loads(old_b["tags_json"] or "[]")
                    if not isinstance(old_btags, list):
                        old_btags = []
                except json.JSONDecodeError:
                    old_btags = []
                if "hub_broadcast" in old_btags and slot_tag in old_btags:
                    upd_b = conn.execute(
                        """
                        UPDATE memory_nodes
                        SET superseded_by = ?, embed_pending = 0, updated_at = ?
                        WHERE id = ? AND superseded_by IS NULL
                        """,
                        (new_id, now, old_bid),
                    )
                    if upd_b.rowcount > 0:
                        superseded_broadcasts += 1

    return {
        "node_id": new_id,
        "node_kind": "semantic",
        "dept_id": effective_dept,
        "superseded_ids": actual_superseded,
        "related_ids": actual_related,
        "collapsed_relays": collapsed_relays,
        "broadcast": is_broadcast,
        "slot": slot_key,
        "superseded_broadcasts": superseded_broadcasts,
        "embed_model": model_tag,
        "embed_pending": pending,
        "scope": scope,
    }


_PROTECTED_EPISODIC_TAGS: Set[str] = {"pinned", "protected", "relay_checkpoint"}


def _compact_episodic_in_conn(
    conn: sqlite3.Connection,
    workspace_key: Optional[str] = None,
    dept_id: Optional[str] = None,
    max_age_days: Optional[float] = None,
    keep_recent: Optional[int] = None,
    max_active: Optional[int] = None,
    clear_vectors: bool = True,
    dry_run: bool = False,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Cold-archive aged or over-capacity active episodic nodes within an open transaction.
    Uses `node_kind = 'episodic_archived'` (zero schema migration) and optionally clears
    heavy `embed_vec` BLOBs so archived cards neither bloat recall nor trigger backfill.
    """
    eff_max_age_days = float(EPISODIC_ARCHIVE_DAYS if max_age_days is None else max_age_days)
    eff_keep_recent = max(0, int(EPISODIC_KEEP_RECENT if keep_recent is None else keep_recent))
    eff_max_active = max(0, int(EPISODIC_MAX_ACTIVE if max_active is None else max_active))
    cap_limit = max(eff_keep_recent, eff_max_active)
    now = float(now_ts) if now_ts is not None else time.time()
    cutoff_ts = now - max(0.0, eff_max_age_days) * 86400.0

    where_clauses = ["node_kind = 'episodic'", "superseded_by IS NULL"]
    params: List[Any] = []
    if workspace_key is not None and str(workspace_key).strip() != "":
        where_clauses.append("workspace_key = ?")
        params.append(str(workspace_key))
    if dept_id is not None and str(dept_id).strip() != "":
        where_clauses.append("dept_id = ?")
        params.append(str(dept_id))

    rows = conn.execute(
        f"""
        SELECT id, workspace_key, dept_id, tags_json,
               COALESCE(updated_at, created_at) AS eff_ts,
               COALESCE(LENGTH(embed_vec), 0) AS embed_bytes
        FROM memory_nodes
        WHERE {' AND '.join(where_clauses)}
        ORDER BY workspace_key ASC, dept_id ASC, COALESCE(updated_at, created_at) DESC, id DESC
        """,
        tuple(params),
    ).fetchall()

    total_scanned = len(rows)
    if total_scanned == 0:
        return {
            "scanned": 0,
            "candidates": 0,
            "archived": 0,
            "archived_by_age": 0,
            "archived_by_cap": 0,
            "protected": 0,
            "remaining_active": 0,
            "freed_embed_bytes": 0,
            "estimated_freed_embed_bytes": 0,
            "clear_vectors": bool(clear_vectors),
            "dry_run": bool(dry_run),
            "candidate_ids": [],
        }

    strong_synapse_ids: Set[int] = set()
    for er in conn.execute(
        "SELECT src_node_id, dst_node_id FROM memory_edges WHERE weight >= 0.85"
    ).fetchall():
        strong_synapse_ids.add(int(er[0]))
        strong_synapse_ids.add(int(er[1]))

    groups: Dict[Tuple[str, str], List[Any]] = {}
    for r in rows:
        gk = (str(r["workspace_key"] or ""), str(r["dept_id"] or "local"))
        groups.setdefault(gk, []).append(r)

    to_archive: List[Tuple[int, List[str], int]] = []
    archived_by_age = 0
    archived_by_cap = 0
    protected_count = 0

    for _gk, g_rows in groups.items():
        for rank, r in enumerate(g_rows):
            nid = int(r["id"])
            try:
                raw_tags = json.loads(r["tags_json"] or "[]")
                tag_list = [str(x) for x in raw_tags] if isinstance(raw_tags, list) else []
            except json.JSONDecodeError:
                tag_list = []

            has_protected_tag = any(
                t.strip().lower() in _PROTECTED_EPISODIC_TAGS for t in tag_list
            )
            is_protected = (
                rank < eff_keep_recent
                or has_protected_tag
                or (nid in strong_synapse_ids)
            )
            if is_protected:
                protected_count += 1
                continue

            eff_ts = float(r["eff_ts"] if r["eff_ts"] is not None else 0.0)
            is_aged = eff_ts <= cutoff_ts
            is_overflow = rank >= cap_limit
            if is_aged or is_overflow:
                if is_aged:
                    archived_by_age += 1
                else:
                    archived_by_cap += 1
                to_archive.append((nid, tag_list, int(r["embed_bytes"] or 0)))

    estimated_freed = sum(eb for _, _, eb in to_archive) if clear_vectors else 0

    if not dry_run and to_archive:
        for nid, tag_list, _eb in to_archive:
            new_tags = list(tag_list)
            if "episodic_archived" not in new_tags:
                new_tags.append("episodic_archived")
            new_tags_json = json.dumps(new_tags, ensure_ascii=False)
            if clear_vectors:
                conn.execute(
                    """
                    UPDATE memory_nodes
                    SET node_kind = 'episodic_archived',
                        tags_json = ?,
                        embed_vec = NULL,
                        embed_dim = 0,
                        embed_model = '',
                        embed_pending = 0
                    WHERE id = ?
                    """,
                    (new_tags_json, nid),
                )
            else:
                conn.execute(
                    """
                    UPDATE memory_nodes
                    SET node_kind = 'episodic_archived',
                        tags_json = ?
                    WHERE id = ?
                    """,
                    (new_tags_json, nid),
                )

    archived_cnt = 0 if dry_run else len(to_archive)
    return {
        "scanned": total_scanned,
        "candidates": len(to_archive),
        "archived": archived_cnt,
        "archived_by_age": archived_by_age,
        "archived_by_cap": archived_by_cap,
        "protected": protected_count,
        "remaining_active": total_scanned - archived_cnt,
        "freed_embed_bytes": 0 if dry_run else estimated_freed,
        "estimated_freed_embed_bytes": estimated_freed,
        "clear_vectors": bool(clear_vectors),
        "dry_run": bool(dry_run),
        "candidate_ids": [item[0] for item in to_archive],
    }


def compact_episodic_nodes(
    project_root: Optional[str] = None,
    dept_id: Optional[str] = None,
    all_depts: bool = False,
    max_age_days: Optional[float] = None,
    keep_recent: Optional[int] = None,
    max_active: Optional[int] = None,
    clear_vectors: bool = True,
    dry_run: bool = False,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Public entrypoint to cold-archive aged or over-capacity episodic memory nodes."""
    scope = resolve_right_brain_scope(project_root)
    scope_role = str(scope.get("role") or ("mesh" if scope["federated"] else "local"))
    is_spoke = bool(scope["federated"] and scope_role == "spoke")

    if not os.path.isfile(scope["db_path"]):
        return {
            "db_exists": False,
            "scanned": 0,
            "candidates": 0,
            "archived": 0,
            "archived_by_age": 0,
            "archived_by_cap": 0,
            "protected": 0,
            "remaining_active": 0,
            "freed_embed_bytes": 0,
            "estimated_freed_embed_bytes": 0,
            "clear_vectors": bool(clear_vectors),
            "dry_run": bool(dry_run),
            "candidate_ids": [],
            "scope": scope,
        }

    if is_spoke:
        target_ws: Optional[str] = scope["workspace_key"]
        target_dept: Optional[str] = scope["dept_id"]
    elif all_depts:
        target_ws = None
        target_dept = None
    elif dept_id is not None and str(dept_id).strip() != "":
        target_ws = None
        target_dept = str(dept_id).strip()
    else:
        target_ws = scope["workspace_key"]
        target_dept = scope["dept_id"]

    with _open_db(scope["db_path"]) as conn:
        res = _compact_episodic_in_conn(
            conn,
            workspace_key=target_ws,
            dept_id=target_dept,
            max_age_days=max_age_days,
            keep_recent=keep_recent,
            max_active=max_active,
            clear_vectors=clear_vectors,
            dry_run=dry_run,
            now_ts=now_ts,
        )
        if not dry_run and res["archived"] > 0:
            conn.commit()

    res["db_exists"] = True
    res["scope"] = scope
    return res


def backfill_embeddings(
    project_root: Optional[str] = None,
    limit: int = 500,
    adapter: Optional[EmbeddingAdapter] = None,
) -> Dict[str, Any]:
    """Backfill pending or missing embeddings in batches with per-batch commits."""
    scope = resolve_right_brain_scope(project_root)
    embedder = adapter or EmbeddingAdapter()
    if not os.path.isfile(scope["db_path"]) or not embedder.is_vector_enabled:
        rem = 0
        if os.path.isfile(scope["db_path"]):
            with _open_db(scope["db_path"]) as conn:
                rem_sec = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM doc_sections WHERE embed_pending = 1 OR embed_vec IS NULL"
                    ).fetchone()[0]
                )
                rem_nodes = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM memory_nodes WHERE superseded_by IS NULL AND node_kind != 'episodic_archived' AND (embed_pending = 1 OR embed_vec IS NULL)"
                    ).fetchone()[0]
                )
                rem = rem_sec + rem_nodes
        return {
            "updated_sections": 0,
            "updated_nodes": 0,
            "remaining_pending": rem,
            "active_provider": embedder.provider,
            "scope": scope,
        }

    updated_sec = 0
    updated_nodes = 0
    target_model = embedder.model_tag
    chunk_size = 32
    effective_limit = max(1, int(limit))

    with _open_db(scope["db_path"]) as conn:
        sec_rows = conn.execute(
            """
            SELECT id, rel_path, heading_path, summary
            FROM doc_sections
            WHERE embed_pending = 1 OR embed_vec IS NULL OR embed_model != ?
            LIMIT ?
            """,
            (target_model, effective_limit),
        ).fetchall()
        node_rows = conn.execute(
            """
            SELECT id, title, summary, tags_json
            FROM memory_nodes
            WHERE superseded_by IS NULL AND node_kind != 'episodic_archived' AND (embed_pending = 1 OR embed_vec IS NULL OR embed_model != ?)
            LIMIT ?
            """,
            (target_model, effective_limit),
        ).fetchall()

        ollama_reachable = True
        if (sec_rows or node_rows) and embedder.provider == "ollama":
            ollama_reachable = _probe_local_tcp_reachable(
                embedder.base_url, OLLAMA_CONNECT_PROBE_TIMEOUT_SEC
            )

        if ollama_reachable:
            for start in range(0, len(sec_rows), chunk_size):
                batch = sec_rows[start : start + chunk_size]
                texts = [f"{r['rel_path']} | {r['heading_path']}\n{r['summary']}" for r in batch]
                emb_results = embedder.embed_texts_batch(texts, allow_remote=True, batch_size=chunk_size)
                batch_updated = 0
                for r, (blob, mtag, dim, _pending, _unit) in zip(batch, emb_results):
                    if blob is not None and dim > 0:
                        conn.execute(
                            "UPDATE doc_sections SET embed_vec = ?, embed_model = ?, embed_dim = ?, embed_pending = 0 WHERE id = ?",
                            (blob, mtag, dim, int(r["id"])),
                        )
                        updated_sec += 1
                        batch_updated += 1
                if batch_updated > 0:
                    conn.commit()

            for start in range(0, len(node_rows), chunk_size):
                batch = node_rows[start : start + chunk_size]
                texts = [f"{r['title']}\n{r['tags_json']}\n{r['summary']}" for r in batch]
                emb_results = embedder.embed_texts_batch(texts, allow_remote=True, batch_size=chunk_size)
                batch_updated = 0
                for r, (blob, mtag, dim, _pending, _unit) in zip(batch, emb_results):
                    if blob is not None and dim > 0:
                        conn.execute(
                            "UPDATE memory_nodes SET embed_vec = ?, embed_model = ?, embed_dim = ?, embed_pending = 0 WHERE id = ?",
                            (blob, mtag, dim, int(r["id"])),
                        )
                        updated_nodes += 1
                        batch_updated += 1
                if batch_updated > 0:
                    conn.commit()

        rem_sec = int(
            conn.execute(
                "SELECT COUNT(*) FROM doc_sections WHERE embed_pending = 1 OR embed_vec IS NULL OR embed_model != ?",
                (target_model,),
            ).fetchone()[0]
        )
        rem_nodes = int(
            conn.execute(
                "SELECT COUNT(*) FROM memory_nodes WHERE superseded_by IS NULL AND node_kind != 'episodic_archived' AND (embed_pending = 1 OR embed_vec IS NULL OR embed_model != ?)",
                (target_model,),
            ).fetchone()[0]
        )
        remaining_pending = rem_sec + rem_nodes

    return {
        "updated_sections": updated_sec,
        "updated_nodes": updated_nodes,
        "remaining_pending": remaining_pending,
        "active_provider": embedder.provider,
        "model_tag": target_model,
        "scope": scope,
    }


def get_right_brain_status(
    project_root: Optional[str] = None,
    adapter: Optional[EmbeddingAdapter] = None,
    ping: bool = False,
) -> Dict[str, Any]:
    scope = resolve_right_brain_scope(project_root)
    embedder = adapter or EmbeddingAdapter()
    counts = {
        "db_exists": os.path.isfile(scope["db_path"]),
        "doc_files": 0,
        "doc_sections": 0,
        "doc_synapses": 0,
        "episodic_nodes_active": 0,
        "episodic_nodes_archived": 0,
        "semantic_nodes_active": 0,
        "superseded_nodes": 0,
        "pending_embeddings": 0,
    }
    if counts["db_exists"]:
        with _open_db(scope["db_path"]) as conn:
            counts["doc_files"] = int(conn.execute("SELECT COUNT(*) FROM doc_files").fetchone()[0])
            counts["doc_sections"] = int(conn.execute("SELECT COUNT(*) FROM doc_sections").fetchone()[0])
            counts["doc_synapses"] = int(conn.execute("SELECT COUNT(*) FROM doc_synapses").fetchone()[0])
            counts["episodic_nodes_active"] = int(
                conn.execute(
                    "SELECT COUNT(*) FROM memory_nodes WHERE node_kind = 'episodic' AND superseded_by IS NULL"
                ).fetchone()[0]
            )
            counts["episodic_nodes_archived"] = int(
                conn.execute(
                    "SELECT COUNT(*) FROM memory_nodes WHERE node_kind = 'episodic_archived'"
                ).fetchone()[0]
            )
            counts["semantic_nodes_active"] = int(
                conn.execute(
                    "SELECT COUNT(*) FROM memory_nodes WHERE node_kind = 'semantic' AND superseded_by IS NULL"
                ).fetchone()[0]
            )
            counts["superseded_nodes"] = int(
                conn.execute("SELECT COUNT(*) FROM memory_nodes WHERE superseded_by IS NOT NULL").fetchone()[0]
            )
            sec_pend = int(conn.execute("SELECT COUNT(*) FROM doc_sections WHERE embed_pending = 1").fetchone()[0])
            node_pend = int(
                conn.execute(
                    "SELECT COUNT(*) FROM memory_nodes WHERE embed_pending = 1 AND node_kind != 'episodic_archived'"
                ).fetchone()[0]
            )
            counts["pending_embeddings"] = sec_pend + node_pend

    status_obj: Dict[str, Any] = {
        "scope": scope,
        "embedding": embedder.describe(),
        "counts": counts,
    }
    if ping:
        blob, model_tag, dim, _pend, _unit = embedder.embed_text("右脑向量连通性自检")
        if blob is not None and dim > 0:
            status_obj["live_ping"] = {
                "ok": True,
                "status": "OK",
                "dim": dim,
                "model_tag": model_tag,
                "message": f"OK (verified cloud/model vector, dim={dim}, model={model_tag})",
            }
        else:
            status_obj["live_ping"] = {
                "ok": False,
                "status": "FALLBACK_LOCAL_IDF",
                "dim": 0,
                "model_tag": "",
                "message": (
                    "FALLBACK_LOCAL_IDF (no active remote vector returned; "
                    "check API key/model permission or network)"
                ),
            }
    return status_obj


# ==============================================================================
# Module 5: Hybrid Anti-Crosstalk Wakeup Engine (`wakeup_right_brain`)
# ==============================================================================

def _compute_query_token_weights(
    query_tokens: List[str],
    corpus_df: Dict[str, int],
    total_items: int,
    synonym_weights: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """
    Compute exponentially suppressed IDF weights for query tokens:
      - Smoothed effective corpus floor (`N_eff = max(total_items, 8)`) prevents small-workspace
        shared project topics (`N <= 3`) from self-annihilating.
      - Corpus-wide ubiquitous terms (`df > 3` and `df / total_items > 0.25`) undergo steep
        exponential IDF suppression (`exp(-4.5 * (df_ratio - 0.25))`), approaching 0.
      - Polysemous UI/workflow carrier words (`弹窗`, `方案`, `设计`, etc.) are damped toward 0.
      - Rare domain modifiers, 3-grams, and quantitative business anchors retain peak weight.
      - Offline expanded synonyms (if supplied) receive damped IDF weight (`damping * IDF`,
        default `0.55x`) so exact original query tokens always outrank synonym bridges.
    """
    weights: Dict[str, float] = {}
    N_eff = max(8, total_items)
    max_idf = math.log((N_eff + 0.5) / 1.5)

    def _base_idf_weight(tok: str) -> float:
        df = corpus_df.get(tok, 0)
        if df > 0:
            raw_idf = max(0.0, math.log((N_eff + 0.5) / (min(df, N_eff) + 0.5)))
            norm_idf = raw_idf / max_idf
            if total_items >= 4 and df > 3:
                df_ratio = df / float(total_items)
                exp_suppress = math.exp(-4.5 * max(0.0, df_ratio - 0.25))
            else:
                exp_suppress = 1.0
            w = norm_idf * exp_suppress
        else:
            w = 1.0

        if tok in GENERIC_CARRIER_TERMS:
            w *= 0.08
        elif tok.startswith(("price:", "dur:", "tag:", "term:")):
            w *= 1.55
        elif len(tok) >= 3 and CJK_RUN_RE.fullmatch(tok):
            w *= 1.40
        return w

    for tok in query_tokens:
        weights[tok] = _base_idf_weight(tok)

    if synonym_weights:
        for syn_tok, damp in synonym_weights.items():
            if syn_tok in weights:
                continue
            d_val = max(0.0, min(1.0, float(damp)))
            if d_val <= 0.0:
                continue
            weights[syn_tok] = _base_idf_weight(syn_tok) * d_val

    return weights


def _score_lexical_idf(
    query_tokens: List[str],
    q_weights: Dict[str, float],
    cand_tokens: Set[str],
    title_text: str,
    synonym_tokens: Optional[Sequence[str]] = None,
) -> float:
    if not query_tokens or not cand_tokens:
        return 0.0

    matched_orig = [t for t in query_tokens if t in cand_tokens]
    if synonym_tokens is None:
        orig_set = set(query_tokens)
        syn_iter: Sequence[str] = [t for t in q_weights.keys() if t not in orig_set]
    else:
        syn_iter = synonym_tokens

    matched_syn = [t for t in syn_iter if t in cand_tokens] if syn_iter else []
    matched = matched_orig + matched_syn if matched_syn else matched_orig
    if not matched:
        return 0.0

    # Anti-crosstalk gate: require at least one discriminative non-carrier match
    discriminative_hits = [
        t for t in matched if t not in GENERIC_CARRIER_TERMS and q_weights.get(t, 0.0) >= 0.18
    ]
    if not discriminative_hits:
        return 0.0

    total_q_w = sum(max(0.05, q_weights.get(t, 0.0)) for t in query_tokens)
    orig_matched_w = sum(q_weights.get(t, 0.0) for t in matched_orig)
    if matched_syn:
        raw_syn_w = sum(q_weights.get(t, 0.0) for t in matched_syn)
        unmatched_orig_w = max(0.0, total_q_w - orig_matched_w)
        eff_syn_w = min(raw_syn_w, unmatched_orig_w * OFFLINE_SYNONYM_DAMPING)
        matched_w = orig_matched_w + eff_syn_w
    else:
        matched_w = orig_matched_w

    if matched_w <= 1e-6:
        return 0.0

    coverage = min(1.0, matched_w / max(total_q_w, 1e-6))
    strength = min(1.0, matched_w / 1.15)
    score = 0.55 * coverage + 0.45 * strength

    title_lower = title_text.lower()
    if any(t in title_lower for t in discriminative_hits):
        has_orig_title = any(
            t in title_lower
            for t in matched_orig
            if t not in GENERIC_CARRIER_TERMS and q_weights.get(t, 0.0) >= 0.18
        )
        score += 0.12 if has_orig_title else 0.08

    low_cov_floor = 0.50 if (matched_syn and not matched_orig) else 0.60
    if coverage < 0.20 and matched_w < low_cov_floor:
        score *= 0.35

    return score


def _fast_json_list(raw: Any) -> List[Any]:
    if not raw or raw == "[]":
        return []
    try:
        val = json.loads(raw)
        return val if isinstance(val, list) else []
    except Exception:
        return []


def recall_right_brain(
    project_root: Optional[str],
    intent: str,
    targets: Optional[Sequence[str]] = None,
    max_tokens: int = 800,
    dept_id: str = "",
    allow_remote_embed: bool = True,
    min_score: float = 0.28,
    top_k: int = 5,
    adapter: Optional[EmbeddingAdapter] = None,
    now_ts: Optional[float] = None,
    coupled_neurons: Optional[Sequence[str]] = None,
    filter_dept: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute hybrid Right Brain recall and return both structured hits and formatted prompt text.
    """
    scope = resolve_right_brain_scope(project_root)
    scope_role = str(scope.get("role") or ("mesh" if scope["federated"] else "local"))
    is_spoke = bool(scope["federated"] and scope_role == "spoke")
    norm_filter_dept = str(filter_dept or "").strip()

    norm_coupled: List[str] = []
    for raw_cn in (coupled_neurons or []):
        cn = str(raw_cn or "").strip()
        if cn.lower().startswith("neuron:"):
            cn = cn.split(":", 1)[1].strip()
        cn = cn.upper()
        if cn and cn not in norm_coupled:
            norm_coupled.append(cn)
    primary_coupled_set: Set[str] = set(norm_coupled[:1])
    all_coupled_set: Set[str] = set(norm_coupled)

    query_parts = [s.strip() for s in [intent or ""] + list(targets or []) if s and s.strip()]
    query_str = " ".join(query_parts).strip()
    if not query_str and norm_coupled:
        query_str = " ".join(norm_coupled)

    bcast_info: Dict[str, Any] = {
        "federated": bool(scope["federated"]),
        "broadcasts": [],
        "formatted": "",
    }
    empty_res = {
        "scope": scope,
        "role": scope_role,
        "hits": [],
        "formatted": "",
        "estimated_tokens": 0,
        "vector_prefilter_applied": False,
        "vector_candidates_total": 0,
        "vector_candidates_scored": 0,
        "hub_broadcasts": [],
        "hub_broadcast_block": "",
    }
    if not os.path.isfile(scope["db_path"]):
        return empty_res
    if not query_str or max_tokens <= 0:
        if scope["federated"]:
            bcast_info = list_active_hub_broadcasts(project_root)
            empty_res["hub_broadcasts"] = bcast_info["broadcasts"]
            empty_res["hub_broadcast_block"] = bcast_info["formatted"]
        return empty_res

    if is_spoke:
        # Physical SQL hard wall: spoke is permanently locked to its own bound dept_id
        # regardless of any caller-supplied `dept_id` or `filter_dept`.
        effective_dept = scope["dept_id"]
        sql_dept_filter = scope["dept_id"]
    else:
        effective_dept = (dept_id or "").strip() or scope["dept_id"]
        sql_dept_filter = norm_filter_dept

    now = float(now_ts) if now_ts is not None else time.time()
    embedder = adapter or EmbeddingAdapter()

    _, q_model, q_dim, _, q_vec = embedder.embed_text(query_str, allow_remote=allow_remote_embed)
    q_tokens = tokenize_right_brain(query_str, is_query=True)
    q_synonym_weights = expand_offline_synonyms(
        q_tokens,
        project_root=scope.get("project_root") or project_root,
        damping=OFFLINE_SYNONYM_DAMPING,
    )
    q_synonym_tokens = list(q_synonym_weights.keys())

    with _open_db(scope["db_path"]) as conn:
        if scope["federated"]:
            bcast_info = _list_active_hub_broadcasts_in_conn(conn, scope)
            empty_res["hub_broadcasts"] = bcast_info["broadcasts"]
            empty_res["hub_broadcast_block"] = bcast_info["formatted"]
        # Select only columns positioned BEFORE `embed_vec` BLOB so SQLite avoids
        # traversing 12KB+ overflow page chains during full metadata scans.
        if sql_dept_filter:
            sec_rows = conn.execute(
                """
                SELECT id, workspace_key, dept_id, rel_path, section_title, heading_path,
                       start_line, end_line, byte_offset, summary, anchors_json, tokens_json
                FROM doc_sections
                WHERE dept_id = ?
                """,
                (sql_dept_filter,),
            ).fetchall()
        else:
            sec_rows = conn.execute(
                """
                SELECT id, workspace_key, dept_id, rel_path, section_title, heading_path,
                       start_line, end_line, byte_offset, summary, anchors_json, tokens_json
                FROM doc_sections
                """
            ).fetchall()

        if is_spoke:
            # Pillar 5B: keep spoke locked to own dept_id, while opening a read-only window
            # exclusively for active federated `hub_broadcast` nodes (strict peer isolation!).
            node_rows = conn.execute(
                """
                SELECT id, node_kind, dept_id, workspace_key, conversation_id, title, summary,
                       tags_json, anchors_json, tokens_json
                FROM memory_nodes
                WHERE superseded_by IS NULL
                  AND node_kind != 'episodic_archived'
                  AND (
                        (dept_id = ? AND (COALESCE(tags_json, '') NOT LIKE '%"relay_checkpoint"%' OR workspace_key = ?))
                        OR COALESCE(tags_json, '') LIKE '%"hub_broadcast"%'
                      )
                """,
                (sql_dept_filter, scope["workspace_key"]),
            ).fetchall()
            if node_rows:
                verified_spoke_rows = []
                for r in node_rows:
                    if str(r["dept_id"] or "") == sql_dept_filter:
                        verified_spoke_rows.append(r)
                    else:
                        r_tags = [str(x) for x in _fast_json_list(r["tags_json"])]
                        if "hub_broadcast" in r_tags and "relay_checkpoint" not in r_tags:
                            verified_spoke_rows.append(r)
                node_rows = verified_spoke_rows
        elif sql_dept_filter:
            node_rows = conn.execute(
                """
                SELECT id, node_kind, dept_id, workspace_key, conversation_id, title, summary,
                       tags_json, anchors_json, tokens_json
                FROM memory_nodes
                WHERE superseded_by IS NULL
                  AND node_kind != 'episodic_archived'
                  AND dept_id = ?
                """,
                (sql_dept_filter,),
            ).fetchall()
        else:
            node_rows = conn.execute(
                """
                SELECT id, node_kind, dept_id, workspace_key, conversation_id, title, summary,
                       tags_json, anchors_json, tokens_json
                FROM memory_nodes
                WHERE superseded_by IS NULL
                  AND node_kind != 'episodic_archived'
                """
            ).fetchall()

        total_items = len(sec_rows) + len(node_rows)
        if total_items == 0:
            return empty_res

        can_score_vec = bool(q_vec is not None and q_dim > 0)

        # Fetch post-`embed_vec` metadata exclusively via COVERING INDEX queries (zero table/overflow I/O).
        sec_meta_by_id: Dict[int, Tuple[str, int, float]] = {}
        node_meta_by_id: Dict[int, Tuple[str, int, float, float]] = {}
        meta_cur = conn.cursor()
        meta_cur.row_factory = None
        if sec_rows and can_score_vec:
            if is_spoke or sql_dept_filter:
                sec_meta_rows = meta_cur.execute(
                    """
                    SELECT id, embed_model, embed_dim, updated_at
                    FROM doc_sections
                    WHERE dept_id = ?
                    """,
                    (sql_dept_filter,),
                ).fetchall()
            else:
                sec_meta_rows = meta_cur.execute(
                    """
                    SELECT id, embed_model, embed_dim, updated_at
                    FROM doc_sections
                    """
                ).fetchall()
            sec_meta_by_id = {
                int(mr[0]): (
                    str(mr[1] or ""),
                    int(mr[2] or 0),
                    float(mr[3] if mr[3] is not None else 0.0),
                )
                for mr in sec_meta_rows
            }

        if node_rows:
            if is_spoke or sql_dept_filter:
                node_meta_rows = meta_cur.execute(
                    """
                    SELECT id, embed_model, embed_dim, created_at, updated_at
                    FROM memory_nodes
                    WHERE superseded_by IS NULL
                      AND dept_id = ?
                      AND node_kind != 'episodic_archived'
                    """,
                    (sql_dept_filter,),
                ).fetchall()
            else:
                node_meta_rows = meta_cur.execute(
                    """
                    SELECT id, embed_model, embed_dim, created_at, updated_at
                    FROM memory_nodes
                    WHERE superseded_by IS NULL
                      AND node_kind != 'episodic_archived'
                    """
                ).fetchall()
            node_meta_by_id = {
                int(mr[0]): (
                    str(mr[1] or ""),
                    int(mr[2] or 0),
                    float(mr[3] if mr[3] is not None else 0.0),
                    float(
                        mr[4]
                        if mr[4] is not None
                        else (mr[3] if mr[3] is not None else 0.0)
                    ),
                )
                for mr in node_meta_rows
            }
            if is_spoke:
                bcast_ext_ids = [
                    int(r["id"])
                    for r in node_rows
                    if str(r["dept_id"] or "") != sql_dept_filter and int(r["id"]) not in node_meta_by_id
                ]
                if bcast_ext_ids:
                    for b_off in range(0, len(bcast_ext_ids), 200):
                        b_chunk = bcast_ext_ids[b_off : b_off + 200]
                        b_ph = ",".join("?" for _ in b_chunk)
                        b_meta_rows = meta_cur.execute(
                            f"""
                            SELECT id, embed_model, embed_dim, created_at, updated_at
                            FROM memory_nodes
                            WHERE id IN ({b_ph})
                              AND superseded_by IS NULL
                              AND node_kind != 'episodic_archived'
                              AND COALESCE(tags_json, '') LIKE '%"hub_broadcast"%'
                            """,
                            tuple(b_chunk),
                        ).fetchall()
                        for mr in b_meta_rows:
                            node_meta_by_id[int(mr[0])] = (
                                str(mr[1] or ""),
                                int(mr[2] or 0),
                                float(mr[3] if mr[3] is not None else 0.0),
                                float(
                                    mr[4]
                                    if mr[4] is not None
                                    else (mr[3] if mr[3] is not None else 0.0)
                                ),
                            )

        # Build corpus DF across all active sections & memory nodes, plus node metadata caches
        corpus_df: Dict[str, int] = {}
        parsed_sec_tokens: Dict[int, Set[str]] = {}
        parsed_node_tokens: Dict[int, Set[str]] = {}
        parsed_node_tags: Dict[int, List[str]] = {}
        parsed_node_neurons: Dict[int, Set[str]] = {}
        relay_by_ws: Dict[Tuple[str, str], List[Tuple[float, int]]] = {}

        for r in sec_rows:
            sid = int(r["id"])
            tok_set = set(_fast_json_list(r["tokens_json"]))
            parsed_sec_tokens[sid] = tok_set
            for t in tok_set:
                corpus_df[t] = corpus_df.get(t, 0) + 1

        for r in node_rows:
            nid = int(r["id"])
            tok_set = set(_fast_json_list(r["tokens_json"]))
            parsed_node_tokens[nid] = tok_set
            for t in tok_set:
                corpus_df[t] = corpus_df.get(t, 0) + 1

            raw_tags = _fast_json_list(r["tags_json"])
            tag_list = [str(x) for x in raw_tags] if raw_tags else []
            parsed_node_tags[nid] = tag_list

            n_set: Set[str] = set()
            for tg in tag_list:
                if tg.lower().startswith("neuron:"):
                    val = tg.split(":", 1)[1].strip().upper()
                    if val:
                        n_set.add(val)
                elif tg.upper().startswith("NEURON_"):
                    n_set.add(tg.strip().upper())
            for anc in _fast_json_list(r["anchors_json"]):
                if isinstance(anc, dict):
                    ak = str(anc.get("key") or "")
                    if ak.lower().startswith("neuron:"):
                        val = ak.split(":", 1)[1].strip().upper()
                        if val:
                            n_set.add(val)
            parsed_node_neurons[nid] = n_set

            if tag_list and "relay_checkpoint" in tag_list and "relay_archived" not in tag_list:
                ws_k = (str(r["workspace_key"] or ""), str(r["dept_id"] or "local"))
                _, _, n_created_at, _ = node_meta_by_id.get(nid, ("", 0, 0.0, 0.0))
                relay_by_ws.setdefault(ws_k, []).append((n_created_at, nid))

        active_relay_ids: Set[int] = set()
        newest_relay_by_neuron: Dict[str, int] = {}
        for ws_k, items in relay_by_ws.items():
            items.sort(key=lambda pair: (pair[0], pair[1]), reverse=True)
            for _, rnid in items[:3]:
                active_relay_ids.add(rnid)
                for mn in parsed_node_neurons.get(rnid, set()):
                    if mn not in newest_relay_by_neuron:
                        newest_relay_by_neuron[mn] = rnid

        q_weights = _compute_query_token_weights(
            q_tokens,
            corpus_df,
            total_items,
            synonym_weights=q_synonym_weights,
        )

        # Stage 1: Full lexical + coupling pre-scoring without loading embed_vec BLOBs
        sec_lex_map: Dict[int, float] = {}
        node_lex_map: Dict[int, float] = {}
        node_meta_map: Dict[int, Tuple[bool, bool, Set[str]]] = {}
        # Tuple fields: (kind_tag, row_id, lex_s, coupling_hint, in_lex_pool, dept_aff, is_semantic, recency_ts)
        vec_eligible: List[Tuple[str, int, float, float, bool, int, int, float]] = []

        for r in sec_rows:
            sid = int(r["id"])
            lex_s = _score_lexical_idf(
                q_tokens,
                q_weights,
                parsed_sec_tokens[sid],
                f"{r['rel_path']} {r['heading_path']}",
                synonym_tokens=q_synonym_tokens,
            )
            sec_lex_map[sid] = lex_s
            if can_score_vec:
                s_model, s_dim, s_updated_at = sec_meta_by_id.get(sid, ("", 0, 0.0))
                if s_model == q_model and s_dim == q_dim:
                    c_dept = str(r["dept_id"] or "local")
                    dept_aff = 1 if c_dept == effective_dept else 0
                    vec_eligible.append(
                        ("doc", sid, lex_s, 0.0, lex_s > 0.0, dept_aff, 0, s_updated_at)
                    )

        for r in node_rows:
            nid = int(r["id"])
            n_kind = str(r["node_kind"])
            tag_list = parsed_node_tags[nid]
            node_neurons = parsed_node_neurons[nid]
            is_relay_ckpt = "relay_checkpoint" in tag_list
            is_active_relay = is_relay_ckpt and (nid in active_relay_ids)
            matched_coupled = node_neurons & all_coupled_set if all_coupled_set else set()
            node_meta_map[nid] = (is_relay_ckpt, is_active_relay, matched_coupled)

            lex_s = _score_lexical_idf(
                q_tokens,
                q_weights,
                parsed_node_tokens[nid],
                f"{r['title']} {r['tags_json']}",
                synonym_tokens=q_synonym_tokens,
            )
            node_lex_map[nid] = lex_s
            if can_score_vec:
                n_model, n_dim, _, n_updated_at = node_meta_by_id.get(
                    nid, ("", 0, 0.0, 0.0)
                )
                if n_model == q_model and n_dim == q_dim:
                    c_dept = str(r["dept_id"] or "local")
                    dept_aff = 1 if c_dept == effective_dept else 0
                    is_sem = 1 if n_kind == "semantic" else 0
                    rec_ts = n_updated_at
                    if matched_coupled:
                        is_primary_hit = bool(node_neurons & primary_coupled_set)
                        if is_active_relay:
                            coupling_hint = 0.68 if is_primary_hit else 0.62
                        else:
                            coupling_hint = 0.48 if is_primary_hit else 0.44
                    elif is_active_relay:
                        coupling_hint = 0.30
                    else:
                        coupling_hint = 0.0
                    in_lex_pool = (lex_s > 0.0) or bool(matched_coupled) or is_active_relay
                    vec_eligible.append(
                        ("node", nid, lex_s, coupling_hint, in_lex_pool, dept_aff, is_sem, rec_ts)
                    )

        vec_candidates_total = len(vec_eligible)
        vec_prefilter_applied = vec_candidates_total > int(VECTOR_PREFILTER_THRESHOLD)

        if not vec_prefilter_applied:
            selected_vec_items = vec_eligible
        else:
            raw_top_k = max(1, int(VECTOR_RERANK_TOP_K))
            raw_lex = max(0, int(VECTOR_RERANK_LEX_SLOTS))
            raw_anchor = max(0, int(VECTOR_RERANK_ANCHOR_SLOTS))
            if raw_lex + raw_anchor <= raw_top_k:
                eff_lex_cap = raw_lex
            elif raw_anchor < raw_top_k:
                eff_lex_cap = min(raw_lex, raw_top_k - raw_anchor)
            else:
                eff_lex_cap = max(1, raw_top_k - max(1, raw_top_k // 4)) if raw_top_k > 1 else raw_top_k

            lex_candidates = [item for item in vec_eligible if item[4]]
            lex_candidates.sort(
                key=lambda x: (x[2] + x[3], x[5], x[7]),
                reverse=True,
            )
            lex_pool = lex_candidates[:eff_lex_cap]
            selected_keys: Set[Tuple[str, int]] = {(it[0], it[1]) for it in lex_pool}

            rem_slots = max(0, raw_top_k - len(lex_pool))
            if rem_slots > 0:
                anchor_candidates = [
                    item for item in vec_eligible if (item[0], item[1]) not in selected_keys
                ]
                anchor_candidates.sort(
                    key=lambda x: (x[6], x[5], x[7]),
                    reverse=True,
                )
                anchor_pool = anchor_candidates[:rem_slots]
            else:
                anchor_pool = []
            selected_vec_items = lex_pool + anchor_pool

        # Stage 2: Batched lazy BLOB fetch by ID (<=400/batch) + fast vector rerank
        selected_doc_ids = [it[1] for it in selected_vec_items if it[0] == "doc"]
        selected_node_ids = [it[1] for it in selected_vec_items if it[0] == "node"]
        q_np = (
            _np.asarray(q_vec, dtype="<f4")
            if (_np is not None and can_score_vec)
            else None
        )
        doc_vec_scores: Dict[int, float] = {}
        node_vec_scores: Dict[int, float] = {}
        vec_candidates_scored = 0

        if selected_doc_ids and can_score_vec:
            for start in range(0, len(selected_doc_ids), 400):
                chunk = selected_doc_ids[start : start + 400]
                placeholders = ",".join("?" for _ in chunk)
                if sql_dept_filter:
                    blob_rows = conn.execute(
                        f"SELECT id, embed_vec FROM doc_sections WHERE id IN ({placeholders}) AND dept_id = ?",
                        (*chunk, sql_dept_filter),
                    ).fetchall()
                else:
                    blob_rows = conn.execute(
                        f"SELECT id, embed_vec FROM doc_sections WHERE id IN ({placeholders})",
                        tuple(chunk),
                    ).fetchall()
                batch_pairs = [
                    (int(br["id"]), br["embed_vec"])
                    for br in blob_rows
                    if br["embed_vec"]
                ]
                if batch_pairs:
                    batch_scores = _batch_dot_blobs_with_query(
                        batch_pairs, q_vec, q_dim, q_np=q_np
                    )
                    vec_candidates_scored += len(batch_scores)
                    for sid, cos in batch_scores.items():
                        if cos > 0.38:
                            doc_vec_scores[sid] = (cos - 0.38) / 0.62

        if selected_node_ids and can_score_vec:
            for start in range(0, len(selected_node_ids), 400):
                chunk = selected_node_ids[start : start + 400]
                placeholders = ",".join("?" for _ in chunk)
                if is_spoke:
                    blob_rows = conn.execute(
                        f"SELECT id, embed_vec FROM memory_nodes WHERE id IN ({placeholders})"
                        f" AND superseded_by IS NULL AND node_kind != 'episodic_archived'"
                        f" AND (dept_id = ? OR COALESCE(tags_json, '') LIKE '%\"hub_broadcast\"%')",
                        (*chunk, sql_dept_filter),
                    ).fetchall()
                elif sql_dept_filter:
                    blob_rows = conn.execute(
                        f"SELECT id, embed_vec FROM memory_nodes WHERE id IN ({placeholders}) AND dept_id = ?",
                        (*chunk, sql_dept_filter),
                    ).fetchall()
                else:
                    blob_rows = conn.execute(
                        f"SELECT id, embed_vec FROM memory_nodes WHERE id IN ({placeholders})",
                        tuple(chunk),
                    ).fetchall()
                batch_pairs = [
                    (int(br["id"]), br["embed_vec"])
                    for br in blob_rows
                    if br["embed_vec"]
                ]
                if batch_pairs:
                    batch_scores = _batch_dot_blobs_with_query(
                        batch_pairs, q_vec, q_dim, q_np=q_np
                    )
                    vec_candidates_scored += len(batch_scores)
                    for nid, cos in batch_scores.items():
                        if cos > 0.38:
                            node_vec_scores[nid] = (cos - 0.38) / 0.62

        empty_res["vector_prefilter_applied"] = vec_prefilter_applied
        empty_res["vector_candidates_total"] = vec_candidates_total
        empty_res["vector_candidates_scored"] = vec_candidates_scored

        scored_candidates: List[Dict[str, Any]] = []

        # Score Cortex A document sections
        for r in sec_rows:
            sid = int(r["id"])
            lex_s = sec_lex_map[sid]
            vec_s = doc_vec_scores.get(sid, 0.0)

            base_rel = (
                max(vec_s, lex_s) + 0.25 * min(vec_s, lex_s)
                if (vec_s > 0.0 and lex_s > 0.0)
                else max(vec_s, lex_s)
            )
            if base_rel < min_score:
                continue

            c_dept = str(r["dept_id"] or "local")
            dept_mult = 1.20 if c_dept == effective_dept else 1.00
            final_score = base_rel * dept_mult  # Active docs do not time-decay

            scored_candidates.append(
                {
                    "source_type": "doc_section",
                    "id": sid,
                    "dept_id": c_dept,
                    "rel_path": str(r["rel_path"]),
                    "section_title": str(r["section_title"]),
                    "heading_path": str(r["heading_path"]),
                    "start_line": int(r["start_line"]),
                    "end_line": int(r["end_line"]),
                    "byte_offset": int(r["byte_offset"]),
                    "summary": str(r["summary"]),
                    "base_score": round(base_rel, 4),
                    "final_score": round(final_score, 4),
                }
            )

        # Score Cortex B episodic & semantic nodes (`superseded_by IS NULL` enforced in SQL)
        for r in node_rows:
            nid = int(r["id"])
            n_kind = str(r["node_kind"])
            tag_list = parsed_node_tags[nid]
            node_neurons = parsed_node_neurons[nid]
            is_relay_ckpt, is_active_relay, matched_coupled = node_meta_map[nid]

            lex_s = node_lex_map[nid]
            vec_s = node_vec_scores.get(nid, 0.0)

            base_rel = (
                max(vec_s, lex_s) + 0.25 * min(vec_s, lex_s)
                if (vec_s > 0.0 and lex_s > 0.0)
                else max(vec_s, lex_s)
            )

            _, _, n_created_at, _ = node_meta_by_id.get(nid, ("", 0, 0.0, 0.0))
            age_days = max(0.0, (now - n_created_at) / 86400.0)

            if matched_coupled:
                is_primary_hit = bool(node_neurons & primary_coupled_set)
                if is_active_relay:
                    syn_bonus = 0.22 if is_primary_hit else 0.16
                    is_newest_for_n = any(
                        newest_relay_by_neuron.get(mn) == nid for mn in matched_coupled
                    )
                    if not is_newest_for_n:
                        syn_bonus *= 0.65
                    base_rel = max(base_rel, 0.46) + syn_bonus
                elif is_relay_ckpt:
                    # Archived (>3 hops) relay checkpoint: only mild boost when lex/vec matches
                    if base_rel > 0.0:
                        base_rel = (base_rel + (0.10 if is_primary_hit else 0.06)) * 0.70
                else:
                    # Semantic crystallization or recent (<24h) episodic node on coupled neuron
                    if n_kind == "semantic" or age_days <= 1.0:
                        base_rel = max(base_rel, 0.36) + (0.12 if is_primary_hit else 0.08)
                    elif base_rel > 0.0:
                        base_rel = base_rel + (0.12 if is_primary_hit else 0.08)
            elif is_relay_ckpt and not is_active_relay:
                base_rel *= 0.65

            if base_rel < min_score:
                continue

            c_dept = str(r["dept_id"] or "local")
            dept_mult = 1.20 if c_dept == effective_dept else 1.00
            kind_mult = 1.15 if n_kind == "semantic" else 1.00
            if n_kind == "episodic":
                decay = 1.0 / (1.0 + age_days / 30.0)
            else:
                decay = 1.0

            final_score = base_rel * dept_mult * kind_mult * decay
            scored_candidates.append(
                {
                    "source_type": "memory_node",
                    "id": nid,
                    "node_kind": n_kind,
                    "dept_id": c_dept,
                    "title": str(r["title"]),
                    "summary": str(r["summary"]),
                    "tags": tag_list,
                    "base_score": round(base_rel, 4),
                    "final_score": round(final_score, 4),
                }
            )

        if not scored_candidates:
            return empty_res

        scored_candidates.sort(key=lambda x: (x["final_score"], x["base_score"]), reverse=True)
        primary_hits = scored_candidates[: max(1, int(top_k))]

        # 1-Hop Synaptic Diffusion (`doc_synapses` & `memory_edges`)
        for hit in primary_hits:
            if hit["source_type"] == "doc_section":
                if sql_dept_filter:
                    syn_rows = conn.execute(
                        """
                        SELECT s.shared_anchors_json, s.weight,
                               d.id AS dst_id, d.dept_id AS dst_dept, d.rel_path, d.heading_path,
                               d.start_line, d.end_line
                        FROM doc_synapses s
                        JOIN doc_sections d ON d.id = s.dst_section_id
                        WHERE s.src_section_id = ? AND d.dept_id = ?
                        ORDER BY s.weight DESC
                        LIMIT 3
                        """,
                        (hit["id"], sql_dept_filter),
                    ).fetchall()
                else:
                    syn_rows = conn.execute(
                        """
                        SELECT s.shared_anchors_json, s.weight,
                               d.id AS dst_id, d.dept_id AS dst_dept, d.rel_path, d.heading_path,
                               d.start_line, d.end_line
                        FROM doc_synapses s
                        JOIN doc_sections d ON d.id = s.dst_section_id
                        WHERE s.src_section_id = ?
                        ORDER BY s.weight DESC
                        LIMIT 3
                        """,
                        (hit["id"],),
                    ).fetchall()
                couplings: List[Dict[str, Any]] = []
                for sr in syn_rows:
                    try:
                        ancs = json.loads(sr["shared_anchors_json"] or "[]")
                    except json.JSONDecodeError:
                        ancs = []
                    couplings.append(
                        {
                            "dst_section_id": int(sr["dst_id"]),
                            "dept_id": str(sr["dst_dept"]),
                            "rel_path": str(sr["rel_path"]),
                            "heading_path": str(sr["heading_path"]),
                            "start_line": int(sr["start_line"]),
                            "end_line": int(sr["end_line"]),
                            "shared_anchors": ancs,
                            "weight": float(sr["weight"]),
                        }
                    )
                hit["couplings"] = couplings
            else:
                if is_spoke:
                    sup_rows = conn.execute(
                        """
                        SELECT m.id, m.title
                        FROM memory_edges e
                        JOIN memory_nodes m ON m.id = e.dst_node_id
                        WHERE e.src_node_id = ? AND e.edge_type = 'supersedes'
                          AND (m.dept_id = ? OR COALESCE(m.tags_json, '') LIKE '%"hub_broadcast"%')
                        ORDER BY m.id DESC
                        """,
                        (hit["id"], sql_dept_filter),
                    ).fetchall()
                elif sql_dept_filter:
                    sup_rows = conn.execute(
                        """
                        SELECT m.id, m.title
                        FROM memory_edges e
                        JOIN memory_nodes m ON m.id = e.dst_node_id
                        WHERE e.src_node_id = ? AND e.edge_type = 'supersedes' AND m.dept_id = ?
                        ORDER BY m.id DESC
                        """,
                        (hit["id"], sql_dept_filter),
                    ).fetchall()
                else:
                    sup_rows = conn.execute(
                        """
                        SELECT m.id, m.title
                        FROM memory_edges e
                        JOIN memory_nodes m ON m.id = e.dst_node_id
                        WHERE e.src_node_id = ? AND e.edge_type = 'supersedes'
                        ORDER BY m.id DESC
                        """,
                        (hit["id"],),
                    ).fetchall()
                hit["superseded_notes"] = [
                    {"old_id": int(sr["id"]), "old_title": str(sr["title"])}
                    for sr in sup_rows
                ]

                if is_spoke:
                    rel_rows = conn.execute(
                        """
                        SELECT e.weight, m.id, m.title, m.summary
                        FROM memory_edges e
                        JOIN memory_nodes m ON m.id = e.dst_node_id
                        WHERE e.src_node_id = ?
                          AND e.edge_type = 'related'
                          AND m.superseded_by IS NULL
                          AND m.node_kind != 'episodic_archived'
                          AND (
                                (m.dept_id = ? AND (COALESCE(m.tags_json, '') NOT LIKE '%"relay_checkpoint"%' OR m.workspace_key = ?))
                                OR COALESCE(m.tags_json, '') LIKE '%"hub_broadcast"%'
                              )
                        ORDER BY e.weight DESC, m.id DESC
                        LIMIT 4
                        """,
                        (hit["id"], sql_dept_filter, scope["workspace_key"]),
                    ).fetchall()
                elif sql_dept_filter:
                    rel_rows = conn.execute(
                        """
                        SELECT e.weight, m.id, m.title, m.summary
                        FROM memory_edges e
                        JOIN memory_nodes m ON m.id = e.dst_node_id
                        WHERE e.src_node_id = ?
                          AND e.edge_type = 'related'
                          AND m.superseded_by IS NULL
                          AND m.node_kind != 'episodic_archived'
                          AND m.dept_id = ?
                        ORDER BY e.weight DESC, m.id DESC
                        LIMIT 4
                        """,
                        (hit["id"], sql_dept_filter),
                    ).fetchall()
                else:
                    rel_rows = conn.execute(
                        """
                        SELECT e.weight, m.id, m.title, m.summary
                        FROM memory_edges e
                        JOIN memory_nodes m ON m.id = e.dst_node_id
                        WHERE e.src_node_id = ?
                          AND e.edge_type = 'related'
                          AND m.superseded_by IS NULL
                          AND m.node_kind != 'episodic_archived'
                        ORDER BY e.weight DESC, m.id DESC
                        LIMIT 4
                        """,
                        (hit["id"],),
                    ).fetchall()
                hit_n_set = parsed_node_neurons.get(hit["id"], set())
                filtered_rel: List[Dict[str, Any]] = []
                for rr in rel_rows:
                    dst_id = int(rr["id"])
                    if is_spoke and dst_id not in parsed_node_tokens:
                        continue
                    ew = float(rr["weight"])
                    if ew < 0.84:
                        dst_tags = parsed_node_tags.get(dst_id, [])
                        dst_neurons = parsed_node_neurons.get(dst_id, set())
                        dst_lex = _score_lexical_idf(
                            q_tokens,
                            q_weights,
                            parsed_node_tokens.get(dst_id, set()),
                            str(rr["title"]),
                            synonym_tokens=q_synonym_tokens,
                        )
                        has_syn_bridge = (
                            "relay_checkpoint" in dst_tags
                            or bool(dst_neurons & all_coupled_set)
                            or bool(hit_n_set and (dst_neurons & hit_n_set))
                            or dst_lex >= 0.20
                        )
                        if not has_syn_bridge:
                            continue
                    filtered_rel.append(
                        {
                            "id": dst_id,
                            "title": str(rr["title"]),
                            "summary": str(rr["summary"])[:100],
                        }
                    )
                    if len(filtered_rel) >= 2:
                        break
                hit["related_notes"] = filtered_rel

    # Format output strictly capped by `max_tokens`
    header = "### 🧩 右脑语义联想与业务情景唤醒 (Right Brain Recall)"
    used_tokens = _estimate_tokens(header)
    if used_tokens >= max_tokens:
        return empty_res

    blocks: List[str] = [header]
    included_hits: List[Dict[str, Any]] = []

    for hit in primary_hits:
        lines_out: List[str] = []
        dept_badge = f"[{hit['dept_id']}] " if scope["federated"] or hit["dept_id"] != "local" else ""
        if hit["source_type"] == "doc_section":
            lines_out.append(
                f"- 📄 {dept_badge}`{hit['rel_path']}` L{hit['start_line']}..L{hit['end_line']} "
                f"({hit['heading_path']}, score={hit['final_score']:.2f}): {hit['summary']}"
            )
            for cp in hit.get("couplings", []):
                anc_str = ", ".join(cp["shared_anchors"][:4])
                cp_dept = f"[{cp['dept_id']}] " if cp["dept_id"] != hit["dept_id"] else ""
                lines_out.append(
                    f"  ↳ [跨文稿耦合预警] 关联 {cp_dept}《{cp['rel_path']}》"
                    f"[{cp['heading_path']} L{cp['start_line']}..L{cp['end_line']}]（共享锚点: {anc_str}）"
                )
        else:
            if "relay_checkpoint" in hit.get("tags", []):
                kind_badge = "🚩接力检查点"
            elif "hub_broadcast" in hit.get("tags", []):
                kind_badge = "📡全局广播"
            elif hit["node_kind"] == "semantic":
                kind_badge = "💎语义结晶"
            else:
                kind_badge = "💬对话情景"
            summary_flat = hit["summary"].replace("\n", " / ")
            lines_out.append(
                f"- {kind_badge} #{hit['id']} {dept_badge}《{hit['title']}》"
                f" (score={hit['final_score']:.2f}): {summary_flat}"
            )
            for sup in hit.get("superseded_notes", []):
                lines_out.append(
                    f"  ↳ [历史演进] 已替代旧方案 #{sup['old_id']}《{sup['old_title']}》"
                )
            for rel_n in hit.get("related_notes", []):
                lines_out.append(
                    f"  ↳ [关联记忆] #{rel_n['id']}《{rel_n['title']}》: {rel_n['summary']}"
                )

        candidate_block = "\n".join(lines_out)
        block_tokens = _estimate_tokens(candidate_block)
        if used_tokens + block_tokens > max_tokens:
            if not included_hits:
                # Fit a compact version of the top-1 hit inside budget
                avail_chars = max(32, int((max_tokens - used_tokens) * 1.4))
                compact = candidate_block[:avail_chars].rstrip() + "…"
                if _estimate_tokens(compact) + used_tokens <= max_tokens:
                    blocks.append(compact)
                    used_tokens += _estimate_tokens(compact)
                    included_hits.append(hit)
            break

        blocks.append(candidate_block)
        used_tokens += block_tokens
        included_hits.append(hit)

    if not included_hits:
        return empty_res

    formatted = "\n".join(blocks)
    return {
        "scope": scope,
        "role": scope_role,
        "hits": included_hits,
        "formatted": formatted,
        "estimated_tokens": used_tokens,
        "vector_prefilter_applied": vec_prefilter_applied,
        "vector_candidates_total": vec_candidates_total,
        "vector_candidates_scored": vec_candidates_scored,
        "hub_broadcasts": bcast_info["broadcasts"],
        "hub_broadcast_block": bcast_info["formatted"],
    }


def _clamp_utf8_bytes(text: str, max_bytes: int, suffix: str = "…") -> str:
    """Truncate text cleanly at UTF-8 character boundaries within `max_bytes`."""
    if max_bytes <= 0 or not text:
        return ""
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    suffix_bytes = suffix.encode("utf-8") if suffix else b""
    if max_bytes <= len(suffix_bytes):
        return raw[:max_bytes].decode("utf-8", errors="ignore")
    budget = max_bytes - len(suffix_bytes)
    trimmed = raw[:budget].decode("utf-8", errors="ignore").rstrip()
    return f"{trimmed}{suffix}"


def _extract_broadcast_slot(tags: Sequence[str]) -> str:
    for t in tags:
        s = str(t or "").strip()
        if s.lower().startswith("slot:") and len(s) > 5:
            return s[5:].strip() or "default"
    return "default"


def _list_active_hub_broadcasts_in_conn(
    conn: sqlite3.Connection,
    scope: Dict[str, Any],
    max_slots: int = 3,
    max_bytes: int = 600,
) -> Dict[str, Any]:
    """
    Query active federated `hub_broadcast` nodes using an existing DB connection.
    Zero-overflow safe: scans only columns before `embed_vec`, then fetches timestamps
    solely for matched broadcast IDs.
    """
    if not scope.get("federated"):
        return {
            "federated": False,
            "broadcasts": [],
            "formatted": "",
        }
    if max_slots <= 0 or max_bytes <= 0:
        return {
            "federated": True,
            "role": scope.get("role", "mesh"),
            "broadcasts": [],
            "formatted": "",
        }

    cand_rows = conn.execute(
        """
        SELECT id, dept_id, title, summary, tags_json
        FROM memory_nodes
        WHERE superseded_by IS NULL
          AND node_kind != 'episodic_archived'
          AND tags_json LIKE '%"hub_broadcast"%'
        """
    ).fetchall()

    matched: List[Dict[str, Any]] = []
    for row in cand_rows:
        try:
            tags = json.loads(row["tags_json"] or "[]")
            if not isinstance(tags, list):
                tags = []
        except json.JSONDecodeError:
            tags = []
        if "hub_broadcast" not in tags:
            continue
        matched.append(
            {
                "id": int(row["id"]),
                "slot": _extract_broadcast_slot(tags),
                "dept_id": str(row["dept_id"] or ""),
                "title": str(row["title"] or "").strip(),
                "summary": str(row["summary"] or "").strip(),
                "tags": tags,
                "created_at": 0.0,
                "updated_at": 0.0,
            }
        )

    if not matched:
        return {
            "federated": True,
            "role": scope.get("role", "mesh"),
            "broadcasts": [],
            "formatted": "",
        }

    id_list = [m["id"] for m in matched]
    ts_map: Dict[int, Tuple[float, float]] = {}
    for off in range(0, len(id_list), 200):
        chunk = id_list[off : off + 200]
        placeholders = ",".join("?" for _ in chunk)
        ts_rows = conn.execute(
            f"""
            SELECT id, created_at, updated_at
            FROM memory_nodes
            WHERE superseded_by IS NULL AND id IN ({placeholders})
            """,
            chunk,
        ).fetchall()
        for tr in ts_rows:
            ts_map[int(tr["id"])] = (
                float(tr["created_at"] or 0.0),
                float(tr["updated_at"] or 0.0),
            )

    for m in matched:
        c_ts, u_ts = ts_map.get(m["id"], (0.0, 0.0))
        m["created_at"] = c_ts
        m["updated_at"] = u_ts

    matched.sort(key=lambda x: (x["updated_at"], x["id"]), reverse=True)
    seen_slots: Set[str] = set()
    broadcasts: List[Dict[str, Any]] = []
    for item in matched:
        sl = item["slot"]
        if sl in seen_slots:
            continue
        seen_slots.add(sl)
        broadcasts.append(item)
        if len(broadcasts) >= max_slots:
            break

    header = "📡 [联邦全局置顶状态广播]"
    header_bytes = len(header.encode("utf-8"))
    if header_bytes > max_bytes:
        formatted = _clamp_utf8_bytes(header, max_bytes)
    else:
        lines: List[str] = [header]
        used_bytes = header_bytes
        total_items = len(broadcasts)
        for idx, item in enumerate(broadcasts):
            remaining_items = total_items - idx
            avail_total = max_bytes - used_bytes - 1
            if avail_total <= 12:
                break
            fair_budget = max(48, (max_bytes - used_bytes - remaining_items) // remaining_items)
            line_budget = min(avail_total, fair_budget)
            dept_part = f"({item['dept_id']}) " if item["dept_id"] else ""
            title_flat = re.sub(r"\s+", " ", item["title"]).strip()
            summary_flat = re.sub(r"\s+", " ", item["summary"]).strip()
            if summary_flat and summary_flat != title_flat:
                raw_line = f"- [{item['slot']}] #{item['id']} {dept_part}{title_flat}: {summary_flat}"
            else:
                raw_line = f"- [{item['slot']}] #{item['id']} {dept_part}{title_flat}"
            clamped_line = _clamp_utf8_bytes(raw_line, line_budget)
            if not clamped_line:
                break
            lines.append(clamped_line)
            used_bytes += 1 + len(clamped_line.encode("utf-8"))
        formatted = "\n".join(lines)
        if len(formatted.encode("utf-8")) > max_bytes:
            formatted = _clamp_utf8_bytes(formatted, max_bytes)

    return {
        "federated": True,
        "role": scope.get("role", "mesh"),
        "broadcasts": broadcasts,
        "formatted": formatted,
    }


def list_active_hub_broadcasts(
    project_root: Optional[str] = None,
    max_slots: int = 3,
    max_bytes: int = 600,
) -> Dict[str, Any]:
    """
    List active federated `hub_broadcast` pinned status slots (deduplicated per slot,
    ordered by `updated_at DESC, id DESC`, formatted strictly <= `max_bytes` UTF-8 bytes).
    Non-federated standalone workspaces short-circuit with ZERO SQL queries and ZERO overhead.
    """
    scope = resolve_right_brain_scope(project_root)
    if not scope["federated"]:
        return {
            "federated": False,
            "broadcasts": [],
            "formatted": "",
        }
    if max_slots <= 0 or max_bytes <= 0 or not os.path.isfile(scope["db_path"]):
        return {
            "federated": True,
            "role": scope.get("role", "mesh"),
            "broadcasts": [],
            "formatted": "",
        }
    with _open_db(scope["db_path"]) as conn:
        return _list_active_hub_broadcasts_in_conn(
            conn,
            scope,
            max_slots=max_slots,
            max_bytes=max_bytes,
        )


def wakeup_right_brain(
    project_root: Optional[str],
    intent: str,
    targets: Optional[Sequence[str]] = None,
    max_tokens: int = 800,
    dept_id: str = "",
    allow_remote_embed: bool = True,
    min_score: float = 0.28,
    top_k: int = 5,
    adapter: Optional[EmbeddingAdapter] = None,
    now_ts: Optional[float] = None,
    coupled_neurons: Optional[Sequence[str]] = None,
    filter_dept: Optional[str] = None,
    include_broadcasts: bool = False,
) -> str:
    """
    Wake up Right Brain associative context within `max_tokens` budget.
    Returns `""` when no item clears the relevance threshold (zero noise).
    When `include_broadcasts=True` in federated mode, prepends the active
    `hub_broadcast_block` (capped <= 600 UTF-8 bytes) ahead of recalled context.
    """
    res = recall_right_brain(
        project_root=project_root,
        intent=intent,
        targets=targets,
        max_tokens=max_tokens,
        dept_id=dept_id,
        allow_remote_embed=allow_remote_embed,
        min_score=min_score,
        top_k=top_k,
        adapter=adapter,
        now_ts=now_ts,
        coupled_neurons=coupled_neurons,
        filter_dept=filter_dept,
    )
    formatted = str(res.get("formatted") or "")
    if include_broadcasts:
        bcast_block = str(res.get("hub_broadcast_block") or "")
        if bcast_block:
            return f"{bcast_block}\n\n{formatted}" if formatted else bcast_block
    return formatted


# ==============================================================================
# CLI Entrypoint
# ==============================================================================

def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="right_brain",
        description="Right Brain Associative Semantic, Document AST & Episodic Memory Engine",
    )
    sub = parser.add_subparsers(dest="command")

    # Module 1: bind / unbind / status
    p_bind = sub.add_parser("bind", help="Bind workspace to a federated project right-brain DB")
    p_bind.add_argument("--project", required=True, help="Federation project ID (e.g. sucad-pro)")
    p_bind.add_argument("--dept", default="", help="Department ID (e.g. marketing, SEO_GEO)")
    p_bind.add_argument(
        "--role",
        choices=list(FEDERATION_ROLES),
        default="mesh",
        help="Federation role: spoke (isolated upward reporting), hub (all-dept oversight), mesh (peer bidirectional)",
    )
    p_bind.add_argument("--root", default="", help="Workspace root directory")
    p_bind.add_argument("--json", action="store_true", help="Output JSON")

    p_unbind = sub.add_parser("unbind", help="Unbind workspace back to isolated local right-brain DB")
    p_unbind.add_argument("--root", default="", help="Workspace root directory")
    p_unbind.add_argument("--json", action="store_true", help="Output JSON")

    p_status = sub.add_parser("status", help="Show Right Brain scope, embedding provider & counts")
    p_status.add_argument("--root", default="", help="Workspace root directory")
    p_status.add_argument(
        "--ping",
        action="store_true",
        help="发起一次真实向量接口连通性自检 (Live embedding connectivity check)",
    )
    p_status.add_argument("--json", action="store_true", help="Output JSON")

    # Module 2: config / backfill-embeddings
    p_cfg = sub.add_parser("config", help="Configure cloud/local embedding provider")
    p_cfg.add_argument("--provider", choices=["auto", "gemini", "openai", "ollama", "local_idf"])
    p_cfg.add_argument("--api-key", default=None, help="API key (stored chmod 0600 outside repo)")
    p_cfg.add_argument("--base-url", default=None, help="Custom API base URL")
    p_cfg.add_argument("--model", default=None, help="Embedding model name")
    p_cfg.add_argument(
        "--keep-alive",
        default=None,
        help="Ollama model residency window (e.g. '3m', '5m', '0' to unload immediately)",
    )
    p_cfg.add_argument("--show", action="store_true", help="Display effective embedding config")
    p_cfg.add_argument("--json", action="store_true", help="Output JSON")

    p_backfill = sub.add_parser("backfill-embeddings", help="Backfill pending embeddings")
    p_backfill.add_argument("--root", default="", help="Workspace root directory")
    p_backfill.add_argument("--limit", type=int, default=500, help="Max items per table")
    p_backfill.add_argument("--json", action="store_true", help="Output JSON")

    # Module 3: index
    p_idx = sub.add_parser("index", help="Incrementally index business .md/.txt documents & synapses")
    p_idx.add_argument("--root", default="", help="Workspace root directory")
    p_idx.add_argument("--force", action="store_true", help="Force full re-index")
    p_idx.add_argument("--no-remote-embed", action="store_true", help="Skip remote embedding calls")
    p_idx.add_argument("--json", action="store_true", help="Output JSON")

    # Module 4: ingest-transcript / memorize
    p_ing = sub.add_parser("ingest-transcript", help="Incrementally capture episodic cards from JSONL transcript")
    p_ing.add_argument("--conversation-id", required=True, help="Conversation ID")
    p_ing.add_argument("--transcript", required=True, help="Path to transcript.jsonl")
    p_ing.add_argument("--root", default="", help="Workspace root directory")
    p_ing.add_argument("--allow-remote-embed", action="store_true", help="Allow remote embedding calls")
    p_ing.add_argument("--json", action="store_true", help="Output JSON")

    p_mem = sub.add_parser("memorize", help="Store a semantic crystallization node (with optional supersedes)")
    p_mem.add_argument("--title", required=True, help="Concise crystallization title")
    p_mem.add_argument("--summary", required=True, help="Core conclusion / business rule summary")
    p_mem.add_argument("--tags", default="", help="Comma-separated tags")
    p_mem.add_argument("--dept", default="", help="Department ID override")
    p_mem.add_argument("--supersedes", default="", help="Comma-separated obsolete node IDs to supersede")
    p_mem.add_argument("--related", default="", help="Comma-separated related node IDs")
    p_mem.add_argument(
        "--collapse-relays",
        action="store_true",
        help="Fold all active in-flight relay_checkpoint nodes for this workspace/dept into superseded_by=new_id",
    )
    p_mem.add_argument(
        "--broadcast",
        action="store_true",
        help="Publish as a federated hub_broadcast pinned status slot (hub/mesh only; forbidden for spoke)",
    )
    p_mem.add_argument(
        "--slot",
        default="",
        help="Broadcast slot key for same-slot auto-superseding (default: 'default')",
    )
    p_mem.add_argument(
        "--root",
        "--project-root",
        dest="root",
        default="",
        help="Workspace root directory",
    )
    p_mem.add_argument("--no-remote-embed", action="store_true", help="Skip remote embedding calls")
    p_mem.add_argument("--json", action="store_true", help="Output JSON")

    p_bcast = sub.add_parser("broadcasts", help="List active federated hub_broadcast pinned status slots")
    p_bcast.add_argument(
        "--root",
        "--project-root",
        dest="root",
        default="",
        help="Workspace root directory",
    )
    p_bcast.add_argument("--max-slots", type=int, default=3, help="Maximum broadcast slots to display")
    p_bcast.add_argument("--max-bytes", type=int, default=600, help="Maximum UTF-8 bytes for formatted block")
    p_bcast.add_argument("--json", action="store_true", help="Output JSON")

    p_cmp = sub.add_parser(
        "compact-episodic",
        help="Cold-archive aged or over-capacity episodic memory nodes",
    )
    p_cmp.add_argument(
        "--root",
        "--project-root",
        dest="root",
        default="",
        help="Workspace root directory",
    )
    p_cmp.add_argument("--dept", default="", help="Department ID override (ignored for spoke)")
    p_cmp.add_argument(
        "--all-depts",
        action="store_true",
        help="Compact across all departments (ignored for spoke)",
    )
    p_cmp.add_argument(
        "--max-age-days",
        type=int,
        default=None,
        help="Archive episodic nodes older than N days",
    )
    p_cmp.add_argument(
        "--keep-recent",
        type=int,
        default=None,
        help="Keep at least N most recent episodic nodes active per workspace/dept",
    )
    p_cmp.add_argument(
        "--max-active",
        type=int,
        default=None,
        help="Maximum active episodic nodes per workspace/dept",
    )
    p_cmp.add_argument(
        "--keep-vectors",
        action="store_true",
        help="Keep embed_vec BLOBs on archived nodes instead of clearing them",
    )
    p_cmp.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview compaction candidates without writing to DB",
    )
    p_cmp.add_argument("--json", action="store_true", help="Output JSON")

    # Module 5: recall / wakeup
    for sub_name in ("recall", "wakeup"):
        p_wk = sub.add_parser(sub_name, help="Hybrid anti-crosstalk Right Brain recall")
        p_wk.add_argument("query", nargs="?", default="", help="Query / task intent")
        p_wk.add_argument("-i", "--intent", default="", help="Task intent")
        p_wk.add_argument("-t", "--targets", nargs="*", default=[], help="Optional target hints")
        p_wk.add_argument("--max-tokens", type=int, default=800, help="Token budget cap")
        p_wk.add_argument("--dept", default="", help="Department ID override")
        p_wk.add_argument(
            "--filter-dept",
            default="",
            help="Optional department filter for hub/mesh recall (ignored for spoke)",
        )
        p_wk.add_argument("--root", default="", help="Workspace root directory")
        p_wk.add_argument("--no-remote-embed", action="store_true", help="Skip remote embedding calls")
        p_wk.add_argument("--json", action="store_true", help="Output JSON")

    return parser


def _parse_int_csv(raw: str) -> List[int]:
    out: List[int] = []
    for part in (raw or "").split(","):
        s = part.strip().lstrip("#")
        if s:
            out.append(int(s))
    return out


def main(argv: Optional[Sequence[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    cmd = args.command
    if cmd == "bind":
        res = bind_federation(args.root or None, args.project, dept_id=args.dept, role=args.role)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[RightBrain] Bound to federation project '{res['federation_project_id']}' "
                f"(dept={res['dept_id']}, role={res['role']}) -> {res['db_path']}"
            )
        return 0

    if cmd == "unbind":
        res = unbind_federation(args.root or None)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"[RightBrain] Unbound; using local isolated DB -> {res['db_path']}")
        return 0

    if cmd == "status":
        st = get_right_brain_status(args.root or None, ping=bool(args.ping))
        if args.json:
            print(json.dumps(st, ensure_ascii=False, indent=2))
        else:
            sc = st["scope"]
            em = st["embedding"]
            ct = st["counts"]
            embed_line = f"  embedding: provider={em['active_provider']} model={em['model'] or 'N/A'}"
            if em["active_provider"] == "ollama" and em.get("keep_alive") not in (None, ""):
                embed_line += f" keep_alive={em['keep_alive']}"
            lines = [
                f"[RightBrain] mode={sc['mode']} role={sc.get('role', 'local')} dept={sc['dept_id']} db={sc['db_path']}",
                embed_line,
                (
                    f"  sections={ct['doc_sections']} synapses={ct['doc_synapses']} "
                    f"semantic={ct['semantic_nodes_active']} episodic={ct['episodic_nodes_active']} "
                    f"superseded={ct['superseded_nodes']} pending_embed={ct['pending_embeddings']}"
                ),
            ]
            if "live_ping" in st:
                lines.append(f"  live_ping: {st['live_ping']['message']}")
            print("\n".join(lines))
        return 0

    if cmd == "config":
        has_updates = any(
            x is not None for x in (args.provider, args.api_key, args.base_url, args.model, args.keep_alive)
        )
        if has_updates:
            save_right_brain_config(
                provider=args.provider,
                api_key=args.api_key,
                base_url=args.base_url,
                model=args.model,
                keep_alive=args.keep_alive,
            )
        desc = EmbeddingAdapter().describe()
        if args.json or args.show or not has_updates:
            print(json.dumps(desc, ensure_ascii=False, indent=2))
        else:
            extra_ka = (
                f" keep_alive={desc['keep_alive']}"
                if desc["active_provider"] == "ollama" and desc.get("keep_alive") not in (None, "")
                else ""
            )
            print(
                f"[RightBrain] Config saved -> active_provider={desc['active_provider']}{extra_ka} ({desc['config_path']})"
            )
        return 0

    if cmd == "backfill-embeddings":
        res = backfill_embeddings(args.root or None, limit=args.limit)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[RightBrain] Backfilled sections={res['updated_sections']}, "
                f"nodes={res['updated_nodes']}, remaining_pending={res.get('remaining_pending', 0)} "
                f"via {res['active_provider']}"
            )
        return 0

    if cmd == "index":
        res = index_documents(
            args.root or None,
            force=bool(args.force),
            allow_remote_embed=not bool(args.no_remote_embed),
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[RightBrain] Indexed scanned={res['scanned_files']} updated={res['updated_files']} "
                f"sections={res['total_sections']} synapses={res['total_synapses']}"
            )
        return 0

    if cmd == "ingest-transcript":
        res = ingest_transcript_incremental(
            args.root or None,
            conversation_id=args.conversation_id,
            transcript_path=args.transcript,
            allow_remote_embed=bool(args.allow_remote_embed),
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[RightBrain] Transcript ingested={res['ingested']} "
                f"skipped_noise={res['skipped_noise']} offset={res['new_offset']}"
            )
        return 0

    if cmd == "memorize":
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        sup_ids = _parse_int_csv(args.supersedes)
        rel_ids = _parse_int_csv(args.related)
        try:
            res = memorize_node(
                args.root or None,
                title=args.title,
                summary=args.summary,
                tags=tags,
                dept_id=args.dept,
                supersedes_ids=sup_ids,
                related_ids=rel_ids,
                allow_remote_embed=not bool(args.no_remote_embed),
                collapse_relays=bool(args.collapse_relays),
                broadcast=bool(args.broadcast),
                slot=args.slot,
            )
        except PermissionError as exc:
            if args.json:
                print(
                    json.dumps(
                        {"ok": False, "error": str(exc), "code": "BROADCAST_FORBIDDEN"},
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                print(f"[RightBrain] ERROR: {exc}", file=sys.stderr)
            return 2
        except ValueError as exc:
            if args.json:
                print(
                    json.dumps(
                        {"ok": False, "error": str(exc), "code": "INVALID_ARGUMENT"},
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                print(f"[RightBrain] ERROR: {exc}", file=sys.stderr)
            return 2

        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            extras: List[str] = [f"superseded={res['superseded_ids']}"]
            if res.get("collapsed_relays"):
                extras.append(f"collapsed_relays={res['collapsed_relays']}")
            if res.get("broadcast"):
                extras.append(
                    f"broadcast=True slot={res['slot']} superseded_broadcasts={res['superseded_broadcasts']}"
                )
            print(f"[RightBrain] Memorized semantic node #{res['node_id']} ({', '.join(extras)})")
        return 0

    if cmd == "broadcasts":
        res = list_active_hub_broadcasts(
            args.root or None,
            max_slots=args.max_slots,
            max_bytes=args.max_bytes,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif res["formatted"]:
            print(res["formatted"])
        return 0

    if cmd == "compact-episodic":
        res = compact_episodic_nodes(
            args.root or None,
            dept_id=(args.dept or None),
            all_depts=bool(args.all_depts),
            max_age_days=args.max_age_days,
            keep_recent=args.keep_recent,
            max_active=args.max_active,
            clear_vectors=not bool(args.keep_vectors),
            dry_run=bool(args.dry_run),
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            mode_tag = "DRY-RUN" if res["dry_run"] else "APPLIED"
            freed = res["estimated_freed_embed_bytes"] if res["dry_run"] else res["freed_embed_bytes"]
            print(
                f"[RightBrain] Compact episodic ({mode_tag}): scanned={res['scanned']} "
                f"candidates={res['candidates']} archived={res['archived']} "
                f"(age={res['archived_by_age']}, cap={res['archived_by_cap']}) "
                f"protected={res['protected']} remaining_active={res['remaining_active']} "
                f"freed_bytes={freed}"
            )
        return 0

    if cmd in ("recall", "wakeup"):
        intent = (args.intent or args.query or "").strip()
        res = recall_right_brain(
            args.root or None,
            intent=intent,
            targets=args.targets,
            max_tokens=args.max_tokens,
            dept_id=args.dept,
            allow_remote_embed=not bool(args.no_remote_embed),
            filter_dept=(args.filter_dept or None),
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            out_parts: List[str] = []
            if cmd == "wakeup" and res.get("hub_broadcast_block"):
                out_parts.append(str(res["hub_broadcast_block"]))
            if res.get("formatted"):
                out_parts.append(str(res["formatted"]))
            if out_parts:
                print("\n\n".join(out_parts))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
