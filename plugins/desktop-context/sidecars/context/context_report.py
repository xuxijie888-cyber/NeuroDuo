#!/usr/bin/env python3
"""Context window usage report for Antigravity 2.0 conversations.

A port of the agy CLI `/context` command (cli/model.ContextModel in agy 1.4.4).
The CLI reads the live trajectory from memory; this script reads the same
protobufs from the conversation database (`steps` and `gen_metadata` tables).
"""

import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from urllib.parse import unquote, urlparse

# --- protobuf ----------------------------------------------------------------


def read_varint(buf: bytes, pos: int) -> tuple[int, int]:
    val = 0
    shift = 0
    while pos < len(buf):
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
    raise ValueError("Truncated varint")


class Msg:
    """Lazily decoded protobuf message: field number -> list of raw values."""

    def __init__(self, buf: bytes | None):
        self.fields: dict[int, list] = {}
        pos, n = 0, len(buf or b"")
        while pos < n:
            try:
                tag, pos = read_varint(buf, pos)
                fn, wt = tag >> 3, tag & 7
                if wt == 0:
                    val, pos = read_varint(buf, pos)
                elif wt == 2:
                    ln, pos = read_varint(buf, pos)
                    val = buf[pos : pos + ln]
                    pos += ln
                elif wt == 1:
                    val, pos = buf[pos : pos + 8], pos + 8
                elif wt == 5:
                    val, pos = buf[pos : pos + 4], pos + 4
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

    def msg(self, fn: int) -> "Msg | None":
        return Msg(self.bytes(fn)) if self.has(fn) else None

    def msgs(self, fn: int) -> list["Msg"]:
        return [Msg(v) for v in self.fields.get(fn, []) if isinstance(v, bytes)]


# CortexStep oneof payload field numbers.
STEP_VIEW_FILE = 14
STEP_USER_INPUT = 19
STEP_PLANNER_RESPONSE = 20
STEP_CHECKPOINT = 30
STEP_CODE_ACTION = 10

STATUS_DONE = 3

# TokenType values of TopLevelTokenGroup.type.
TOKEN_SYSTEM_PROMPT, TOKEN_TOOLS, TOKEN_RULES, TOKEN_MCP_TOOLS, TOKEN_SKILLS = 1, 2, 3, 4, 5
TOKEN_SUBAGENTS, TOKEN_CHAT_MESSAGES, TOKEN_WORKFLOWS, TOKEN_PLUGINS, TOKEN_FLOWS = 6, 7, 8, 9, 10

# CortexStepType names (exa.cortex_pb), used to parse "N: TYPE" chat item names.
STEP_TYPES = {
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

CAT_USER, CAT_AGENT, CAT_TOOL, CAT_CHECKPOINT, CAT_SYSTEM = 0, 1, 2, 3, 4

# --- formatting --------------------------------------------------------------


def fmt_tok(n: int) -> str:
    if n >= 1_000_000:
        v = n / 1_000_000.0
        return f"{v:.0f}M" if v.is_integer() else f"{v:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000.0:.1f}k"
    return str(n)


def fmt_ctx_limit(n: int) -> str:
    return fmt_tok(n)


def go_div4(n: int) -> int:
    """Go's int division by 4 (truncates toward zero)."""
    return int(n / 4)


def shorten_path(uri: str) -> str:
    p = uri
    if p.startswith("file:"):
        parsed = urlparse(p)
        p = unquote(parsed.path)
        if len(p) > 2 and p[0] == "/" and p[2] == ":":
            p = p[1:]
    home = str(Path.home())
    p = p.replace("\\", "/")
    home = home.replace("\\", "/")
    if p.startswith(home):
        return "~" + p[len(home) :]
    return p


# --- stats (model.ContextModel.collectStats) ---------------------------------


def step_category(step_type: int) -> int:
    if step_type == 14:
        return CAT_USER
    if step_type == 15:
        return CAT_AGENT
    if step_type == 23:
        return CAT_CHECKPOINT
    if step_type in (0, 2, 101):
        return CAT_SYSTEM
    return CAT_TOOL


STEP_GENERIC = 140
GENERIC_TYPE = 132
ORIGINAL_STEP_TYPE_URL = "/gemini_coder.Step"


def packed_original_step(generic: Msg) -> bytes | None:
    """The typed step a GENERIC step wraps (rehydration.originalStepAny)."""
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


def is_skill_file(path: str) -> bool:
    return path.replace("\\", "/").endswith("/SKILL.md")


class Step:
    def __init__(
        self,
        pos: int,
        payload: bytes,
        step_type: int,
        status: int,
        metadata: bytes | None,
        idx: int | None = None,
    ):
        self.pos = pos
        self.idx = pos if idx is None else idx
        self.pb = Msg(payload)
        self.raw_pb = self.pb
        self.type = self.pb.int(1) if self.pb.has(1) else step_type
        self.raw_type = self.type
        self.status = self.pb.int(4) if self.pb.has(4) else status
        self.md = self.pb.msg(5) or Msg(metadata)
        self.view_file_override: Msg | None = None
        if self.type == GENERIC_TYPE:
            self.rehydrate()

    def rehydrate(self):
        """Turn a GENERIC tool step back into its typed step, like the CLI's rehydration.RehydrateStep."""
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
        path = next((args[k] for k in ("AbsolutePath", "Path", "FilePath") if isinstance(args.get(k), str) and args[k]), "")
        if path:
            self.type = 8  # VIEW_FILE
            self.view_file_override = Msg(
                b"\x0a" + _varint(len(path.encode())) + path.encode() + (b"\x88\x01\x01" if is_skill_file(path) else b"")
            )

    def payload(self, fn: int) -> Msg | None:
        if fn == STEP_VIEW_FILE and self.view_file_override is not None:
            return self.view_file_override
        return self.pb.msg(fn)


def _varint(n: int) -> bytes:
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out += bytes([b | 0x80])
        else:
            return out + bytes([b])


def estimate_step_tokens(step: Step) -> int:
    ui = step.payload(STEP_USER_INPUT)
    pr = step.payload(STEP_PLANNER_RESPONSE)
    if ui is not None:
        n = len(ui.bytes(2))  # user_response
    elif pr is not None:
        n = len(pr.bytes(1))  # response
    else:
        tc = step.md.msg(4)  # tool_call
        n = len(tc.bytes(3)) if tc else 0  # arguments_json
        out = step.md.int(23, signed32=True)  # tool_call_output_tokens
        if out > 0:
            return out
    if n == 0:
        return 0
    return max(1, go_div4(n))


def step_tokens(step: Step) -> int:
    usage = step.md.msg(9)  # model_usage
    if usage is not None:
        return usage.int(3)  # output_tokens
    return estimate_step_tokens(step)


def compaction_tokens(step: Step) -> int:
    for ri in reversed(step.md.msgs(28)):  # retry_infos
        usage = ri.msg(2)
        if usage is None:
            continue
        resp = usage.int(10)
        if resp:
            return resp
        out, thinking = usage.int(3), usage.int(9)
        return out - thinking if thinking < out else 0
    return 0


def checkpoint_summary_tokens(step: Step) -> int:
    t = compaction_tokens(step)
    if t:
        return t
    ck = step.payload(STEP_CHECKPOINT) or Msg(b"")
    return go_div4(len(ck.bytes(4)) + len(ck.bytes(5)) + len(ck.bytes(6)))


def checkpoint_newer_than_generation(steps: list[Step], chat_start: Msg | None) -> tuple[int, Step | None]:
    i = len(steps) - 1
    while i >= 0:
        s = steps[i]
        if s.payload(STEP_CHECKPOINT) is not None and s.status == STATUS_DONE:
            break
        i -= 1
    if i < 0:
        return -1, None
    for s in steps[i + 1 :]:
        if s.payload(STEP_PLANNER_RESPONSE) is not None and s.status == STATUS_DONE:
            return -1, None
    gen_ck = chat_start.int(2, signed32=True) if chat_start is not None else -1
    ck_idx = steps[i].payload(STEP_CHECKPOINT).int(1)
    if gen_ck >= ck_idx:
        return -1, None
    return i, steps[i]


def chat_tokens_by_category(items: list[Msg]) -> tuple[bool, list[int]]:
    out = [0, 0, 0, 0, 0]  # user, agent, tool, system, compacted_summary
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


def detect_system_files(home: str, workspace: str | None, app_dir: str) -> list[tuple[str, int]]:
    if not home:
        return []
    gemini = Path(home) / ".gemini"
    disp = "~/" + gemini.name
    found = []
    f = gemini / "GEMINI.md"
    if f.exists() and not f.is_dir():
        found.append(disp + "/GEMINI.md")
    for sub in ("skills", "rules", "agents", "global_workflows"):
        if (gemini / sub).is_dir():
            found.append(f"{disp}/{sub}/")
    if app_dir:
        for sub in ("rules", "skills", "agents", "global_workflows"):
            if (gemini / app_dir / sub).is_dir():
                found.append(f"{disp}/{app_dir}/{sub}/")
    if workspace:
        for root in (".agents", "_agents"):
            for sub in ("rules", "skills", "agents", "workflows"):
                if (Path(workspace) / root / sub).is_dir():
                    found.append(f"{root}/{sub}/")
            hooks = Path(workspace) / root / "hooks.json"
            if hooks.exists() and not hooks.is_dir():
                found.append(f"{root}/hooks.json")
    return [(p, 0) for p in found]


def collect_stats(steps: list[Step], gen: Msg | None, limit: int, budget: int = 0) -> dict:
    st = {k: 0 for k in (
        "user", "agent", "compacted_summary", "tool", "checkpoint", "system_messages",
        "system_prompt", "system_tools", "system_overhead", "rules", "skills", "subagents",
        "legacy_workflows", "workflows", "plugins", "mcp_tools",
    )}
    st["has_breakdown"] = False
    st["active_checkpoint"] = -1
    checkpoints, knowledge, artifacts, skill_files = [], [], [], []
    seen_k, seen_a, seen_s = set(), set(), set()

    chat = gen.msg(1) if gen is not None else None
    chat_start = chat.msg(9) if chat is not None else None
    newer_pos, newer_step = checkpoint_newer_than_generation(steps, chat_start)
    has_newer = newer_step is not None
    st["compacted"] = has_newer

    for pos, step in enumerate(steps):
        cat = step_category(step.type)
        tok = step_tokens(step)
        counted = 0 if has_newer and newer_pos > pos else tok
        if cat == CAT_USER:
            st["user"] += counted
        elif cat == CAT_AGENT:
            st["agent"] += counted
        elif cat == CAT_TOOL:
            st["tool"] += counted
        elif cat == CAT_CHECKPOINT:
            st["checkpoint"] += tok
            ck = step.payload(STEP_CHECKPOINT)
            if ck is not None:
                checkpoints.append({
                    "index": ck.int(1),
                    "start": ck.int(11),
                    "end": ck.int(12),
                    "intent": ck.str(4),
                })
        else:
            st["system_messages"] += counted

        ca = step.payload(STEP_CODE_ACTION)
        result = ca.msg(2) if ca is not None else None
        edit = result.msg(1) if result is not None else None
        if edit is not None:
            uri = edit.str(8)  # absolute_uri
            short = shorten_path(uri)
            if ca.int(21) and uri not in seen_a:  # is_artifact_file
                seen_a.add(uri)
                artifacts.append((short, tok))
            if ca.int(24) and uri not in seen_k:  # is_knowledge_file
                seen_k.add(uri)
                knowledge.append((short, tok))

        vf = step.payload(STEP_VIEW_FILE)
        if vf is not None and vf.int(17):  # is_skill_file
            uri = vf.str(1)
            if uri not in seen_s:
                seen_s.add(uri)
                skill_files.append((shorten_path(uri), tok))

    cwm = chat_start.msg(10) if chat_start is not None else None
    breakdown = cwm.msg(3) if cwm is not None else None
    if breakdown is not None:
        st["has_breakdown"] = True
        seen_prompt = seen_tools = False
        chat_tok, chat_items = 0, []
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

        if not seen_prompt and not seen_tools and chat_tok:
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
                    f = chat_tok / est
                    st["user"] = int(st["user"] * f)
                    st["agent"] = int(st["agent"] * f)
                    st["tool"] = int(st["tool"] * f)

    if chat_start is not None:
        st["active_checkpoint"] = chat_start.int(2, signed32=True)
    if has_newer:
        st["compacted_summary"] += checkpoint_summary_tokens(newer_step)
        st["active_checkpoint"] = newer_step.payload(STEP_CHECKPOINT).int(1)

    st["total"] = sum(st[k] for k in (
        "user", "agent", "compacted_summary", "tool", "system_messages", "system_prompt",
        "system_tools", "system_overhead", "rules", "skills", "subagents", "legacy_workflows",
        "workflows", "plugins", "mcp_tools",
    ))
    has_budget_cap = 0 < budget < limit
    eff_limit = budget if has_budget_cap else limit
    st["limit"] = limit
    st["budget"] = budget
    st["effective_limit"] = eff_limit
    st["usable_free"] = max(0, eff_limit - st["total"]) if eff_limit else 0
    st["reserved"] = max(0, limit - max(st["total"], eff_limit)) if has_budget_cap else 0
    st["checkpoints"] = checkpoints
    st["knowledge_files"] = knowledge
    st["artifact_files"] = artifacts
    st["skill_files"] = skill_files
    return st


# --- rendering ---------------------------------------------------------------

CATEGORIES = [
    ("◉", "User messages", "user", True),
    ("◉", "Agent responses", "agent", True),
    ("◈", "Compacted summary", "compacted_summary", False),
    ("◉", "Tool calls", "tool", True),
    ("⛁", "System prompt", "system_prompt", False),
    ("⛁", "System tools", "system_tools", False),
    ("⛁", "System overhead", "system_overhead", False),
    ("⛁", "Rules", "rules", False),
    ("⛁", "Skills", "skills", False),
    ("⛁", "Subagents", "subagents", False),
    ("⛁", "Legacy workflows", "legacy_workflows", False),
    ("⛁", "Workflows", "workflows", False),
    ("⛁", "Plugins", "plugins", False),
    ("⛁", "MCP tools", "mcp_tools", False),
    ("◉", "System messages", "system_messages", False),
]

GRID_COLORS = ["\x1b[90m", "\x1b[36m", "\x1b[35m", "\x1b[32m", "\x1b[33m", "\x1b[34m", "\x1b[2m", "\x1b[90m"]


def pct(n: int, limit: int) -> float:
    return n / limit * 100.0 if limit else 0.0


def stats_heading(st: dict) -> str:
    if st["compacted"]:
        return "Estimated after compaction · updates next turn"
    if st["has_breakdown"]:
        return "Token usage by category"
    return "Estimated usage (awaiting generation)"


def render_stats(st: dict, model: str) -> str:
    used, limit = st["total"], st["limit"]
    out = []
    if limit:
        out.append(f"{model} · {fmt_tok(used)}/{fmt_ctx_limit(limit)} tokens\n ({min(100.0, pct(used, limit)):.1f}%)\n")
    else:
        out.append(f"{model} · {fmt_tok(used)}/Unknown tokens\n")
    out.append(stats_heading(st) + "\n")
    for icon, name, key, always in CATEGORIES:
        tok = st[key]
        if always or tok:
            out.append(f"{icon} {name}: {fmt_tok(tok)} tokens ({pct(tok, limit):.1f}%)\n")
    if st.get("reserved", 0) > 0:
        free = st["usable_free"]
        res = st["reserved"]
        b_str = fmt_tok(st["effective_limit"])
        out.append(f"□ Free space (until {b_str}): {fmt_tok(free)} ({pct(free, limit):.1f}%)\n")
        out.append(f"⛝ Client cap locked (>{b_str}): {fmt_tok(res)} ({pct(res, limit):.1f}%)\n")
    else:
        free = limit - used if used < limit else 0
        out.append(f"□ Free space: {fmt_tok(free)} ({pct(free, limit):.1f}%)\n")
    if st["checkpoint"]:
        out.append(f"⊠ Checkpoint buffer: {fmt_tok(st['checkpoint'])} tokens (not counted in usage)\n")
    return "".join(out)


def grid_segments(st: dict) -> list[int]:
    """Token totals of the grid's six colored segments, in drawing order."""
    return [
        st["system_prompt"] + st["system_tools"] + st["system_overhead"] + st["system_messages"],
        st["user"],
        st["agent"],
        st["compacted_summary"],
        st["tool"],
        sum(st[k] for k in ("rules", "skills", "subagents", "legacy_workflows", "workflows", "plugins", "mcp_tools")),
    ]


def allocate_grid_cells(st: dict, total_cells: int) -> list[int]:
    limit = st["limit"]
    counts = [0 if not tok or not limit else max(1, int(tok / limit * total_cells)) for tok in grid_segments(st)]
    used = sum(counts)
    if used > total_cells:
        f = total_cells / used
        counts = [int(c * f) for c in counts]
        used = sum(counts)
    rem = total_cells - used
    reserved = st.get("reserved", 0)
    if reserved > 0 and limit > 0 and rem > 0:
        res_cells = max(1, round(reserved / limit * total_cells))
        if st.get("usable_free", 0) > 0 and rem >= 2:
            res_cells = min(rem - 1, res_cells)
        else:
            res_cells = min(rem, res_cells)
    else:
        res_cells = 0
    free_cells = rem - res_cells
    return [*counts, free_cells, res_cells]


def render_grid(st: dict, width: int, rows: int, color: bool) -> list[str]:
    cols = max(10, width // 2)
    total_cells = max(1, rows) * cols
    counts = allocate_grid_cells(st, total_cells)

    cells = []
    for i, n in enumerate(counts):
        glyph = "□" if i == 6 else ("⛝" if i == 7 else "◉")
        cells.extend([f"{GRID_COLORS[i]}{glyph}\x1b[0m" if color else glyph] * n)
    return [" ".join(cells[r * cols : (r + 1) * cols]) for r in range(len(cells) // cols)]


def checkpoint_view(st: dict) -> dict | None:
    cks = st["checkpoints"]
    if not cks:
        return None
    active, historical = None, 0
    for ck in cks:
        if st["active_checkpoint"] >= 0 and ck["index"] == st["active_checkpoint"]:
            active = ck
        else:
            historical += 1
    if active is None:
        active, historical = cks[-1], len(cks) - 1
    text = active["intent"]
    if len(text.encode()) > 70:
        text = text.encode()[:67].decode("utf-8", errors="ignore") + "..."
    if not text:
        text = f"steps {active['start']}–{active['end']}"
    return {"count": len(cks), "active_number": active["index"] + 1, "active_text": text, "historical": historical}


def render_checkpoints(st: dict) -> str:
    view = checkpoint_view(st)
    if view is None:
        return ""
    out = [
        f"Checkpoints ({view['count']}) · /rewind\n",
        f"└ Checkpoint {view['active_number']} (active, in context): {view['active_text']}\n",
    ]
    if view["historical"]:
        out.append(f"  {view['historical']} historical checkpoint(s) (summarized, not in context)\n")
    return "".join(out)


def render_file_section(title: str, subtitle: str, items: list[tuple[str, int]]) -> str:
    if not items:
        return ""
    out = [f"\n{title} · {subtitle}\n"]
    for path, tok in items:
        out.append(f" └ {path}: {fmt_tok(tok)} tokens\n" if tok > 0 else f" └ {path}\n")
    return "".join(out)


def render_subagents(subagents: list[dict] | None) -> str:
    if not subagents:
        return ""
    running = sum(1 for s in subagents if s.get("status") == "running")
    out = [f"Subagents ({running} running / {len(subagents)} total)\n"]
    icons = {"running": "●", "completed": "✓", "error": "⚠", "killed": "✕"}
    for s in subagents:
        st_name = s.get("status", "running")
        icon = icons.get(st_name, "•")
        eff = s.get("effective_limit_tokens") or s.get("limit_tokens") or 0
        cap_str = (
            f"{fmt_tok(s['used_tokens'])}/{fmt_tok(eff)} ({s['budget_used_pct']:.1f}%)"
            if eff
            else fmt_tok(s["used_tokens"])
        )
        extras = [f"Peak {fmt_tok(s['peak_used_tokens'])} ({s['peak_budget_pct']:.1f}%)"]
        if s.get("checkpoint_count", 0) > 0:
            extras.append(f"◈ Compacted ×{s['checkpoint_count']}")
        if s.get("partial_handover"):
            extras.append("⚡ Handover")
        extras.append(f"R:{s['read_calls']} E:{s['edit_calls']} Steps:{s['step_count']}")
        out.append(f" └ {icon} [{st_name}] {s['role']} ({s['type']}): {cap_str} · {' · '.join(extras)}\n")
    return "".join(out)


def render(
    st: dict,
    model: str,
    system_files: list[tuple[str, int]],
    term_width: int,
    color: bool,
    subagents: list[dict] | None = None,
) -> str:
    stats = render_stats(st, model)
    grid_width = max(20, (2 * term_width) // 5)
    if term_width >= 70 and term_width - grid_width - 6 >= 40:
        grid = render_grid(st, grid_width, max(3, stats.count("\n")), color)
        stat_lines = stats.rstrip("\n").split("\n")
        pad = max(10, grid_width // 2) * 2 - 1
        lines = []
        for i in range(max(len(grid), len(stat_lines))):
            g = grid[i] if i < len(grid) else " " * pad
            s = stat_lines[i] if i < len(stat_lines) else ""
            lines.append(f"{g}   {s}".rstrip())
        body = "\n".join(lines) + "\n"
    else:
        grid = render_grid(st, term_width if term_width >= 20 else 40, 3, color)
        body = stats + "\n" + "\n".join(grid) + "\n"

    parts = ["└ Context Usage\n", "\n", body]
    subs_txt = render_subagents(subagents)
    if subs_txt:
        parts += ["\n", subs_txt]
    ck = render_checkpoints(st)
    if ck:
        parts += ["\n", ck]
    parts.append(render_file_section("Knowledge files", "/rules", st["knowledge_files"]))
    parts.append(render_file_section("Artifact files", "/artifact", st["artifact_files"]))
    parts.append(render_file_section("Skill files", "/skill", st["skill_files"]))
    parts.append(render_file_section("System files", "auto-loaded", system_files))
    parts.append("\nRelated: /artifact · /skill · /rewind")
    return "".join(parts)


# --- subagent discovery & telemetry ------------------------------------------

TYPE_USER_INPUT = 14
TYPE_PLANNER_RESPONSE = 15
TYPE_SYSTEM_MESSAGE = 101
STEP_SYSTEM_MESSAGE_PAYLOAD = 114
DEFAULT_SUBAGENT_BUDGET = 256_000

SUBAGENT_CID_RE = re.compile(r'"conversationId"\s*:\s*"([0-9a-fA-F-]{36})"')
CONVERSATION_URI_CID_RE = re.compile(
    r"conversation://([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})"
)
SENDER_CID_RE = re.compile(r"\bsender=([0-9a-fA-F-]{36})\b")
UUID_ANY_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
CHILD_TOOL_TYPES = {
    "run_workflow": "workflow",
    "swarm": "swarm",
}


def is_subagent_trajectory(steps: list[Step], traj_meta: Msg | None = None) -> bool:
    if traj_meta is not None and bool(traj_meta.fields):
        return bool(
            (traj_meta.str(5) or "").strip()
            or (traj_meta.has(8) and len(traj_meta.bytes(8)) > 0)
            or traj_meta.int(17) > 0
        )
    return len(steps) > 0 and not any(s.type == TYPE_USER_INPUT for s in steps)


def _extract_generic_tool_name(step: Step, m_pb: Msg | None = None) -> str:
    for md in (step.md, m_pb.msg(5) if m_pb is not None else None):
        if md is not None:
            tc = md.msg(4)
            if tc is not None:
                name = (tc.str(2) or "").strip()
                if name:
                    return name
    return ""


def _extract_candidate_cids(out_txt: str) -> list[str]:
    if not out_txt:
        return []
    cids: list[str] = []
    seen: set[str] = set()
    for pattern in (SUBAGENT_CID_RE, CONVERSATION_URI_CID_RE, UUID_ANY_RE):
        for match in pattern.finditer(out_txt):
            cid = (match.group(1) if match.lastindex else match.group(0)).lower()
            if UUID_ANY_RE.fullmatch(cid) and cid not in seen:
                seen.add(cid)
                cids.append(cid)
    return cids


def _extract_generic_kv_and_output(m_pb: Msg, md: Msg | None = None) -> tuple[dict[str, str], str, Msg | None]:
    t = m_pb.msg(STEP_GENERIC)
    kv: dict[str, str] = {}
    out_txt = ""
    if t is not None:
        kv = {Msg(b).str(1): Msg(b).str(2) for b in t.fields.get(1, []) if isinstance(b, bytes)}
        if 2 in t.fields:
            res_msg = t.msg(2)
            out_txt = res_msg.str(1) if res_msg is not None else ""
    md = md or m_pb.msg(5)
    if not kv and md is not None:
        tc = md.msg(4)
        if tc is not None and tc.str(3):
            try:
                parsed = json.loads(tc.str(3))
                if isinstance(parsed, dict):
                    kv = {
                        str(k): (v if isinstance(v, str) else json.dumps(v))
                        for k, v in parsed.items()
                        if v is not None
                    }
            except json.JSONDecodeError:
                pass
    return kv, out_txt, t


def discover_subagents_from_steps(steps: list[Step]) -> list[dict]:
    by_id: dict[str, dict] = {}
    seen_idx: set[int] = set()
    for step in steps:
        idx = step.idx
        if idx in seen_idx:
            continue
        seen_idx.add(idx)

        if step.raw_type == GENERIC_TYPE or step.type == GENERIC_TYPE:
            m_pb = step.raw_pb if step.raw_pb.has(STEP_GENERIC) else step.pb
            kv, out_txt, t = _extract_generic_kv_and_output(m_pb, step.md)
            tool_name = _extract_generic_tool_name(step, m_pb)
            is_invoke = ("TypeName" in kv and "Prompt" in kv) or (
                not kv and out_txt.lstrip().startswith("Created the following subagent:")
            )
            if is_invoke:
                match = SUBAGENT_CID_RE.search(out_txt)
                if match:
                    cid = match.group(1).lower()
                    role = (kv.get("Role") or kv.get("TypeName") or "Subagent").strip()
                    stype = (kv.get("TypeName") or "self").strip()
                    req_model = (kv.get("Model") or "").strip()
                    if cid not in by_id:
                        by_id[cid] = {
                            "id": cid,
                            "role": role,
                            "type": stype,
                            "requested_model": req_model,
                            "spawn_step": idx,
                            "last_dispatch_step": idx,
                            "last_reply_step": -1,
                            "killed_step": -1,
                            "partial_handover": False,
                        }
                    else:
                        by_id[cid]["last_dispatch_step"] = max(by_id[cid]["last_dispatch_step"], idx)
                        by_id[cid]["requires_db_exists"] = False
                        if role and by_id[cid]["role"] == "Subagent":
                            by_id[cid]["role"] = role
            elif "Recipient" in kv and "Message" in kv:
                rec = kv["Recipient"].strip().lower()
                if rec in by_id:
                    by_id[rec]["last_dispatch_step"] = max(by_id[rec]["last_dispatch_step"], idx)
            elif "Action" in kv:
                action = kv.get("Action", "").strip()
                if action == "kill_all":
                    for info in by_id.values():
                        info["killed_step"] = max(info["killed_step"], idx)
                elif action == "kill":
                    raw_ids = kv.get("ConversationIds", "")
                    if not raw_ids and t is not None:
                        for b in t.fields.get(1, []):
                            if isinstance(b, bytes) and Msg(b).str(1) == "ConversationIds":
                                raw_ids += " " + b.decode("utf-8", errors="ignore")
                    low_raw = raw_ids.lower()
                    for fc in UUID_ANY_RE.findall(low_raw):
                        if fc in by_id:
                            by_id[fc]["killed_step"] = max(by_id[fc]["killed_step"], idx)
                    for known_cid, info in by_id.items():
                        if known_cid in low_raw:
                            info["killed_step"] = max(info["killed_step"], idx)
            elif tool_name in CHILD_TOOL_TYPES:
                stype = CHILD_TOOL_TYPES[tool_name]
                swarm_action = (kv.get("action") or "").strip().lower() if tool_name == "swarm" else ""
                is_swarm_kill = tool_name == "swarm" and (
                    swarm_action == "kill"
                    or (not swarm_action and bool(re.search(r"\bkilled\b", out_txt, re.IGNORECASE)))
                )
                if is_swarm_kill:
                    kill_name = (kv.get("name") or "").strip().lower()
                    kill_raw = out_txt + " " + " ".join(str(v) for v in kv.values())
                    for fc in _extract_candidate_cids(kill_raw):
                        if fc in by_id:
                            by_id[fc]["killed_step"] = max(by_id[fc]["killed_step"], idx)
                    if kill_name:
                        for info in by_id.values():
                            if info.get("type") == "swarm" and (
                                info.get("swarm_name") == kill_name or info.get("role", "").lower() == kill_name
                            ):
                                info["killed_step"] = max(info["killed_step"], idx)
                elif tool_name == "run_workflow" or swarm_action not in ("models", "title"):
                    default_role = "Workflow Agent" if tool_name == "run_workflow" else "Swarm Worker"
                    desc = (kv.get("Description") or "").strip()
                    raw_name = (kv.get("name") or "").strip()
                    raw_title = (kv.get("title") or "").strip()
                    role = (desc[:48] or raw_name or raw_title or default_role).strip()
                    req_model = (kv.get("model") or kv.get("Model") or "").strip()
                    for cid in _extract_candidate_cids(out_txt):
                        if cid not in by_id:
                            entry = {
                                "id": cid,
                                "role": role,
                                "type": stype,
                                "requested_model": req_model,
                                "spawn_step": idx,
                                "last_dispatch_step": idx,
                                "last_reply_step": -1,
                                "killed_step": -1,
                                "partial_handover": False,
                                "requires_db_exists": True,
                            }
                            if tool_name == "swarm" and raw_name:
                                entry["swarm_name"] = raw_name.lower()
                            by_id[cid] = entry
                        else:
                            if not (tool_name == "swarm" and swarm_action == "status"):
                                by_id[cid]["last_dispatch_step"] = max(by_id[cid]["last_dispatch_step"], idx)
                            if role and by_id[cid]["role"] in ("Subagent", "Workflow Agent", "Swarm Worker"):
                                by_id[cid]["role"] = role
                            if tool_name == "swarm" and raw_name and not by_id[cid].get("swarm_name"):
                                by_id[cid]["swarm_name"] = raw_name.lower()

        if step.type == TYPE_SYSTEM_MESSAGE or step.raw_type == TYPE_SYSTEM_MESSAGE:
            m_sys = step.pb if step.pb.has(STEP_SYSTEM_MESSAGE_PAYLOAD) else step.raw_pb
            if STEP_SYSTEM_MESSAGE_PAYLOAD in m_sys.fields:
                sys_msg = m_sys.msg(STEP_SYSTEM_MESSAGE_PAYLOAD)
                msg_txt = sys_msg.str(1) if sys_msg is not None else ""
                if msg_txt:
                    chunks = re.split(r"(?=\[Message\])", msg_txt)
                    for chunk in (chunks if len(chunks) > 1 else [msg_txt]):
                        for sm in SENDER_CID_RE.finditer(chunk):
                            sender_cid = sm.group(1).lower()
                            if sender_cid in by_id:
                                by_id[sender_cid]["last_reply_step"] = max(by_id[sender_cid]["last_reply_step"], idx)
                                body = re.sub(r"^\[Message\][^\n]*?\bcontent=", "", chunk, count=1)
                                if re.search(
                                    r"(?:^\s*(?:[#>*\-\s]*)?\[?PARTIAL_HANDOVER\]?(?:\s*[:：\-—]|\s*$)"
                                    r"|(?:status|状态|交卷状态)[*\s]*[:：=]\s*[`*]*PARTIAL_HANDOVER\b)",
                                    body,
                                    re.IGNORECASE | re.MULTILINE,
                                ):
                                    by_id[sender_cid]["partial_handover"] = True

    return list(by_id.values())


def _generation_used_tokens(gen: Msg, limit: int, budget: int) -> int:
    chat = gen.msg(1)
    chat_start = chat.msg(9) if chat is not None else None
    cwm = chat_start.msg(10) if chat_start is not None else None
    if cwm is not None and cwm.msg(3) is not None:
        return collect_stats([], gen, limit, budget)["total"]
    if chat is not None and chat.msg(4) is not None:
        u = chat.msg(4)
        api_in = u.int(2) + u.int(5)
        if api_in > 0:
            return api_in
    return 0


def _build_window_detail(
    st: dict,
    model: str,
    limit: int,
    system_files: list[tuple[str, int]],
) -> dict:
    eff = st["effective_limit"]
    used = st["total"]
    has_cap = st["reserved"] > 0 and 0 < eff < limit
    return {
        "model": model,
        "used_tokens": used,
        "limit_tokens": limit,
        "effective_limit_tokens": eff,
        "has_budget_cap": has_cap,
        "used_pct": round(min(100.0, pct(used, limit)), 1),
        "budget_used_pct": round(min(100.0, pct(used, eff)), 1) if eff else 0.0,
        "free_tokens": limit - used if used < limit else 0,
        "usable_free_tokens": st["usable_free"],
        "usable_free_pct": round(pct(st["usable_free"], limit), 1),
        "reserved_tokens": st["reserved"],
        "reserved_pct": round(pct(st["reserved"], limit), 1),
        "has_breakdown": st["has_breakdown"],
        "compacted": st["compacted"],
        "heading": stats_heading(st),
        "categories": [
            {"icon": icon, "name": name, "key": key, "tokens": st[key], "pct": round(pct(st[key], limit), 1)}
            for icon, name, key, always in CATEGORIES
            if always or st[key]
        ],
        "grid_segments": grid_segments(st),
        "grid_cells": allocate_grid_cells(st, 100),
        "checkpoint_buffer": st["checkpoint"],
        "checkpoint_view": checkpoint_view(st),
        "knowledge_files": [{"path": p, "tokens": t} for p, t in st["knowledge_files"]],
        "artifact_files": [{"path": p, "tokens": t} for p, t in st["artifact_files"]],
        "skill_files": [{"path": p, "tokens": t} for p, t in st["skill_files"]],
        "system_files": [{"path": p} for p, _ in system_files],
    }


def _guard_zone(budget_pct: float) -> str:
    if budget_pct >= 84.0:
        return "crit"
    if budget_pct >= 72.0:
        return "warn"
    return "ok"


def collect_subagent_telemetry(
    db_path: Path,
    parent_steps: list[Step],
    system_files: list[tuple[str, int]],
    catalog: dict | None = None,
    parent_model: str = "Unknown Model",
    parent_limit: int = DEFAULT_SUBAGENT_BUDGET,
    parent_traj_meta: Msg | None = None,
    ) -> tuple[list[dict], dict]:
    empty_summary = {"total": 0, "running": 0, "completed": 0, "compacted": 0}
    if is_subagent_trajectory(parent_steps, parent_traj_meta):
        return [], empty_summary

    discovered = discover_subagents_from_steps(parent_steps)
    if not discovered:
        return [], empty_summary

    conv_dir = Path(os.path.dirname(os.path.abspath(db_path)))
    parent_cid = db_path.stem.lower()
    items: list[dict] = []

    for info in discovered:
        cid = info["id"]
        if cid == parent_cid:
            continue
        sub_db = conv_dir / f"{cid}.db"
        req_model = info["requested_model"]
        fallback_model = (
            model_label(req_model)
            if req_model and req_model != "inherit"
            else (parent_model or "Subagent")
        )

        if not sub_db.is_file():
            if info.get("requires_db_exists"):
                continue
            if info["last_reply_step"] > info["last_dispatch_step"]:
                status = "completed"
            elif info["killed_step"] > info["last_dispatch_step"]:
                status = "killed"
            else:
                status = "running"
            lim = parent_limit if parent_limit > 0 else DEFAULT_SUBAGENT_BUDGET
            bud = DEFAULT_SUBAGENT_BUDGET if lim >= DEFAULT_SUBAGENT_BUDGET else lim
            st_empty = collect_stats([], None, lim, bud)
            detail = _build_window_detail(st_empty, fallback_model, lim, system_files)
            items.append({
                "id": cid,
                "role": info["role"],
                "type": info["type"],
                "status": status,
                "model": fallback_model,
                "step_count": 0,
                "read_calls": 0,
                "edit_calls": 0,
                "used_tokens": 0,
                "limit_tokens": lim,
                "effective_limit_tokens": st_empty["effective_limit"],
                "has_budget_cap": detail["has_budget_cap"],
                "used_pct": 0.0,
                "budget_used_pct": 0.0,
                "usable_free_tokens": st_empty["usable_free"],
                "peak_used_tokens": 0,
                "peak_budget_pct": 0.0,
                "checkpoint_count": 0,
                "compacted_summary_tokens": 0,
                "partial_handover": info["partial_handover"],
                "guard_zone": "ok",
                "detail": detail,
                "_last_dispatch_step": info["last_dispatch_step"],
            })
            continue

        try:
            uri = "file:" + sub_db.as_posix() + "?mode=ro"
            conn = sqlite3.connect(uri, uri=True, timeout=0.5)
            try:
                step_rows = conn.execute(
                    "SELECT idx, step_type, status, metadata, step_payload FROM steps ORDER BY idx"
                ).fetchall()
                gen_rows = conn.execute("SELECT data FROM gen_metadata ORDER BY idx").fetchall()
            finally:
                conn.close()

            sub_steps = [
                Step(pos, r[4] or b"", r[1], r[2], r[3], idx=r[0])
                for pos, r in enumerate(step_rows)
            ]
            sub_gen = Msg(gen_rows[-1][0]) if gen_rows and gen_rows[-1][0] else None

            step_count = len(sub_steps)
            has_in_progress = any(s.status in (1, 2) for s in sub_steps)
            last_step_type = sub_steps[-1].type if sub_steps else 0
            last_step_status = sub_steps[-1].status if sub_steps else 0
            read_calls = 0
            edit_calls = 0
            for s in sub_steps:
                if s.raw_type == GENERIC_TYPE:
                    kv, _, _ = _extract_generic_kv_and_output(s.raw_pb, s.md)
                    if "Path" in kv:
                        if any(k in kv for k in ("Content", "Target", "Replacement")):
                            edit_calls += 1
                        else:
                            read_calls += 1

            sub_mid = model_id(sub_gen)
            cat_entry = (catalog or {}).get(sub_mid) or {}
            raw_limit = int(cat_entry.get("maxTokens") or 0) or context_limit(sub_gen)
            if raw_limit <= 0:
                raw_limit = parent_limit if parent_limit > 0 else DEFAULT_SUBAGENT_BUDGET
            raw_budget = request_budget(sub_gen)
            if raw_budget > 0:
                sub_budget = raw_budget
            elif sub_gen is None or raw_limit > DEFAULT_SUBAGENT_BUDGET:
                sub_budget = DEFAULT_SUBAGENT_BUDGET
            else:
                sub_budget = raw_limit

            st = collect_stats(sub_steps, sub_gen, raw_limit, sub_budget)
            resolved_name = model_name(sub_gen)
            sub_model = (
                cat_entry.get("displayName")
                or (resolved_name if resolved_name != "Unknown Model" else fallback_model)
            )
            detail = _build_window_detail(st, sub_model, raw_limit, system_files)

            eff_limit = st["effective_limit"]
            current_used = st["total"]
            gen_used_list = [
                _generation_used_tokens(Msg(r[0]), raw_limit, sub_budget)
                for r in gen_rows
                if r and r[0]
            ]
            peak_used = max([current_used, *gen_used_list]) if gen_used_list else current_used
            peak_budget_pct = round(pct(peak_used, eff_limit), 1) if eff_limit else 0.0

            mtimes: list[float] = []
            for candidate in (sub_db, Path(f"{sub_db}-wal")):
                try:
                    if candidate.exists():
                        mtimes.append(candidate.stat().st_mtime)
                except OSError:
                    pass
            age_sec = max(0.0, time.time() - max(mtimes)) if mtimes else 0.0

            if info["last_reply_step"] > info["last_dispatch_step"]:
                status = "completed"
            elif info["killed_step"] > info["last_dispatch_step"]:
                status = "killed"
            elif has_in_progress:
                status = "running"
            elif last_step_status in (4, 5) and age_sec > 3:
                status = "error"
            elif last_step_type == TYPE_PLANNER_RESPONSE and last_step_status == STATUS_DONE and age_sec > 20:
                status = "completed"
            else:
                status = "running"

            budget_pct = detail["budget_used_pct"]
            items.append({
                "id": cid,
                "role": info["role"],
                "type": info["type"],
                "status": status,
                "model": sub_model,
                "step_count": step_count,
                "read_calls": read_calls,
                "edit_calls": edit_calls,
                "used_tokens": current_used,
                "limit_tokens": raw_limit,
                "effective_limit_tokens": eff_limit,
                "has_budget_cap": detail["has_budget_cap"],
                "used_pct": detail["used_pct"],
                "budget_used_pct": budget_pct,
                "usable_free_tokens": st["usable_free"],
                "peak_used_tokens": peak_used,
                "peak_budget_pct": peak_budget_pct,
                "checkpoint_count": len(st["checkpoints"]),
                "compacted_summary_tokens": st["compacted_summary"],
                "partial_handover": info["partial_handover"],
                "guard_zone": _guard_zone(budget_pct),
                "detail": detail,
                "_last_dispatch_step": info["last_dispatch_step"],
            })
        except Exception:
            continue

    items.sort(key=lambda s: (0 if s["status"] == "running" else 1, -s["_last_dispatch_step"]))
    for s in items:
        s.pop("_last_dispatch_step", None)

    summary = {
        "total": len(items),
        "running": sum(1 for s in items if s["status"] == "running"),
        "completed": sum(1 for s in items if s["status"] == "completed"),
        "compacted": sum(
            1 for s in items if s["checkpoint_count"] > 0 or s["compacted_summary_tokens"] > 0
        ),
    }
    return items, summary


# --- main --------------------------------------------------------------------


def _read_trajectory_metadata(conn: sqlite3.Connection) -> Msg | None:
    try:
        row = conn.execute(
            "SELECT data FROM trajectory_metadata_blob "
            "ORDER BY CASE WHEN id = 'main' THEN 0 ELSE 1 END LIMIT 1"
        ).fetchone()
    except sqlite3.Error:
        return None
    if row and row[0]:
        raw = bytes(row[0]) if isinstance(row[0], memoryview) else row[0]
        if isinstance(raw, (bytes, bytearray)) and len(raw) > 0:
            return Msg(bytes(raw))
    return None


def load_trajectory(db_path: Path) -> tuple[list[Step], Msg | None, Msg | None]:
    uri = "file:" + db_path.as_posix() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=0.5)
    try:
        rows = conn.execute("SELECT idx, step_type, status, metadata, step_payload FROM steps ORDER BY idx").fetchall()
        steps = [Step(pos, r[4] or b"", r[1], r[2], r[3], idx=r[0]) for pos, r in enumerate(rows)]
        row = conn.execute("SELECT data FROM gen_metadata ORDER BY idx DESC LIMIT 1").fetchone()
        traj_meta = _read_trajectory_metadata(conn)
    finally:
        conn.close()
    return steps, (Msg(row[0]) if row else None), traj_meta


def load(db_path: Path) -> tuple[list[Step], Msg | None]:
    steps, gen, _ = load_trajectory(db_path)
    return steps, gen


# Native context windows from the model catalog, which the CLI fetches from the server
# (ModelInfo.max_tokens) and never writes to disk. Matched by model ID prefix; the first
# match wins. Add a row when a new model family ships.
NATIVE_CONTEXT_WINDOWS = [
    ("claude-opus-4-6", 250_000),
    ("claude-sonnet-4-6", 250_000),
    ("claude-", 1_000_000),
    ("gpt-oss-", 131_072),
    ("gemini-", 1_048_576),
]

EFFORT_LEVELS = ("minimal", "low", "medium", "high", "xhigh", "max")
WORD_LABELS = {"gpt": "GPT", "oss": "OSS"}


def model_id(gen: Msg | None) -> str:
    planner = gen.msg(3) if gen is not None else None
    return planner.str(28) if planner is not None else ""  # planner_config.model_name


def model_label(slug: str) -> str:
    """Catalog-style label from a model ID: gemini-3.8-flash-medium -> Gemini 3.8 Flash (Medium)."""
    parts = slug.split("-")
    effort = parts.pop().capitalize() if len(parts) > 1 and parts[-1] in EFFORT_LEVELS else ""
    words: list[str] = []
    for p in parts:
        if p.isdigit() and words and words[-1][-1:].isdigit():
            words[-1] += "." + p  # claude-opus-5-5 -> 5.5
        elif p in WORD_LABELS:
            words.append(WORD_LABELS[p])
        elif p[:1].isdigit():
            words.append(p.upper())  # 120b -> 120B
        else:
            words.append(p.capitalize())
    label = " ".join(words).replace("GPT OSS", "GPT-OSS")
    return f"{label} ({effort})" if effort else label


def model_name(gen: Msg | None) -> str:
    chat = gen.msg(1) if gen is not None else None
    if chat is not None and chat.str(21):  # model_display_name
        return chat.str(21)
    if model_id(gen):
        return model_label(model_id(gen))
    if chat is not None and chat.str(19):  # response_model
        return chat.str(19)
    return "Unknown Model"


def context_limit(gen: Msg | None) -> int:
    """The model's native window, like the CLI; else the request budget (max_context_tokens)."""
    slug = model_id(gen)
    for prefix, tokens in NATIVE_CONTEXT_WINDOWS:
        if slug.startswith(prefix):
            return tokens
    return request_budget(gen)


def request_budget(gen: Msg | None) -> int:
    chat = gen.msg(1) if gen is not None else None
    start = chat.msg(9) if chat is not None else None
    cwm = start.msg(10) if start is not None else None
    return cwm.int(4, signed32=True) if cwm is not None else 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Analyze Antigravity 2.0 conversation context usage.")
    parser.add_argument("--conversation-id", help="Conversation UUID (auto-detected if omitted)")
    parser.add_argument("--db", help="Path to a conversation .db file (e.g. one from ~/.gemini/antigravity-cli/conversations)")
    parser.add_argument("--workspace", help="Active workspace path", default=None)
    parser.add_argument("--limit", type=int, default=0, help="Context window token limit override")
    parser.add_argument("--app-dir", default="antigravity", help="App data folder under ~/.gemini (default: antigravity)")
    parser.add_argument("--width", type=int, default=100, help="Terminal width used for the grid layout")
    parser.add_argument("--color", action="store_true", help="Color the grid segments with ANSI escapes")
    parser.add_argument("--json", action="store_true", help="Output JSON data")
    parser.add_argument("--model-catalog", help='JSON file of {"<model id>": {"maxTokens": n, "displayName": "..."}} '
                        "from the app's live model catalog; overrides the built-in limits and labels")
    args = parser.parse_args()

    if args.db:
        db_path = Path(args.db).expanduser()
        conv_id = db_path.stem
    else:
        conv_dir = Path.home() / ".gemini" / "antigravity" / "conversations"
        conv_id = args.conversation_id
        if not conv_id:
            dbs = sorted(conv_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
            if not dbs:
                raise SystemExit("No conversation databases found.")
            conv_id = dbs[0].stem
        db_path = conv_dir / f"{conv_id}.db"
    if not db_path.is_file():
        raise SystemExit(f"Conversation database not found: {db_path}")

    steps, gen, traj_meta = load_trajectory(db_path)
    catalog = {}
    if args.model_catalog:
        with open(args.model_catalog, encoding="utf-8") as fh:
            catalog = json.load(fh) or {}
    catalog_entry = catalog.get(model_id(gen)) or {}
    limit = args.limit if args.limit > 0 else int(catalog_entry.get("maxTokens") or 0) or context_limit(gen)
    budget = request_budget(gen)
    st = collect_stats(steps, gen, limit, budget if args.limit <= 0 else 0)
    model = catalog_entry.get("displayName") or model_name(gen)
    system_files = detect_system_files(os.path.expanduser("~"), args.workspace, args.app_dir)
    is_sub = is_subagent_trajectory(steps, traj_meta)
    subagents, subagent_summary = collect_subagent_telemetry(
        db_path,
        steps,
        system_files,
        catalog=catalog,
        parent_model=model,
        parent_limit=limit,
        parent_traj_meta=traj_meta,
    )

    if args.json:
        print(json.dumps({
            "conversation_id": conv_id,
            "is_subagent": is_sub,
            "model": model,
            "heading": stats_heading(st),
            "grid_segments": grid_segments(st),
            "grid_cells": allocate_grid_cells(st, 100),
            "checkpoint_view": checkpoint_view(st),
            "text": render(st, model, system_files, args.width, False, subagents=subagents),
            "model_id": model_id(gen),
            "request_budget_tokens": budget,
            "effective_limit_tokens": st["effective_limit"],
            "has_budget_cap": st["reserved"] > 0 and 0 < st["effective_limit"] < limit,
            "used_tokens": st["total"],
            "limit_tokens": limit,
            "used_pct": round(min(100.0, pct(st["total"], limit)), 1),
            "budget_used_pct": round(min(100.0, pct(st["total"], st["effective_limit"])), 1) if st["effective_limit"] else 0.0,
            "free_tokens": limit - st["total"] if st["total"] < limit else 0,
            "usable_free_tokens": st["usable_free"],
            "usable_free_pct": round(pct(st["usable_free"], limit), 1),
            "reserved_tokens": st["reserved"],
            "reserved_pct": round(pct(st["reserved"], limit), 1),
            "has_breakdown": st["has_breakdown"],
            "compacted": st["compacted"],
            "checkpoint_buffer": st["checkpoint"],
            "categories": [
                {"icon": icon, "name": name, "key": key, "tokens": st[key], "pct": round(pct(st[key], limit), 1)}
                for icon, name, key, always in CATEGORIES
                for _ in (0,)
                if always or st[key]
            ],
            "active_checkpoint": st["active_checkpoint"],
            "checkpoints": st["checkpoints"],
            "knowledge_files": [{"path": p, "tokens": t} for p, t in st["knowledge_files"]],
            "artifact_files": [{"path": p, "tokens": t} for p, t in st["artifact_files"]],
            "skill_files": [{"path": p, "tokens": t} for p, t in st["skill_files"]],
            "system_files": [{"path": p} for p, _ in system_files],
            "subagents": subagents,
            "subagent_summary": subagent_summary,
        }, indent=2))
        return

    print(render(st, model, system_files, args.width, args.color, subagents=subagents))


if __name__ == "__main__":
    main()
