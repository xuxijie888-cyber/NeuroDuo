#!/usr/bin/env python3
"""256k Hardware Context Watermark Fuse & Cross-Session Relay Hook for Antigravity.

100% Python 3.8+ standard library, zero third-party dependencies, Fail-Open by design:
- Reads live conversation protobuf watermarks from Antigravity SQLite (`<cid>.db`) in read-only mode.
- Detects post-compaction (`STEP_CHECKPOINT`) state accurately to prevent false-positive blocks.
- Supports four lifecycle events:
  1. `SessionStart`: Auto-mounts `.memory_cache/SESSION_RELAY.md` (<48h) for seamless cross-session relay.
  2. `PreInvocation`: Resets auto-relay hop count on human input and injects real-time context gauge warning at >= 72%.
  3. `PreToolUse`: Blocks large `read_file` expansions at >= 84% (`215.0k`, allowing <=60-line narrow closing
     slices up to 90%) and blocks all non-exempt `read_file` calls at >= 90% (`230.4k`).
  4. `Stop`: Enqueues pending auto-relay job and pokes `desktop-context` sidecar when `SESSION_RELAY.md` is ready.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
from typing import Any, Dict, List, Optional, Tuple
import urllib.parse
import urllib.request
import uuid


DEFAULT_BUDGET = 256_000
WARN_RATIO = 0.72       # 184,320 / 256,000
LARGE_WINDOW_ADAPTIVE_RATIO = 0.62
LARGE_WINDOW_BUDGET_FLOOR = 450_000
SOFT_FUSE_RATIO = 0.84  # 215,040 / 256,000
HARD_FUSE_RATIO = 0.90  # 230,400 / 256,000
MAX_NARROW_SLICE_LINES = 60
DEFAULT_RUN_COMMAND_TIMEOUT_SECONDS = 180
RELAY_MAX_AGE_SECONDS = 48 * 3600
POST_COMPACTION_BASELINE_TOKENS = 30_000
DEFAULT_MAX_AUTO_RELAY_HOPS = 5
AUTO_RELAY_FRESH_SECONDS = 900
AUTO_RELAY_PROMPT_PREFIX = "[🔗 Three-Tier Memory 自动跨窗接力"
HOOK_ERROR_LOG_MAX_BYTES = 262_144  # 256 KB
HOOK_ERROR_LOG_KEEP_BYTES = 65_536  # 64 KB

# CortexStep oneof payload field numbers (aligned with agy 1.4.4 / context_report.py)
STEP_VIEW_FILE = 14
STEP_USER_INPUT = 19
STEP_PLANNER_RESPONSE = 20
STEP_CHECKPOINT = 30
STEP_GENERIC = 140

# CortexStepType enum values
USER_INPUT_STEP_TYPE = 14
PLANNER_RESPONSE_STEP_TYPE = 15
CHECKPOINT_STEP_TYPE = 23
GENERIC_TYPE = 132
STATUS_DONE = 3
ORIGINAL_STEP_TYPE_URL = "/gemini_coder.Step"

# TopLevelTokenGroup.type values
TOKEN_SYSTEM_PROMPT, TOKEN_TOOLS, TOKEN_RULES, TOKEN_MCP_TOOLS, TOKEN_SKILLS = 1, 2, 3, 4, 5
TOKEN_SUBAGENTS, TOKEN_CHAT_MESSAGES, TOKEN_WORKFLOWS, TOKEN_PLUGINS, TOKEN_FLOWS = 6, 7, 8, 9, 10

CAT_USER, CAT_AGENT, CAT_TOOL, CAT_CHECKPOINT, CAT_SYSTEM = 0, 1, 2, 3, 4

STEP_TYPES: Dict[str, int] = {
    "UNSPECIFIED": 0, "DUMMY": 1, "FINISH": 2, "PLAN_INPUT": 3, "MQUERY": 4, "CODE_ACTION": 5,
    "GIT_COMMIT": 6, "GREP_SEARCH": 7, "VIEW_FILE": 8, "LIST_DIRECTORY": 9, "COMPILE": 10,
    "VIEW_CODE_ITEM": 13, "USER_INPUT": 14, "PLANNER_RESPONSE": 15, "ERROR_MESSAGE": 17,
    "RUN_COMMAND": 21, "CHECKPOINT": 23, "PROPOSE_CODE": 24, "FIND": 25, "SUGGESTED_RESPONSES": 27,
    "COMMAND_STATUS": 28, "MEMORY": 29, "READ_URL_CONTENT": 31, "VIEW_CONTENT_CHUNK": 32,
    "SEARCH_WEB": 33, "RETRIEVE_MEMORY": 34, "MCP_TOOL": 38, "MANAGER_FEEDBACK": 39,
    "TOOL_CALL_PROPOSAL": 40, "TOOL_CALL_CHOICE": 41, "TRAJECTORY_CHOICE": 42, "CLIPBOARD": 45,
    "VIEW_FILE_OUTLINE": 47, "POST_PR_REVIEW": 49, "LIST_RESOURCES": 51, "READ_RESOURCE": 52,
    "LINT_DIFF": 53, "FIND_ALL_REFERENCES": 54, "BRAIN_UPDATE": 55, "OPEN_BROWSER_URL": 56,
    "RUN_EXTENSION_CODE": 57, "PROPOSAL_FEEDBACK": 59, "TRAJECTORY_SEARCH": 60,
    "EXECUTE_BROWSER_JAVASCRIPT": 61, "LIST_BROWSER_PAGES": 62, "CAPTURE_BROWSER_SCREENSHOT": 63,
    "CLICK_BROWSER_PIXEL": 64, "READ_TERMINAL": 65, "CAPTURE_BROWSER_CONSOLE_LOGS": 66,
    "READ_BROWSER_PAGE": 67, "BROWSER_GET_DOM": 68, "CODE_SEARCH": 73, "BROWSER_INPUT": 74,
    "BROWSER_MOVE_MOUSE": 75, "BROWSER_SELECT_OPTION": 76, "BROWSER_SCROLL_UP": 77,
    "BROWSER_SCROLL_DOWN": 78, "BROWSER_CLICK_ELEMENT": 79, "BROWSER_PRESS_KEY": 80,
    "TASK_BOUNDARY": 81, "NOTIFY_USER": 82, "CODE_ACKNOWLEDGEMENT": 83, "INTERNAL_SEARCH": 84,
    "BROWSER_SUBAGENT": 85, "FILE_CHANGE": 86, "MOVE": 87, "BROWSER_SCROLL": 88,
    "KNOWLEDGE_GENERATION": 89, "EPHEMERAL_MESSAGE": 90, "GENERATE_IMAGE": 91,
    "DELETE_DIRECTORY": 92, "COMPILE_APPLET": 93, "INSTALL_APPLET_DEPENDENCIES": 94,
    "INSTALL_APPLET_PACKAGE": 95, "BROWSER_RESIZE_WINDOW": 96, "BROWSER_DRAG_PIXEL_TO_PIXEL": 97,
    "CONVERSATION_HISTORY": 98, "KNOWLEDGE_ARTIFACTS": 99, "SEND_COMMAND_INPUT": 100,
    "SYSTEM_MESSAGE": 101, "WAIT": 102, "AGENCY_TOOL_CALL": 103, "CIDER_AGENT_DUMMY": 104,
    "BUILD_CLEANER": 105, "BLAZE_BUILD_TARGETS": 106, "BLAZE_TEST_TARGETS": 107,
    "SET_UP_FIREBASE": 108, "MOMA": 109, "RESTART_DEV_SERVER": 110, "DEPLOY_FIREBASE": 111,
    "SHELL_EXEC": 112, "BROWSER_MOUSE_WHEEL": 113, "LINT_APPLET": 114, "KI_INSERTION": 116,
    "RETRIEVE_CONTENT": 117, "CRITIQUE": 118, "FINDINGS": 119, "BROWSER_MOUSE_UP": 120,
    "BROWSER_MOUSE_DOWN": 121, "WORKSPACE_API": 122, "BROWSER_LIST_NETWORK_REQUESTS": 123,
    "BROWSER_GET_NETWORK_REQUEST": 124, "BROWSER_REFRESH_PAGE": 125, "EDIT_NOTEBOOK": 126,
    "INVOKE_SUBAGENT": 127, "WRITE_BLOB": 128, "READ_NOTEBOOK": 129, "PROPOSE_AI_COMMENTS": 130,
    "START_CODE_REVIEW": 131, "GENERIC": 132, "SET_UP_CLOUD_SQL": 133, "EXECUTE_NOTEBOOK": 134,
    "CLOUD_SQL_UPDATE_SCHEMA": 135, "RPC_ACTION": 136, "CLOUD_SQL_EXECUTE_SQL": 137,
    "ASK_QUESTION": 138, "DIRECTORY_RULES": 139, "TOOL_SEARCH": 140,
}


# ==============================================================================
# Minimal Zero-Dependency Protobuf Wire Decoder
# ==============================================================================
def read_varint(buf: bytes, pos: int) -> Tuple[int, int]:
    val = 0
    shift = 0
    n = len(buf)
    while pos < n:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
    raise ValueError("Truncated varint")


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


class Msg:
    """Lazily decoded protobuf message: field number -> list of raw values."""

    def __init__(self, buf: Optional[bytes]):
        self.fields: Dict[int, List[Any]] = {}
        raw = buf or b""
        pos, n = 0, len(raw)
        while pos < n:
            try:
                tag, pos = read_varint(raw, pos)
                fn, wt = tag >> 3, tag & 7
                if wt == 0:
                    val, pos = read_varint(raw, pos)
                elif wt == 2:
                    ln, pos = read_varint(raw, pos)
                    if pos + ln > n:
                        break
                    val = raw[pos : pos + ln]
                    pos += ln
                elif wt == 1:
                    if pos + 8 > n:
                        break
                    val, pos = raw[pos : pos + 8], pos + 8
                elif wt == 5:
                    if pos + 4 > n:
                        break
                    val, pos = raw[pos : pos + 4], pos + 4
                else:
                    break
            except ValueError:
                break
            self.fields.setdefault(fn, []).append(val)

    def has(self, fn: int) -> bool:
        return fn in self.fields

    def int(self, fn: int, signed32: bool = False) -> int:
        v = self.fields.get(fn, [0])[-1]
        v = v if isinstance(v, int) else 0
        if signed32 and v >= 1 << 63:
            v -= 1 << 64
        return v

    def bytes(self, fn: int) -> bytes:
        v = self.fields.get(fn, [b""])[-1]
        return v if isinstance(v, bytes) else b""

    def str(self, fn: int) -> str:
        return self.bytes(fn).decode("utf-8", errors="replace")

    def msg(self, fn: int) -> Optional["Msg"]:
        return Msg(self.bytes(fn)) if self.has(fn) else None

    def msgs(self, fn: int) -> List["Msg"]:
        return [Msg(v) for v in self.fields.get(fn, []) if isinstance(v, bytes)]


# ==============================================================================
# Step & Watermark Calculation (Strictly Aligned with context_report.py)
# ==============================================================================
def go_div4(n: int) -> int:
    return int(n / 4)


def fmt_tok(n: int) -> str:
    if n >= 1_000_000:
        v = n / 1_000_000.0
        return f"{v:.0f}M" if v.is_integer() else f"{v:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000.0:.1f}k"
    return str(n)


def step_category(step_type: int) -> int:
    if step_type == USER_INPUT_STEP_TYPE:
        return CAT_USER
    if step_type == PLANNER_RESPONSE_STEP_TYPE:
        return CAT_AGENT
    if step_type == CHECKPOINT_STEP_TYPE:
        return CAT_CHECKPOINT
    if step_type in (0, 2, 101):
        return CAT_SYSTEM
    return CAT_TOOL


def packed_original_step(generic: Msg) -> Optional[bytes]:
    result = generic.msg(2)
    if result is None:
        return None
    payload = result.msg(6)
    if payload is not None and payload.str(1).endswith(ORIGINAL_STEP_TYPE_URL):
        return payload.bytes(2)
    for entry in result.msgs(5):
        if entry.str(1) == "__original_cortex_step":
            value = entry.msg(2)
            if value is not None and value.str(1).endswith(ORIGINAL_STEP_TYPE_URL):
                return value.bytes(2)
    return None


class Step:
    def __init__(self, pos: int, payload: bytes, step_type: int, status: int, metadata: Optional[bytes]):
        self.pos = pos
        self.raw_step_type = step_type
        self.pb = Msg(payload)
        self.type = self.pb.int(1) if self.pb.has(1) else step_type
        self.status = self.pb.int(4) if self.pb.has(4) else status
        self.md = self.pb.msg(5) or Msg(metadata)
        self.view_file_override: Optional[Msg] = None
        if self.type == GENERIC_TYPE:
            self._rehydrate()

    def _rehydrate(self) -> None:
        generic = self.pb.msg(STEP_GENERIC)
        if generic is None:
            return
        original = packed_original_step(generic)
        if original is not None:
            self.pb = Msg(original)
            self.type = self.pb.int(1)
            self.md = self.pb.msg(5) or Msg(b"")
            return
        tc = self.md.msg(4)
        if tc is None or tc.str(2) not in ("view_file", "read_file"):
            return
        try:
            args = json.loads(tc.str(3) or "{}")
        except json.JSONDecodeError:
            return
        path = next(
            (args[k] for k in ("AbsolutePath", "Path", "FilePath") if isinstance(args.get(k), str) and args[k]),
            "",
        )
        if path:
            self.type = 8  # VIEW_FILE
            enc = path.encode("utf-8", errors="replace")
            is_skill = path.replace("\\", "/").endswith("/SKILL.md")
            self.view_file_override = Msg(b"\x0a" + _varint(len(enc)) + enc + (b"\x88\x01\x01" if is_skill else b""))

    def payload(self, fn: int) -> Optional[Msg]:
        if fn == STEP_VIEW_FILE and self.view_file_override is not None:
            return self.view_file_override
        return self.pb.msg(fn)


def estimate_step_tokens(step: Step) -> int:
    ui = step.payload(STEP_USER_INPUT)
    pr = step.payload(STEP_PLANNER_RESPONSE)
    if ui is not None:
        n = len(ui.bytes(2))
    elif pr is not None:
        n = len(pr.bytes(1))
    else:
        tc = step.md.msg(4)
        n = len(tc.bytes(3)) if tc else 0
        out = step.md.int(23, signed32=True)
        if out > 0:
            return out
    if n == 0:
        return 0
    return max(1, go_div4(n))


def step_tokens(step: Step) -> int:
    usage = step.md.msg(9)
    if usage is not None:
        return usage.int(3)
    return estimate_step_tokens(step)


def compaction_tokens(step: Step) -> int:
    for ri in reversed(step.md.msgs(28)):
        usage = ri.msg(2)
        if usage is None:
            continue
        resp = usage.int(10)
        if resp:
            return resp
        out, thinking = usage.int(3), usage.int(9)
        return out - thinking if thinking < out else 0
    return 0


def _checkpoint_payload(step: Step) -> Optional[Msg]:
    ck = step.payload(STEP_CHECKPOINT)
    if ck is not None:
        return ck
    if step.type == CHECKPOINT_STEP_TYPE:
        return Msg(b"")
    return None


def checkpoint_summary_tokens(step: Step) -> int:
    t = compaction_tokens(step)
    if t:
        return t
    ck = _checkpoint_payload(step) or Msg(b"")
    return go_div4(len(ck.bytes(4)) + len(ck.bytes(5)) + len(ck.bytes(6)))


def checkpoint_newer_than_generation(steps: List[Step], chat_start: Optional[Msg]) -> Tuple[int, Optional[Step]]:
    i = len(steps) - 1
    while i >= 0:
        s = steps[i]
        if _checkpoint_payload(s) is not None and s.status == STATUS_DONE:
            break
        i -= 1
    if i < 0:
        return -1, None
    for s in steps[i + 1 :]:
        if (s.payload(STEP_PLANNER_RESPONSE) is not None or s.type == PLANNER_RESPONSE_STEP_TYPE) and s.status == STATUS_DONE:
            return -1, None
    gen_ck = chat_start.int(2, signed32=True) if (chat_start is not None and chat_start.has(2)) else -1
    ck_msg = _checkpoint_payload(steps[i])
    if ck_msg is not None and ck_msg.has(1):
        ck_idx = ck_msg.int(1)
    else:
        ck_idx = sum(1 for x in steps[:i] if _checkpoint_payload(x) is not None and x.status == STATUS_DONE)
    if gen_ck >= ck_idx:
        return -1, None
    return i, steps[i]


def chat_tokens_by_category(items: List[Msg]) -> Tuple[bool, List[int]]:
    out = [0, 0, 0, 0, 0]
    if not items:
        return False, out
    for it in items:
        left, sep, right = it.str(1).partition(": ")
        if not sep or not re.fullmatch(r"[+-]?[0-9]+", left) or right not in STEP_TYPES:
            return False, [0, 0, 0, 0, 0]
        cat = step_category(STEP_TYPES[right])
        tok = it.int(3, signed32=True)
        if cat == CAT_USER:
            out[0] += tok
        elif cat == CAT_AGENT:
            out[1] += tok
        elif cat == CAT_CHECKPOINT:
            out[4] += tok
        elif cat == CAT_TOOL:
            out[2] += tok
        else:
            out[3] += tok
    return True, out


def request_budget(gen: Optional[Msg]) -> int:
    chat = gen.msg(1) if gen is not None else None
    start = chat.msg(9) if chat is not None else None
    cwm = start.msg(10) if start is not None else None
    return cwm.int(4, signed32=True) if cwm is not None else 0


def compute_context_state(
    steps: List[Step],
    gen: Optional[Msg],
    traj_meta: Optional[Msg] = None,
) -> Dict[str, Any]:
    raw_budget = request_budget(gen)
    budget = raw_budget if raw_budget > 0 else DEFAULT_BUDGET

    user_steps = sum(1 for s in steps if s.raw_step_type == USER_INPUT_STEP_TYPE or s.type == USER_INPUT_STEP_TYPE)
    if traj_meta is not None and bool(traj_meta.fields):
        is_subagent = bool(
            (traj_meta.str(5) or "").strip()
            or len(traj_meta.bytes(8)) > 0
            or traj_meta.int(17) > 0
        )
    else:
        is_subagent = len(steps) > 0 and user_steps == 0

    st: Dict[str, int] = {k: 0 for k in (
        "user", "agent", "compacted_summary", "tool", "system_messages",
        "system_prompt", "system_tools", "system_overhead", "rules", "skills",
        "subagents", "legacy_workflows", "workflows", "plugins", "mcp_tools",
    )}

    chat = gen.msg(1) if gen is not None else None
    chat_start = chat.msg(9) if chat is not None else None
    newer_pos, newer_step = checkpoint_newer_than_generation(steps, chat_start)
    has_newer = newer_step is not None

    for pos, step in enumerate(steps):
        cat = step_category(step.type)
        tok = step_tokens(step)
        counted = 0 if (has_newer and newer_pos > pos) else tok
        if cat == CAT_USER:
            st["user"] += counted
        elif cat == CAT_AGENT:
            st["agent"] += counted
        elif cat == CAT_TOOL:
            st["tool"] += counted
        elif cat == CAT_CHECKPOINT:
            pass
        else:
            st["system_messages"] += counted

    cwm = chat_start.msg(10) if chat_start is not None else None
    breakdown = cwm.msg(3) if cwm is not None else None
    has_breakdown = False

    if breakdown is not None:
        has_breakdown = True
        seen_prompt = seen_tools = False
        chat_tok = 0
        chat_items: List[Msg] = []
        for g in breakdown.msgs(1):
            gtype, gtok = g.int(2), g.int(4, signed32=True)
            if gtype == TOKEN_SYSTEM_PROMPT:
                extracted = 0
                for child in g.msgs(5):
                    name, ctok = child.str(1), child.int(3, signed32=True)
                    if name == "flows":
                        st["workflows"] += ctok
                    elif name == "skills":
                        st["skills"] += ctok
                    elif name == "subagents":
                        st["subagents"] += ctok
                    else:
                        continue
                    extracted += ctok
                st["system_prompt"] = gtok - extracted
                seen_prompt = True
            elif gtype == TOKEN_TOOLS:
                st["system_tools"] = gtok
                seen_tools = True
            elif gtype == TOKEN_RULES:
                st["rules"] += gtok
            elif gtype == TOKEN_MCP_TOOLS:
                st["mcp_tools"] += gtok
            elif gtype == TOKEN_SKILLS:
                st["skills"] += gtok
            elif gtype == TOKEN_SUBAGENTS:
                st["subagents"] += gtok
            elif gtype == TOKEN_CHAT_MESSAGES:
                chat_tok, chat_items = gtok, g.msgs(5)
            elif gtype == TOKEN_WORKFLOWS:
                st["legacy_workflows"] += gtok
            elif gtype == TOKEN_PLUGINS:
                st["plugins"] += gtok
            elif gtype == TOKEN_FLOWS:
                st["workflows"] += gtok

        if not seen_prompt and not seen_tools and chat_tok and chat is not None:
            usage = chat.msg(4)
            api_input = usage.int(2) + usage.int(5) if usage is not None else 0
            if chat_tok < api_input:
                st["system_overhead"] = api_input - chat_tok

        if chat_tok and not has_newer:
            ok, cats = chat_tokens_by_category(chat_items)
            if ok:
                st["user"], st["agent"], st["tool"], st["system_messages"], st["compacted_summary"] = cats
            else:
                est = st["user"] + st["agent"] + st["tool"]
                if est == 0:
                    st["agent"] = chat_tok
                else:
                    factor = chat_tok / est
                    st["user"] = int(st["user"] * factor)
                    st["agent"] = int(st["agent"] * factor)
                    st["tool"] = int(st["tool"] * factor)

    if has_newer and newer_step is not None:
        st["compacted_summary"] += checkpoint_summary_tokens(newer_step)
        static_sum = sum(
            st[k] for k in (
                "system_prompt", "system_tools", "system_overhead", "rules",
                "skills", "subagents", "legacy_workflows", "workflows", "plugins", "mcp_tools",
            )
        )
        if static_sum == 0:
            st["system_overhead"] = POST_COMPACTION_BASELINE_TOKENS

    used_tokens = sum(st.values())

    if not has_breakdown and not has_newer and chat is not None:
        usage = chat.msg(4)
        api_input = (usage.int(2) + usage.int(5)) if usage is not None else 0
        if api_input > used_tokens:
            used_tokens = api_input

    return {
        "used_tokens": max(0, used_tokens),
        "budget": budget,
        "is_subagent": is_subagent,
        "compacted": has_newer,
    }


# ==============================================================================
# Database Discovery & Read-Only Query
# ==============================================================================
def find_conversation_db(conversation_id: str, transcript_path: str) -> Optional[str]:
    cid = (conversation_id or "").strip()
    if not cid or "/" in cid or "\\" in cid or ".." in cid:
        return None

    candidates: List[str] = []
    env_dir = os.environ.get("TTM_CONV_DB_DIR", "").strip()
    if env_dir:
        candidates.append(os.path.join(os.path.expanduser(env_dir), f"{cid}.db"))

    if transcript_path:
        cleaned_tp = _clean_ws_path(transcript_path)
        if cleaned_tp:
            cur = os.path.abspath(cleaned_tp)
            for _ in range(7):
                parent = os.path.dirname(cur)
                if not parent or parent == cur:
                    break
                candidates.append(os.path.join(parent, "conversations", f"{cid}.db"))
                cur = parent

    home_dir = os.path.expanduser("~")
    for app_dir in ("antigravity", "antigravity-ide", "antigravity-cli"):
        candidates.append(os.path.join(home_dir, ".gemini", app_dir, "conversations", f"{cid}.db"))

    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def inspect_db(db_path: Optional[str]) -> Dict[str, Any]:
    if not db_path or not os.path.isfile(db_path):
        return {
            "used_tokens": 0,
            "budget": DEFAULT_BUDGET,
            "is_subagent": False,
            "compacted": False,
            "db_found": False,
        }

    uri = "file:" + Path(db_path).resolve().as_posix() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=0.5)
    traj_meta: Optional[Msg] = None
    try:
        rows = conn.execute(
            "SELECT idx, step_type, status, metadata, step_payload FROM steps ORDER BY idx"
        ).fetchall()
        steps = [Step(pos, r[4] or b"", int(r[1] or 0), int(r[2] or 0), r[3]) for pos, r in enumerate(rows)]
        gen_row = conn.execute("SELECT data FROM gen_metadata ORDER BY idx DESC LIMIT 1").fetchone()
        gen = Msg(gen_row[0]) if (gen_row and gen_row[0]) else None
        try:
            tm_row = conn.execute(
                "SELECT data FROM trajectory_metadata_blob ORDER BY (id = 'main') DESC LIMIT 1"
            ).fetchone()
            if tm_row and tm_row[0]:
                traj_meta = Msg(tm_row[0])
        except sqlite3.Error:
            traj_meta = None
    finally:
        conn.close()

    state = compute_context_state(steps, gen, traj_meta=traj_meta)
    state["db_found"] = True
    return state


# ==============================================================================
# Lifecycle Event Handlers (SessionStart / PreInvocation / PreToolUse)
# ==============================================================================
NORTH_STAR_MAX_READ_BYTES = 12_288
SESSION_BRIEF_MAX_CHARS = 1_500
UNSEALED_GIT_SUBPROCESS_TIMEOUT = 0.6
UNSEALED_GIT_BUDGET_SECONDS = 0.55
_HEADING_LINE_RE = re.compile(r"^\s*(#{1,4})\s+(.+?)\s*$")
_LIST_ITEM_RE = re.compile(r"^\s*(?:\d+[.)、]|[-*+])\s+(.+?)\s*$")
_TABLE_SEP_RE = re.compile(r"^[\s|:\-]+$")
_FED_SAFE_ID_RE = re.compile(r"[^A-Za-z0-9._\-\u4e00-\u9fff]+")
_HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")


def _clip_chars(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    if max_chars <= 1:
        return text[:max_chars]
    return text[: max_chars - 1].rstrip() + "…"


def _clean_inline_md(text: str) -> str:
    return " ".join(text.replace("**", "").split())


def _extract_north_star_layer(ws_root: str) -> str:
    handover_path = os.path.join(ws_root, "PROJECT_HANDOVER.md")
    if not os.path.isfile(handover_path):
        return ""
    try:
        with open(handover_path, "rb") as f:
            head_text = f.read(NORTH_STAR_MAX_READ_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return ""
    if not head_text.strip():
        return ""

    title = ""
    fallback_title = ""
    in_fence = False
    in_cluster_sec = False
    in_neuron_sec = False
    cluster_items: List[str] = []
    neuron_items: List[str] = []
    generic_items: List[str] = []

    for raw_line in head_text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue

        if not fallback_title and not stripped.startswith("---"):
            cand = _clean_inline_md(stripped.lstrip("#> ").strip())
            if cand:
                fallback_title = cand

        m_head = _HEADING_LINE_RE.match(stripped)
        if m_head:
            hashes, h_text = m_head.group(1), _clean_inline_md(m_head.group(2))
            if hashes == "#" and not title and h_text:
                title = h_text
            h_low = h_text.lower()
            in_cluster_sec = any(
                kw in h_low
                for kw in (
                    "核心神经域簇",
                    "不变量导览",
                    "domain invariant",
                    "神经域簇",
                    "核心不变量",
                    "神经元概览",
                    "架构不变量",
                )
            )
            in_neuron_sec = (not in_cluster_sec) and any(
                kw in h_low for kw in ("神经元拓扑", "project_neurons", "神经元", "neuron")
            )
            continue

        m_item = _LIST_ITEM_RE.match(raw_line)
        if m_item:
            item_txt = _clean_inline_md(m_item.group(1))
            if item_txt and "[请填写" not in item_txt:
                clipped = _clip_chars(item_txt, 95)
                if in_cluster_sec and len(cluster_items) < 5:
                    cluster_items.append(clipped)
                elif len(generic_items) < 4:
                    generic_items.append(clipped)
            continue

        if (in_neuron_sec or "NEURON_" in stripped) and stripped.startswith("|") and len(neuron_items) < 5:
            if _TABLE_SEP_RE.match(stripped):
                continue
            cells = [_clean_inline_md(c) for c in stripped.strip("|").split("|")]
            cells = [c for c in cells if c]
            if not cells:
                continue
            head_cell = cells[0].lower()
            if "神经元 id" in head_cell or "neuron id" in head_cell or "母仓受控路径" in head_cell:
                continue
            row_summary = " — ".join(cells[:3])
            if row_summary and "[请填写" not in row_summary:
                neuron_items.append(_clip_chars(row_summary, 95))

    final_title = _clip_chars(title or fallback_title, 110)
    picked = cluster_items or neuron_items or generic_items[:4]
    out_lines = [f"🏛️ [全局全貌北极星锚点] {final_title}" if final_title else "🏛️ [全局全貌北极星锚点]"]
    for item in picked[:5]:
        out_lines.append(f"  - {item}")
    out_lines.append(
        "  （涉及全局架构或跨模块设计时可直接 read_file PROJECT_HANDOVER.md 恢复 100% 全景，"
        "编码/修改前必调 neural_wakeup；若用户发送传统交接提示词，请完整读取 PROJECT_HANDOVER.md 并汇报基线与方案）"
    )
    return "\n".join(out_lines)


def _normalize_federation_role(raw: Any, default: str = "mesh") -> str:
    val = str(raw or "").strip().lower()
    if val in ("spoke", "hub", "mesh"):
        return val
    fallback = str(default or "mesh").strip().lower()
    return fallback if fallback in ("spoke", "hub", "mesh") else "mesh"


def _resolve_right_brain_scope_for_ws(ws_root: str) -> Dict[str, Any]:
    norm_root = os.path.abspath(os.path.expanduser(ws_root))
    ws_key = _norm_ws_key(norm_root)
    fed_file = os.path.join(norm_root, ".agents", "memory_federation.json")
    if os.path.isfile(fed_file):
        try:
            with open(fed_file, "r", encoding="utf-8", errors="replace") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                raw_proj = str(cfg.get("federation_project_id") or "").strip()
                safe_proj = _FED_SAFE_ID_RE.sub("_", raw_proj).replace("..", "_").strip("._-") if raw_proj else ""
                if safe_proj:
                    raw_dept = str(cfg.get("dept_id") or "").strip()
                    dept_id = raw_dept or os.path.basename(norm_root) or "default"
                    role = _normalize_federation_role(cfg.get("role"), default="mesh")
                    env_fed = (os.environ.get("TTM_FEDERATION_ROOT") or "").strip()
                    fed_root = (
                        os.path.abspath(os.path.expanduser(env_fed))
                        if env_fed
                        else os.path.join(os.path.expanduser("~"), ".gemini", "memory_federation")
                    )
                    return {
                        "db_path": os.path.join(fed_root, safe_proj, "right_brain.db"),
                        "workspace_key": ws_key,
                        "dept_id": dept_id,
                        "federated": True,
                        "role": role,
                    }
        except (OSError, ValueError, json.JSONDecodeError):
            pass
    return {
        "db_path": os.path.join(norm_root, ".memory_cache", "right_brain.db"),
        "workspace_key": ws_key,
        "dept_id": "local",
        "federated": False,
        "role": "local",
    }


def _resolve_right_brain_db_for_ws(ws_root: str) -> Tuple[str, str, str, bool]:
    sc = _resolve_right_brain_scope_for_ws(ws_root)
    return sc["db_path"], sc["workspace_key"], sc["dept_id"], bool(sc["federated"])


def _clip_inline_utf8_bytes(text: str, max_bytes: int) -> str:
    if max_bytes <= 0:
        return ""
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    ellipsis = "…"
    ellipsis_bytes = len(ellipsis.encode("utf-8"))
    if max_bytes <= ellipsis_bytes:
        return encoded[:max_bytes].decode("utf-8", errors="ignore")
    trimmed = encoded[: max_bytes - ellipsis_bytes].decode("utf-8", errors="ignore").rstrip()
    out = trimmed + ellipsis
    while len(out.encode("utf-8")) > max_bytes and trimmed:
        trimmed = trimmed[:-1]
        out = trimmed + ellipsis
    if len(out.encode("utf-8")) <= max_bytes:
        return out
    return encoded[:max_bytes].decode("utf-8", errors="ignore")


def _extract_hub_broadcast_layer(ws_root: str, max_slots: int = 3, max_bytes: int = 600) -> str:
    """Extract top-pinned federated hub_broadcast status slots (0 overhead for non-federated repos)."""
    if max_slots <= 0 or max_bytes <= 0:
        return ""
    try:
        scope = _resolve_right_brain_scope_for_ws(ws_root)
        if not scope.get("federated"):
            return ""
        db_path = str(scope.get("db_path") or "")
        if not db_path or not os.path.isfile(db_path) or os.path.getsize(db_path) <= 0:
            return ""
    except Exception:
        return ""

    conn: Optional[sqlite3.Connection] = None
    rows: List[Tuple[Any, ...]] = []
    try:
        uri = Path(db_path).resolve().as_uri() + "?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=0.3)
        cur = conn.execute(
            "SELECT id, title, summary, tags_json FROM memory_nodes "
            "WHERE superseded_by IS NULL "
            "AND COALESCE(node_kind, '') != 'episodic_archived' "
            "AND tags_json LIKE '%\"hub_broadcast\"%' "
            "ORDER BY updated_at DESC, id DESC "
            "LIMIT ?",
            (max(max_slots * 10, 30),),
        )
        rows = list(cur.fetchall())
    except Exception:
        return ""
    finally:
        if conn is not None:
            try:
                conn.close()
            except sqlite3.Error:
                pass

    if not rows:
        return ""

    seen_slots: set = set()
    picked: List[Tuple[str, str]] = []
    for row in rows:
        raw_tags = row[3]
        tags: List[str] = []
        if isinstance(raw_tags, str) and raw_tags.strip():
            try:
                parsed = json.loads(raw_tags)
                if isinstance(parsed, list):
                    tags = [str(t).strip() for t in parsed if str(t).strip()]
            except (ValueError, TypeError):
                continue
        if "hub_broadcast" not in tags:
            continue

        slot = "default"
        for tag in tags:
            if tag.startswith("slot:"):
                cand = tag[5:].strip()
                if cand:
                    slot = cand
                    break
        if slot in seen_slots:
            continue

        title = " ".join(str(row[1] or "").split())
        summary = " ".join(str(row[2] or "").split())
        if title and summary and title not in summary:
            body = f"{title}：{summary}"
        else:
            body = summary or title
        if not body:
            continue

        seen_slots.add(slot)
        picked.append((slot, body))
        if len(picked) >= max_slots:
            break

    if not picked:
        return ""

    header = "📡 [联邦全局置顶状态广播]"
    header_bytes = len(header.encode("utf-8"))
    if header_bytes >= max_bytes:
        return _clip_inline_utf8_bytes(header, max_bytes)

    raw_lines = [f"  - [{slot}] {body}" for slot, body in picked]
    full_block = "\n".join([header] + raw_lines)
    if len(full_block.encode("utf-8")) <= max_bytes:
        return full_block

    rem_budget = max_bytes - header_bytes - len(raw_lines)
    if rem_budget < len(raw_lines) * 12:
        return _clip_inline_utf8_bytes(full_block, max_bytes)

    line_byte_lens = [len(ln.encode("utf-8")) for ln in raw_lines]
    caps = [0] * len(raw_lines)
    unresolved = list(range(len(raw_lines)))
    left = rem_budget
    while unresolved:
        share = left // len(unresolved)
        small = [i for i in unresolved if line_byte_lens[i] <= share]
        if not small:
            extra = left % len(unresolved)
            for pos, i in enumerate(unresolved):
                caps[i] = share + (1 if pos < extra else 0)
            break
        for i in small:
            caps[i] = line_byte_lens[i]
            left -= line_byte_lens[i]
        unresolved = [i for i in unresolved if i not in small]

    clipped_lines = [
        _clip_inline_utf8_bytes(raw_lines[i], caps[i])
        for i in range(len(raw_lines))
        if caps[i] > 0
    ]
    block = "\n".join([header] + clipped_lines)
    return _clip_inline_utf8_bytes(block, max_bytes)


def _extract_dialogue_warmth_layer(ws_root: str) -> str:
    scope = _resolve_right_brain_scope_for_ws(ws_root)
    db_path = scope["db_path"]
    ws_key = scope["workspace_key"]
    dept_id = scope["dept_id"]
    federated = bool(scope["federated"])
    role = str(scope.get("role", "mesh") if federated else "local")
    try:
        if not os.path.isfile(db_path) or os.path.getsize(db_path) <= 0:
            return ""
    except OSError:
        return ""

    conn: Optional[sqlite3.Connection] = None
    try:
        try:
            uri = Path(db_path).resolve().as_uri() + "?mode=ro"
            conn = sqlite3.connect(uri, uri=True, timeout=0.3)
        except sqlite3.Error:
            conn = sqlite3.connect(db_path, timeout=0.3)

        if federated:
            cur = conn.execute(
                "SELECT id, dept_id, title, summary FROM memory_nodes "
                "WHERE superseded_by IS NULL AND (workspace_key = ? OR dept_id = ?) "
                "ORDER BY id DESC LIMIT 3",
                (ws_key, dept_id),
            )
            rows = list(cur.fetchall())
            # Only peer `mesh` mode backfills cross-dept items; `spoke` and `hub` stay strictly isolated
            # so spokes never leak sibling depts and hubs never drown strategic warmth in spoke chatter.
            if role == "mesh" and len(rows) < 3:
                need = 3 - len(rows)
                seen_ids = [int(r[0]) for r in rows]
                if seen_ids:
                    placeholders = ",".join("?" for _ in seen_ids)
                    cur2 = conn.execute(
                        f"SELECT id, dept_id, title, summary FROM memory_nodes "
                        f"WHERE superseded_by IS NULL AND id NOT IN ({placeholders}) "
                        f"ORDER BY id DESC LIMIT ?",
                        (*seen_ids, need),
                    )
                else:
                    cur2 = conn.execute(
                        "SELECT id, dept_id, title, summary FROM memory_nodes "
                        "WHERE superseded_by IS NULL ORDER BY id DESC LIMIT ?",
                        (need,),
                    )
                rows.extend(cur2.fetchall())
        else:
            cur = conn.execute(
                "SELECT id, dept_id, title, summary FROM memory_nodes "
                "WHERE superseded_by IS NULL ORDER BY id DESC LIMIT 3"
            )
            rows = list(cur.fetchall())
    except sqlite3.Error:
        return ""
    finally:
        if conn is not None:
            try:
                conn.close()
            except sqlite3.Error:
                pass

    if not rows:
        return ""

    rows.sort(key=lambda r: int(r[0]))
    item_lines: List[str] = []
    for row in rows:
        row_dept = str(row[1] or "").strip()
        title = " ".join(str(row[2] or "").split())
        summary = " ".join(str(row[3] or "").split())
        if title and summary and title not in summary:
            body = f"{title}：{summary}"
        else:
            body = summary or title
        if not body:
            continue
        dept_prefix = f"[{row_dept}] " if (federated and row_dept and row_dept != "local") else ""
        item_lines.append(f"  {len(item_lines) + 1}. {_clip_chars(dept_prefix + body, 120)}")

    if not item_lines:
        return ""
    return "💬 [近期跨窗对话余温 (最新 3 条)]\n" + "\n".join(item_lines)


def _is_ignored_git_delta_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").strip("/")
    if not norm:
        return True
    parts = norm.split("/")
    if any(
        p in (".memory_cache", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache")
        for p in parts
    ):
        return True
    if norm.endswith((".pyc", ".pyo", ".DS_Store", "Thumbs.db")):
        return True
    return False


def _read_fast_git_head_sha(ws_root: str) -> str:
    git_dir = os.path.join(ws_root, ".git")
    if not os.path.isdir(git_dir):
        return ""
    try:
        with open(os.path.join(git_dir, "HEAD"), "r", encoding="utf-8", errors="replace") as f:
            head_raw = f.read(256).strip()
        if head_raw.startswith("ref:"):
            ref_rel = head_raw[4:].strip().lstrip("/")
            if not ref_rel or ".." in ref_rel:
                return ""
            ref_file = os.path.join(git_dir, *ref_rel.split("/"))
            if not os.path.isfile(ref_file):
                return ""
            with open(ref_file, "r", encoding="utf-8", errors="replace") as rf:
                cand = rf.read(64).strip()
            return cand.lower() if _HEX_SHA_RE.match(cand) else ""
        return head_raw.lower() if _HEX_SHA_RE.match(head_raw) else ""
    except OSError:
        return ""


def _run_git_quick(ws_root: str, args: List[str]) -> Optional[subprocess.CompletedProcess]:
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_TERMINAL_PROMPT"] = "0"
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        return subprocess.run(
            ["git", "-C", ws_root, "-c", "core.quotepath=false"] + args,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=UNSEALED_GIT_SUBPROCESS_TIMEOUT,
            check=False,
            creationflags=creationflags,
        )
    except Exception:
        return None


def _extract_sensitized_synapse_line(ws_root: str) -> str:
    """Fail-open lightweight probe of in-flight sensitized neurons & synaptic couplings."""
    try:
        neurons_path = os.path.join(ws_root, "docs", "PROJECT_NEURONS.json")
        if not os.path.isfile(neurons_path):
            return ""
        with open(neurons_path, "r", encoding="utf-8", errors="replace") as f:
            graph = json.load(f)
        if not isinstance(graph, dict):
            return ""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import neuron_audit  # type: ignore

        sens_map = neuron_audit.detect_unsealed_sensitized_neurons(ws_root, graph)
        if not isinstance(sens_map, dict) or not sens_map:
            return ""

        sens_ids = [str(nid).strip() for nid in sens_map.keys() if str(nid).strip()]
        if not sens_ids:
            return ""
        sens_set = set(sens_ids)

        raw_edges = graph.get("synaptic_edges", [])
        coupled_edges: List[Tuple[float, str]] = []
        seen_pairs = set()
        if isinstance(raw_edges, list):
            for edge in raw_edges:
                if not isinstance(edge, dict):
                    continue
                frm = str(edge.get("from") or "").strip()
                to = str(edge.get("to") or "").strip()
                if not frm or not to or (frm, to) in seen_pairs:
                    continue
                if frm in sens_set or to in sens_set:
                    seen_pairs.add((frm, to))
                    try:
                        w = float(edge.get("weight", 0.0) or 0.0)
                    except (ValueError, TypeError):
                        w = 0.0
                    coupled_edges.append((w, f"{frm}➔{to}"))

        coupled_edges.sort(key=lambda x: -x[0])
        shown_neurons = ", ".join(sens_ids[:4])
        if len(sens_ids) > 4:
            shown_neurons += f" (+{len(sens_ids) - 4})"
        if coupled_edges:
            edge_str = ", ".join(tag for _, tag in coupled_edges[:2])
            return f"  - 🧠 在途致敏神经元: {shown_neurons} | ⚡ 突触联动关注: {edge_str}"
        return f"  - 🧠 在途致敏神经元: {shown_neurons}"
    except Exception:
        return ""


def _extract_unsealed_git_delta_layer(ws: str) -> str:
    try:
        raw = (ws or "").strip()
        if not raw:
            return ""
        ws_root = os.path.abspath(os.path.expanduser(raw))
        if not os.path.isdir(ws_root):
            return ""

        git_marker = os.path.join(ws_root, ".git")
        if not (os.path.isdir(git_marker) or os.path.isfile(git_marker)):
            return ""

        handover_path = os.path.join(ws_root, "PROJECT_HANDOVER.md")
        has_handover = os.path.isfile(handover_path)
        local_rb_path = os.path.join(ws_root, ".memory_cache", "right_brain.db")
        resolved_rb_path, _, _, _ = _resolve_right_brain_db_for_ws(ws_root)
        has_rb = os.path.isfile(local_rb_path) or os.path.isfile(resolved_rb_path)
        if not (has_handover or has_rb):
            return ""

        t0 = time.perf_counter()
        proc_status = _run_git_quick(ws_root, ["status", "--porcelain", "-uall"])
        if proc_status is None or proc_status.returncode != 0:
            return ""

        dirty_files: List[str] = []
        seen_dirty = set()
        for raw_line in (proc_status.stdout or "").splitlines():
            if len(raw_line) < 4 or raw_line[:2] == "!!" or raw_line[2] != " ":
                continue
            path_part = raw_line[3:].strip()
            if " -> " in path_part and ("R" in raw_line[:2] or "C" in raw_line[:2]):
                path_part = path_part.split(" -> ", 1)[1].strip()
            rel_path = path_part.strip('"').replace("\\", "/")
            while rel_path.startswith("./"):
                rel_path = rel_path[2:]
            rel_path = rel_path.lstrip("/")
            if not rel_path or _is_ignored_git_delta_path(rel_path):
                continue
            if rel_path not in seen_dirty:
                seen_dirty.add(rel_path)
                dirty_files.append(rel_path)

        unsealed_commits: List[str] = []
        if has_handover and (time.perf_counter() - t0) < UNSEALED_GIT_BUDGET_SECONDS:
            proc_seal = _run_git_quick(
                ws_root,
                ["log", "-n", "1", "--format=%H", "--", "PROJECT_HANDOVER.md"],
            )
            seal_sha = (proc_seal.stdout or "").strip().lower() if (proc_seal and proc_seal.returncode == 0) else ""
            if seal_sha and _HEX_SHA_RE.match(seal_sha):
                fast_head = _read_fast_git_head_sha(ws_root)
                if fast_head != seal_sha and (time.perf_counter() - t0) < UNSEALED_GIT_BUDGET_SECONDS:
                    proc_ahead = _run_git_quick(
                        ws_root,
                        ["log", "--oneline", f"{seal_sha}..HEAD", "-n", "3"],
                    )
                    if proc_ahead and proc_ahead.returncode == 0:
                        for c_line in (proc_ahead.stdout or "").splitlines():
                            cleaned = _clean_inline_md(c_line.strip())
                            if cleaned:
                                unsealed_commits.append(_clip_chars(cleaned, 72))

        if not dirty_files and not unsealed_commits:
            return ""

        total_dirty = len(dirty_files)
        shown_dirty = dirty_files[:6]
        out_lines: List[str] = []
        if dirty_files:
            dirty_join = _clip_chars(", ".join(shown_dirty), 240)
            count_tag = f"共 {total_dirty} 个，前 6 个" if total_dirty > 6 else f"共 {total_dirty} 个"
            out_lines.append(f"🛠️ [未封版实时改动兜底] 未提交改动 ({count_tag}): {dirty_join}")
            if unsealed_commits:
                out_lines.append(f"  - 未封版提交: {' | '.join(unsealed_commits[:3])}")
        else:
            out_lines.append(f"🛠️ [未封版实时改动兜底] 未封版提交: {' | '.join(unsealed_commits[:3])}")

        sens_line = _extract_sensitized_synapse_line(ws_root)
        if sens_line:
            out_lines.append(sens_line)

        out_lines.append(
            "  （以上改动尚未同步进 PROJECT_HANDOVER.md，触碰相关模块前请先用 git diff <file> 或 neural_wakeup 核查上轮具体手术逻辑！）"
        )
        return "\n".join(out_lines)
    except Exception:
        return ""


def _build_north_star_and_warmth_brief(ws: str) -> str:
    """Build lightweight (<=1500 chars, 0 network) SessionStart tri-layer briefing."""
    try:
        raw = (ws or "").strip()
        if not raw:
            return ""
        ws_root = os.path.abspath(os.path.expanduser(raw))
        if not os.path.isdir(ws_root):
            return ""

        sections: List[str] = []
        try:
            hub_broadcast = _extract_hub_broadcast_layer(ws_root)
            if hub_broadcast:
                sections.append(hub_broadcast)
        except Exception:
            pass

        try:
            north_star = _extract_north_star_layer(ws_root)
            if north_star:
                sections.append(north_star)
        except Exception:
            pass

        try:
            git_delta = _extract_unsealed_git_delta_layer(ws_root)
            if git_delta:
                sections.append(git_delta)
        except Exception:
            pass

        try:
            warmth = _extract_dialogue_warmth_layer(ws_root)
            if warmth:
                sections.append(warmth)
        except Exception:
            pass

        if not sections:
            return ""
        return _clip_chars("\n".join(sections), SESSION_BRIEF_MAX_CHARS)
    except Exception:
        return ""


def handle_session_start(payload: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    if state.get("is_subagent"):
        return {}

    workspaces = _extract_workspaces(payload)

    now = time.time()
    for ws in workspaces:
        ws_exp = _clean_ws_path(ws)
        if not ws_exp:
            continue
        relay_file = os.path.join(ws_exp, ".memory_cache", "SESSION_RELAY.md")
        if not os.path.isfile(relay_file):
            continue
        try:
            st = os.stat(relay_file)
            if st.st_size <= 0 or (now - st.st_mtime) > RELAY_MAX_AGE_SECONDS:
                continue
            with open(relay_file, "rb") as f:
                head_chunk = f.read(256).decode("utf-8", errors="replace")
            if not head_chunk.strip():
                continue
        except OSError:
            continue

        standby_hint = (
            "（检测到系统超水位收尾预热换窗 `STANDBY_READY`，"
            "消费交接单恢复语境后简短汇报就绪待命即可，严禁擅自重做已完成任务）"
            if "AUTO_SYNTHESIZED: STANDBY_READY" in head_chunk
            else ""
        )
        relay_msg = (
            "🔗 [跨会话无损断点接力就绪] 检测到未消费的薄交接单 .memory_cache/SESSION_RELAY.md。"
            "若用户发送“继续”或要求接续前序任务，请优先读取薄交接单 .memory_cache/SESSION_RELAY.md"
            "（接手后重命名为 .memory_cache/SESSION_RELAY.consumed.md 防止重复触发），"
            "随后携带当棒靶标调用 neural_wakeup 触发海马体按需切片与在途双向突触共振"
            "（非全局架构重构、显式全景交接请求或同步记忆封版时，严禁盲目全量通读 PROJECT_HANDOVER.md）。"
            f"{standby_hint}"
        )
        brief = _build_north_star_and_warmth_brief(ws_exp)
        full_msg = f"{relay_msg}\n\n{brief}" if brief else relay_msg
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": full_msg
                    }
                }
            ]
        }

    for ws in workspaces:
        ws_exp = _clean_ws_path(ws)
        if not ws_exp:
            continue
        brief = _build_north_star_and_warmth_brief(ws_exp)
        if brief:
            return {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": brief
                        }
                    }
                ]
            }
    return {}


def get_relay_state_dir() -> str:
    env_dir = (os.environ.get("TTM_RELAY_STATE_DIR") or "").strip()
    if env_dir:
        return os.path.expanduser(env_dir)
    return os.path.join(os.path.expanduser("~"), ".gemini", "antigravity", "context_relay")


_WIN_URI_DRIVE_RE = re.compile(r"^/[A-Za-z]:(/|$)")
_WIN_DRIVE_NETLOC_RE = re.compile(r"^[A-Za-z]:$")


def _clean_ws_path(raw: Any) -> str:
    if raw is None:
        return ""
    s = str(raw).strip()
    if not s:
        return ""
    if s.lower().startswith("file://"):
        parsed = urllib.parse.urlparse(s)
        netloc = urllib.parse.unquote(parsed.netloc or "")
        path = urllib.parse.unquote(parsed.path or "")
        if netloc and netloc.lower() != "localhost":
            if _WIN_DRIVE_NETLOC_RE.match(netloc):
                path = f"{netloc}{path}"
            else:
                path = f"//{netloc}{path}"
        elif _WIN_URI_DRIVE_RE.match(path):
            path = path[1:]
        return os.path.expanduser(path)
    return os.path.expanduser(s)


def _log_hook_error(stage: str, err: Any) -> None:
    """Fail-Open rolling error logger for `<relay_state_dir>/relay_hook.log`."""
    try:
        state_dir = get_relay_state_dir()
        os.makedirs(state_dir, exist_ok=True)
        log_path = os.path.join(state_dir, "relay_hook.log")
        try:
            if os.path.isfile(log_path) and os.path.getsize(log_path) > HOOK_ERROR_LOG_MAX_BYTES:
                with open(log_path, "rb") as rf:
                    rf.seek(-HOOK_ERROR_LOG_KEEP_BYTES, os.SEEK_END)
                    tail = rf.read()
                nl_idx = tail.find(b"\n")
                if nl_idx != -1:
                    tail = tail[nl_idx + 1 :]
                tmp_path = os.path.join(
                    state_dir,
                    f".relay_hook.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp",
                )
                try:
                    with open(tmp_path, "wb") as wf:
                        wf.write(tail)
                    os.replace(tmp_path, log_path)
                except Exception:
                    try:
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)
                    except OSError:
                        pass
                    with open(log_path, "wb") as wf:
                        wf.write(tail)
        except Exception:
            pass

        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        stage_s = re.sub(r"[\r\n\t]+", " ", str(stage or "unknown")).strip() or "unknown"
        err_msg = f"{type(err).__name__}: {err}" if isinstance(err, BaseException) else str(err)
        err_s = re.sub(r"[\r\n]+", " | ", err_msg).strip()
        if len(err_s) > 400:
            err_s = err_s[:397] + "..."
        with open(log_path, "a", encoding="utf-8", errors="replace", newline="\n") as af:
            af.write(f"[{ts}] [{stage_s}] {err_s}\n")
    except Exception:
        pass


def _norm_ws_key(ws_path: str) -> str:
    return os.path.normcase(os.path.abspath(_clean_ws_path(ws_path))).replace("\\", "/").rstrip("/")


def _extract_workspaces(payload: Optional[Dict[str, Any]]) -> List[str]:
    if isinstance(payload, dict):
        raw_ws = payload.get("workspacePaths")
        if isinstance(raw_ws, list):
            ws_list: List[str] = []
            for p in raw_ws:
                if isinstance(p, str):
                    cleaned = _clean_ws_path(p)
                    if cleaned:
                        ws_list.append(cleaned)
            if ws_list:
                return ws_list
        cwd = _clean_ws_path(payload.get("cwd") or "")
        if cwd:
            return [cwd]
    return [os.getcwd()]


def _normalize_warn_ratio(val: Any, fallback: float = WARN_RATIO) -> float:
    if val is None or isinstance(val, bool) or val == "":
        return fallback
    try:
        num = float(val)
    except (ValueError, TypeError):
        return fallback
    if not (num == num and abs(num) != float("inf")):
        return fallback
    return round(max(0.45, min(0.85, num)), 2)


def _fmt_budget_tag(budget: int) -> str:
    b = int(budget or DEFAULT_BUDGET) or DEFAULT_BUDGET
    if b >= 1000 and b % 1000 == 0:
        return f"{b // 1000}k"
    return fmt_tok(b)


def _load_relay_state(state_dir: str) -> Dict[str, Any]:
    default_state: Dict[str, Any] = {
        "enabled": True,
        "max_auto_hops": DEFAULT_MAX_AUTO_RELAY_HOPS,
        "warn_ratio": WARN_RATIO,
        "adaptive_large_window": True,
        "workspaces": {},
        "dispatched_fingerprints": [],
        "auto_synthesized_cids": [],
        "jobs": [],
    }
    state_file = os.path.join(state_dir, "relay_state.json")
    if not os.path.isfile(state_file):
        return default_state
    try:
        with open(state_file, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read().strip()
        if not raw:
            return default_state
        loaded = json.loads(raw)
        if not isinstance(loaded, dict):
            return default_state
        out = dict(loaded)
        out["enabled"] = loaded["enabled"] if isinstance(loaded.get("enabled"), bool) else True
        try:
            out["max_auto_hops"] = max(
                1,
                int(loaded.get("max_auto_hops", DEFAULT_MAX_AUTO_RELAY_HOPS) or DEFAULT_MAX_AUTO_RELAY_HOPS),
            )
        except (ValueError, TypeError):
            out["max_auto_hops"] = DEFAULT_MAX_AUTO_RELAY_HOPS
        out["warn_ratio"] = _normalize_warn_ratio(loaded.get("warn_ratio"), WARN_RATIO)
        out["adaptive_large_window"] = (
            loaded["adaptive_large_window"]
            if isinstance(loaded.get("adaptive_large_window"), bool)
            else True
        )
        out["workspaces"] = loaded["workspaces"] if isinstance(loaded.get("workspaces"), dict) else {}
        out["dispatched_fingerprints"] = (
            [str(x) for x in loaded["dispatched_fingerprints"]]
            if isinstance(loaded.get("dispatched_fingerprints"), list)
            else []
        )
        out["auto_synthesized_cids"] = (
            [str(x) for x in loaded["auto_synthesized_cids"] if str(x).strip()]
            if isinstance(loaded.get("auto_synthesized_cids"), list)
            else []
        )
        out["jobs"] = [x for x in loaded["jobs"] if isinstance(x, dict)] if isinstance(loaded.get("jobs"), list) else []
        return out
    except Exception as exc:
        _log_hook_error("_load_relay_state", exc)
        return default_state


def resolve_effective_thresholds(
    budget: int,
    relay_state: Optional[Dict[str, Any]] = None,
) -> Tuple[float, float, float]:
    if relay_state is None:
        try:
            relay_state = _load_relay_state(get_relay_state_dir())
        except Exception:
            relay_state = {}
    base_warn = _normalize_warn_ratio(
        relay_state.get("warn_ratio") if isinstance(relay_state, dict) else None,
        WARN_RATIO,
    )
    adaptive_lw = (
        relay_state.get("adaptive_large_window", True) is not False
        if isinstance(relay_state, dict)
        else True
    )
    eff_budget = int(budget or DEFAULT_BUDGET) or DEFAULT_BUDGET
    if adaptive_lw and eff_budget >= LARGE_WINDOW_BUDGET_FLOOR:
        eff_warn = min(base_warn, LARGE_WINDOW_ADAPTIVE_RATIO)
    else:
        eff_warn = base_warn
    eff_warn = round(eff_warn, 2)
    if eff_warn < WARN_RATIO:
        eff_soft = min(SOFT_FUSE_RATIO, round(eff_warn + 0.08, 2))
        eff_hard = min(HARD_FUSE_RATIO, round(eff_soft + 0.08, 2))
    else:
        eff_soft = min(0.88, max(round(eff_warn + 0.08, 2), SOFT_FUSE_RATIO))
        eff_hard = min(0.94, max(round(eff_soft + 0.05, 2), HARD_FUSE_RATIO))
    if eff_soft <= eff_warn:
        eff_soft = round(min(0.94, eff_warn + 0.01), 2)
    if eff_hard <= eff_soft:
        eff_hard = round(min(0.95, eff_soft + 0.01), 2)
    eff_hard = min(0.95, eff_hard)
    return eff_warn, eff_soft, eff_hard


def _save_relay_state(state_dir: str, state_obj: Dict[str, Any]) -> None:
    tmp_path = ""
    try:
        os.makedirs(state_dir, exist_ok=True)
        if isinstance(state_obj.get("dispatched_fingerprints"), list) and len(state_obj["dispatched_fingerprints"]) > 40:
            state_obj["dispatched_fingerprints"] = state_obj["dispatched_fingerprints"][-40:]
        if isinstance(state_obj.get("auto_synthesized_cids"), list) and len(state_obj["auto_synthesized_cids"]) > 40:
            state_obj["auto_synthesized_cids"] = state_obj["auto_synthesized_cids"][-40:]
        if isinstance(state_obj.get("jobs"), list) and len(state_obj["jobs"]) > 40:
            state_obj["jobs"] = state_obj["jobs"][-40:]
        target_path = os.path.join(state_dir, "relay_state.json")
        tmp_path = os.path.join(state_dir, f".relay_state.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(state_obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp_path, target_path)
    except Exception as exc:
        _log_hook_error("_save_relay_state", exc)
        try:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass


def _is_auto_relay_enabled() -> bool:
    try:
        state_dir = get_relay_state_dir()
        if not os.path.isfile(os.path.join(state_dir, "relay_state.json")):
            return True
        relay_state = _load_relay_state(state_dir)
        return relay_state.get("enabled", True) is not False
    except Exception:
        return True


def _poke_sidecar_relay(state_dir: str, job_id: str) -> None:
    ep_path = os.path.join(state_dir, "sidecar_endpoint.json")
    if not os.path.isfile(ep_path):
        return
    try:
        with open(ep_path, "r", encoding="utf-8") as f:
            ep = json.load(f)
        if not isinstance(ep, dict):
            return
        port = int(ep.get("port") or 0)
        token = str(ep.get("token") or "").strip()
        if port <= 0 or port > 65535 or not token:
            return
        body = json.dumps({"jobId": job_id}).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/poke-relay",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-Relay-Token": token,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            resp.read(256)
    except Exception as exc:
        _log_hook_error("_poke_sidecar_relay", exc)


def handle_pre_invocation(state: Dict[str, Any], payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    state_dir = get_relay_state_dir()
    relay_state = _load_relay_state(state_dir)

    if payload and isinstance(payload, dict) and not state.get("is_subagent"):
        last_input = str(payload.get("lastUserInput") or "").strip()
        if last_input and not last_input.startswith(AUTO_RELAY_PROMPT_PREFIX):
            try:
                if os.path.isfile(os.path.join(state_dir, "relay_state.json")):
                    ws_map = relay_state.get("workspaces")
                    if isinstance(ws_map, dict) and ws_map:
                        changed = False
                        for ws_raw in _extract_workspaces(payload):
                            ws_key = _norm_ws_key(ws_raw)
                            ws_entry = ws_map.get(ws_key)
                            if isinstance(ws_entry, dict):
                                cur_hops = int(ws_entry.get("current_hops", 0) or 0)
                                paused = bool(ws_entry.get("paused_hop_limit", False))
                                if cur_hops > 0 or paused:
                                    ws_entry["current_hops"] = 0
                                    ws_entry["paused_hop_limit"] = False
                                    ws_entry["updated_at"] = time.time()
                                    changed = True
                        if changed:
                            _save_relay_state(state_dir, relay_state)
            except Exception as exc:
                _log_hook_error("handle_pre_invocation:reset_hops", exc)

    used = int(state.get("used_tokens", 0))
    budget = int(state.get("budget", DEFAULT_BUDGET)) or DEFAULT_BUDGET
    eff_warn, eff_soft, _ = resolve_effective_thresholds(budget, relay_state)
    warn_limit = int(budget * eff_warn)
    if used < warn_limit:
        return {}

    ratio = used / budget
    pct = ratio * 100.0
    rem_budget = max(0, budget - used)
    soft_limit = int(budget * eff_soft)
    rem_fuse = max(0, soft_limit - used)
    used_s, budget_s = fmt_tok(used), fmt_tok(budget)
    rem_s = fmt_tok(rem_budget)
    fuse_s = fmt_tok(rem_fuse)
    budget_tag = _fmt_budget_tag(budget)
    warn_pct_s = f"{int(round(eff_warn * 100))}%"
    soft_pct_s = f"{int(round(eff_soft * 100))}%"
    over_soft = (ratio >= eff_soft) or (used >= soft_limit)

    if state.get("is_subagent"):
        advice = (
            f"当前处于子代理沙箱：严禁继续大段盲读源码触发 {budget_tag} 自动压缩！请尽快收尾当前已修改逻辑、"
            "跑通语法校验，并主动以 PARTIAL_HANDOVER 状态交卷汇报「已完成坐标 + 剩余待改坐标」由主脑派新沙箱接力。"
        )
    elif relay_state.get("enabled", True) is not False:
        if over_soft:
            advice = (
                "当前处于主对话窗口：严禁亲自深读源码！后续步骤必须通过 invoke_subagent 派发全新子沙箱执行；"
                f"🚨 已超换窗软熔断线（{pct:.1f}% >= 软红线 {soft_pct_s}）！若本轮停机时仍未手写交接单，"
                "`Stop` 钩子将自动兜底合成薄交接单并拉起新窗口（收尾待命或继续接力），请尽量主动收束当前动作"
                "（仅当确认本任务彻底完结且无需换窗时写首行含 `<!-- AUTO_RELAY: OFF -->` 的 `.memory_cache/SESSION_RELAY.md` 显式关闭）。"
            )
        else:
            advice = (
                "当前处于主对话窗口：严禁亲自深读源码！后续步骤必须通过 invoke_subagent 派发全新子沙箱执行；"
                f"已触及换窗预警线（{pct:.1f}%），请在本轮收尾前务必写入首行含 `<!-- AUTO_RELAY: READY -->` 且 `<= 4 KB` "
                "的薄交接单 `.memory_cache/SESSION_RELAY.md`（历史阶段折叠单行、仅保留总目标骨架 + 当棒待办切面与靶标函数/文件 + 锁定决策，"
                "历史细节由 Stop 钩子自动归档双脑海马体）触发自动无损换窗"
                "（仅当确认本任务彻底完结且无需换窗时写 `<!-- AUTO_RELAY: OFF -->` 显式关闭）；"
                "纯 CLI 环境请提示用户新开会话发送“继续”。"
            )
    else:
        if over_soft:
            advice = (
                "当前处于主对话窗口：严禁亲自深读源码！后续步骤必须通过 invoke_subagent 派发全新子沙箱执行；"
                f"🚨 已超换窗软熔断线（{pct:.1f}% >= 软红线 {soft_pct_s}），当前自动换窗已关闭，请尽量主动收束当前动作，"
                "立即写入 `<= 4 KB` 的薄交接单 `.memory_cache/SESSION_RELAY.md`，并提示用户新开会话发送“继续”一键满血换窗接力。"
            )
        else:
            advice = (
                "当前处于主对话窗口：严禁亲自深读源码！后续步骤必须通过 invoke_subagent 派发全新子沙箱执行；"
                f"已触及换窗预警线（{pct:.1f}%），当前自动换窗已关闭，请在本轮收尾前务必写入 `<= 4 KB` 的薄交接单 "
                "`.memory_cache/SESSION_RELAY.md`（历史阶段折叠单行、仅保留总目标骨架 + 当棒待办切面与靶标函数/文件 + 锁定决策，"
                "历史细节由 Stop 钩子自动归档双脑海马体），并提示用户新开会话发送“继续”一键满血换窗接力。"
            )

    if over_soft and not state.get("is_subagent"):
        msg = (
            f"🚨 [上下文水位软熔断 · {budget_tag} 硬件水位] 当前真实上下文水位 {used_s} / {budget_s} Tokens "
            f"({pct:.1f}% >= 软红线 {soft_pct_s}，预警线 {warn_pct_s})，剩余总空间 {rem_s}。{advice}"
        )
    else:
        msg = (
            f"⚠️ [上下文水位预警 · {budget_tag} 硬件水位] 当前真实上下文水位 {used_s} / {budget_s} Tokens "
            f"({pct:.1f}%，预警线 {warn_pct_s})，剩余总空间 {rem_s}（距 {soft_pct_s} 扩读熔断线仅剩 {fuse_s}）。{advice}"
        )
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": msg
                }
            }
        ]
    }


def is_exempt_read_path(target_path: str) -> bool:
    if not target_path:
        return False
    norm = target_path.replace("\\", "/").strip()
    base = norm.rsplit("/", 1)[-1]
    if base in ("SESSION_RELAY.md", "PROJECT_HANDOVER.md"):
        return True
    if "/.gemini/antigravity/mcp/" in norm or norm.startswith(".gemini/antigravity/mcp/"):
        return True
    if "/.gemini/antigravity-ide/mcp/" in norm or "/.gemini/antigravity-cli/mcp/" in norm:
        return True
    if "/.gemini/" in norm and "/mcp/" in norm:
        return True
    return False


_NULL_STDIN_RE = re.compile(
    r"(?:(?<![<0-9])<|(?:^|[\s;|&(])0<)\s*(?:nul:?|/dev/null)(?=$|[\s;|&)>])",
    re.IGNORECASE,
)
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_PS_VAR_RE = re.compile(r"^\$[A-Za-z_][A-Za-z0-9_]*$")
_PS_VAR_ASSIGN_RE = re.compile(r"^\$[A-Za-z_][A-Za-z0-9_]*=")
_REDIR_SELF_RE = re.compile(r"(?:[0-9*]?>>?&[0-9-]|[0-9]?<&[0-9-])")
_REDIR_TARGET_RE = re.compile(r"(?:[0-9*]?>>?|&>>?|[0-9]?<<?)")
_FINDSTR_FLAG_RE = re.compile(r"^[/-](?:[A-Za-z]+|\?)(?::.*)?$")

_RG_INFO_FLAGS = frozenset({"--version", "-V", "--help", "-h", "--type-list"})
_GREP_INFO_FLAGS = frozenset({"--version", "-V", "--help"})
_GREP_SHORT_VAL_FLAGS = frozenset({"e", "f", "m", "A", "B", "C", "d", "D"})
_GREP_LONG_VAL_FLAGS = frozenset(
    {
        "--include",
        "--exclude",
        "--exclude-dir",
        "--exclude-from",
        "--file",
        "--regexp",
        "--max-count",
        "--after-context",
        "--before-context",
        "--context",
        "--binary-files",
        "--devices",
        "--directories",
        "--label",
    }
)
_GIT_GLOBAL_VAL_FLAGS = frozenset(
    {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
)
_GIT_COMMIT_SAFE_LONG_FLAGS = frozenset(
    {
        "--message",
        "--file",
        "--no-edit",
        "--reuse-message",
        "--fixup",
        "--squash",
        "--dry-run",
        "--help",
    }
)
_GIT_COMMIT_VAL_LONG_FLAGS = frozenset(
    {
        "--template",
        "--author",
        "--date",
        "--cleanup",
        "--trailer",
        "--pathspec-from-file",
        "--reedit-message",
        "--untracked-files",
    }
)


def _split_command_statements(command_line: str) -> List[str]:
    """Split a shell command line into top-level statements while preserving quotes."""
    statements: List[str] = []
    buf: List[str] = []
    in_single = False
    in_double = False
    n = len(command_line)
    i = 0

    def _flush() -> None:
        if buf:
            part = "".join(buf).strip()
            if part:
                statements.append(part)
            buf.clear()

    while i < n:
        ch = command_line[i]
        if in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue
        if in_double:
            if ch in ("\\", "`") and i + 1 < n and command_line[i + 1] in ('"', ch):
                buf.append(ch)
                buf.append(command_line[i + 1])
                i += 2
                continue
            buf.append(ch)
            if ch == '"':
                in_double = False
            i += 1
            continue

        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue
        if ch in ("\r", "\n", ";"):
            _flush()
            i += 1
            continue
        if ch == "&" and i + 1 < n and command_line[i + 1] == "&":
            _flush()
            i += 2
            continue
        if ch == "|" and i + 1 < n and command_line[i + 1] == "|":
            _flush()
            i += 2
            continue
        if ch == "&":
            prev_ch = command_line[i - 1] if i > 0 else ""
            next_ch = command_line[i + 1] if i + 1 < n else ""
            cur_stripped = "".join(buf).strip()
            is_redir = prev_ch in (">", "<") or next_ch == ">"
            is_ps_call = (
                not cur_stripped
                or cur_stripped.endswith("|")
                or cur_stripped.endswith("(")
                or cur_stripped.endswith("{")
                or cur_stripped.endswith("=")
            )
            if is_redir or is_ps_call:
                buf.append(ch)
            else:
                _flush()
            i += 1
            continue

        buf.append(ch)
        i += 1

    _flush()
    return statements


def _split_pipeline_stages(statement: str) -> List[Tuple[str, bool]]:
    """Split a statement into pipeline stages `(stage_text, has_pipe_in)` while respecting quotes."""
    stages: List[Tuple[str, bool]] = []
    buf: List[str] = []
    in_single = False
    in_double = False
    seen_prev_stage = False
    n = len(statement)
    i = 0

    def _flush() -> None:
        nonlocal seen_prev_stage
        part = "".join(buf).strip()
        buf.clear()
        if part:
            stages.append((part, seen_prev_stage))
            seen_prev_stage = True

    while i < n:
        ch = statement[i]
        if in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue
        if in_double:
            if ch in ("\\", "`") and i + 1 < n and statement[i + 1] in ('"', ch):
                buf.append(ch)
                buf.append(statement[i + 1])
                i += 2
                continue
            buf.append(ch)
            if ch == '"':
                in_double = False
            i += 1
            continue

        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            buf.append(ch)
            i += 1
            continue
        if ch == "|":
            _flush()
            i += 1
            continue

        buf.append(ch)
        i += 1

    _flush()
    return stages


def _extract_unquoted_text(stage: str) -> str:
    """Return `stage` with quoted substrings replaced by spaces for safe unquoted redirection checks."""
    out: List[str] = []
    in_single = False
    in_double = False
    n = len(stage)
    i = 0
    while i < n:
        ch = stage[i]
        if in_single:
            if ch == "'":
                in_single = False
                out.append(" ")
            i += 1
            continue
        if in_double:
            if ch in ("\\", "`") and i + 1 < n and stage[i + 1] in ('"', ch):
                i += 2
                continue
            if ch == '"':
                in_double = False
                out.append(" ")
            i += 1
            continue
        if ch == "'":
            in_single = True
            out.append(" ")
            i += 1
            continue
        if ch == '"':
            in_double = True
            out.append(" ")
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _tokenize_stage_without_redirs(stage: str) -> List[Tuple[str, bool]]:
    """Windows-safe quote-aware stage tokenizer returning `(token_text, started_quoted)` minus shell redirections."""
    tokens: List[Tuple[str, bool]] = []
    n = len(stage)
    i = 0
    skip_next = False

    while i < n:
        while i < n and stage[i].isspace():
            i += 1
        if i >= n:
            break

        # Detect unquoted shell redirections at token start
        if stage[i] not in ("'", '"'):
            m_self = _REDIR_SELF_RE.match(stage, i)
            if m_self:
                i = m_self.end()
                continue
            m_target = _REDIR_TARGET_RE.match(stage, i)
            if m_target:
                i = m_target.end()
                skip_next = True
                continue

        started_quoted = stage[i] in ("'", '"')
        tok_start_i = i
        buf: List[str] = []
        in_single = False
        in_double = False

        while i < n:
            ch = stage[i]
            if in_single:
                if ch == "'":
                    in_single = False
                else:
                    buf.append(ch)
                i += 1
                continue
            if in_double:
                if ch in ("\\", "`") and i + 1 < n and stage[i + 1] in ('"', ch):
                    buf.append(stage[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    in_double = False
                else:
                    buf.append(ch)
                i += 1
                continue

            if ch.isspace() or ch in ("<", ">"):
                break
            if ch == "'":
                in_single = True
                i += 1
                continue
            if ch == '"':
                in_double = True
                i += 1
                continue
            buf.append(ch)
            i += 1

        if i == tok_start_i:
            i += 1
            continue

        tok = "".join(buf)
        if skip_next:
            skip_next = False
            continue
        if tok or started_quoted:
            tokens.append((tok, started_quoted))

    return tokens


def _normalize_exe_name(raw_exe: str) -> str:
    base = re.split(r"[\\/]", raw_exe.strip())[-1].lower()
    for ext in (".exe", ".cmd", ".bat", ".com"):
        if base.endswith(ext) and len(base) > len(ext):
            base = base[: -len(ext)]
            break
    return base


def _extract_stage_command(tokens: List[Tuple[str, bool]]) -> Tuple[str, List[Tuple[str, bool]]]:
    """Extract normalized executable name and remaining argument tokens from a stage."""
    idx = 0
    total = len(tokens)
    while idx < total:
        tok, quoted = tokens[idx]
        if not quoted:
            stripped = tok.lstrip("({")
            if stripped != tok:
                if not stripped:
                    idx += 1
                    continue
                tok = stripped
                tokens = list(tokens)
                tokens[idx] = (tok, False)
            if tok in ("&", "!"):
                idx += 1
                continue
            if _ENV_ASSIGN_RE.match(tok):
                idx += 1
                continue
            if _PS_VAR_ASSIGN_RE.match(tok):
                rhs = tok.split("=", 1)[1].lstrip("({")
                if not rhs:
                    idx += 1
                    continue
                tokens = list(tokens)
                tokens[idx] = (rhs, False)
                continue
            if _PS_VAR_RE.match(tok) and idx + 1 < total and tokens[idx + 1] == ("=", False):
                idx += 2
                continue
        break

    if idx >= total:
        return "", []

    exe_tok, exe_quoted = tokens[idx]
    if not exe_quoted:
        exe_tok = exe_tok.rstrip(")}")
    exe = _normalize_exe_name(exe_tok)
    return exe, tokens[idx + 1 :]


def _is_bare_grep_missing_path(args: List[Tuple[str, bool]]) -> bool:
    has_explicit_pattern = False
    positional_count = 0
    after_double_dash = False
    i = 0
    n = len(args)

    while i < n:
        tok, quoted = args[i]
        if not after_double_dash and not quoted:
            if tok in _GREP_INFO_FLAGS:
                return False
            if tok == "--":
                after_double_dash = True
                i += 1
                continue
            if tok == "-":
                # '-' means stdin, not a concrete file path
                i += 1
                continue
            if tok.startswith("--"):
                flag_name = tok.split("=", 1)[0]
                has_eq = "=" in tok
                if flag_name in ("--regexp", "--file"):
                    has_explicit_pattern = True
                    if not has_eq:
                        i += 1
                    i += 1
                    continue
                if flag_name in ("--color", "--colour"):
                    if not has_eq and i + 1 < n and args[i + 1][0] in ("auto", "always", "never"):
                        i += 1
                    i += 1
                    continue
                if flag_name in _GREP_LONG_VAL_FLAGS:
                    if not has_eq:
                        i += 1
                    i += 1
                    continue
                i += 1
                continue
            if tok.startswith("-") and len(tok) >= 2:
                j = 1
                while j < len(tok):
                    ch = tok[j]
                    if ch in ("e", "f"):
                        has_explicit_pattern = True
                    if ch in _GREP_SHORT_VAL_FLAGS:
                        if j + 1 >= len(tok):
                            i += 1
                        break
                    j += 1
                i += 1
                continue

        positional_count += 1
        i += 1

    min_needed = 1 if has_explicit_pattern else 2
    return positional_count < min_needed


def _is_bare_findstr_missing_path(args: List[Tuple[str, bool]]) -> bool:
    has_explicit_pattern = False
    positional_count = 0
    i = 0
    n = len(args)

    while i < n:
        tok, quoted = args[i]
        if not quoted and _FINDSTR_FLAG_RE.match(tok):
            upper = tok.upper()
            if upper == "/?":
                return False
            if upper.startswith(("/C:", "-C:", "/G:", "-G:")):
                has_explicit_pattern = True
                if upper.endswith(":"):
                    i += 1
                i += 1
                continue
            if upper in ("/C", "-C", "/G", "-G"):
                has_explicit_pattern = True
                i += 2
                continue
            if upper.startswith(("/F:", "-F:", "/D:", "-D:", "/A:", "-A:")) and upper.endswith(":"):
                i += 2
                continue
            i += 1
            continue

        positional_count += 1
        i += 1

    min_needed = 1 if has_explicit_pattern else 2
    return positional_count < min_needed


def _is_cmd_keep_open(args: List[Tuple[str, bool]]) -> bool:
    for tok, quoted in args:
        if quoted or not tok.startswith("/"):
            break
        upper = tok.upper()
        if upper == "/K" or upper.startswith("/K:"):
            return True
        if upper == "/C" or upper.startswith("/C:"):
            return False
    return False


def _is_interactive_git_commit(args: List[Tuple[str, bool]]) -> bool:
    i = 0
    n = len(args)
    subcmd = ""

    while i < n:
        tok, quoted = args[i]
        if not quoted and tok.startswith("-"):
            if tok in _GIT_GLOBAL_VAL_FLAGS:
                i += 2
                continue
            if (tok.startswith("-C") or tok.startswith("-c")) and len(tok) > 2:
                i += 1
                continue
            i += 1
            continue
        subcmd = tok.lower()
        i += 1
        break

    if subcmd != "commit":
        return False

    while i < n:
        tok, quoted = args[i]
        if not quoted:
            if tok == "--":
                break
            if tok.startswith("--"):
                flag_name = tok.split("=", 1)[0]
                if flag_name in _GIT_COMMIT_SAFE_LONG_FLAGS:
                    return False
                if flag_name in _GIT_COMMIT_VAL_LONG_FLAGS and "=" not in tok:
                    i += 2
                    continue
                i += 1
                continue
            if tok.startswith("-") and len(tok) >= 2:
                j = 1
                while j < len(tok):
                    ch = tok[j]
                    if ch in ("m", "F", "C", "h"):
                        return False
                    if ch in ("t", "c", "u"):
                        if j + 1 >= len(tok):
                            i += 1
                        break
                    j += 1
                i += 1
                continue
        i += 1

    return True


def inspect_run_command_for_hang_risk(command_line: str) -> Optional[str]:
    """Detect Windows non-TTY stdin deadlocks and interactive blocking commands.

    Returns a concise deny reason with rewrite guidance if high-risk, else `None`.
    """
    if not isinstance(command_line, str) or not command_line.strip():
        return None

    for stmt in _split_command_statements(command_line):
        for stage_text, has_pipe_in in _split_pipeline_stages(stmt):
            unquoted = _extract_unquoted_text(stage_text)
            has_null_stdin = bool(_NULL_STDIN_RE.search(unquoted))
            tokens = _tokenize_stage_without_redirs(stage_text)
            exe, args = _extract_stage_command(tokens)
            if not exe:
                continue

            if exe == "rg":
                if not has_pipe_in and not has_null_stdin:
                    has_info = False
                    for tok, quoted in args:
                        if not quoted and tok == "--":
                            break
                        if not quoted and tok in _RG_INFO_FLAGS:
                            has_info = True
                            break
                    if not has_info:
                        return (
                            "⛔ [Windows non-TTY 防卡死拦截] 检测到无管道且无 `< NUL` 的 `rg` 命令"
                            "（Windows 非 TTY 环境下 ripgrep 易永久阻塞等待 stdin）。"
                            "请改用 `Select-String -Path <路径> -Pattern <正则>`、`python` 脚本或 "
                            "`python tools/neural_router.py locate-symbols <符号>`（或显式管道输入 / 追加 `< NUL`）。"
                        )

            elif exe in ("grep", "egrep", "fgrep"):
                if not has_pipe_in and not has_null_stdin and _is_bare_grep_missing_path(args):
                    return (
                        f"⛔ [Windows non-TTY 防卡死拦截] 检测到缺少文件/目录路径且无管道/`< NUL` 的 `{exe}` 命令"
                        "（会永久阻塞等待 stdin）。请显式指定目标文件或目录路径"
                        f"（如 `{exe} -n \"pattern\" <路径>`），或改用 `Select-String -Path <路径> -Pattern <正则>` / 追加 `< NUL`。"
                    )

            elif exe == "findstr":
                if not has_pipe_in and not has_null_stdin and _is_bare_findstr_missing_path(args):
                    return (
                        "⛔ [Windows non-TTY 防卡死拦截] 检测到缺少目标路径且无管道/`< NUL` 的 `findstr` 命令"
                        "（会永久阻塞等待 stdin）。请显式指定文件/通配符路径"
                        "（如 `findstr /s /n \"pattern\" *.py`），或改用 `Select-String -Path <路径> -Pattern <正则>`。"
                    )

            elif exe == "pause":
                return (
                    "⛔ [交互阻塞命令拦截] 检测到会永久等待按键输入的 `pause` 命令，"
                    "在无头终端中会导致任务死锁。请移除 `pause`。"
                )

            elif exe == "read-host":
                return (
                    "⛔ [交互阻塞命令拦截] 检测到交互式 PowerShell `Read-Host` 命令，"
                    "在非交互终端中会永久等待用户输入导致死锁。请改用参数或环境变量传入。"
                )

            elif exe == "more":
                if not has_pipe_in and not has_null_stdin:
                    return (
                        "⛔ [交互阻塞命令拦截] 检测到无管道且无 `< NUL` 的分页命令 `more`"
                        "（会永久等待按键翻页导致死锁）。请改用 `Get-Content -TotalCount <N>` 或 `read_file` 切片读取。"
                    )

            elif exe == "cmd":
                if _is_cmd_keep_open(args):
                    return (
                        "⛔ [交互阻塞命令拦截] 检测到 `cmd /k`（执行后保持交互式子 Shell 不退出导致永久挂起）。"
                        "请改用 `cmd /c <命令>` 执行后自动退出。"
                    )

            elif exe == "git":
                if _is_interactive_git_commit(args):
                    return (
                        "⛔ [交互阻塞命令拦截] 检测到缺少非交互提交参数的 `git commit`"
                        "（将拉起外部编辑器导致终端永久卡死）。请补充 `-m \"...\"`、`-F <file>` 或 `--no-edit` 后重试。"
                    )

    return None


def handle_run_command_pre_tool_use(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Fail-Open PreToolUse guard for `run_command`: block stdin hangs & inject 180s watchdog."""
    try:
        if not isinstance(payload, dict):
            return {"decision": "allow"}
        tool_call = payload.get("toolCall")
        if not isinstance(tool_call, dict):
            return {"decision": "allow"}
        args = tool_call.get("args")
        if not isinstance(args, dict):
            return {"decision": "allow"}

        cmd_raw = args.get("CommandLine")
        if cmd_raw is None:
            cmd_raw = args.get("commandLine")
        if not isinstance(cmd_raw, str) or not cmd_raw.strip():
            return {"decision": "allow"}

        deny_reason = inspect_run_command_for_hang_risk(cmd_raw)
        if deny_reason:
            return {"decision": "deny", "reason": deny_reason}

        is_daemon_raw = args.get("IsDaemon")
        if is_daemon_raw is None:
            is_daemon_raw = args.get("isDaemon")
        if isinstance(is_daemon_raw, bool):
            is_daemon = is_daemon_raw
        elif isinstance(is_daemon_raw, str):
            is_daemon = is_daemon_raw.strip().lower() in ("true", "1", "yes")
        elif isinstance(is_daemon_raw, (int, float)):
            is_daemon = bool(is_daemon_raw)
        else:
            is_daemon = False

        if is_daemon:
            return {"decision": "allow"}

        timeout_raw = args.get("NotificationTimeoutSeconds")
        if timeout_raw is None:
            timeout_raw = args.get("notificationTimeoutSeconds")

        has_valid_timeout = False
        if timeout_raw is not None and not isinstance(timeout_raw, bool):
            try:
                if float(timeout_raw) > 0:
                    has_valid_timeout = True
            except (ValueError, TypeError):
                has_valid_timeout = False

        if not has_valid_timeout:
            return {
                "decision": "allow",
                "overwrite": {
                    "NotificationTimeoutSeconds": DEFAULT_RUN_COMMAND_TIMEOUT_SECONDS,
                },
            }
        return {"decision": "allow"}
    except Exception:
        return {"decision": "allow"}


def handle_pre_tool_use(payload: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {"decision": "allow"}

    tool_name = str(tool_call.get("name") or "").strip()
    if tool_name == "run_command":
        return handle_run_command_pre_tool_use(payload)
    if tool_name and tool_name not in ("read_file", "view_file"):
        return {"decision": "allow"}

    args = tool_call.get("args")
    if not isinstance(args, dict):
        args = {}

    target_path = ""
    for k in ("Path", "AbsolutePath", "FilePath", "path", "file_path"):
        val = args.get(k)
        if isinstance(val, str) and val.strip():
            cleaned_target = _clean_ws_path(val)
            if cleaned_target:
                target_path = cleaned_target
                break

    if is_exempt_read_path(target_path):
        return {"decision": "allow"}

    used = int(state.get("used_tokens", 0))
    budget = int(state.get("budget", DEFAULT_BUDGET)) or DEFAULT_BUDGET
    relay_state = _load_relay_state(get_relay_state_dir())
    _, eff_soft, eff_hard = resolve_effective_thresholds(budget, relay_state)
    soft_fuse = int(budget * eff_soft)
    hard_fuse = int(budget * eff_hard)

    if used < soft_fuse:
        return {"decision": "allow"}

    if used < hard_fuse:
        start_raw = args.get("StartLine")
        end_raw = args.get("EndLine")
        if (
            start_raw is not None
            and end_raw is not None
            and not isinstance(start_raw, bool)
            and not isinstance(end_raw, bool)
        ):
            try:
                s_line = int(start_raw)
                e_line = int(end_raw)
                if s_line >= 1 and e_line >= s_line and (e_line - s_line + 1) <= MAX_NARROW_SLICE_LINES:
                    return {"decision": "allow"}
            except (ValueError, TypeError):
                pass

    pct = used / budget * 100.0
    used_s, budget_s = fmt_tok(used), fmt_tok(budget)
    budget_tag = _fmt_budget_tag(budget)
    soft_pct_s = f"{int(round(eff_soft * 100))}%"
    hard_pct_s = f"{int(round(eff_hard * 100))}%"
    slice_hint = (
        f"（{soft_pct_s}~{hard_pct_s} 缓冲带内仅放行同时指定 StartLine..EndLine 且跨度 <= {MAX_NARROW_SLICE_LINES} 行的极窄收尾核验切片）"
        if used < hard_fuse
        else f"（已达 >={hard_pct_s} 硬熔断红线，除 PROJECT_HANDOVER.md / SESSION_RELAY.md 外一切源码读取已锁定）"
    )

    if state.get("is_subagent"):
        reason = (
            f"⛔ [{budget_tag} 硬件水位熔断拦截: {used_s} / {budget_s} Tokens ({pct:.1f}%)] "
            f"子代理沙箱上下文逼近自动压缩上限，已阻断本次大段 read_file{slice_hint}。"
            "请立即停止扩读，确保当前已修改代码语法闭合与基础门禁通过，主动以 PARTIAL_HANDOVER 状态交卷并列出"
            f"「已完成修改坐标 + 剩余待改坐标」，由主窗口重刷索引后派全新 {budget_tag} 子沙箱接力。"
        )
    elif relay_state.get("enabled", True) is not False:
        reason = (
            f"⛔ [{budget_tag} 硬件水位熔断拦截: {used_s} / {budget_s} Tokens ({pct:.1f}%)] "
            f"主窗口上下文逼近自动压缩上限，已阻断本次 read_file{slice_hint}。"
            "严禁在主窗口继续深读源码！请立即改用 invoke_subagent 委派全新独立子沙箱执行，或将"
            "【总目标骨架 + 当棒待办切面与靶标函数/文件 + 已锁定决策】写入 <= 4 KB 薄交接单 .memory_cache/SESSION_RELAY.md"
            "（首行加 `<!-- AUTO_RELAY: READY -->`）并直接结束本轮回复，系统将通过 Stop 钩子与 desktop-context "
            f"自动拉起全新 {budget_tag} 窗口无缝继续执行；纯 CLI 环境请提示用户点击 + 新开会话输入“继续”。"
        )
    else:
        reason = (
            f"⛔ [{budget_tag} 硬件水位熔断拦截: {used_s} / {budget_s} Tokens ({pct:.1f}%)] "
            f"主窗口上下文逼近自动压缩上限，已阻断本次 read_file{slice_hint}。"
            "严禁在主窗口继续深读源码！请立即改用 invoke_subagent 委派全新独立子沙箱执行，或将"
            "【总目标骨架 + 当棒待办切面与靶标函数/文件 + 已锁定决策】写入 <= 4 KB 薄交接单 .memory_cache/SESSION_RELAY.md，"
            "并提示用户点击 + 新开会话输入“继续”一键无损换窗接力。"
        )

    return {"decision": "deny", "reason": reason}


def _poke_sidecar_backfill(state_dir: str) -> None:
    """Fail-open 0.35s local loopback nudge telling sidecar to schedule debounced vector backfill."""
    ep_path = os.path.join(state_dir, "sidecar_endpoint.json")
    if not os.path.isfile(ep_path):
        return
    try:
        with open(ep_path, "r", encoding="utf-8") as f:
            ep = json.load(f)
        if not isinstance(ep, dict):
            return
        port = int(ep.get("port") or 0)
        token = str(ep.get("token") or "").strip()
        if port <= 0 or port > 65535 or not token:
            return
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/poke-backfill",
            data=b"{}",
            headers={
                "Content-Type": "application/json",
                "X-Relay-Token": token,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=0.35) as resp:
            resp.read(128)
    except Exception as exc:
        _log_hook_error("_poke_sidecar_backfill", exc)


def _resolve_transcript_path(payload: Dict[str, Any]) -> str:
    cid = str(payload.get("conversationId") or "").strip()
    raw_tp = str(payload.get("transcriptPath") or payload.get("transcript_path") or "").strip()
    if raw_tp:
        return os.path.abspath(os.path.expanduser(raw_tp))
    if cid:
        return os.path.join(
            os.path.expanduser("~"),
            ".gemini",
            "antigravity",
            "brain",
            cid,
            ".system_generated",
            "logs",
            "transcript.jsonl",
        )
    return ""


def _capture_stop_transcript_to_right_brain(payload: Dict[str, Any]) -> bool:
    """Fail-open local incremental capture of main-session dialogue turns (<50ms, 0 network/tokens)."""
    ws_list = _extract_workspaces(payload)
    if not ws_list:
        return False
    ws_root = os.path.abspath(os.path.expanduser(ws_list[0]))
    if not os.path.isdir(ws_root):
        return False

    cid = str(payload.get("conversationId") or "").strip()
    transcript_path = _resolve_transcript_path(payload)
    if not transcript_path or not os.path.isfile(transcript_path):
        return False

    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import right_brain  # type: ignore

    res = right_brain.ingest_transcript_incremental(
        ws_root,
        cid or "default",
        transcript_path,
        allow_remote_embed=False,
    )
    return bool(isinstance(res, dict) and int(res.get("ingested") or 0) > 0)


def _refresh_hippocampus_incremental_safe(workspaces: List[str]) -> int:
    """Fail-open silent incremental refresh of left-brain hippocampus.db on Stop."""
    refreshed = 0
    if not workspaces:
        return 0
    seen_roots = set()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sibling_indexer = os.path.join(script_dir, "neural_indexer.py")
    py_exe = sys.executable or "python"

    for ws_item in workspaces:
        try:
            raw = (ws_item or "").strip()
            if not raw:
                continue
            ws_root = os.path.abspath(os.path.expanduser(raw))
            norm_key = _norm_ws_key(ws_root)
            if norm_key in seen_roots or not os.path.isdir(ws_root):
                continue
            seen_roots.add(norm_key)

            hippo_db = os.path.join(ws_root, ".memory_cache", "hippocampus.db")
            neurons_json = os.path.join(ws_root, "docs", "PROJECT_NEURONS.json")
            if not (os.path.isfile(hippo_db) or os.path.isfile(neurons_json)):
                continue

            ws_indexer = os.path.join(ws_root, "tools", "neural_indexer.py")
            indexer_path = sibling_indexer if os.path.isfile(sibling_indexer) else (
                ws_indexer if os.path.isfile(ws_indexer) else ""
            )
            if not indexer_path:
                continue

            proc = subprocess.run(
                [py_exe, indexer_path, "--project-root", ws_root, "-q"],
                cwd=ws_root,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=3.5,
            )
            if proc.returncode == 0:
                refreshed += 1
        except Exception:
            continue
    return refreshed


def _capture_relay_checkpoint_safe(
    ws_raw: str,
    relay_file: str,
    cid: str = "",
    hop_index: int = 1,
    raw_text: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Fail-open crystallization of SESSION_RELAY.md into right_brain.db (auto & manual shared)."""
    try:
        text = raw_text
        if text is None:
            if not relay_file or not os.path.isfile(relay_file):
                return None
            with open(relay_file, "r", encoding="utf-8", errors="replace") as f:
                text = f.read(32768)
        if not (text or "").strip():
            return None

        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import right_brain  # type: ignore

        return right_brain.record_relay_checkpoint(
            ws_raw,
            text,
            conversation_id=cid,
            hop_index=max(1, int(hop_index or 1)),
            allow_remote_embed=False,
        )
    except Exception as exc:
        _log_hook_error("_capture_relay_checkpoint_safe", exc)
        return None


_FALLBACK_COMPLETED_REPORT_RE = re.compile(
    r"(?:全部(?:已)?完成|均已完成|任务(?:已)?(?:彻底)?完成|已(?:经)?全部搞定|全部通过|验收通过|已闭环|已收尾|all\s+(?:tasks?\s+)?(?:done|completed)|fully\s+completed)",
    re.IGNORECASE,
)
_FALLBACK_PENDING_HINT_RE = re.compile(
    r"(?:剩余|待完成|未完成|下一步|继续推进|待办|pending|remaining|todo)",
    re.IGNORECASE,
)


def _extract_jsonl_text(raw_content: Any) -> str:
    if isinstance(raw_content, str):
        return raw_content.strip()
    if isinstance(raw_content, list):
        parts: List[str] = []
        for item in raw_content:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, dict) and item.get("type") == "text":
                t = str(item.get("text") or "").strip()
                if t:
                    parts.append(t)
        return "\n".join(parts).strip()
    return ""


def _read_transcript_tail_text(
    payload: Dict[str, Any],
    max_read_bytes: int = 65536,
    max_chars: int = 1000,
) -> str:
    """Fail-open bounded tail reader for transcript.jsonl (extracts recent user/planner turns)."""
    try:
        t_path = _resolve_transcript_path(payload)
        entries: List[Tuple[str, str]] = []
        if t_path and os.path.isfile(t_path):
            fsize = os.path.getsize(t_path)
            if fsize > 0:
                start_pos = max(0, fsize - max_read_bytes)
                with open(t_path, "rb") as f:
                    if start_pos > 0:
                        f.seek(start_pos)
                    chunk = f.read(max_read_bytes)
                lines = chunk.splitlines()
                if start_pos > 0 and lines:
                    lines = lines[1:]
                for raw_ln in lines:
                    s = raw_ln.strip()
                    if not s:
                        continue
                    try:
                        obj = json.loads(s.decode("utf-8", errors="replace"))
                    except Exception:
                        continue
                    if not isinstance(obj, dict):
                        continue
                    step_type = str(obj.get("type") or "").upper()
                    role = str(obj.get("role") or "").lower()
                    if step_type in ("USER_INPUT", "CORTEX_STEP_TYPE_USER_INPUT") or (
                        not step_type and role == "user"
                    ):
                        txt = _extract_jsonl_text(obj.get("content"))
                        if txt:
                            entries.append(("用户", txt))
                    elif step_type in ("PLANNER_RESPONSE", "CORTEX_STEP_TYPE_PLANNER_RESPONSE") or (
                        not step_type and role == "assistant"
                    ):
                        txt = _extract_jsonl_text(obj.get("content"))
                        if txt:
                            entries.append(("助手", txt))

        if not entries:
            fallback_parts: List[str] = []
            u_in = str(payload.get("lastUserInput") or "").strip()
            a_msg = str(payload.get("lastAssistantMessage") or "").strip()
            if u_in:
                fallback_parts.append(f"[用户] {u_in[:280]}")
            if a_msg:
                fallback_parts.append(f"[助手] {a_msg[:650]}")
            return "\n".join(fallback_parts)[:max_chars].strip()

        recent = entries[-3:]
        formatted: List[str] = []
        for idx, (label, txt) in enumerate(recent):
            norm_txt = re.sub(r"\r\n?", "\n", txt)
            norm_txt = re.sub(r"\n{3,}", "\n\n", norm_txt).strip()
            limit = 600 if idx == len(recent) - 1 else 220
            if len(norm_txt) > limit:
                norm_txt = norm_txt[: limit - 1].rstrip() + "…"
            formatted.append(f"[{label}] {norm_txt}")
        out = "\n".join(formatted).strip()
        if len(out) > max_chars:
            out = out[-max_chars:].lstrip()
        return out
    except Exception as exc:
        _log_hook_error("_read_transcript_tail_text", exc)
        return ""


def _clip_utf8_bytes(text: str, max_bytes: int = 3800) -> str:
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    suffix = "\n...(已按 3800B 上限自动截断)\n"
    suffix_bytes = suffix.encode("utf-8")
    keep = max(0, max_bytes - len(suffix_bytes))
    clipped = raw[:keep].decode("utf-8", errors="ignore").rstrip()
    out = clipped + suffix
    while len(out.encode("utf-8")) > max_bytes and clipped:
        clipped = clipped[:-1]
        out = clipped + suffix
    return out


def _detect_fallback_synth_mode(termination_reason: str, transcript_tail_text: str) -> str:
    """Conservatively classify auto-synthesized relay mode (default STANDBY_READY to prevent duplicate work)."""
    term = str(termination_reason or "").strip().upper()
    if term in ("MAX_TOKEN_BUDGET_EXCEEDED", "MAX_INVOCATIONS"):
        return "IN_PROGRESS"

    tail = str(transcript_tail_text or "").strip()
    if not tail:
        return "STANDBY_READY"

    clean_tail = re.sub(r"`[^`\n]+`", "", tail)
    if "PARTIAL_HANDOVER" in clean_tail:
        return "IN_PROGRESS"

    has_unchecked = bool(
        re.search(r"(?:^|\n)\s*[-*+]\s*\[\s\]\s*\S", clean_tail)
        or re.search(r"(?<![\"'`])(?:- \[\s\]|\[\s\])(?![\"'`])", clean_tail)
    )
    if has_unchecked:
        tail_end = clean_tail[-300:]
        if _FALLBACK_COMPLETED_REPORT_RE.search(tail_end) and not _FALLBACK_PENDING_HINT_RE.search(tail_end):
            return "STANDBY_READY"
        return "IN_PROGRESS"

    return "STANDBY_READY"


def _synthesize_fallback_relay_file(
    ws_root: str,
    cid: str,
    ctx_state: Dict[str, Any],
    eff_soft: float,
    synth_mode: str,
    transcript_tail_text: str,
) -> Tuple[str, str]:
    """Atomically synthesize a compact (<= 3,800 B UTF-8) fallback SESSION_RELAY.md on Stop."""
    mode_norm = "IN_PROGRESS" if str(synth_mode or "").strip().upper() == "IN_PROGRESS" else "STANDBY_READY"
    used_tokens = int((ctx_state or {}).get("used_tokens", 0) or 0)
    budget = int((ctx_state or {}).get("budget", DEFAULT_BUDGET) or DEFAULT_BUDGET)
    pct = (used_tokens / budget * 100.0) if budget > 0 else 0.0
    soft_pct = int(round(float(eff_soft) * 100))
    used_s, budget_s = fmt_tok(used_tokens), fmt_tok(budget)
    ts_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    if mode_norm == "IN_PROGRESS":
        directive = (
            "检测到未完中断信号，请基于以下切面继续推进："
            "消费本交接单并重命名为 `.memory_cache/SESSION_RELAY.consumed.md`，"
            "随后携带靶标调用 `neural_wakeup` 恢复精确坐标继续执行剩余工作。"
        )
    else:
        directive = (
            "前序主窗任务已收尾，严禁重复执行已完成操作；"
            "消费交接单（重命名为 `.memory_cache/SESSION_RELAY.consumed.md`）并简短汇报就绪待命，"
            "等待用户下达下一条指令。"
        )

    git_delta = ""
    try:
        git_delta = _extract_unsealed_git_delta_layer(ws_root).strip()
    except Exception as exc:
        _log_hook_error("_synthesize_fallback_relay_file:git_delta", exc)

    warmth = ""
    try:
        warmth = _extract_dialogue_warmth_layer(ws_root).strip()
    except Exception as exc:
        _log_hook_error("_synthesize_fallback_relay_file:warmth", exc)

    tail_clean = str(transcript_tail_text or "").strip()

    sections: List[str] = [
        "<!-- AUTO_RELAY: READY -->",
        f"<!-- AUTO_SYNTHESIZED: {mode_norm} -->",
        f"# 🔗 系统自动兜底薄交接单 ({mode_norm})",
        f"- **源会话 ID**: `{cid}`",
        f"- **触发水位**: `{used_s} / {budget_s} ({pct:.1f}% >= 软红线 {soft_pct}%)`",
        f"- **生成时间 (UTC)**: `{ts_utc}`",
        f"- **模式行为准则**: {directive}",
        "",
        "## 🛠️ 未封版改动安全带",
        _clip_utf8_bytes(git_delta, 1000).strip() if git_delta else "（当前工作区无未封版 Git 改动）",
        "",
        "## 💬 近期对话余温与最近上下文摘要",
    ]
    if warmth:
        sections.append(_clip_utf8_bytes(warmth, 900).strip())
    if tail_clean:
        sections.append("### 最近会话尾部切面")
        sections.append(_clip_utf8_bytes(tail_clean, 1000).strip())
    if not warmth and not tail_clean:
        sections.append("（暂无近期对话摘要，请按需调用 `neural_wakeup` 恢复项目上下文）")

    raw_doc = "\n".join(sections).rstrip() + "\n"
    final_text = _clip_utf8_bytes(raw_doc, 3800)
    if not final_text.endswith("\n"):
        if len((final_text + "\n").encode("utf-8")) <= 3800:
            final_text += "\n"

    cache_dir = os.path.join(ws_root, ".memory_cache")
    os.makedirs(cache_dir, exist_ok=True)
    relay_path = os.path.join(cache_dir, "SESSION_RELAY.md")
    tmp_path = os.path.join(cache_dir, f".SESSION_RELAY.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as wf:
            wf.write(final_text)
        os.replace(tmp_path, relay_path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise
    return relay_path, final_text


def handle_stop(payload: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    if state.get("is_subagent"):
        return {}

    term = str(payload.get("terminationReason") or "").strip()
    if term and term not in ("NO_TOOL_CALL", "MAX_TOKEN_BUDGET_EXCEEDED", "MAX_INVOCATIONS"):
        return {}

    if payload.get("fullyIdle") is False:
        return {}

    captured_new_rb = False
    try:
        captured_new_rb = bool(_capture_stop_transcript_to_right_brain(payload))
    except Exception as exc:
        _log_hook_error("handle_stop:right_brain_transcript", exc)

    workspaces_list = _extract_workspaces(payload)
    try:
        _refresh_hippocampus_incremental_safe(workspaces_list)
    except Exception as exc:
        _log_hook_error("handle_stop:hippocampus_refresh", exc)

    now = time.time()
    used_tokens = int(state.get("used_tokens", 0) or 0)
    budget = int(state.get("budget", DEFAULT_BUDGET) or DEFAULT_BUDGET)
    state_dir = get_relay_state_dir()
    relay_state = _load_relay_state(state_dir)
    eff_warn, eff_soft, _ = resolve_effective_thresholds(budget, relay_state)
    warn_threshold = int(budget * eff_warn)
    soft_threshold = int(budget * eff_soft)
    cid = str(payload.get("conversationId") or "").strip()
    explicit_opt_out = False

    try:
        for ws_item in workspaces_list:
            ws_raw = os.path.abspath(os.path.expanduser(ws_item))
            relay_file = os.path.join(ws_raw, ".memory_cache", "SESSION_RELAY.md")
            if not os.path.isfile(relay_file):
                continue
            try:
                st = os.stat(relay_file)
                if st.st_size <= 0 or (now - st.st_mtime) > AUTO_RELAY_FRESH_SECONDS:
                    continue
                with open(relay_file, "rb") as f:
                    head_text = f.read(32768).decode("utf-8", errors="replace")
                if not head_text.strip():
                    continue
            except OSError as exc:
                _log_hook_error("handle_stop:read_manual_relay", exc)
                continue

            ws_key = _norm_ws_key(ws_raw)
            ws_map_ro = relay_state.get("workspaces") if isinstance(relay_state.get("workspaces"), dict) else {}
            ws_entry_ro = ws_map_ro.get(ws_key) if isinstance(ws_map_ro.get(ws_key), dict) else {}
            cur_hops_ro = int(ws_entry_ro.get("current_hops", 0) or 0)

            # Persist relay checkpoint into right brain BEFORE checking relay_state.enabled or AUTO_RELAY tags
            ckpt_res = _capture_relay_checkpoint_safe(ws_raw, relay_file, cid, cur_hops_ro + 1, raw_text=head_text)
            if isinstance(ckpt_res, dict) and ckpt_res.get("recorded") and not ckpt_res.get("deduplicated"):
                captured_new_rb = True

            if "<!-- AUTO_RELAY: OFF -->" in head_text:
                explicit_opt_out = True
                continue

            if not (("<!-- AUTO_RELAY: READY -->" in head_text) or (used_tokens >= warn_threshold)):
                continue

            if relay_state.get("enabled", True) is False:
                return {}

            fingerprint = f"{ws_key}|{st.st_mtime_ns}|{st.st_size}"
            dispatched = relay_state.setdefault("dispatched_fingerprints", [])
            jobs = relay_state.setdefault("jobs", [])
            if fingerprint in dispatched:
                return {}
            if any(
                isinstance(j, dict)
                and j.get("fingerprint") == fingerprint
                and j.get("status") in ("pending", "spawning", "spawned")
                for j in jobs
            ):
                return {}

            max_hops = max(
                1,
                int(relay_state.get("max_auto_hops", DEFAULT_MAX_AUTO_RELAY_HOPS) or DEFAULT_MAX_AUTO_RELAY_HOPS),
            )
            workspaces = relay_state.setdefault("workspaces", {})
            ws_entry = workspaces.setdefault(
                ws_key,
                {"workspace": ws_raw, "current_hops": 0, "paused_hop_limit": False},
            )
            ws_entry["workspace"] = ws_raw

            cur_hops = int(ws_entry.get("current_hops", 0) or 0)
            if cur_hops >= max_hops:
                ws_entry["paused_hop_limit"] = True
                ws_entry["updated_at"] = now
                _save_relay_state(state_dir, relay_state)
                return {}

            job: Dict[str, Any] = {
                "id": uuid.uuid4().hex[:12],
                "workspace": ws_raw,
                "workspaceKey": ws_key,
                "relayFile": relay_file,
                "fingerprint": fingerprint,
                "sourceConversationId": cid,
                "usedTokens": used_tokens,
                "budget": budget,
                "hopIndex": cur_hops + 1,
                "maxHops": max_hops,
                "status": "pending",
                "createdAt": now,
            }
            jobs.append(job)
            dispatched.append(fingerprint)
            ws_entry["last_job_id"] = job["id"]
            ws_entry["updated_at"] = now
            _save_relay_state(state_dir, relay_state)
            _poke_sidecar_relay(state_dir, job["id"])
            return {}

        # Plan A: 7-gate fallback auto-synthesis when manual SESSION_RELAY.md was not dispatched
        is_subagent = bool(state.get("is_subagent"))
        ctx_valid = (
            isinstance(state, dict)
            and state.get("db_found") is not False
            and budget > 0
            and used_tokens >= soft_threshold
        )
        ws_root = os.path.abspath(os.path.expanduser(workspaces_list[0])) if workspaces_list else ""
        if (
            not is_subagent
            and not explicit_opt_out
            and ctx_valid
            and bool(relay_state.get("enabled", True))
            and bool(cid)
            and bool(ws_root)
            and os.path.isdir(ws_root)
        ):
            auto_cids = relay_state.setdefault("auto_synthesized_cids", [])
            jobs = relay_state.setdefault("jobs", [])
            already_handled_cid = (cid in auto_cids) or any(
                isinstance(j, dict) and str(j.get("sourceConversationId") or "").strip() == cid
                for j in jobs
            )
            if not already_handled_cid:
                ws_key = _norm_ws_key(ws_root)
                max_hops = max(
                    1,
                    int(relay_state.get("max_auto_hops", DEFAULT_MAX_AUTO_RELAY_HOPS) or DEFAULT_MAX_AUTO_RELAY_HOPS),
                )
                workspaces = relay_state.setdefault("workspaces", {})
                ws_entry = workspaces.setdefault(
                    ws_key,
                    {"workspace": ws_root, "current_hops": 0, "paused_hop_limit": False},
                )
                ws_entry["workspace"] = ws_root
                cur_hops = int(ws_entry.get("current_hops", 0) or 0)
                next_hop = cur_hops + 1
                if next_hop > max_hops:
                    ws_entry["paused_hop_limit"] = True
                    ws_entry["updated_at"] = now
                    _save_relay_state(state_dir, relay_state)
                    return {}

                try:
                    transcript_tail = _read_transcript_tail_text(payload)
                    synth_mode = _detect_fallback_synth_mode(term, transcript_tail)
                    relay_path, relay_text = _synthesize_fallback_relay_file(
                        ws_root,
                        cid,
                        state,
                        eff_soft,
                        synth_mode,
                        transcript_tail,
                    )
                    st = os.stat(relay_path)
                    fingerprint = f"{ws_key}|{st.st_mtime_ns}|{st.st_size}"

                    ckpt_res = _capture_relay_checkpoint_safe(
                        ws_root,
                        relay_path,
                        cid=cid,
                        hop_index=next_hop,
                        raw_text=relay_text,
                    )
                    if isinstance(ckpt_res, dict) and ckpt_res.get("recorded") and not ckpt_res.get("deduplicated"):
                        captured_new_rb = True

                    auto_cids.append(cid)
                    if len(auto_cids) > 40:
                        relay_state["auto_synthesized_cids"] = auto_cids[-40:]

                    dispatched = relay_state.setdefault("dispatched_fingerprints", [])
                    job_mode = "standby_ready" if synth_mode == "STANDBY_READY" else "in_progress"
                    fallback_job: Dict[str, Any] = {
                        "id": uuid.uuid4().hex[:12],
                        "workspace": ws_root,
                        "workspaceKey": ws_key,
                        "relayFile": relay_path,
                        "fingerprint": fingerprint,
                        "sourceConversationId": cid,
                        "usedTokens": used_tokens,
                        "budget": budget,
                        "hopIndex": next_hop,
                        "maxHops": max_hops,
                        "status": "pending",
                        "createdAt": now,
                        "autoSynthesized": True,
                        "mode": job_mode,
                    }
                    jobs.append(fallback_job)
                    dispatched.append(fingerprint)
                    ws_entry["last_job_id"] = fallback_job["id"]
                    ws_entry["updated_at"] = now
                    _save_relay_state(state_dir, relay_state)
                    _poke_sidecar_relay(state_dir, fallback_job["id"])
                except Exception as exc:
                    _log_hook_error("handle_stop:fallback_synthesize", exc)

        return {}
    finally:
        if captured_new_rb:
            _poke_sidecar_backfill(state_dir)


def _detect_fallback_event(argv: List[str]) -> str:
    for idx, tok in enumerate(argv):
        if tok == "--event" and idx + 1 < len(argv):
            return argv[idx + 1]
        if tok.startswith("--event="):
            return tok.split("=", 1)[1]
    return ""


def _configure_utf8_stdio() -> None:
    for stream_name in ("stdin", "stdout"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
        elif stream is not None and hasattr(stream, "buffer"):
            try:
                setattr(sys, stream_name, io.TextIOWrapper(stream.buffer, encoding="utf-8", errors="replace"))
            except Exception:
                pass


def _fail_open_result(event: str) -> Dict[str, Any]:
    """Antigravity PreToolUse requires explicit `decision` ('allow'); bare `{}` causes empty-reason deny."""
    return {"decision": "allow"} if event == "PreToolUse" else {}


def main() -> int:
    event_hint = _detect_fallback_event(sys.argv[1:])
    try:
        _configure_utf8_stdio()
        parser = argparse.ArgumentParser(add_help=False)
        parser.add_argument("--event", default="")
        args, _ = parser.parse_known_args()
        event = (args.event or event_hint).strip()

        raw_in = sys.stdin.read() if sys.stdin is not None else ""
        payload: Dict[str, Any] = {}
        if raw_in and raw_in.strip():
            try:
                loaded = json.loads(raw_in)
            except Exception as exc:
                _log_hook_error(f"main:json_decode:{event or 'unknown'}", exc)
                sys.stdout.write(json.dumps(_fail_open_result(event), ensure_ascii=False) + "\n")
                sys.stdout.flush()
                return 0
            if isinstance(loaded, dict):
                payload = loaded
            else:
                sys.stdout.write(json.dumps(_fail_open_result(event), ensure_ascii=False) + "\n")
                sys.stdout.flush()
                return 0

        # Zero-DB fast path for PreToolUse(run_command) and strict Fail-Open on empty PreToolUse payload
        if event == "PreToolUse":
            tc = payload.get("toolCall")
            if not isinstance(tc, dict):
                sys.stdout.write(json.dumps({"decision": "allow"}, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                return 0
            if str(tc.get("name") or "").strip() == "run_command":
                result = handle_run_command_pre_tool_use(payload)
                sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                return 0

        cid = str(payload.get("conversationId") or "").strip()
        transcript_path = _clean_ws_path(payload.get("transcriptPath") or "")
        db_path = find_conversation_db(cid, transcript_path)
        state = inspect_db(db_path)

        if event == "SessionStart":
            result = handle_session_start(payload, state)
        elif event == "PreInvocation":
            result = handle_pre_invocation(state, payload)
        elif event == "PreToolUse":
            result = handle_pre_tool_use(payload, state)
        elif event == "Stop":
            result = handle_stop(payload, state)
        else:
            result = {}

        sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
        sys.stdout.flush()
        return 0
    except Exception as exc:
        _log_hook_error(f"main:{event_hint or 'unknown'}", exc)
        fallback: Dict[str, Any] = _fail_open_result(event_hint)
        try:
            sys.stdout.write(json.dumps(fallback, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except Exception:
            pass
        return 0


if __name__ == "__main__":
    sys.exit(main())
