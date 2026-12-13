#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
neural_mcp_server.py (v3.0 Stdio MCP Server) - 仿生神经记忆路由本地 MCP 服务
==============================================================================
100% Python 标准库零依赖实现 Model Context Protocol (MCP) Stdio 传输协议：
- 自动兼容换行符分隔 JSON-RPC 2.0 (MCP 2024-11-05 / 2025-03-26 标准) 与
  `Content-Length:` 头部帧格式；
- 暴露 7 个核心外科手术工具（左脑 3 + 右脑 3 + 原子封版结单 1）：
  1. `neural_wakeup(intent, targets, max_tokens, project_root)`
  2. `slice_rules(rule_ids, max_chars_per_rule, project_root)`
  3. `locate_symbols(query, file_filter, limit, project_root)`
  4. `right_brain_memorize(title, summary, tags, dept_id, supersedes_ids, related_ids, collapse_relays, broadcast, slot, project_root)`
  5. `right_brain_recall(intent, targets, max_tokens, dept_id, project_root)`
  6. `right_brain_federation(action, federation_project_id, dept_id, project_root)`
  7. `memory_seal(card, project_root, dry_run, auto_split, skip_right_brain)`
==============================================================================
"""

import argparse
import json
import os
import sys
import traceback
from typing import Any, Dict, Optional, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from neural_router import (  # noqa: E402
    DEFAULT_ROOT,
    locate_symbols,
    neural_wakeup,
    slice_rules,
)

SERVER_NAME = "neural-memory-router"
SERVER_VERSION = "3.0.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"


def _load_right_brain_module():
    import right_brain as _rb  # type: ignore

    return _rb


def _load_memory_seal_module():
    """Load atomic closing-card engine from sibling `memory_seal.py` or `seal_memory.py`."""
    if SCRIPT_DIR not in sys.path:
        sys.path.insert(0, SCRIPT_DIR)
    candidates = []
    for mod_name in ("memory_seal", "seal_memory"):
        if os.path.isfile(os.path.join(SCRIPT_DIR, f"{mod_name}.py")):
            candidates.append(mod_name)
    for mod_name in ("memory_seal", "seal_memory"):
        if mod_name not in candidates:
            candidates.append(mod_name)

    last_exc: Optional[Exception] = None
    for mod_name in candidates:
        try:
            return __import__(mod_name)
        except ModuleNotFoundError as exc:
            if exc.name == mod_name:
                last_exc = exc
                continue
            raise
    raise ModuleNotFoundError(
        f"Neither 'memory_seal.py' nor 'seal_memory.py' could be loaded from {SCRIPT_DIR}"
    ) from last_exc


def _to_bool(val: Any, default: bool = False) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("1", "true", "yes", "on")
    return bool(val)


def build_tools_schema(default_root: str) -> list:
    return [
        {
            "name": "neural_wakeup",
            "description": (
                "Thalamus spreading-activation memory router. Always call before analyzing complex logic or editing large source files. "
                "Given a task intent or target file:line/symbol list (e.g. ['src/engine.py:500']), returns a <6 KB surgical memory capsule "
                "with exact StartLine..EndLine symbol spans, neuron code guards, 1-hop cross-hub side-effect warnings, "
                "cold-archive rule slices, and right-brain business/decision context. | "
                "丘脑突触扩散唤醒路由器 (Thalamus Spreading Activation)：在分析复杂逻辑或修改巨石源码前必须首先调用。"
                "输入任务意图 (intent) 或拟触碰的文件/行号/函数名 (targets，如 ['src/engine.py:500'])，"
                "返回 < 6 KB 的高纯度外科手术记忆微胶囊（含靶标函数精确起止行号 StartLine..EndLine、"
                "主神经元物理守卫、1 跳跨中枢副作用预警、海马体冷库铁律精准切片及胼胝体动态融合的右脑业务文稿/决策脉络）。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "intent": {
                        "type": "string",
                        "description": "Natural-language or technical task intent | 自然语言或技术修改意图",
                    },
                    "targets": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "List of target file:line locations, symbol names, or rule IDs (e.g. ['src/engine.py:500', 'Rule 1']) | "
                            "拟触碰的文件:行号、函数名或规则号列表（例：['src/engine.py:500', 'Rule 1']）"
                        ),
                    },
                    "max_tokens": {
                        "type": "integer",
                        "description": "Maximum token budget for the returned memory capsule (default: 4500) | 返回记忆胶囊的 Token 预算上限，默认 4500",
                        "default": 4500,
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                },
            },
        },
        {
            "name": "slice_rules",
            "description": (
                "Hippocampus O(1) byte-offset rule slicer: fetches the full specification and derivation of any archived "
                "`Rule N` from cold volumes via `.memory_cache/hippocampus.db` without reading large archive files. | "
                "海马体冷库铁律字节级直切器：按 `.memory_cache/hippocampus.db` 记录的精确字节偏移 O(1) 切出任意 "
                "`Rule N` 在冷归档分卷中的完整详案与数学推导，彻底免除翻阅几百 KB 历史归档大文件。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "rule_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "List of integer rule IDs to retrieve (e.g. [1, 2]) | 要调阅的铁律编号数组（例：[1, 2]）",
                    },
                    "max_chars_per_rule": {
                        "type": "integer",
                        "description": "Max characters per rule (default: 3600; pass 0 for no truncation) | 单条规则返回最大字符数（默认 3600，传 0 表示不截断）",
                        "default": 3600,
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                },
                "required": ["rule_ids"],
            },
        },
        {
            "name": "locate_symbols",
            "description": (
                "Hippocampus repository symbol and document-section locator: resolves functions, classes, modules, `.md/.txt` headings, "
                "or `file:line` queries to exact `[StartLine..EndLine]` ranges in milliseconds for targeted `read_file` slicing. | "
                "海马体全库源码符号与业务文稿章节定位器：毫秒级查询任意函数、类、模块、`.md/.txt` 章节或 `file:line` "
                "在源码与业务长文档中的精确起止行号 `[StartLine..EndLine]`，便于随后用 `read_file` 精准区间直读。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Function name, class name, document heading, keyword, or `file:line` | 函数名、类名、文稿章节名、关键词或 `file:line`",
                    },
                    "file_filter": {
                        "type": "string",
                        "description": "Optional filename substring filter (e.g. `.md` or a module name) | 可选文件名过滤子串（如 `.md` 或模块名）",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 15) | 最大返回条数，默认 15",
                        "default": 15,
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                },
                "required": ["query"],
            },
        },
        {
            "name": "right_brain_memorize",
            "description": (
                "Right-brain long-term semantic memory writer: stores confirmed business decisions, pricing updates, "
                "operational conclusions, or architecture consensus as structured semantic nodes. Supports `supersedes_ids` "
                "to demote replaced legacy decisions into history, `collapse_relays` to fold recent auto-relay checkpoints, "
                "and `broadcast`/`slot` to publish pinned star-federation status slots (hub/mesh roles only). | "
                "右脑长期语义结晶写入器：将经过确认的业务决策、定价变更、运营定论或关键架构共识提炼为高纯度语义记忆节点写入项目右脑，"
                "支持通过 `supersedes_ids` 标记被新决策推翻替代的旧方案 ID（旧方案自动降级为历史演进底座，不再作为主结论误导），"
                "支持通过 `collapse_relays` 自动坍缩历史自动接力草稿，以及通过 `broadcast`/`slot` 在联邦 hub/mesh 角色下发布全局置顶状态广播槽。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Concise title summarizing the decision, policy, or conclusion | 语义结晶标题（简明概括核心决策、定价或业务定论）",
                    },
                    "summary": {
                        "type": "string",
                        "description": "High-density long-term semantic conclusion body (never paste raw tool logs) | 高纯度长期语义结论正文（严禁粘贴工具原始日志）",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional business/topic tags (e.g. ['pricing', 'release']) | 可选业务标签数组（例：['定价', '发布']）",
                    },
                    "dept_id": {
                        "type": "string",
                        "description": "Optional department identifier (e.g. 'marketing', 'SEO_GEO') | 可选部门标识（例：'marketing', 'SEO_GEO'）",
                    },
                    "supersedes_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "Integer IDs of superseded legacy memory nodes replaced by this decision | 被本次新决策推翻替代的旧记忆节点整数 ID 数组",
                    },
                    "related_ids": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "Integer IDs of related memory nodes | 关联记忆节点整数 ID 数组",
                    },
                    "collapse_relays": {
                        "type": "boolean",
                        "description": (
                            "Optional: if true, fold recent uncollapsed auto-relay checkpoints (`auto_relay`) into this node (default: false) | "
                            "可选：若为 true，写入语义结晶后自动将近期未坍缩的自动接力快照 (auto_relay) 折叠归并至本节点，默认 false"
                        ),
                        "default": False,
                    },
                    "broadcast": {
                        "type": "boolean",
                        "description": (
                            "Optional: if true, publish a pinned star-federation broadcast (`hub_broadcast`); allowed only for hub/mesh roles "
                            "(spoke calls fail with BROADCAST_FORBIDDEN; default: false) | "
                            "可选：若为 true，发布星型联邦全局置顶状态广播 (hub_broadcast)；仅 hub/mesh 角色允许，spoke 越权调用将被拒绝 (BROADCAST_FORBIDDEN)，默认 false"
                        ),
                        "default": False,
                    },
                    "slot": {
                        "type": "string",
                        "description": (
                            "Optional: global status slot key used with `broadcast=true` (e.g. 'global_baseline', 'qa_standard'); "
                            "newer broadcasts replace the same slot (default: empty string) | "
                            "可选：配合 broadcast=true 使用的全局状态槽标识（例：'global_baseline'、'qa_standard'），同槽位新广播自动顶替旧广播，默认空字符串"
                        ),
                        "default": "",
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                },
                "required": ["title", "summary"],
            },
        },
        {
            "name": "right_brain_recall",
            "description": (
                "Right-brain semantic recall and episodic business wakeup: retrieves exact `.md/.txt` document sections "
                "`[LStart..LEnd]` (with 1-hop cross-document coupling alerts) alongside cross-session episodic chats and long-term semantic decision history. | "
                "右脑语义联想与业务情景唤醒器：直接检索正式业务 `.md/.txt` 精确章节 `[LStart..LEnd]`（含跨文稿 1 跳锚点耦合预警）"
                "以及跨会话日常聊天情景与长期语义演进记忆。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "intent": {
                        "type": "string",
                        "description": "Business intent, planning topic, or historical decision query to recall | 要唤醒的业务意图、策划主题或历史决策问题",
                    },
                    "targets": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of target document paths or anchor hints | 可选目标文稿路径或锚点提示列表",
                    },
                    "max_tokens": {
                        "type": "integer",
                        "description": "Maximum token budget for recalled context (default: 1500) | 返回内容的 Token 预算上限，默认 1500",
                        "default": 1500,
                    },
                    "dept_id": {
                        "type": "string",
                        "description": (
                            "Optional department ID (grants a 1.20x affinity boost to the current department in federated mode) | "
                            "可选当前部门 ID（同项目跨部门联邦共享时赋予本部门 ×1.20 亲和加权）"
                        ),
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                },
                "required": ["intent"],
            },
        },
        {
            "name": "right_brain_federation",
            "description": (
                "Right-brain status and cross-department project federation manager: inspect storage stats and vector backend health (`status`), "
                "bind this workspace to a shared project ID for cross-department memory sharing with strict physical isolation across distinct projects (`bind`), "
                "or detach back to a private repo store (`unbind`). | "
                "右脑状态与同项目跨部门联邦共享管理器：查看右脑存储统计与向量后端状态（status），"
                "或将当前工作区绑定到指定共享项目标识实现跨部门记忆互通（bind，异构项目严格物理分库隔离），"
                "或解绑回退至本仓独立私有库（unbind）。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["status", "bind", "unbind"],
                        "description": "Operation type: 'status', 'bind', or 'unbind' | 操作类型：'status' / 'bind' / 'unbind'",
                        "default": "status",
                    },
                    "federation_project_id": {
                        "type": "string",
                        "description": "Required when action='bind': shared project identifier (e.g. 'my-project') | 当 action='bind' 时必填的共享项目标识（如 'my-project'）",
                    },
                    "dept_id": {
                        "type": "string",
                        "description": "Optional department identifier for this workspace (e.g. 'marketing', 'SEO_GEO') | 可选当前工作区所属部门标识（如 'marketing', 'SEO_GEO'）",
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                },
                "required": ["action"],
            },
        },
        {
            "name": "memory_seal",
            "description": (
                "Atomic single-card memory sealing engine (Atomic Memory Seal): accepts a structured closing card (`card`), "
                "runs 45KB byte-wall preflight checks (with optional `auto_split` cold-volume rotation), transactionally updates "
                "all three-tier memory ledgers and SSoT anchors, verifies dual physical audit gates with automatic 100% rollback on failure, "
                "and refreshes the hippocampus index and right-brain semantic memory. | "
                "单卡填报·一键原子结单分账引擎 (Atomic Memory Seal)：接收单张结构化结单卡 (card)，"
                "自动执行 45KB 字节墙预检（可选 auto_split 自动切分冷分卷）、事务级同步写入三级记忆全部账本与 SSoT 锚点、"
                "跑通双核物理门禁校验（校验失败时 100% 自动回滚至写前快照，绝不留脏状态），并自动刷新海马体索引与右脑语义结晶。"
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "card": {
                        "anyOf": [
                            {
                                "type": "object",
                                "properties": {
                                    "rule_title": {"type": "string", "description": "Required: title of the new engineering rule | 必填：新铁律标题"},
                                    "neuron": {"type": "string", "description": "Required: target neuron ID or hub name | 必填：所属神经元标识或中枢名称"},
                                    "radar_line": {"type": "string", "description": "Required: single-line high-density guardrail summary for the radar index | 必填：单行高密度避坑雷达摘要"},
                                    "rule_body": {"type": "string", "description": "Required: detailed cold-archive rule specification | 必填：冷归档铁律正文详案"},
                                    "changelog_title": {"type": "string", "description": "Required: changelog entry title | 必填：演进变更记录标题"},
                                    "changelog_body": {"type": "string", "description": "Required: changelog entry body | 必填：演进变更记录正文"},
                                    "handover_bullet": {"type": "string", "description": "Required: hot-memory PROJECT_HANDOVER summary bullet | 必填：热记忆 PROJECT_HANDOVER 摘要条目"},
                                    "rule_id": {"description": "Optional: explicit rule ID (integer or 'Rule N'); auto-incremented if omitted | 可选：指定铁律编号（整数或 'Rule N'），省略则自动递增"},
                                    "version": {"type": "string", "description": "Optional: target version string (e.g. 'v3.1.0'); omitted keeps current version locked | 可选：目标版本号（如 'v3.1.0'）；省略则严锁当前版本不动"},
                                    "date": {"type": "string", "description": "Optional: closing date in YYYY-MM-DD format | 可选：结单日期 YYYY-MM-DD"},
                                    "domain_tag": {"type": "string", "description": "Optional: domain tag | 可选：域标签"},
                                    "handover_changelog_bullet": {"type": "string", "description": "Optional: single-line hot-memory changelog bullet | 可选：热记忆版本演进单行摘要"},
                                    "memorize_title": {"type": "string", "description": "Optional: right-brain semantic memory title | 可选：右脑语义结晶标题"},
                                    "memorize_summary": {"type": "string", "description": "Optional: right-brain semantic memory summary body | 可选：右脑语义结晶正文"},
                                    "tags": {
                                        "type": "array",
                                        "items": {"type": "string"},
                                        "description": "Optional: list of right-brain semantic memory tags | 可选：右脑语义结晶标签数组",
                                    },
                                },
                                "required": [
                                    "rule_title",
                                    "neuron",
                                    "radar_line",
                                    "rule_body",
                                    "changelog_title",
                                    "changelog_body",
                                    "handover_bullet",
                                ],
                            },
                            {
                                "type": "string",
                                "description": "JSON string representation of the structured closing card | 结构化结单卡的 JSON 字符串形式",
                            },
                        ],
                        "description": (
                            "Structured closing card object or equivalent JSON string. Required fields: rule_title, neuron, radar_line, rule_body, changelog_title, changelog_body, handover_bullet; "
                            "optional: rule_id, version, date, domain_tag, handover_changelog_bullet, memorize_title, memorize_summary, tags. | "
                            "结构化单卡结单对象（object）或等价 JSON 字符串。"
                            "必填字段：rule_title, neuron, radar_line, rule_body, changelog_title, changelog_body, handover_bullet；"
                            "可选字段：rule_id, version, date, domain_tag, handover_changelog_bullet, memorize_title, memorize_summary, tags。"
                        ),
                    },
                    "project_root": {
                        "type": "string",
                        "description": f"Optional project root directory (defaults to {default_root}) | 可选项目根目录（默认绑定 {default_root}）",
                    },
                    "dry_run": {
                        "type": "boolean",
                        "description": "Optional: if true, run preflight validation and preview changes without writing files (default: false) | 可选：若为 true，仅执行预检与变更计划推演而不落盘修改文件，默认 false",
                        "default": False,
                    },
                    "auto_split": {
                        "type": "boolean",
                        "description": "Optional: if true, automatically rotate to a new cold archive volume when nearing the 42-45 KB byte wall (default: false) | 可选：若为 true，当冷主档逼近 42~45 KB 字节墙时自动切出下一纪元冷分卷，默认 false",
                        "default": False,
                    },
                    "skip_right_brain": {
                        "type": "boolean",
                        "description": "Optional: if true, skip post-seal right-brain indexing and semantic crystallization (default: false) | 可选：若为 true，跳过结单后的右脑索引与语义结晶刷新，默认 false",
                        "default": False,
                    },
                },
                "required": ["card"],
            },
        },
    ]


def read_mcp_message(stdin_buf) -> Tuple[Optional[Dict[str, Any]], str]:
    """
    Read one JSON-RPC message from binary stdin.
    Returns `(msg_dict, framing_mode)` where `framing_mode` is `'line'` or `'lsp'`.
    """
    while True:
        first_line = stdin_buf.readline()
        if not first_line:
            return None, "line"
        stripped = first_line.strip()
        if not stripped:
            continue

        if stripped.lower().startswith(b"content-length:"):
            content_len = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr_line = stdin_buf.readline()
                if not hdr_line or hdr_line in (b"\r\n", b"\n"):
                    break
            body = stdin_buf.read(content_len)
            return json.loads(body.decode("utf-8", errors="replace")), "lsp"

        return json.loads(stripped.decode("utf-8", errors="replace")), "line"


def write_mcp_message(stdout_buf, payload: Dict[str, Any], framing_mode: str = "line"):
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if framing_mode == "lsp":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stdout_buf.write(header + raw)
    else:
        stdout_buf.write(raw + b"\n")
    stdout_buf.flush()


def handle_request(req: Dict[str, Any], default_root: str) -> Optional[Dict[str, Any]]:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if req_id is None:
        return None

    if method == "initialize":
        client_proto = params.get("protocolVersion") or DEFAULT_PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_proto,
                "capabilities": {
                    "tools": {"listChanged": False},
                },
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": SERVER_VERSION,
                },
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": build_tools_schema(default_root)},
        }

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": []}}

    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": []}}

    if method == "tools/call":
        tool_name = params.get("name", "")
        args = params.get("arguments") or {}
        proj_root = args.get("project_root") or default_root
        try:
            if tool_name == "neural_wakeup":
                text = neural_wakeup(
                    intent=str(args.get("intent", "")),
                    targets=list(args.get("targets") or []),
                    max_tokens=int(args.get("max_tokens", 4500)),
                    project_root=proj_root,
                    include_right_brain=bool(args.get("include_right_brain", True)),
                )
            elif tool_name == "slice_rules":
                text = slice_rules(
                    rule_ids=list(args.get("rule_ids") or []),
                    max_chars_per_rule=int(args.get("max_chars_per_rule", 3600)),
                    project_root=proj_root,
                )
            elif tool_name == "locate_symbols":
                text = locate_symbols(
                    query=str(args.get("query", "")),
                    file_filter=str(args.get("file_filter", "")),
                    limit=int(args.get("limit", 15)),
                    project_root=proj_root,
                )
            elif tool_name == "right_brain_memorize":
                rb = _load_right_brain_module()
                title = str(args.get("title") or "").strip()
                summary = str(args.get("summary") or "").strip()
                if not title or not summary:
                    raise ValueError("Both 'title' and 'summary' are required for right_brain_memorize.")
                sup_ids = [int(x) for x in (args.get("supersedes_ids") or [])]
                rel_ids = [int(x) for x in (args.get("related_ids") or [])]
                tags = [str(t).strip() for t in (args.get("tags") or []) if str(t).strip()]
                collapse_relays = _to_bool(args.get("collapse_relays"), default=False)
                broadcast = _to_bool(args.get("broadcast"), default=False)
                slot = str(args.get("slot") or "").strip()
                try:
                    mem_res = rb.memorize_node(
                        proj_root,
                        title=title,
                        summary=summary,
                        tags=tags,
                        dept_id=str(args.get("dept_id") or ""),
                        supersedes_ids=sup_ids,
                        related_ids=rel_ids,
                        collapse_relays=collapse_relays,
                        broadcast=broadcast,
                        slot=slot,
                    )
                except PermissionError as perm_exc:
                    err_payload = {
                        "ok": False,
                        "error_code": "BROADCAST_FORBIDDEN",
                        "error": str(perm_exc),
                    }
                    return {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(err_payload, ensure_ascii=False, indent=2),
                                }
                            ],
                            "isError": True,
                        },
                    }
                text = json.dumps(mem_res, ensure_ascii=False, indent=2)
            elif tool_name == "right_brain_recall":
                rb = _load_right_brain_module()
                intent_str = str(args.get("intent") or "").strip()
                if not intent_str:
                    raise ValueError("'intent' is required for right_brain_recall.")
                if rb.discover_business_documents(proj_root):
                    rb.index_documents(proj_root, allow_remote_embed=False)
                rec_res = rb.recall_right_brain(
                    proj_root,
                    intent=intent_str,
                    targets=list(args.get("targets") or []),
                    max_tokens=int(args.get("max_tokens", 1500)),
                    dept_id=str(args.get("dept_id") or ""),
                )
                text = (
                    str(rec_res.get("formatted") or "")
                    or "[RightBrain] 未检索到超过相关性阈值的右脑业务文稿或历史对话记忆（零噪声静默）。"
                )
            elif tool_name == "right_brain_federation":
                rb = _load_right_brain_module()
                action = str(args.get("action") or "status").strip().lower()
                if action == "status":
                    fed_res = rb.get_right_brain_status(proj_root)
                elif action == "bind":
                    fed_id = str(args.get("federation_project_id") or "").strip()
                    if not fed_id:
                        raise ValueError("'federation_project_id' is required when action='bind'.")
                    fed_res = rb.bind_federation(
                        proj_root,
                        fed_id,
                        dept_id=str(args.get("dept_id") or ""),
                    )
                elif action == "unbind":
                    fed_res = rb.unbind_federation(proj_root)
                else:
                    raise ValueError(f"Unsupported right_brain_federation action: {action}")
                text = json.dumps(fed_res, ensure_ascii=False, indent=2)
            elif tool_name == "memory_seal":
                seal_mod = _load_memory_seal_module()
                raw_card = args.get("card")
                if raw_card is None:
                    raise ValueError("'card' is required for memory_seal.")
                if isinstance(raw_card, str):
                    try:
                        parsed_card = json.loads(raw_card)
                    except json.JSONDecodeError as je:
                        err_payload = {
                            "ok": False,
                            "rolled_back": False,
                            "error_code": "INVALID_CARD_JSON",
                            "error": f"Failed to parse 'card' JSON string: {je}",
                        }
                        return {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "result": {
                                "content": [
                                    {
                                        "type": "text",
                                        "text": json.dumps(err_payload, ensure_ascii=False, indent=2),
                                    }
                                ],
                                "isError": True,
                            },
                        }
                elif isinstance(raw_card, dict):
                    parsed_card = raw_card
                else:
                    raise ValueError("'card' must be a JSON object or JSON string.")

                seal_res = seal_mod.seal_memory_card(
                    project_root=proj_root,
                    card=parsed_card,
                    dry_run=_to_bool(args.get("dry_run"), default=False),
                    auto_split=_to_bool(args.get("auto_split"), default=False),
                    skip_right_brain=_to_bool(args.get("skip_right_brain"), default=False),
                )
                text = json.dumps(seal_res, ensure_ascii=False, indent=2)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": text}],
                        "isError": not bool(seal_res.get("ok")),
                    },
                }
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {tool_name}"},
                }

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "isError": False,
                },
            }
        except Exception as exc:
            err_detail = f"[MCP Tool Error in {tool_name}] {exc}\n{traceback.format_exc()}"
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": err_detail}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main():
    parser = argparse.ArgumentParser(description="Biomimetic Neural Memory Router Stdio MCP Server v3.0")
    parser.add_argument(
        "--project-root",
        "-d",
        default=DEFAULT_ROOT,
        help="Default bound project root directory | 默认绑定的项目根目录",
    )
    args = parser.parse_args()
    default_root = os.path.abspath(args.project_root)

    stdin_buf = sys.stdin.buffer
    stdout_buf = sys.stdout.buffer

    while True:
        try:
            msg, framing = read_mcp_message(stdin_buf)
            if msg is None:
                break
            resp = handle_request(msg, default_root)
            if resp is not None:
                write_mcp_message(stdout_buf, resp, framing_mode=framing)
        except Exception as e:
            sys.stderr.write(f"[neural_mcp_server fatal loop error] {e}\n")
            sys.stderr.flush()


if __name__ == "__main__":
    main()
