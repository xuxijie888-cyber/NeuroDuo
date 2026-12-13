#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
neuron_audit.py (v3.0 Biomimetic Universal) - 跨语言神经元脉络审计与突触感知探针
==============================================================================
零第三方依赖（100% Python 3.8+ 标准库），通用适配 Ruby / Python / TypeScript /
JavaScript / HTML / Go / Rust / Java / C# / C++ 等十万行级巨石工程。

v3.0 核心升级特性：
1. 全域真实词法/缩进作用域解析器：彻底根除 400 行向上回扫与 3500 行向下截断盲区，
   支持 Ruby (module/class/def..end + Heredoc 免疫)、Python (缩进栈 + 三引号免疫)
   与 C/JS/TS/Go/Rust/HTML-Script (花括号深度栈) 精确起止行号定位。
2. 状态机级行内与块注释剥离器：准确剥离行尾 `#`、`//` 及 Ruby `=begin..=end`、
   C/JS `/*..*/` 块注释，同时 100% 保护字符串字面量与 Ruby `"#{expr}"` 插值。
3. 精确标识符边界匹配：废除裸子串双向包含误判，消除巨石文件全脑扇出爆炸。
4. 跨中枢有向突触边 (`synaptic_edges`)：支持 1 跳带权电位扩散预警与无关中枢侧抑制。
5. Git `--staged` 暂存区快照预检：精准反查变更行所属宿主函数区间并核验全图谱守卫。
==============================================================================
"""

import argparse
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = (
    os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
    if os.path.basename(SCRIPT_DIR) in ("tools", "scripts")
    else os.getcwd()
)
NEURONS_REL_PATH = "docs/PROJECT_NEURONS.json"

ALLOWED_ROOT_KEYS = {
    "$schema",
    "title",
    "version",
    "description",
    "updated_at",
    "ssot_version_files",
    "test_registry",
    "asset_hygiene_guards",
    "artifact_guards",
    "precommit_run_tests",
    "neurons",
    "synaptic_edges",
}
ALLOWED_NEURON_KEYS = {
    "name",
    "description",
    "source_files",
    "anchor_symbols",
    "keywords",
    "test_commands",
    "test_archetype",
    "artifact_guards",
    "synaptic_links",
}
ALLOWED_SYNAPSE_KEYS = {
    "domain_archetype",
    "associated_rules",
    "invariants",
    "code_guards",
    "test_archetype",
    "test_commands",
    "guard_exemption",
}
ALLOWED_GUARD_KEYS = {
    "file",
    "pattern",
    "forbidden_pattern",
    "forbidden_patterns",
    "max_matches",
    "must_be_guarded_by",
    "anti_short_circuit",
    "scope",
    "description",
    "reason",
}
ALLOWED_MUST_BE_GUARDED_KEYS = {
    "target_pattern",
    "guard_pattern",
    "window_lines",
    "before_lines",
    "after_lines",
}
ALLOWED_ANTI_SHORT_CIRCUIT_KEYS = {
    "anchor_pattern",
    "jump_pattern",
    "allowed_jump_patterns",
    "max_jumps_before",
}
DEFAULT_ANTI_SHORT_CIRCUIT_JUMP_PATTERN = r"\b(?:return|next|continue|break|raise|throw)\b"
ALLOWED_EDGE_KEYS = {
    "from",
    "to",
    "weight",
    "shared_contract",
    "trigger_symbols",
    "associated_rules",
    "description",
    "test_commands",
    "test_archetype",
}
ALLOWED_ARTIFACT_GUARD_KINDS = {"json_metric", "file_check", "image_check"}
ALLOWED_METRIC_OPS = {"eq", "ne", "lte", "lt", "gte", "gt", "in"}
ALLOWED_ARTIFACT_GUARD_KEYS = {
    "rule",
    "description",
    "kind",
    "path",
    "optional_if_missing",
    "checks",
    "min_bytes",
    "max_bytes",
    "min_width",
    "max_width",
    "min_height",
    "max_height",
    "roi_max_opaque_pixels",
    "require_non_blank",
}
ALLOWED_JSON_CHECK_ITEM_KEYS = {"path", "op", "value", "description"}
ALLOWED_ROI_KEYS = {"box", "max_pixels", "alpha_threshold", "label"}

BRACE_EXTS = {
    ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
    ".go", ".rs", ".java", ".cs", ".c", ".cpp", ".cc", ".h", ".hpp", ".swift", ".kt",
}
STRUCTURED_DOC_EXTS = {
    ".md", ".mdc", ".json", ".yaml", ".yml", ".toml", ".ps1", ".sh", ".sql",
}
PREFLIGHT_SYMBOL_EXTS = {".rb", ".py", ".html", ".htm"} | BRACE_EXTS | STRUCTURED_DOC_EXTS
TOUCH_FILE_EXTS = tuple(PREFLIGHT_SYMBOL_EXTS)


@dataclass
class SymbolSpan:
    name: str
    bare_name: str
    qualified_name: str
    kind: str  # 'module' | 'class' | 'method' | 'function' | 'section' | 'config_key' | 'sql_object'
    start_line: int  # 1-based inclusive
    end_line: int    # 1-based inclusive
    parent_scope: str
    signature: str


# ==============================================================================
# 1. Repository File Snapshot Reader
# ==============================================================================

def read_repo_file(project_root: str, rel_path: str, staged: bool = False) -> Optional[str]:
    norm_rel = rel_path.replace("\\", "/")
    if staged:
        try:
            res = subprocess.run(
                ["git", "show", f":{norm_rel}"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                cwd=project_root,
            )
            if res.returncode == 0:
                return res.stdout
        except OSError:
            pass
    fpath = os.path.join(project_root, norm_rel)
    if not os.path.isfile(fpath):
        return None
    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def load_neurons_data(project_root: str, staged: bool = False) -> dict:
    raw = read_repo_file(project_root, NEURONS_REL_PATH, staged=staged)
    if raw is None:
        print(f"[ERROR] 找不到神经元拓扑图谱文件: {os.path.join(project_root, NEURONS_REL_PATH)}")
        sys.exit(1)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"[ERROR] PROJECT_NEURONS.json JSON 语法损坏: {e}")
        sys.exit(1)


# ==============================================================================
# 2. Lexical Comment Stripper (Line-Count Preserving, String/Interpolation Safe)
# ==============================================================================

def _strip_hash_comment_line_ruby(line: str) -> str:
    """Strip inline `# ...` in Ruby while preserving strings, `#{...}` interpolation, and `?#`."""
    s = line.lstrip()
    if s.startswith("#"):
        return ""
    n = len(line)
    i = 0
    in_single = False
    in_double = False
    in_backtick = False
    interp_depth_stack: List[int] = []

    while i < n:
        ch = line[i]
        if in_single:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == "'":
                in_single = False
            i += 1
            continue

        if in_backtick:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == "`":
                in_backtick = False
            i += 1
            continue

        if in_double:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == "#" and i + 1 < n and line[i + 1] == "{":
                interp_depth_stack.append(1)
                in_double = False
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
            continue

        if interp_depth_stack:
            if ch == "{":
                interp_depth_stack[-1] += 1
            elif ch == "}":
                interp_depth_stack[-1] -= 1
                if interp_depth_stack[-1] <= 0:
                    interp_depth_stack.pop()
                    in_double = True
                    i += 1
                    continue

        if ch == "?" and i + 1 < n and line[i + 1] == "#":
            i += 2
            continue
        if ch == "'":
            in_single = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            i += 1
            continue
        if ch == "`":
            in_backtick = True
            i += 1
            continue
        if ch == "#" and not interp_depth_stack:
            prefix = line[:i]
            if "/" in prefix and "/" in line[i + 1:]:
                slash_before = prefix.rfind("/")
                slash_after = line.find("/", i + 1)
                if slash_before >= 0 and slash_after > i and " " not in line[slash_before:slash_after + 1]:
                    i += 1
                    continue
            return line[:i].rstrip()
        i += 1
    return line


def _strip_python_comments(content: str) -> str:
    """Strip Python `#` comments while preserving line count and triple-quoted strings."""
    out: List[str] = []
    in_triple: Optional[str] = None

    for line in content.splitlines():
        if in_triple is None:
            if "#" not in line and "'''" not in line and '"""' not in line:
                out.append(line.rstrip())
                continue
        elif in_triple not in line:
            out.append(line.rstrip())
            continue

        i = 0
        n = len(line)
        buf: List[str] = []
        in_single = False
        in_double = False

        while i < n:
            if in_triple:
                idx = line.find(in_triple, i)
                if idx == -1:
                    buf.append(line[i:])
                    i = n
                else:
                    buf.append(line[i:idx + 3])
                    i = idx + 3
                    in_triple = None
                continue

            ch = line[i]
            if in_single:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == "'":
                    in_single = False
                i += 1
                continue

            if in_double:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    in_double = False
                i += 1
                continue

            if line.startswith("'''", i) or line.startswith('"""', i):
                q = line[i:i + 3]
                end_idx = line.find(q, i + 3)
                if end_idx != -1:
                    buf.append(line[i:end_idx + 3])
                    i = end_idx + 3
                else:
                    buf.append(q)
                    in_triple = q
                    i += 3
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
            if ch == "#":
                break
            buf.append(ch)
            i += 1

        out.append("".join(buf).rstrip())
    return "\n".join(out)


def _strip_c_js_comments(content: str) -> str:
    """Strip `//` and `/* ... */` comments in C/JS/TS/Go/Rust while preserving exact line count."""
    out: List[str] = []
    in_block = False

    for line in content.splitlines():
        if not in_block:
            if "//" not in line and "/*" not in line:
                out.append(line.rstrip())
                continue
        elif "*/" not in line:
            out.append("")
            continue

        i = 0
        n = len(line)
        buf: List[str] = []
        in_single = False
        in_double = False
        in_backtick = False

        while i < n:
            if in_block:
                end_idx = line.find("*/", i)
                if end_idx == -1:
                    i = n
                else:
                    in_block = False
                    i = end_idx + 2
                continue

            ch = line[i]
            if in_single:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == "'":
                    in_single = False
                i += 1
                continue
            if in_double:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    in_double = False
                i += 1
                continue
            if in_backtick:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == "`":
                    in_backtick = False
                i += 1
                continue

            if ch == "/" and i + 1 < n and line[i + 1] == "/":
                break
            if ch == "/" and i + 1 < n and line[i + 1] == "*":
                in_block = True
                i += 2
                continue
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            elif ch == "`":
                in_backtick = True
            buf.append(ch)
            i += 1

        out.append("".join(buf).rstrip())
    return "\n".join(out)


_HTML_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")

_MASK_SCAN_PY_RE = re.compile(r"""['"#]""")
_MASK_SCAN_RB_RE = re.compile(r"""['"#]|^=begin(?=[ \t\r\n]|\Z)""", re.MULTILINE)
_MASK_SCAN_BRACE_RE = re.compile(r"""['"`]|/[/*]""")
_MASK_SCAN_EMPTY_RE = re.compile(r"""['"`]""")
_MASK_SCAN_DEFAULT_RE = re.compile(r"""['"]""")

_MASK_TRIPLE_SQ_RE = re.compile(r"'''|\\|[\n\r]+")
_MASK_TRIPLE_DQ_RE = re.compile(r'"""|\\|[\n\r]+')
_MASK_BT_ESC_RE = re.compile(r"[`\\]|[\n\r]+")
_MASK_BT_NOESC_RE = re.compile(r"`|[\n\r]+")
_MASK_SQ_RE = re.compile(r"['\\\n\r]")
_MASK_DQ_RE = re.compile(r'["\\\n\r]')


_MD_FENCE_OPEN_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$")
_MD_FENCE_CLOSE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[ \t]*$")


def _strip_markdown_html_comments(content: str) -> str:
    """Strip HTML `<!-- ... -->` comments outside Markdown fenced code blocks while preserving `#` and line numbers."""
    if "<!--" not in content:
        return content
    lines = content.splitlines(keepends=True)
    out_chunks: List[str] = []
    non_fence_buf: List[str] = []
    fence_char = ""
    fence_len = 0

    def _flush_non_fence() -> None:
        if not non_fence_buf:
            return
        chunk = "".join(non_fence_buf)
        if "<!--" in chunk:
            chunk = _HTML_COMMENT_RE.sub(
                lambda m: "\n" * m.group(0).count("\n"),
                chunk,
            )
        out_chunks.append(chunk)
        non_fence_buf.clear()

    for line in lines:
        stripped_nl = line.rstrip("\r\n")
        if fence_char:
            out_chunks.append(line)
            fm = _MD_FENCE_CLOSE_RE.match(stripped_nl)
            if fm and fm.group(1)[0] == fence_char and len(fm.group(1)) >= fence_len:
                fence_char = ""
                fence_len = 0
            continue
        fm = _MD_FENCE_OPEN_RE.match(stripped_nl)
        if fm:
            fc = fm.group(1)[0]
            rest = fm.group(2)
            if not (fc == "`" and "`" in rest):
                _flush_non_fence()
                fence_char = fc
                fence_len = len(fm.group(1))
                out_chunks.append(line)
                continue
        non_fence_buf.append(line)

    _flush_non_fence()
    return "".join(out_chunks)


_SQL_DOLLAR_TAG_RE = re.compile(r"\$(?:[A-Za-z_][A-Za-z0-9_]*)?\$")


def _strip_sql_comments(content: str) -> str:
    """Strip SQL `-- ...` and `/* ... */` comments while preserving strings, dollar-quoted blocks, and line numbers."""
    if "--" not in content and "/*" not in content:
        return content
    out: List[str] = []
    i = 0
    n = len(content)
    in_single = False
    in_double = False
    dollar_tag: Optional[str] = None

    while i < n:
        ch = content[i]
        if dollar_tag is not None:
            if content.startswith(dollar_tag, i):
                out.append(dollar_tag)
                i += len(dollar_tag)
                dollar_tag = None
            else:
                out.append(ch)
                i += 1
            continue
        if in_single:
            out.append(ch)
            if ch == "'":
                if i + 1 < n and content[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            out.append(ch)
            if ch == '"':
                if i + 1 < n and content[i + 1] == '"':
                    out.append('"')
                    i += 2
                    continue
                in_double = False
            i += 1
            continue

        if ch == "-" and i + 1 < n and content[i + 1] == "-":
            nl = content.find("\n", i + 2)
            if nl == -1:
                break
            out.append("\n")
            i = nl + 1
            continue
        if ch == "/" and i + 1 < n and content[i + 1] == "*":
            end_idx = content.find("*/", i + 2)
            if end_idx == -1:
                out.append("\n" * content[i:].count("\n"))
                break
            out.append("\n" * content[i:end_idx + 2].count("\n"))
            i = end_idx + 2
            continue
        if ch == "'":
            in_single = True
            out.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            out.append(ch)
            i += 1
            continue
        if ch == "$":
            dm = _SQL_DOLLAR_TAG_RE.match(content, i)
            if dm:
                dollar_tag = dm.group(0)
                out.append(dollar_tag)
                i += len(dollar_tag)
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _strip_ps1_comments(content: str) -> str:
    """Strip PowerShell `# ...` and `<# ... #>` comments while preserving strings, here-strings, and line numbers."""
    if "#" not in content:
        return content
    out: List[str] = []
    lines = content.splitlines()
    in_block = False
    here_end: Optional[str] = None

    for line in lines:
        if here_end is not None:
            out.append(line)
            if line.startswith(here_end):
                here_end = None
            continue

        i = 0
        n = len(line)
        buf: List[str] = []
        in_single = False
        in_double = False

        while i < n:
            if in_block:
                end_idx = line.find("#>", i)
                if end_idx == -1:
                    i = n
                else:
                    in_block = False
                    i = end_idx + 2
                continue
            ch = line[i]
            if in_single:
                buf.append(ch)
                if ch == "'":
                    if i + 1 < n and line[i + 1] == "'":
                        buf.append("'")
                        i += 2
                        continue
                    in_single = False
                i += 1
                continue
            if in_double:
                buf.append(ch)
                if ch == "`" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    in_double = False
                i += 1
                continue

            if ch == "@" and i + 1 < n and line[i + 1] in ('"', "'") and line[i + 2:].strip() == "":
                buf.append(line[i:])
                here_end = line[i + 1] + "@"
                i = n
                break
            if ch == "<" and i + 1 < n and line[i + 1] == "#":
                in_block = True
                i += 2
                continue
            if ch == "#":
                break
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            buf.append(ch)
            i += 1

        out.append("".join(buf).rstrip())
    return "\n".join(out)


def _strip_hash_config_comments(content: str, ext: str = "") -> str:
    """Strip `#` comments for YAML/TOML/Shell while preserving quoted strings, TOML multiline strings, and line numbers."""
    if "#" not in content:
        return content
    is_toml = ext == ".toml"
    require_leading_ws = ext in (".yaml", ".yml", ".sh")
    out: List[str] = []
    ml_delim: Optional[str] = None

    for line in content.splitlines():
        i = 0
        n = len(line)
        buf: List[str] = []
        in_single = False
        in_double = False

        while i < n:
            if ml_delim is not None:
                if ml_delim == '"""' and line[i] == "\\" and i + 1 < n:
                    buf.append(line[i:i + 2])
                    i += 2
                    continue
                if line.startswith(ml_delim, i):
                    buf.append(ml_delim)
                    i += len(ml_delim)
                    ml_delim = None
                    continue
                buf.append(line[i])
                i += 1
                continue

            ch = line[i]
            if in_single:
                buf.append(ch)
                if not is_toml and ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == "'":
                    in_single = False
                i += 1
                continue
            if in_double:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    in_double = False
                i += 1
                continue

            if is_toml and (line.startswith('"""', i) or line.startswith("'''", i)):
                ml_delim = line[i:i + 3]
                buf.append(ml_delim)
                i += 3
                continue
            if ch == "#":
                if not require_leading_ws or i == 0 or line[i - 1].isspace():
                    break
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            buf.append(ch)
            i += 1

        out.append("".join(buf).rstrip())
    return "\n".join(out)


def strip_comment_lines(content: str, ext: str = "") -> str:
    """Strip full-line, inline, and block comments while preserving exact 1-based line numbers."""
    ext_low = ext.lower()
    if ext_low == ".json":
        return content
    if ext_low in (".md", ".mdc"):
        return _strip_markdown_html_comments(content)
    if ext_low == ".py":
        return _strip_python_comments(content)
    if ext_low in BRACE_EXTS:
        return _strip_c_js_comments(content)
    if ext_low in (".html", ".htm"):
        if "<!--" not in content:
            return content
        return _HTML_COMMENT_RE.sub(
            lambda m: "\n" * m.group(0).count("\n"),
            content,
        )
    if ext_low == ".sql":
        return _strip_sql_comments(content)
    if ext_low == ".ps1":
        return _strip_ps1_comments(content)
    if ext_low in (".yaml", ".yml", ".toml", ".sh"):
        return _strip_hash_config_comments(content, ext=ext_low)

    out: List[str] = []
    in_ruby_block = False
    for line in content.splitlines():
        if in_ruby_block:
            out.append("")
            if line.startswith("=end") and (len(line) == 4 or line[4].isspace()):
                in_ruby_block = False
            continue
        if line.startswith("=begin") and (len(line) == 6 or line[6].isspace()):
            in_ruby_block = True
            out.append("")
            continue
        if "#" not in line:
            out.append(line)
            continue
        out.append(_strip_hash_comment_line_ruby(line))
    return "\n".join(out)


def _mask_string_literals_preserve_lines(code: str, ext: str = "") -> str:
    """Replace interiors of string literals with spaces while preserving exact newlines and line numbers."""
    if not code:
        return code

    ext_low = (ext or "").lower()
    if ext_low in (".md", ".json"):
        return code

    allow_triple = ext_low == ".py"
    allow_backtick = (ext_low in BRACE_EXTS) or (ext_low == "")
    backtick_has_escape = ext_low != ".go"
    hash_comment = ext_low in (".py", ".rb")
    slash_comment = ext_low in BRACE_EXTS
    single_line_quotes = (ext_low == ".py") or (ext_low in BRACE_EXTS)

    if ext_low == ".py":
        scan_re = _MASK_SCAN_PY_RE
    elif ext_low == ".rb":
        scan_re = _MASK_SCAN_RB_RE
    elif ext_low in BRACE_EXTS:
        scan_re = _MASK_SCAN_BRACE_RE
    elif ext_low == "":
        scan_re = _MASK_SCAN_EMPTY_RE
    else:
        scan_re = _MASK_SCAN_DEFAULT_RE

    bt_re = _MASK_BT_ESC_RE if backtick_has_escape else _MASK_BT_NOESC_RE

    out: List[str] = []
    i = 0
    n = len(code)

    while i < n:
        m = scan_re.search(code, i)
        if m is None:
            out.append(code[i:])
            break
        pos = m.start()
        if pos > i:
            out.append(code[i:pos])
            i = pos

        ch = code[i]

        if hash_comment and ch == "#":
            end_nl = code.find("\n", i)
            if end_nl == -1:
                out.append(code[i:])
                break
            out.append(code[i:end_nl])
            i = end_nl
            continue

        if ext_low == ".rb" and (i == 0 or code[i - 1] == "\n") and code.startswith("=begin", i):
            after = i + 6
            if after == n or code[after] in (" ", "\t", "\r", "\n"):
                end_pos = i
                while True:
                    nl = code.find("\n", end_pos)
                    if nl == -1:
                        out.append(code[i:])
                        i = n
                        break
                    next_start = nl + 1
                    if code.startswith("=end", next_start):
                        after_end = next_start + 4
                        if after_end == n or code[after_end] in (" ", "\t", "\r", "\n"):
                            out.append(code[i:after_end])
                            i = after_end
                            break
                    end_pos = next_start
                continue

        if slash_comment and ch == "/" and i + 1 < n:
            nxt = code[i + 1]
            if nxt == "/":
                end_nl = code.find("\n", i)
                if end_nl == -1:
                    out.append(code[i:])
                    break
                out.append(code[i:end_nl])
                i = end_nl
                continue
            if nxt == "*":
                end_blk = code.find("*/", i + 2)
                if end_blk == -1:
                    out.append(code[i:])
                    break
                out.append(code[i:end_blk + 2])
                i = end_blk + 2
                continue

        if allow_triple and (code.startswith("'''", i) or code.startswith('"""', i)):
            q = code[i:i + 3]
            triple_re = _MASK_TRIPLE_SQ_RE if ch == "'" else _MASK_TRIPLE_DQ_RE
            out.append(q)
            i += 3
            while i < n:
                tm = triple_re.search(code, i)
                if tm is None:
                    out.append(" " * (n - i))
                    i = n
                    break
                tpos = tm.start()
                if tpos > i:
                    out.append(" " * (tpos - i))
                tok = tm.group(0)
                if tok == q:
                    out.append(q)
                    i = tpos + 3
                    break
                if tok == "\\":
                    if tpos + 1 < n:
                        nxt_c = code[tpos + 1]
                        out.append(" " + (nxt_c if nxt_c in ("\n", "\r") else " "))
                        i = tpos + 2
                    else:
                        out.append(" ")
                        i = tpos + 1
                else:
                    out.append(tok)
                    i = tm.end()
            continue

        if allow_backtick and ch == "`":
            out.append("`")
            i += 1
            while i < n:
                bm = bt_re.search(code, i)
                if bm is None:
                    out.append(" " * (n - i))
                    i = n
                    break
                bpos = bm.start()
                if bpos > i:
                    out.append(" " * (bpos - i))
                tok = bm.group(0)
                if tok == "`":
                    out.append("`")
                    i = bpos + 1
                    break
                if tok == "\\":
                    if bpos + 1 < n:
                        nxt_c = code[bpos + 1]
                        out.append(" " + (nxt_c if nxt_c in ("\n", "\r") else " "))
                        i = bpos + 2
                    else:
                        out.append(" ")
                        i = bpos + 1
                else:
                    out.append(tok)
                    i = bm.end()
            continue

        if ch in ("'", '"'):
            quote = ch
            q_re = _MASK_SQ_RE if quote == "'" else _MASK_DQ_RE
            out.append(quote)
            i += 1
            while i < n:
                qm = q_re.search(code, i)
                if qm is None:
                    out.append(" " * (n - i))
                    i = n
                    break
                qpos = qm.start()
                if qpos > i:
                    out.append(" " * (qpos - i))
                c = code[qpos]
                if single_line_quotes and c == "\n":
                    out.append("\n")
                    i = qpos + 1
                    break
                if c == "\\":
                    if qpos + 1 < n:
                        nxt_c = code[qpos + 1]
                        if nxt_c == "\r" and qpos + 2 < n and code[qpos + 2] == "\n":
                            out.append(" \r\n")
                            i = qpos + 3
                        else:
                            out.append(" " + (nxt_c if nxt_c in ("\n", "\r") else " "))
                            i = qpos + 2
                    else:
                        out.append(" ")
                        i = qpos + 1
                    continue
                if c == quote:
                    out.append(quote)
                    i = qpos + 1
                    break
                out.append(c)
                i = qpos + 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


# ==============================================================================
# 3. Full-File Symbol & Scope Interval Parser (Ruby / Python / JS-C-HTML)
# ==============================================================================

_RUBY_SCOPE_RE = re.compile(
    r"^(\s*)(module|class|def)\s+"
    r"(?:<<\s*(self)\b|((?:[A-Za-z_][A-Za-z0-9_]*::)*[A-Za-z_][A-Za-z0-9_]*\.)?([A-Za-z_][A-Za-z0-9_]*[?!=]?))"
)
_RUBY_END_RE = re.compile(r"^(\s*)end\b")
_RUBY_ONELINER_END_RE = re.compile(r"(?:;|\))\s*end\s*$")
_RUBY_HEREDOC_OPEN_RE = re.compile(
    r"(?:^|[=(,\[:+|&!~]|return\s+|<<\s*)<<([~-]?)['\"`]?([A-Z_][A-Z0-9_]*)['\"`]?"
)

_PY_SCOPE_RE = re.compile(r"^(\s*)(?:async\s+)?(def|class)\s+([A-Za-z_][A-Za-z0-9_]*)\b")

_BRACE_CONTROL_KWS = {
    "if", "else", "for", "while", "switch", "catch", "try", "do",
    "return", "sizeof", "typeof", "new", "delete", "super", "import", "export",
}

_BRACE_FUNC_PATTERNS = [
    re.compile(
        r"^\s*(?:(?:public|private|protected|internal|static|async|export|default|pub|unsafe|extern|virtual|override|inline|abstract)\s+)*"
        r"(function|func|fn|class|struct|interface)\s+([A-Za-z_$][A-Za-z0-9_$]*)"
    ),
    re.compile(
        r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:<[^>]*>\s*)?(?:\([^)]*\)|[A-Za-z_$][A-Za-z0-9_$]*)\s*(?::\s*[^=]+)?=>"
    ),
    re.compile(
        r"^\s*(?:(?:public|private|protected|internal|static|async|readonly|abstract|virtual|override|final|synchronized|inline|constexpr|get|set)\s+)*"
        r"(?:[A-Za-z_$][\w$<>[\],.?*&:\s]*?\s+)?"
        r"([A-Za-z_$][A-Za-z0-9_$]*)\s*(?:<[^>]*>)?\s*\([^;]*\)\s*(?:const\s*)?(?:noexcept\s*)?(?::\s*[^{;]+)?\s*\{"
    ),
]


def normalize_bare_symbol(sym: str) -> str:
    s = sym.strip()
    if "#" in s:
        s = s.split("#")[-1]
    if "::" in s:
        s = s.split("::")[-1]
    if "." in s:
        s = s.split(".")[-1]
    return s


def _parse_ruby_symbols(
    content: str,
    prestripped_active: Optional[str] = None,
) -> List[SymbolSpan]:
    active = prestripped_active if prestripped_active is not None else strip_comment_lines(content, ext=".rb")
    raw_lines = content.splitlines()
    act_lines = active.splitlines()
    n = len(act_lines)

    spans: List[SymbolSpan] = []
    stack: List[list] = []
    heredoc_term: Optional[Tuple[str, bool]] = None

    for idx in range(n):
        ln = idx + 1
        raw_line = raw_lines[idx] if idx < len(raw_lines) else ""
        line = act_lines[idx]

        if heredoc_term is not None:
            term, allow_indent = heredoc_term
            check = raw_line.strip() if allow_indent else raw_line.rstrip("\r\n")
            if check == term:
                heredoc_term = None
            continue

        if not line.strip():
            continue

        hm = _RUBY_HEREDOC_OPEN_RE.search(line)
        if hm:
            allow_ind = hm.group(1) in ("-", "~")
            heredoc_term = (hm.group(2), allow_ind)

        expanded = line.expandtabs(2)
        m = _RUBY_SCOPE_RE.match(expanded)
        if m:
            indent = len(m.group(1))
            kw = m.group(2)
            singleton_self = m.group(3)
            receiver = m.group(4) or ""
            ident = m.group(5) or ("<<self" if singleton_self else "anonymous")

            while stack and stack[-1][4] >= indent and kw == "def" and stack[-1][0] == "def":
                popped = stack.pop()
                spans.append(SymbolSpan(
                    name=popped[1], bare_name=popped[2], qualified_name=popped[3],
                    kind=popped[0], start_line=popped[5], end_line=max(popped[5], ln - 1),
                    parent_scope=popped[6], signature=popped[7],
                ))

            kind = "method" if kw == "def" else kw
            bare = ident
            full_name = f"{receiver}{ident}" if receiver else ident
            parent_q = "::".join(f[2] for f in stack if f[0] in ("module", "class") and f[2] != "<<self")
            if kind == "method":
                sep = "." if receiver.startswith("self.") else "#"
                qname = f"{parent_q}{sep}{bare}" if parent_q else full_name
            else:
                qname = f"{parent_q}::{bare}" if parent_q else bare
            sig = raw_line.strip()[:160]

            if _RUBY_ONELINER_END_RE.search(line):
                spans.append(SymbolSpan(
                    name=full_name, bare_name=bare, qualified_name=qname,
                    kind=kind, start_line=ln, end_line=ln,
                    parent_scope=parent_q, signature=sig,
                ))
            else:
                stack.append([kind, full_name, bare, qname, indent, ln, parent_q, sig])
            continue

        em = _RUBY_END_RE.match(expanded)
        if em and stack:
            end_indent = len(em.group(1))
            while stack and stack[-1][4] > end_indent:
                popped = stack.pop()
                spans.append(SymbolSpan(
                    name=popped[1], bare_name=popped[2], qualified_name=popped[3],
                    kind=popped[0], start_line=popped[5], end_line=ln,
                    parent_scope=popped[6], signature=popped[7],
                ))
            if stack and stack[-1][4] == end_indent:
                popped = stack.pop()
                spans.append(SymbolSpan(
                    name=popped[1], bare_name=popped[2], qualified_name=popped[3],
                    kind=popped[0], start_line=popped[5], end_line=ln,
                    parent_scope=popped[6], signature=popped[7],
                ))

    while stack:
        popped = stack.pop()
        spans.append(SymbolSpan(
            name=popped[1], bare_name=popped[2], qualified_name=popped[3],
            kind=popped[0], start_line=popped[5], end_line=n,
            parent_scope=popped[6], signature=popped[7],
        ))

    spans.sort(key=lambda s: (s.start_line, -(s.end_line - s.start_line)))
    return spans


def _parse_python_symbols(
    content: str,
    prestripped_active: Optional[str] = None,
) -> List[SymbolSpan]:
    raw_lines = content.splitlines()
    active = prestripped_active if prestripped_active is not None else _strip_python_comments(content)
    act_lines = active.splitlines()
    n = len(act_lines)

    spans: List[SymbolSpan] = []
    stack: List[list] = []
    in_triple: Optional[str] = None
    paren_depth = 0
    last_nonblank_ln = 1

    def close_to_indent(cur_indent: int, end_ln: int):
        while stack and stack[-1][4] >= cur_indent:
            popped = stack.pop()
            spans.append(SymbolSpan(
                name=popped[1], bare_name=popped[2], qualified_name=popped[3],
                kind=popped[0], start_line=popped[5], end_line=max(popped[5], end_ln),
                parent_scope=popped[6], signature=popped[7],
            ))

    for idx in range(n):
        ln = idx + 1
        line = act_lines[idx]
        raw_line = raw_lines[idx] if idx < len(raw_lines) else ""

        scan_i = 0
        was_in_triple = in_triple is not None
        was_in_paren = paren_depth > 0
        in_s = False
        in_d = False
        while scan_i < len(raw_line):
            ch = raw_line[scan_i]
            if in_triple:
                if ch == "\\" and scan_i + 1 < len(raw_line):
                    scan_i += 2
                    continue
                if raw_line.startswith(in_triple, scan_i):
                    in_triple = None
                    scan_i += 3
                else:
                    scan_i += 1
            elif in_s:
                if ch == "\\" and scan_i + 1 < len(raw_line):
                    scan_i += 2
                elif ch == "'":
                    in_s = False
                    scan_i += 1
                else:
                    scan_i += 1
            elif in_d:
                if ch == "\\" and scan_i + 1 < len(raw_line):
                    scan_i += 2
                elif ch == '"':
                    in_d = False
                    scan_i += 1
                else:
                    scan_i += 1
            else:
                if raw_line.startswith("'''", scan_i) or raw_line.startswith('"""', scan_i):
                    in_triple = raw_line[scan_i:scan_i + 3]
                    scan_i += 3
                elif ch == "'":
                    in_s = True
                    scan_i += 1
                elif ch == '"':
                    in_d = True
                    scan_i += 1
                elif ch == "#":
                    break
                elif ch in "([{":
                    paren_depth += 1
                    scan_i += 1
                elif ch in ")]}":
                    paren_depth = max(0, paren_depth - 1)
                    scan_i += 1
                else:
                    scan_i += 1

        if was_in_triple or was_in_paren or not line.strip():
            if raw_line.strip():
                last_nonblank_ln = ln
            continue

        expanded = line.expandtabs(4)
        cur_indent = len(expanded) - len(expanded.lstrip())
        close_to_indent(cur_indent, last_nonblank_ln)

        m = _PY_SCOPE_RE.match(expanded)
        if m:
            kw = m.group(2)
            ident = m.group(3)
            kind = "function" if kw == "def" else "class"
            parent_q = ".".join(f[2] for f in stack)
            if parent_q and kind == "function" and stack and stack[-1][0] == "class":
                kind = "method"
            qname = f"{parent_q}.{ident}" if parent_q else ident
            sig = raw_line.strip()[:160]
            stack.append([kind, ident, ident, qname, cur_indent, ln, parent_q, sig])

        last_nonblank_ln = ln

    close_to_indent(-1, last_nonblank_ln)
    spans.sort(key=lambda s: (s.start_line, -(s.end_line - s.start_line)))
    return spans


def _parse_brace_symbols(
    content: str,
    is_html: bool = False,
    prestripped_active: Optional[str] = None,
) -> List[SymbolSpan]:
    raw_lines = content.splitlines()
    if is_html:
        masked: List[str] = []
        in_script = False
        for line in raw_lines:
            low = line.lower()
            if "<script" in low:
                in_script = True
                masked.append("")
                continue
            if "</script" in low:
                in_script = False
                masked.append("")
                continue
            masked.append(line if in_script else "")
        clean_text = _strip_c_js_comments("\n".join(masked))
    else:
        clean_text = (
            prestripped_active
            if prestripped_active is not None
            else _strip_c_js_comments(content)
        )

    act_lines = clean_text.splitlines()
    spans: List[SymbolSpan] = []
    stack: List[list] = []
    brace_depth = 0
    sig_paren = 0
    in_b = False
    pending_decl: Optional[Tuple[str, str, str, int, int, str, str]] = None

    for idx, line in enumerate(act_lines):
        ln = idx + 1
        if not line.strip():
            continue

        if (
            pending_decl is not None
            and ln > pending_decl[4]
            and sig_paren == 0
            and not line.lstrip().startswith("{")
        ):
            pending_decl = None

        if not in_b and (pending_decl is None or sig_paren == 0):
            for pat_idx, pat in enumerate(_BRACE_FUNC_PATTERNS):
                m = pat.match(line)
                if m:
                    if pat_idx == 0:
                        kw, ident = m.group(1), m.group(2)
                        kind = "class" if kw in ("class", "struct", "interface") else "function"
                    else:
                        ident = m.group(1)
                        if ident in _BRACE_CONTROL_KWS:
                            continue
                        in_class = any(f[0] == "class" for f in stack)
                        kind = "method" if in_class else "function"
                    parent_q = ".".join(f[1] for f in stack if f[0] == "class")
                    qname = f"{parent_q}.{ident}" if parent_q else ident
                    sig = raw_lines[idx].strip()[:160]
                    pending_decl = (kind, ident, qname, brace_depth, ln, parent_q, sig)
                    sig_paren = 0
                    break

        in_s = in_d = False
        j = 0
        while j < len(line):
            c = line[j]
            if (in_s or in_d or in_b) and c == "\\":
                j += 2
                continue
            if not in_d and not in_b and c == "'":
                in_s = not in_s
            elif not in_s and not in_b and c == '"':
                in_d = not in_d
            elif not in_s and not in_d and c == "`":
                in_b = not in_b
            elif not (in_s or in_d or in_b):
                if c == "(" and pending_decl is not None:
                    sig_paren += 1
                elif c == ")" and pending_decl is not None:
                    sig_paren = max(0, sig_paren - 1)
                elif c == ";" and pending_decl is not None and sig_paren == 0:
                    pending_decl = None
                elif c == "{":
                    if pending_decl is not None and sig_paren == 0:
                        p_kind, p_ident, p_qname, _, p_ln, p_parent, p_sig = pending_decl
                        stack.append([p_kind, p_ident, p_qname, brace_depth, p_ln, True, p_parent, p_sig])
                        pending_decl = None
                        sig_paren = 0
                    brace_depth += 1
                elif c == "}":
                    brace_depth = max(0, brace_depth - 1)
                    while stack and stack[-1][5] and brace_depth <= stack[-1][3]:
                        popped = stack.pop()
                        spans.append(SymbolSpan(
                            name=popped[1], bare_name=popped[1], qualified_name=popped[2],
                            kind=popped[0], start_line=popped[4], end_line=ln,
                            parent_scope=popped[6], signature=popped[7],
                        ))
            j += 1

    spans.sort(key=lambda s: (s.start_line, -(s.end_line - s.start_line)))
    return spans


_MD_HEADING_RE = re.compile(r"^[ \t]{0,3}(#{1,4})(?:[ \t]+|$)(.*)$")
_MD_LEADING_EMOJI_RE = re.compile(
    r"^[\s\U0001F000-\U0001FFFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\uFE0E\uFE0F\u200D]+"
)
_MD_LEADING_NUM_PATTERNS = (
    re.compile(r"^\s*\d+(?:\.\d+)*\s*[.、:：)]\s*"),
    re.compile(r"^\s*[（(]\s*(?:\d+|[一二三四五六七八九十百]+|[A-Za-z])\s*[)）]\s*"),
    re.compile(r"^\s*[一二三四五六七八九十百]+\s*[、.．:：]\s*"),
    re.compile(r"^\s*[-*•·▪▸►▶]\s+"),
)
_MD_FRONTMATTER_LINE_RE = re.compile(r"^(?:\s*|\s*#.*|\s+.*|[A-Za-z0-9_\-.\"']+\s*:.*)$")


def _clean_markdown_heading_title(raw_title: str) -> str:
    """Normalize a Markdown heading title by stripping leading decorative emoji and section numbering."""
    orig = re.sub(r"\s+", " ", raw_title).strip()
    if not orig:
        return ""
    s = orig
    for _ in range(6):
        prev = s
        s = _MD_LEADING_EMOJI_RE.sub("", s).strip()
        for pat in _MD_LEADING_NUM_PATTERNS:
            s = pat.sub("", s).strip()
        if s == prev:
            break
    s = re.sub(r"\s+", " ", s).strip()
    return s if s else orig


def _detect_markdown_frontmatter_end(lines: List[str]) -> int:
    """Return 1-based end line of leading YAML frontmatter (`--- ... ---`), or 0 if none."""
    if not lines:
        return 0
    first = lines[0].lstrip("\ufeff").strip()
    if first != "---":
        return 0
    limit = min(len(lines), 120)
    for idx in range(1, limit):
        stripped = lines[idx].strip()
        if stripped in ("---", "..."):
            return idx + 1
        if not _MD_FRONTMATTER_LINE_RE.match(lines[idx]):
            return 0
    return 0


def _parse_markdown_heading_spans(content: str) -> List[SymbolSpan]:
    """Fence-aware Markdown `#`..`####` section span parser (ignores headings inside code fences or HTML comments)."""
    raw_lines = content.splitlines()
    total_lines = len(raw_lines)
    if total_lines == 0:
        return []
    active = _strip_markdown_html_comments(content)
    active_lines = active.splitlines()
    if len(active_lines) < total_lines:
        active_lines.extend([""] * (total_lines - len(active_lines)))

    fm_end = _detect_markdown_frontmatter_end(raw_lines)
    spans: List[SymbolSpan] = []
    stack: List[Tuple[int, str, int]] = []  # (level, clean_title, span_idx)
    fence_char = ""
    fence_len = 0

    for lineno in range(1, total_lines + 1):
        if lineno <= fm_end:
            continue
        line = active_lines[lineno - 1]
        if fence_char:
            fm = _MD_FENCE_CLOSE_RE.match(line)
            if fm and fm.group(1)[0] == fence_char and len(fm.group(1)) >= fence_len:
                fence_char = ""
                fence_len = 0
            continue
        fm = _MD_FENCE_OPEN_RE.match(line)
        if fm:
            fc = fm.group(1)[0]
            rest = fm.group(2)
            if not (fc == "`" and "`" in rest):
                fence_char = fc
                fence_len = len(fm.group(1))
                continue

        hm = _MD_HEADING_RE.match(line)
        if not hm:
            continue
        level = len(hm.group(1))
        raw_title = re.sub(r"[ \t]+#+[ \t]*$", "", hm.group(2).strip()).strip()
        if not raw_title:
            continue
        clean_title = _clean_markdown_heading_title(raw_title)

        while stack and stack[-1][0] >= level:
            _, _, prev_idx = stack.pop()
            spans[prev_idx].end_line = max(spans[prev_idx].start_line, lineno - 1)

        parent_title = stack[-1][1] if stack else ""
        qualified_title = " > ".join([item[1] for item in stack] + [clean_title])
        sig = raw_lines[lineno - 1].strip()
        spans.append(
            SymbolSpan(
                name=clean_title,
                bare_name=clean_title,
                qualified_name=qualified_title,
                kind="section",
                start_line=lineno,
                end_line=total_lines,
                parent_scope=parent_title,
                signature=sig,
            )
        )
        stack.append((level, clean_title, len(spans) - 1))

    while stack:
        _, _, prev_idx = stack.pop()
        spans[prev_idx].end_line = max(spans[prev_idx].start_line, total_lines)

    return spans


def _parse_json_top_keys(content: str) -> List[SymbolSpan]:
    """Parse top-level JSON/JSONC object keys with exact 1-based start/end line spans (`kind='config_key'`)."""
    if not content or "{" not in content:
        return []
    raw_lines = content.splitlines()
    spans: List[SymbolSpan] = []

    line = 1
    brace_depth = 0
    bracket_depth = 0
    root_is_object: Optional[bool] = None
    in_string = False
    escape = False
    in_line_comment = False
    in_block_comment = False

    expecting_key = False
    reading_key_buf: Optional[List[str]] = None
    key_start_line = 1
    pending_key: Optional[Tuple[str, int]] = None
    current_entry: Optional[Tuple[str, int]] = None
    current_last_line = 1

    def _emit_current() -> None:
        nonlocal current_entry
        if current_entry is None:
            return
        k_name, s_line = current_entry
        e_line = max(s_line, current_last_line)
        sig = raw_lines[s_line - 1].strip()[:120] if 0 < s_line <= len(raw_lines) else f'"{k_name}"'
        spans.append(
            SymbolSpan(
                name=k_name,
                bare_name=k_name,
                qualified_name=k_name,
                kind="config_key",
                start_line=s_line,
                end_line=e_line,
                parent_scope="",
                signature=sig,
            )
        )
        current_entry = None

    i = 0
    n = len(content)
    while i < n:
        ch = content[i]
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
                line += 1
            i += 1
            continue
        if in_block_comment:
            if ch == "\n":
                line += 1
                i += 1
            elif ch == "*" and i + 1 < n and content[i + 1] == "/":
                in_block_comment = False
                i += 2
            else:
                i += 1
            continue
        if in_string:
            if escape:
                if reading_key_buf is not None:
                    reading_key_buf.append(ch)
                if ch == "\n":
                    line += 1
                escape = False
                i += 1
                continue
            if ch == "\\":
                if reading_key_buf is not None:
                    reading_key_buf.append(ch)
                escape = True
                i += 1
                continue
            if ch == '"':
                in_string = False
                if reading_key_buf is not None:
                    raw_k = "".join(reading_key_buf)
                    try:
                        decoded_k = json.loads('"' + raw_k + '"')
                    except Exception:
                        decoded_k = raw_k
                    pending_key = (decoded_k, key_start_line)
                    reading_key_buf = None
                    expecting_key = False
                elif current_entry is not None:
                    current_last_line = line
                i += 1
                continue
            if ch == "\n":
                line += 1
            if reading_key_buf is not None:
                reading_key_buf.append(ch)
            i += 1
            continue

        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch in " \t\r\ufeff":
            i += 1
            continue
        if ch == "/" and i + 1 < n and content[i + 1] == "/":
            in_line_comment = True
            i += 2
            continue
        if ch == "/" and i + 1 < n and content[i + 1] == "*":
            in_block_comment = True
            i += 2
            continue

        if root_is_object is None:
            if ch == "{":
                root_is_object = True
                brace_depth = 1
                expecting_key = True
                i += 1
                continue
            return []

        if ch == '"':
            if brace_depth == 1 and bracket_depth == 0 and expecting_key:
                reading_key_buf = []
                key_start_line = line
            elif current_entry is not None:
                current_last_line = line
            in_string = True
            i += 1
            continue

        if ch == ":" and brace_depth == 1 and bracket_depth == 0 and pending_key is not None:
            current_entry = pending_key
            current_last_line = line
            pending_key = None
            i += 1
            continue

        if ch == "," and brace_depth == 1 and bracket_depth == 0:
            _emit_current()
            pending_key = None
            expecting_key = True
            i += 1
            continue

        if ch == "{":
            brace_depth += 1
            if current_entry is not None:
                current_last_line = line
            i += 1
            continue

        if ch == "}":
            if brace_depth == 1 and bracket_depth == 0:
                _emit_current()
                brace_depth = 0
                break
            brace_depth = max(0, brace_depth - 1)
            if current_entry is not None:
                current_last_line = line
            i += 1
            continue

        if ch == "[":
            bracket_depth += 1
            if current_entry is not None:
                current_last_line = line
            i += 1
            continue

        if ch == "]":
            bracket_depth = max(0, bracket_depth - 1)
            if current_entry is not None:
                current_last_line = line
            i += 1
            continue

        if current_entry is not None:
            current_last_line = line
        i += 1

    _emit_current()
    return spans


_YAML_TOP_KEY_RE = re.compile(
    r"""^(?:"([^"\r\n]+)"|'([^'\r\n]+)'|([^\s#:\-\[\]{},&*!|>'"%@`?][^:\r\n]*?))\s*:(?:\s|$)"""
)
_TOML_ARRAY_TABLE_RE = re.compile(r"^\s*\[\[\s*([^\]]+?)\s*\]\]\s*$")
_TOML_TABLE_RE = re.compile(r"^\s*\[\s*([^\[\]]+?)\s*\]\s*$")
_TOML_ROOT_KEY_RE = re.compile(
    r"""^(?:"([^"\r\n]+)"|'([^'\r\n]+)'|([A-Za-z0-9_\-]+(?:\.[A-Za-z0-9_\-]+)*))\s*="""
)


def _scan_toml_line_balance(line: str, ml_delim: Optional[str]) -> Tuple[int, int, Optional[str]]:
    """Return `(bracket_delta, brace_delta, new_ml_delim)` for a comment-stripped TOML line."""
    b_delta = 0
    c_delta = 0
    i = 0
    n = len(line)
    in_single = False
    in_double = False
    while i < n:
        if ml_delim is not None:
            if ml_delim == '"""' and line[i] == "\\" and i + 1 < n:
                i += 2
                continue
            if line.startswith(ml_delim, i):
                i += len(ml_delim)
                ml_delim = None
                continue
            i += 1
            continue
        ch = line[i]
        if in_single:
            if ch == "'":
                in_single = False
            i += 1
            continue
        if in_double:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
            continue
        if line.startswith('"""', i) or line.startswith("'''", i):
            ml_delim = line[i:i + 3]
            i += 3
            continue
        if ch == "'":
            in_single = True
        elif ch == '"':
            in_double = True
        elif ch == "[":
            b_delta += 1
        elif ch == "]":
            b_delta -= 1
        elif ch == "{":
            c_delta += 1
        elif ch == "}":
            c_delta -= 1
        i += 1
    return b_delta, c_delta, ml_delim


def _parse_yaml_toml_top_keys(content: str, ext: str = ".yaml") -> List[SymbolSpan]:
    """Parse YAML zero-indent top-level keys or TOML `[section]`/`[[table]]`/root `key =` spans (`kind='config_key'`)."""
    raw_lines = content.splitlines()
    if not raw_lines:
        return []
    ext_low = ext.lower()
    spans: List[SymbolSpan] = []

    if ext_low == ".toml":
        active_lines = _strip_hash_config_comments(content, ext=".toml").splitlines()
        if len(active_lines) < len(raw_lines):
            active_lines.extend([""] * (len(raw_lines) - len(active_lines)))

        in_table_mode = False
        cur_table_idx: Optional[int] = None
        cur_table_last_eff = 0
        cur_root_idx: Optional[int] = None
        bracket_depth = 0
        brace_depth = 0
        ml_delim: Optional[str] = None

        for lineno in range(1, len(raw_lines) + 1):
            line = active_lines[lineno - 1]
            raw_line = raw_lines[lineno - 1]
            stripped = line.strip()

            if ml_delim is not None or bracket_depth > 0 or brace_depth > 0:
                bd, cd, ml_delim = _scan_toml_line_balance(line, ml_delim)
                bracket_depth = max(0, bracket_depth + bd)
                brace_depth = max(0, brace_depth + cd)
                if cur_root_idx is not None:
                    spans[cur_root_idx].end_line = lineno
                    if ml_delim is None and bracket_depth == 0 and brace_depth == 0:
                        cur_root_idx = None
                elif cur_table_idx is not None and stripped:
                    cur_table_last_eff = lineno
                continue

            if not stripped:
                continue

            am = _TOML_ARRAY_TABLE_RE.match(stripped)
            tm = None if am else _TOML_TABLE_RE.match(stripped)
            if am or tm:
                if cur_table_idx is not None:
                    spans[cur_table_idx].end_line = max(spans[cur_table_idx].start_line, cur_table_last_eff)
                cur_root_idx = None
                in_table_mode = True
                t_name = (am.group(1) if am else tm.group(1)).strip()
                spans.append(
                    SymbolSpan(
                        name=t_name,
                        bare_name=t_name,
                        qualified_name=t_name,
                        kind="config_key",
                        start_line=lineno,
                        end_line=lineno,
                        parent_scope="",
                        signature=raw_line.strip()[:120],
                    )
                )
                cur_table_idx = len(spans) - 1
                cur_table_last_eff = lineno
                continue

            if in_table_mode:
                if cur_table_idx is not None:
                    cur_table_last_eff = lineno
                bd, cd, ml_delim = _scan_toml_line_balance(line, ml_delim)
                bracket_depth = max(0, bracket_depth + bd)
                brace_depth = max(0, brace_depth + cd)
                continue

            km = _TOML_ROOT_KEY_RE.match(line.lstrip("\ufeff"))
            if km:
                k_name = (km.group(1) or km.group(2) or km.group(3) or "").strip()
                if k_name:
                    spans.append(
                        SymbolSpan(
                            name=k_name,
                            bare_name=k_name,
                            qualified_name=k_name,
                            kind="config_key",
                            start_line=lineno,
                            end_line=lineno,
                            parent_scope="",
                            signature=raw_line.strip()[:120],
                        )
                    )
                    bd, cd, ml_delim = _scan_toml_line_balance(line, ml_delim)
                    bracket_depth = max(0, bracket_depth + bd)
                    brace_depth = max(0, brace_depth + cd)
                    if ml_delim is not None or bracket_depth > 0 or brace_depth > 0:
                        cur_root_idx = len(spans) - 1
        if cur_table_idx is not None:
            spans[cur_table_idx].end_line = max(spans[cur_table_idx].start_line, cur_table_last_eff)
        return spans

    # YAML (.yaml / .yml)
    cur_idx: Optional[int] = None
    cur_last_eff = 0
    for lineno, raw_line in enumerate(raw_lines, 1):
        clean_bom = raw_line.lstrip("\ufeff") if lineno == 1 else raw_line
        stripped = clean_bom.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            if cur_idx is not None and clean_bom[:1].isspace():
                cur_last_eff = lineno
            continue
        if not clean_bom[0].isspace():
            if stripped in ("---", "..."):
                if cur_idx is not None:
                    spans[cur_idx].end_line = max(spans[cur_idx].start_line, cur_last_eff)
                    cur_idx = None
                continue
            ym = _YAML_TOP_KEY_RE.match(clean_bom)
            if ym:
                k_name = (ym.group(1) or ym.group(2) or ym.group(3) or "").strip()
                if k_name:
                    if cur_idx is not None:
                        spans[cur_idx].end_line = max(spans[cur_idx].start_line, cur_last_eff)
                    spans.append(
                        SymbolSpan(
                            name=k_name,
                            bare_name=k_name,
                            qualified_name=k_name,
                            kind="config_key",
                            start_line=lineno,
                            end_line=lineno,
                            parent_scope="",
                            signature=raw_line.strip()[:120],
                        )
                    )
                    cur_idx = len(spans) - 1
                    cur_last_eff = lineno
                    continue
        if cur_idx is not None:
            cur_last_eff = lineno

    if cur_idx is not None:
        spans[cur_idx].end_line = max(spans[cur_idx].start_line, cur_last_eff)
    return spans


_PS1_FUNC_RE = re.compile(
    r"^\s*(?:function|filter)\s+(?:(?:global|script|local|private):)?([A-Za-z_][A-Za-z0-9_\-]*)\b",
    re.IGNORECASE,
)
_SH_FUNC_KW_RE = re.compile(r"^\s*function\s+([A-Za-z_][A-Za-z0-9_\-]*)\s*(?:\(\s*\))?\s*(\{)?")
_SH_FUNC_PAREN_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_\-]*)\s*\(\s*\)\s*(\{)?")
_SH_HEREDOC_OPEN_RE = re.compile(r"<<(-?)\s*(['\"\\]?)([A-Za-z_][A-Za-z0-9_]*)\2")
_SH_CONTROL_KWS = frozenset({"if", "for", "while", "until", "case", "select", "elif", "else", "then", "do"})


def _scan_shell_ps_braces(line: str, is_ps1: bool) -> Tuple[int, int, Optional[int]]:
    """Scan a comment-stripped `.ps1`/`.sh` line for `{`/`}` outside quotes.

    Returns `(open_count, close_count, first_open_offset_delta_seq)` where the third
    element is the minimum relative depth reached after at least one `{` (or None).
    """
    opens = 0
    closes = 0
    rel = 0
    seen_open = False
    min_after_open: Optional[int] = None
    in_single = False
    in_double = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_single:
            if ch == "'":
                if is_ps1 and i + 1 < n and line[i + 1] == "'":
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if in_double:
            esc_ch = "`" if is_ps1 else "\\"
            if ch == esc_ch and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_double = False
            i += 1
            continue
        if not is_ps1 and ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "'":
            in_single = True
        elif ch == '"':
            in_double = True
        elif ch == "{":
            opens += 1
            rel += 1
            seen_open = True
        elif ch == "}":
            closes += 1
            rel -= 1
            if seen_open:
                min_after_open = rel if min_after_open is None else min(min_after_open, rel)
        i += 1
    return opens, closes, min_after_open


def _parse_shell_ps_symbols(content: str, ext: str = ".sh") -> List[SymbolSpan]:
    """Parse PowerShell (`.ps1`) and Shell (`.sh`) function definitions with exact brace-balanced spans (`kind='function'`)."""
    raw_lines = content.splitlines()
    if not raw_lines:
        return []
    is_ps1 = ext.lower() == ".ps1"
    spans: List[SymbolSpan] = []

    if is_ps1:
        active_lines = _strip_ps1_comments(content).splitlines()
        if len(active_lines) < len(raw_lines):
            active_lines.extend([""] * (len(raw_lines) - len(active_lines)))
        here_end: Optional[str] = None
    else:
        active_lines = raw_lines
        heredoc_delim: Optional[str] = None
        heredoc_strip_tabs = False

    brace_depth = 0
    pending: Optional[Tuple[str, int, str, int]] = None  # (fname, start_line, sig, lines_waited)
    func_stack: List[Tuple[str, int, str, int]] = []  # (fname, start_line, sig, target_depth)

    for lineno in range(1, len(raw_lines) + 1):
        raw_line = raw_lines[lineno - 1]
        if is_ps1:
            line = active_lines[lineno - 1]
            if here_end is not None:
                if raw_line.startswith(here_end):
                    here_end = None
                continue
            stripped_r = line.rstrip()
            if stripped_r.endswith('@"') or stripped_r.endswith("@'"):
                here_end = stripped_r[-1] + "@"
        else:
            if heredoc_delim is not None:
                candidate = raw_line.lstrip("\t").rstrip("\r\n") if heredoc_strip_tabs else raw_line.rstrip("\r\n")
                if candidate == heredoc_delim:
                    heredoc_delim = None
                    heredoc_strip_tabs = False
                continue
            line = _strip_hash_config_comments(raw_line, ext=".sh")
            hm = _SH_HEREDOC_OPEN_RE.search(line)
            if hm:
                heredoc_strip_tabs = bool(hm.group(1))
                heredoc_delim = hm.group(3)

        if not line.strip():
            continue

        matched_name: Optional[str] = None
        if is_ps1:
            fm = _PS1_FUNC_RE.match(line)
            if fm:
                matched_name = fm.group(1)
        else:
            fm = _SH_FUNC_KW_RE.match(line)
            if fm:
                matched_name = fm.group(1)
            else:
                pm = _SH_FUNC_PAREN_RE.match(line)
                if pm and pm.group(1) not in _SH_CONTROL_KWS:
                    matched_name = pm.group(1)

        if matched_name is not None:
            pending = (matched_name, lineno, raw_line.strip()[:120], 0)

        depth_before = brace_depth
        opens, closes, min_after_open = _scan_shell_ps_braces(line, is_ps1=is_ps1)
        brace_depth = max(0, brace_depth + opens - closes)

        if pending is not None:
            p_name, p_start, p_sig, p_wait = pending
            if opens > 0:
                pending = None
                if min_after_open is not None and (depth_before + min_after_open) <= depth_before and brace_depth <= depth_before:
                    spans.append(
                        SymbolSpan(
                            name=p_name,
                            bare_name=p_name,
                            qualified_name=p_name,
                            kind="function",
                            start_line=p_start,
                            end_line=lineno,
                            parent_scope="",
                            signature=p_sig,
                        )
                    )
                else:
                    func_stack.append((p_name, p_start, p_sig, depth_before))
            else:
                if p_wait >= 6:
                    pending = None
                else:
                    pending = (p_name, p_start, p_sig, p_wait + 1)

        while func_stack and brace_depth <= func_stack[-1][3]:
            f_name, f_start, f_sig, _ = func_stack.pop()
            spans.append(
                SymbolSpan(
                    name=f_name,
                    bare_name=f_name,
                    qualified_name=f_name,
                    kind="function",
                    start_line=f_start,
                    end_line=lineno,
                    parent_scope="",
                    signature=f_sig,
                )
            )

    spans.sort(key=lambda sp: (sp.start_line, sp.end_line))
    return spans


_SQL_CREATE_RE = re.compile(
    r"^\s*CREATE\s+"
    r"(?:OR\s+REPLACE\s+)?"
    r"(?:(?:GLOBAL\s+|LOCAL\s+)?TEMP(?:ORARY)?\s+|UNIQUE\s+|VIRTUAL\s+|MATERIALIZED\s+)?"
    r"(TABLE|VIEW|FUNCTION|PROCEDURE|TRIGGER|INDEX)\s+"
    r"(?:IF\s+NOT\s+EXISTS\s+)?"
    r"([`\"'\[]?[A-Za-z_][A-Za-z0-9_$]*[`\"'\]]?(?:\s*\.\s*[`\"'\[]?[A-Za-z_][A-Za-z0-9_$]*[`\"'\]]?)?)",
    re.IGNORECASE,
)
_SQL_GO_RE = re.compile(r"^\s*GO\s*$", re.IGNORECASE)
_SQL_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _clean_sql_identifier(raw_ident: str) -> Tuple[str, str, str]:
    """Return `(qualified_name, bare_name, parent_scope)` for a SQL identifier."""
    parts = [p.strip().strip("`\"'[]") for p in raw_ident.split(".") if p.strip()]
    if not parts:
        clean = raw_ident.strip()
        return clean, clean, ""
    if len(parts) == 1:
        return parts[0], parts[0], ""
    return ".".join(parts), parts[-1], ".".join(parts[:-1])


def _parse_sql_symbols(content: str) -> List[SymbolSpan]:
    """Parse SQL `CREATE ... (TABLE|VIEW|FUNCTION|PROCEDURE|TRIGGER|INDEX)` spans (`kind='sql_object'`)."""
    raw_lines = content.splitlines()
    if not raw_lines:
        return []
    active_lines = _strip_sql_comments(content).splitlines()
    if len(active_lines) < len(raw_lines):
        active_lines.extend([""] * (len(raw_lines) - len(active_lines)))

    spans: List[SymbolSpan] = []
    cur: Optional[Tuple[str, str, str, int, str]] = None  # (qual, bare, parent, start_line, sig)
    cur_last_nonempty = 0
    paren_depth = 0
    block_depth = 0
    in_single = False
    dollar_tag: Optional[str] = None

    def _close_cur(end_line: int) -> None:
        nonlocal cur, paren_depth, block_depth, in_single, dollar_tag
        if cur is None:
            return
        q_name, b_name, p_scope, s_line, sig = cur
        spans.append(
            SymbolSpan(
                name=q_name,
                bare_name=b_name,
                qualified_name=q_name,
                kind="sql_object",
                start_line=s_line,
                end_line=max(s_line, end_line),
                parent_scope=p_scope,
                signature=sig,
            )
        )
        cur = None
        paren_depth = 0
        block_depth = 0
        in_single = False
        dollar_tag = None

    for lineno in range(1, len(raw_lines) + 1):
        line = active_lines[lineno - 1]
        raw_line = raw_lines[lineno - 1]
        stripped = line.strip()
        if not stripped:
            continue

        if cur is not None and not in_single and dollar_tag is None and paren_depth == 0 and block_depth == 0:
            if _SQL_GO_RE.match(stripped):
                _close_cur(cur_last_nonempty)
                continue
            if _SQL_CREATE_RE.match(line):
                _close_cur(cur_last_nonempty)

        if cur is None:
            cm = _SQL_CREATE_RE.match(line)
            if not cm:
                continue
            q_name, b_name, p_scope = _clean_sql_identifier(cm.group(2))
            cur = (q_name, b_name, p_scope, lineno, raw_line.strip()[:120])
            cur_last_nonempty = lineno
        else:
            cur_last_nonempty = lineno

        # Scan active line for quotes, dollar-quotes, parens, BEGIN/CASE/END, and terminating `;`
        i = 0
        n = len(line)
        closed_here = False
        while i < n:
            if dollar_tag is not None:
                if line.startswith(dollar_tag, i):
                    i += len(dollar_tag)
                    dollar_tag = None
                else:
                    i += 1
                continue
            ch = line[i]
            if in_single:
                if ch == "'":
                    if i + 1 < n and line[i + 1] == "'":
                        i += 2
                        continue
                    in_single = False
                i += 1
                continue
            if ch == "'":
                in_single = True
                i += 1
                continue
            if ch == "$":
                dm = _SQL_DOLLAR_TAG_RE.match(line, i)
                if dm:
                    dollar_tag = dm.group(0)
                    i += len(dollar_tag)
                    continue
            if ch == "(":
                paren_depth += 1
                i += 1
                continue
            if ch == ")":
                paren_depth = max(0, paren_depth - 1)
                i += 1
                continue
            if ch == ";" and paren_depth == 0 and block_depth == 0:
                _close_cur(lineno)
                closed_here = True
                break
            if ch.isalpha() or ch == "_":
                wm = _SQL_WORD_RE.match(line, i)
                if wm:
                    word_u = wm.group(0).upper()
                    nxt_pos = wm.end()
                    if word_u in ("BEGIN", "CASE"):
                        # Avoid `BEGIN TRANSACTION` / `BEGIN WORK`
                        rest_u = line[nxt_pos:].lstrip().upper()
                        if word_u == "BEGIN" and (
                            rest_u.startswith("TRANSACTION") or rest_u.startswith("WORK")
                        ):
                            pass
                        else:
                            block_depth += 1
                    elif word_u == "END":
                        # Avoid decrementing on `END IF` / `END LOOP` unless matched by BEGIN/CASE
                        rest_u = line[nxt_pos:].lstrip().upper()
                        if not (rest_u.startswith("IF") or rest_u.startswith("LOOP")):
                            block_depth = max(0, block_depth - 1)
                    i = nxt_pos
                    continue
            i += 1
        if closed_here:
            continue

    if cur is not None:
        _close_cur(cur_last_nonempty)
    return spans


def parse_code_symbols(
    content: str,
    ext: str = "",
    prestripped_active: Optional[str] = None,
) -> List[SymbolSpan]:
    """Parse all module/class/method/function/section/config/SQL spans across the full file without line limits."""
    ext_low = ext.lower()
    if ext_low == ".py":
        return _parse_python_symbols(content, prestripped_active=prestripped_active)
    if ext_low in BRACE_EXTS:
        return _parse_brace_symbols(content, is_html=False, prestripped_active=prestripped_active)
    if ext_low in (".html", ".htm"):
        # HTML's strip_comment_lines only strips <!--...-->, whereas script symbol parsing
        # masks non-<script> lines before stripping JS comments; ignore prestripped_active.
        return _parse_brace_symbols(content, is_html=True)
    if ext_low in (".rb", ""):
        return _parse_ruby_symbols(content, prestripped_active=prestripped_active)
    if ext_low in (".md", ".mdc"):
        return _parse_markdown_heading_spans(content)
    if ext_low == ".json":
        return _parse_json_top_keys(content)
    if ext_low in (".yaml", ".yml", ".toml"):
        return _parse_yaml_toml_top_keys(content, ext=ext_low)
    if ext_low in (".ps1", ".sh"):
        return _parse_shell_ps_symbols(content, ext=ext_low)
    if ext_low == ".sql":
        return _parse_sql_symbols(content)
    return []


_STRUCTURED_SCOPE_KINDS = frozenset({"section", "config_key"})


def _extract_raw_structured_label(sp: SymbolSpan) -> str:
    """Extract raw heading/config label from SymbolSpan.signature without leading Markdown `#` or TOML `[...]`."""
    sig = (sp.signature or "").strip()
    if sp.kind == "section":
        m = _MD_HEADING_RE.match(sig)
        if m:
            return re.sub(r"[ \t]+#+[ \t]*$", "", m.group(2).strip()).strip()
        return sig.lstrip("#").strip()
    if sp.kind == "config_key":
        if sig.startswith("[[") and sig.endswith("]]"):
            return sig[2:-2].strip()
        if sig.startswith("[") and sig.endswith("]"):
            return sig[1:-1].strip()
        return sp.name
    return sp.name


def _normalize_raw_scope_label(label: str) -> str:
    """Case-insensitive label normalization preserving numbering, stripping `#`/TOML brackets/extra whitespace."""
    s = label.strip()
    s = re.sub(r"^#{1,6}[ \t]+", "", s)
    s = re.sub(r"[ \t]+#+[ \t]*$", "", s)
    if s.startswith("[[") and s.endswith("]]"):
        s = s[2:-2].strip()
    elif s.startswith("[") and s.endswith("]"):
        s = s[1:-1].strip()
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _normalize_clean_scope_label(label: str) -> str:
    """Case-insensitive normalized label stripping `#`, TOML brackets, leading emoji/numbering, and backticks/asterisks."""
    s = _normalize_raw_scope_label(label)
    s = _clean_markdown_heading_title(s)
    s = re.sub(r"[`*]+", "", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _match_structured_scope_spans_indexed(
    structured_indexed: List[Tuple[int, SymbolSpan]],
    scope_symbol: str,
) -> List[Tuple[int, SymbolSpan]]:
    """Match `section`/`config_key` spans by exact, normalized-exact, or normalized containment."""
    s_raw = scope_symbol.strip()
    if not s_raw or not structured_indexed:
        return []

    # Tier 1: exact case-sensitive match
    hits = [
        (idx, sp)
        for idx, sp in structured_indexed
        if sp.name == s_raw
        or sp.qualified_name == s_raw
        or _extract_raw_structured_label(sp) == s_raw
    ]
    if hits:
        return hits

    # Tier 2: case-insensitive raw label exact match (preserves numbering)
    raw_t = _normalize_raw_scope_label(s_raw)
    if raw_t:
        hits = [
            (idx, sp)
            for idx, sp in structured_indexed
            if raw_t
            in (
                _normalize_raw_scope_label(sp.name),
                _normalize_raw_scope_label(sp.qualified_name),
                _normalize_raw_scope_label(_extract_raw_structured_label(sp)),
            )
        ]
        if hits:
            return hits

    # Tier 3: case-insensitive clean label exact match (strips emoji/numbering)
    clean_t = _normalize_clean_scope_label(s_raw)
    if clean_t:
        hits = [
            (idx, sp)
            for idx, sp in structured_indexed
            if clean_t
            in (
                _normalize_clean_scope_label(sp.name),
                _normalize_clean_scope_label(sp.qualified_name),
                _normalize_clean_scope_label(_extract_raw_structured_label(sp)),
            )
        ]
        if hits:
            return hits

    # Tier 4: normalized containment match (avoid duplicating child sections on parent match)
    if ">" in s_raw:
        segs = [_normalize_clean_scope_label(seg) for seg in s_raw.split(">") if seg.strip()]
        if segs and len(segs[-1]) >= 2:
            leaf = segs[-1]
            ancestors = [seg for seg in segs[:-1] if seg]
            hits = []
            for idx, sp in structured_indexed:
                own_clean = _normalize_clean_scope_label(sp.name)
                own_raw_clean = _normalize_clean_scope_label(_extract_raw_structured_label(sp))
                qual_clean = _normalize_clean_scope_label(sp.qualified_name)
                if (leaf in own_clean or leaf in own_raw_clean) and all(a in qual_clean for a in ancestors):
                    hits.append((idx, sp))
            if hits:
                return hits
        return []

    hits = []
    for idx, sp in structured_indexed:
        own_raw = _normalize_raw_scope_label(sp.name)
        sig_raw = _normalize_raw_scope_label(_extract_raw_structured_label(sp))
        own_clean = _normalize_clean_scope_label(sp.name)
        sig_clean = _normalize_clean_scope_label(_extract_raw_structured_label(sp))
        if (
            (len(clean_t) >= 2 and (clean_t in own_clean or clean_t in sig_clean))
            or (len(raw_t) >= 2 and (raw_t in own_raw or raw_t in sig_raw))
        ):
            hits.append((idx, sp))
    return hits


def _match_structured_scope_spans(spans: List[SymbolSpan], scope_symbol: str) -> List[SymbolSpan]:
    """Convenience wrapper matching structured (`section`/`config_key`) spans."""
    indexed = [(i, sp) for i, sp in enumerate(spans) if sp.kind in _STRUCTURED_SCOPE_KINDS]
    return [sp for _, sp in _match_structured_scope_spans_indexed(indexed, scope_symbol)]


def _match_scope_spans(spans: List[SymbolSpan], scope_symbol: str) -> List[SymbolSpan]:
    """Return SymbolSpans matching `scope_symbol` (exact/qualified for code; exact + normalized containment for section/config_key)."""
    target_bare = normalize_bare_symbol(scope_symbol)
    merged: Dict[int, SymbolSpan] = {}
    structured_indexed: List[Tuple[int, SymbolSpan]] = []
    for i, sp in enumerate(spans):
        if sp.kind in _STRUCTURED_SCOPE_KINDS:
            structured_indexed.append((i, sp))
            continue
        if (
            sp.bare_name == target_bare
            or sp.name == scope_symbol
            or sp.qualified_name == scope_symbol
            or sp.qualified_name.endswith(f"#{target_bare}")
            or sp.qualified_name.endswith(f".{target_bare}")
            or sp.qualified_name.endswith(f"::{target_bare}")
        ):
            merged[i] = sp

    if structured_indexed:
        for i, sp in _match_structured_scope_spans_indexed(structured_indexed, scope_symbol):
            merged[i] = sp

    return [merged[i] for i in sorted(merged)]


def extract_scope_blocks_with_lines(
    content: str,
    scope_symbol: str,
    ext: str = "",
    preparsed_spans: Optional[List[SymbolSpan]] = None,
    preparsed_lines: Optional[List[str]] = None,
    matched_spans: Optional[List[SymbolSpan]] = None,
) -> List[Tuple[str, int]]:
    """Extract `(block_code, start_line_1based)` pairs matching `scope_symbol` using full-file symbol spans."""
    if matched_spans is not None:
        resolved_spans = matched_spans
    else:
        spans = preparsed_spans if preparsed_spans is not None else parse_code_symbols(content, ext=ext)
        resolved_spans = _match_scope_spans(spans, scope_symbol)
    if not resolved_spans:
        return []
    lines = preparsed_lines if preparsed_lines is not None else content.splitlines()
    blocks: List[Tuple[str, int]] = []
    for sp in resolved_spans:
        s_idx = max(0, sp.start_line - 1)
        e_idx = min(len(lines), sp.end_line)
        blocks.append(("\n".join(lines[s_idx:e_idx]), s_idx + 1))
    return blocks


def extract_scope_blocks(
    content: str,
    scope_symbol: str,
    ext: str = "",
    preparsed_spans: Optional[List[SymbolSpan]] = None,
    preparsed_lines: Optional[List[str]] = None,
    matched_spans: Optional[List[SymbolSpan]] = None,
) -> List[str]:
    """Extract active-code or raw blocks matching `scope_symbol` using full-file symbol spans."""
    return [
        blk for blk, _ in extract_scope_blocks_with_lines(
            content,
            scope_symbol,
            ext=ext,
            preparsed_spans=preparsed_spans,
            preparsed_lines=preparsed_lines,
            matched_spans=matched_spans,
        )
    ]


def resolve_enclosing_spans(
    content: str,
    line_numbers: List[int],
    ext: str = "",
    preparsed_spans: Optional[List[SymbolSpan]] = None,
) -> List[SymbolSpan]:
    """Return enclosing SymbolSpans ordered from innermost (methods/functions/sections/keys) to outermost."""
    if not content or not line_numbers:
        return []
    spans = preparsed_spans if preparsed_spans is not None else parse_code_symbols(content, ext=ext)
    hit_map: Dict[Tuple[str, int, int], SymbolSpan] = {}
    for ln in line_numbers:
        for sp in spans:
            if sp.start_line <= ln <= sp.end_line:
                hit_map[(sp.qualified_name, sp.start_line, sp.end_line)] = sp

    def sort_key(sp: SymbolSpan):
        is_callable = 0 if sp.kind in ("method", "function", "section", "config_key", "sql_object") else 1
        span_len = sp.end_line - sp.start_line
        return (is_callable, span_len, sp.start_line)

    return sorted(hit_map.values(), key=sort_key)


# ==============================================================================
# 4. Exact Identifier Matching & Synaptic Propagation Helpers
# ==============================================================================

def anchor_matches_symbol(anchor: str, target_sym: str) -> bool:
    """Strict identifier equality (or qualified Class#method suffix equality), zero substring false positives."""
    if not anchor or not target_sym:
        return False
    a_clean = anchor.strip()
    t_clean = target_sym.strip()
    if a_clean == t_clean:
        return True
    a_bare = normalize_bare_symbol(a_clean)
    t_bare = normalize_bare_symbol(t_clean)
    if a_bare != t_bare:
        return False
    if ("#" in a_clean or "." in a_clean) and ("#" in t_clean or "." in t_clean):
        a_qual = re.split(r"[#.]", a_clean)[0].replace("self", "").strip(":")
        t_qual = re.split(r"[#.]", t_clean)[0].replace("self", "").strip(":")
        if a_qual and t_qual and not (a_qual.endswith(t_qual) or t_qual.endswith(a_qual)):
            return False
    return True


def compile_symbol_boundary_regex(sym: str) -> re.Pattern:
    bare = normalize_bare_symbol(sym)
    return re.compile(rf"(?<![A-Za-z0-9_@$:]){re.escape(bare)}(?![A-Za-z0-9_?!=])")


_ANCHOR_TOKEN_RE = re.compile(r"[A-Za-z0-9_@$:?!=]+")
_ANCHOR_LEFT_BOUNDARY = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@$:"
)
_ANCHOR_RIGHT_BOUNDARY = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_?!="
)


def _match_symbol_boundary_fast(text: str, bare: str) -> bool:
    """Exact C-level str.find equivalent of compile_symbol_boundary_regex(bare).search(text)."""
    if not bare:
        return bool(compile_symbol_boundary_regex(bare).search(text))
    blen = len(bare)
    tlen = len(text)
    start = 0
    left_b = _ANCHOR_LEFT_BOUNDARY
    right_b = _ANCHOR_RIGHT_BOUNDARY
    while True:
        idx = text.find(bare, start)
        if idx < 0:
            return False
        if (idx == 0 or text[idx - 1] not in left_b) and (
            idx + blen == tlen or text[idx + blen] not in right_b
        ):
            return True
        start = idx + 1


def find_outgoing_synaptic_edges(
    data: dict,
    active_neuron_ids: Set[str],
    touched_symbols: Optional[Set[str]] = None,
) -> List[dict]:
    """Traverse 1-hop directed `synaptic_edges` from activated primary neurons."""
    edges = data.get("synaptic_edges", [])
    if not isinstance(edges, list):
        return []
    results = []
    touched_bares = {normalize_bare_symbol(s) for s in (touched_symbols or set()) if s}
    for edge in edges:
        src = edge.get("from")
        dst = edge.get("to")
        if src not in active_neuron_ids or dst in active_neuron_ids:
            continue
        base_weight = float(edge.get("weight", 0.5))
        trig_syms = edge.get("trigger_symbols", [])
        trig_hit = [
            ts for ts in trig_syms
            if normalize_bare_symbol(ts) in touched_bares
        ]
        eff_weight = base_weight
        if trig_syms and touched_bares and not trig_hit:
            eff_weight = round(base_weight * 0.75, 3)
        if eff_weight >= 0.25:
            item = dict(edge)
            item["effective_weight"] = eff_weight
            item["matched_triggers"] = trig_hit
            results.append(item)
    results.sort(key=lambda e: (-e["effective_weight"], e.get("to", "")))
    return results


def _match_rel_path_to_neuron_file(rel_path: str, pattern: str) -> bool:
    """Match a workspace-relative dirty/changed file path against a neuron's owned/source file entry."""
    rel = (rel_path or "").replace("\\", "/").strip().lstrip("./")
    raw_pat = (pattern or "").replace("\\", "/").strip().lstrip("./")
    if not rel or not raw_pat:
        return False
    is_dir_pat = raw_pat.endswith("/")
    pat = raw_pat.rstrip("/")
    if not pat:
        return False
    if rel == pat:
        return True
    if rel.startswith(pat + "/"):
        return True
    if not is_dir_pat and "/" in pat and ("/" + rel).endswith("/" + pat):
        return True
    # Mother-repo dual-mirror mapping (`tools/<x>.py` <-> `installer/payload/skills/three-tier-memory/scripts/<x>.py`)
    mirror_prefix = "installer/payload/skills/three-tier-memory/scripts/"
    if pat.startswith(mirror_prefix):
        script_name = pat[len(mirror_prefix):]
        if "/" not in script_name and rel == f"tools/{script_name}":
            return True
    elif pat.startswith("tools/"):
        script_name = pat[len("tools/"):]
        if "/" not in script_name and rel == f"{mirror_prefix}{script_name}":
            return True
    return False


def _is_ignored_sensitized_path(rel_path: str) -> bool:
    rel = (rel_path or "").replace("\\", "/").strip().lstrip("./")
    if not rel:
        return True
    padded = f"/{rel}/"
    if "/.memory_cache/" in padded or "/__pycache__/" in padded or "/.git/" in padded:
        return True
    if rel.endswith((".pyc", ".pyo", ".tmp")):
        return True
    return False


def detect_unsealed_sensitized_neurons(
    project_root: str,
    graph: Optional[dict] = None,
) -> Dict[str, List[str]]:
    """
    Pure-local zero-blocking (`stdin=DEVNULL, timeout=2.5`, fail-open `{}`) probe extracting:
      1. Uncommitted dirty files via `git status --porcelain -uall` (excluding `.memory_cache/`, `__pycache__/`);
      2. Unsealed committed files in `seal_sha..HEAD` relative to `PROJECT_HANDOVER.md`'s latest commit.
    Maps changed relative paths against `graph["neurons"]` (`owned_files` / `source_files` + prefix match)
    into `{neuron_id: [changed_rel_paths]}`.
    """
    try:
        root = os.path.abspath(os.path.expanduser(project_root or DEFAULT_ROOT))
        if not os.path.isdir(root):
            return {}
        if graph is None:
            n_path = os.path.join(root, NEURONS_REL_PATH)
            if not os.path.isfile(n_path):
                return {}
            with open(n_path, "r", encoding="utf-8", errors="replace") as f:
                graph = json.load(f)
        if not isinstance(graph, dict):
            return {}
        neurons = graph.get("neurons", {})
        if not isinstance(neurons, dict) or not neurons:
            return {}

        changed_files: List[str] = []
        seen_files: Set[str] = set()

        def _record_path(raw_p: str) -> None:
            p = (raw_p or "").strip().strip('"').replace("\\", "/").lstrip("./")
            if p and not _is_ignored_sensitized_path(p) and p not in seen_files:
                seen_files.add(p)
                changed_files.append(p)

        st_proc = subprocess.run(
            ["git", "status", "--porcelain", "-uall"],
            cwd=root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2.5,
        )
        if st_proc.returncode != 0:
            return {}

        for raw_ln in st_proc.stdout.splitlines():
            if len(raw_ln) < 4:
                continue
            path_part = raw_ln[3:].strip()
            if " -> " in path_part:
                path_part = path_part.split(" -> ", 1)[1].strip()
            _record_path(path_part)

        handover_path = os.path.join(root, "PROJECT_HANDOVER.md")
        if os.path.isfile(handover_path):
            seal_proc = subprocess.run(
                ["git", "log", "-n", "1", "--format=%H", "--", "PROJECT_HANDOVER.md"],
                cwd=root,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2.5,
            )
            seal_sha = seal_proc.stdout.strip() if seal_proc.returncode == 0 else ""
            if seal_sha:
                diff_proc = subprocess.run(
                    ["git", "diff", "--name-only", f"{seal_sha}..HEAD"],
                    cwd=root,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=2.5,
                )
                if diff_proc.returncode == 0:
                    for d_ln in diff_proc.stdout.splitlines():
                        _record_path(d_ln)

        if not changed_files:
            return {}

        sensitized: Dict[str, List[str]] = {}
        for nid, ninfo in neurons.items():
            if not isinstance(ninfo, dict):
                continue
            patterns = list(ninfo.get("owned_files") or []) + list(ninfo.get("source_files") or [])
            if not patterns:
                continue
            matched_rels: List[str] = []
            for rel_f in changed_files:
                if any(_match_rel_path_to_neuron_file(rel_f, str(pat)) for pat in patterns):
                    matched_rels.append(rel_f)
            if matched_rels:
                sensitized[str(nid)] = matched_rels
        return sensitized
    except Exception:
        return {}


def find_sensitized_incoming_synaptic_edges(
    graph: dict,
    active_neuron_ids: Iterable[str],
    sensitized_neurons: Dict[str, List[str]],
    touched_symbols: Optional[Iterable[str]] = None,
) -> List[dict]:
    """
    Find incoming `synaptic_edges` where `from_id in sensitized_neurons`,
    `to_id in active_neuron_ids`, and `from_id not in active_neuron_ids`.
    Attaches `sensitized_files` (up to 3) and sorts descending by weight.
    """
    if not isinstance(graph, dict) or not sensitized_neurons:
        return []
    edges = graph.get("synaptic_edges", [])
    if not isinstance(edges, list):
        return []
    active_set = {str(x) for x in (active_neuron_ids or []) if x}
    if not active_set:
        return []
    touched_bares = {normalize_bare_symbol(s) for s in (touched_symbols or []) if s}

    results: List[dict] = []
    for edge in edges:
        if not isinstance(edge, dict):
            continue
        src = edge.get("from")
        dst = edge.get("to")
        if (
            not src
            or not dst
            or src not in sensitized_neurons
            or not sensitized_neurons.get(src)
            or dst not in active_set
            or src in active_set
        ):
            continue
        base_weight = float(edge.get("weight", 0.5))
        trig_syms = edge.get("trigger_symbols", [])
        trig_hit = [
            ts for ts in trig_syms
            if normalize_bare_symbol(ts) in touched_bares
        ]
        eff_weight = round(min(0.99, base_weight + (0.05 if trig_hit else 0.0)), 3)
        if eff_weight > 0.0:
            item = dict(edge)
            item["effective_weight"] = eff_weight
            item["matched_triggers"] = trig_hit
            item["sensitized_files"] = list(sensitized_neurons.get(src, []))[:3]
            results.append(item)

    results.sort(
        key=lambda e: (
            -float(e.get("effective_weight", 0.0)),
            -float(e.get("weight", 0.0)),
            str(e.get("from", "")),
            str(e.get("to", "")),
        )
    )
    return results


# ==============================================================================
# 5. Graph Validation Engine (--validate)
# ==============================================================================


class FileAnalysisCache:
    """File-level lazy analysis cache shared across validate_graph and cmd_preflight."""

    def __init__(self, repo_root: str, staged: bool = False) -> None:
        self.repo_root = repo_root
        self.staged = staged
        self._raw: Dict[str, Optional[str]] = {}
        self._raw_lines: Dict[str, List[str]] = {}
        self._active: Dict[str, Optional[str]] = {}
        self._active_lines: Dict[str, List[str]] = {}
        self._spans: Dict[str, List[SymbolSpan]] = {}
        self._span_index: Dict[
            str,
            Tuple[
                Dict[str, List[Tuple[int, SymbolSpan]]],
                Dict[str, List[Tuple[int, SymbolSpan]]],
                List[Tuple[int, SymbolSpan]],
            ],
        ] = {}
        self._scope_text: Dict[Tuple[str, str], Optional[str]] = {}
        self._tokens: Dict[str, Set[str]] = {}
        self._masked_info: Dict[str, Tuple[str, List[str]]] = {}
        self._regex_cache: Dict[Tuple[str, int], re.Pattern] = {}

    @staticmethod
    def _norm_key(rel_file: str) -> str:
        return rel_file.replace("\\", "/")

    def get_raw(self, rel_file: str) -> Optional[str]:
        key = self._norm_key(rel_file)
        if key not in self._raw:
            self._raw[key] = read_repo_file(self.repo_root, key, staged=self.staged)
        return self._raw[key]

    def get_raw_lines(self, rel_file: str) -> List[str]:
        key = self._norm_key(rel_file)
        if key not in self._raw_lines:
            raw = self.get_raw(key)
            self._raw_lines[key] = (raw or "").splitlines()
        return self._raw_lines[key]

    def get_active(self, rel_file: str) -> Optional[str]:
        key = self._norm_key(rel_file)
        if key not in self._active:
            raw = self.get_raw(key)
            if raw is None:
                self._active[key] = None
            else:
                _, ext = os.path.splitext(key)
                self._active[key] = strip_comment_lines(raw, ext=ext)
        return self._active[key]

    def get_active_lines(self, rel_file: str) -> List[str]:
        key = self._norm_key(rel_file)
        if key not in self._active_lines:
            act = self.get_active(key)
            self._active_lines[key] = act.splitlines() if act else []
        return self._active_lines[key]

    def get_spans(self, rel_file: str) -> List[SymbolSpan]:
        key = self._norm_key(rel_file)
        if key not in self._spans:
            raw = self.get_raw(key)
            if raw is None:
                self._spans[key] = []
            else:
                _, ext = os.path.splitext(key)
                ext_low = ext.lower()
                if ext_low in (".py", ".rb", "") or ext_low in BRACE_EXTS:
                    act = self.get_active(key)
                    self._spans[key] = parse_code_symbols(
                        raw, ext=ext, prestripped_active=act
                    )
                else:
                    self._spans[key] = parse_code_symbols(raw, ext=ext)
        return self._spans[key]

    def _get_span_index(
        self, key: str
    ) -> Tuple[
        Dict[str, List[Tuple[int, SymbolSpan]]],
        Dict[str, List[Tuple[int, SymbolSpan]]],
        List[Tuple[int, SymbolSpan]],
    ]:
        idx_triple = self._span_index.get(key)
        if idx_triple is not None:
            return idx_triple
        spans = self.get_spans(key)
        by_bare: Dict[str, List[Tuple[int, SymbolSpan]]] = {}
        by_exact: Dict[str, List[Tuple[int, SymbolSpan]]] = {}
        structured_indexed: List[Tuple[int, SymbolSpan]] = []
        for i, sp in enumerate(spans):
            entry = (i, sp)
            if sp.kind in _STRUCTURED_SCOPE_KINDS:
                structured_indexed.append(entry)
                continue
            bare_keys = {sp.bare_name}
            q = sp.qualified_name
            if "#" in q:
                bare_keys.add(q.rsplit("#", 1)[1])
            if "." in q:
                bare_keys.add(q.rsplit(".", 1)[1])
            if "::" in q:
                lhs, rhs = q.rsplit("::", 1)
                bare_keys.add(rhs)
                if lhs.endswith(":"):
                    bare_keys.add(":" + rhs)
            for bk in bare_keys:
                by_bare.setdefault(bk, []).append(entry)

            exact_keys = {sp.name, q}
            for ek in exact_keys:
                by_exact.setdefault(ek, []).append(entry)

        idx_triple = (by_bare, by_exact, structured_indexed)
        self._span_index[key] = idx_triple
        return idx_triple

    def match_scope_spans(self, rel_file: str, scope_name: str) -> List[SymbolSpan]:
        key = self._norm_key(rel_file)
        by_bare, by_exact, structured_indexed = self._get_span_index(key)
        target_bare = normalize_bare_symbol(scope_name)
        hits_bare = by_bare.get(target_bare)
        hits_exact = by_exact.get(scope_name)
        hits_struct = (
            _match_structured_scope_spans_indexed(structured_indexed, scope_name)
            if structured_indexed
            else []
        )
        if not hits_bare and not hits_exact and not hits_struct:
            return []
        if not hits_struct:
            if hits_bare and not hits_exact:
                return [sp for _, sp in hits_bare]
            if hits_exact and not hits_bare:
                return [sp for _, sp in hits_exact]
            if (
                len(hits_bare) == 1
                and len(hits_exact) == 1
                and hits_bare[0][0] == hits_exact[0][0]
            ):
                return [hits_bare[0][1]]
        elif not hits_bare and not hits_exact:
            return [sp for _, sp in hits_struct]
        merged: Dict[int, SymbolSpan] = {}
        for i, sp in (hits_bare or ()):
            merged[i] = sp
        for i, sp in (hits_exact or ()):
            merged[i] = sp
        for i, sp in hits_struct:
            merged[i] = sp
        return [merged[i] for i in sorted(merged)]

    def get_scope_text(self, rel_file: str, scope_name: str) -> Optional[str]:
        key = self._norm_key(rel_file)
        s_key = (key, scope_name)
        if s_key not in self._scope_text:
            active = self.get_active(key)
            if active is None:
                self._scope_text[s_key] = None
            else:
                matched = self.match_scope_spans(key, scope_name)
                if not matched:
                    self._scope_text[s_key] = ""
                else:
                    _, ext = os.path.splitext(key)
                    active_lines = self.get_active_lines(key)
                    blocks = extract_scope_blocks(
                        active,
                        scope_name,
                        ext=ext,
                        preparsed_spans=self._spans.get(key),
                        preparsed_lines=active_lines,
                        matched_spans=matched,
                    )
                    self._scope_text[s_key] = "\n\n".join(blocks)
        return self._scope_text[s_key]

    def get_tokens(self, rel_file: str) -> Set[str]:
        key = self._norm_key(rel_file)
        if key not in self._tokens:
            active = self.get_active(key)
            self._tokens[key] = (
                set(_ANCHOR_TOKEN_RE.findall(active)) if active else set()
            )
        return self._tokens[key]

    def get_masked_info(
        self,
        rel_file: str,
        mask_fn: Optional[Callable[..., str]] = None,
    ) -> Tuple[str, List[str]]:
        key = self._norm_key(rel_file)
        if key not in self._masked_info:
            act = self.get_active(key)
            if act is None:
                self._masked_info[key] = ("", [])
            else:
                _, ext = os.path.splitext(key)
                fn = (
                    mask_fn
                    if mask_fn is not None
                    else _mask_string_literals_preserve_lines
                )
                masked_txt = fn(act, ext=ext) or ""
                raw_lines = self.get_raw_lines(key)
                scan_lines = masked_txt.split("\n") if raw_lines else []
                if len(scan_lines) < len(raw_lines):
                    scan_lines.extend([""] * (len(raw_lines) - len(scan_lines)))
                self._masked_info[key] = (masked_txt, scan_lines)
        return self._masked_info[key]

    def compile_regex(self, pattern: str, flags: int = re.MULTILINE) -> re.Pattern:
        r_key = (pattern, flags)
        compiled = self._regex_cache.get(r_key)
        if compiled is None:
            compiled = re.compile(pattern, flags)
            self._regex_cache[r_key] = compiled
        return compiled


def validate_graph(
    project_root: str,
    data: dict,
    staged: bool = False,
    quiet: bool = False,
    exit_on_error: bool = True,
    file_cache: Optional[FileAnalysisCache] = None,
) -> Tuple[List[str], List[str], int]:
    """Validate Schema v3.0 whitelist, source files, anchor symbols, scoped guards, and synaptic_edges."""
    errors: List[str] = []
    warnings: List[str] = []

    unknown_root = set(data.keys()) - ALLOWED_ROOT_KEYS
    if unknown_root:
        errors.append(f"[ROOT] 存在未知顶层 Schema 字段: {sorted(unknown_root)}")

    precommit_run_tests = data.get("precommit_run_tests")
    if precommit_run_tests is not None and not isinstance(precommit_run_tests, bool):
        errors.append("[ROOT] `precommit_run_tests` 必须为布尔值 (bool)")

    asset_hygiene_guards = data.get("asset_hygiene_guards")
    if asset_hygiene_guards is not None:
        if not isinstance(asset_hygiene_guards, list):
            errors.append("[ROOT] `asset_hygiene_guards` 必须为数组 (list)")
        else:
            for ah_idx, ah_item in enumerate(asset_hygiene_guards):
                if not isinstance(ah_item, dict):
                    errors.append(f"[ROOT] `asset_hygiene_guards[{ah_idx}]` 必须为对象 (dict)")
                else:
                    ah_file = ah_item.get("file")
                    if not isinstance(ah_file, str) or not ah_file.strip():
                        errors.append(f"[ROOT] `asset_hygiene_guards[{ah_idx}]` 缺少非空字符串 `file`")

    artifact_guard_count = _validate_artifact_guards_schema(
        "[ROOT]", data.get("artifact_guards"), errors
    )

    def _validate_test_entry(owner: str, field: str, val) -> None:
        if val is None:
            return
        if isinstance(val, str):
            if not val.strip():
                errors.append(f"{owner} `{field}` 字符串不能为空")
            return
        if isinstance(val, dict):
            cmd_val = val.get("cmd") if "cmd" in val else val.get("command")
            if not isinstance(cmd_val, str) or not cmd_val.strip():
                errors.append(f"{owner} `{field}` 字典缺少非空 `cmd`/`command`")
            for t_key in ("timeout", "timeout_sec"):
                if t_key in val and val[t_key] is not None:
                    t_val = val[t_key]
                    if not isinstance(t_val, (int, float)) or isinstance(t_val, bool) or t_val <= 0:
                        errors.append(f"{owner} `{field}.{t_key}` 必须为正数")
            if "run_on_precommit" in val and val["run_on_precommit"] is not None:
                if not isinstance(val["run_on_precommit"], bool):
                    errors.append(f"{owner} `{field}.run_on_precommit` 必须为布尔值 (bool)")
            if "cwd" in val and val["cwd"] is not None and not isinstance(val["cwd"], str):
                errors.append(f"{owner} `{field}.cwd` 必须为字符串")
            return
        if isinstance(val, list):
            for idx, item in enumerate(val):
                if isinstance(item, str):
                    if not item.strip():
                        errors.append(f"{owner} `{field}[{idx}]` 不能为空字符串")
                elif isinstance(item, dict):
                    _validate_test_entry(owner, f"{field}[{idx}]", item)
                else:
                    errors.append(f"{owner} `{field}[{idx}]` 必须为字符串或命令字典")
            return
        errors.append(f"{owner} `{field}` 类型非法: 期望 str / list / dict")

    def _validate_test_archetype(owner: str, val) -> None:
        if val is None:
            return
        if isinstance(val, str):
            return
        if isinstance(val, list):
            for idx, item in enumerate(val):
                if not isinstance(item, str) or not item.strip():
                    errors.append(f"{owner} `test_archetype[{idx}]` 必须为非空字符串")
            return
        errors.append(f"{owner} `test_archetype` 必须为字符串或字符串数组")

    test_registry = data.get("test_registry")
    if test_registry is not None:
        if not isinstance(test_registry, dict):
            errors.append("[ROOT] `test_registry` 必须为字典 (dict)")
        else:
            for arch_name, arch_entry in test_registry.items():
                if not isinstance(arch_name, str) or not arch_name.strip():
                    errors.append("[ROOT] `test_registry` 键名必须为非空字符串")
                    continue
                _validate_test_entry("[ROOT]", f"test_registry[{arch_name!r}]", arch_entry)

    neurons = data.get("neurons", {})
    if not isinstance(neurons, dict) or not neurons:
        errors.append("[ROOT] 神经元字典 `neurons` 为空或格式非法！")
        return errors, warnings, 0

    cache = (
        file_cache
        if file_cache is not None
        else FileAnalysisCache(project_root, staged=staged)
    )
    guard_count = 0

    def _get_masked_info(rel_file: str) -> Tuple[str, List[str]]:
        return cache.get_masked_info(
            rel_file, mask_fn=_mask_string_literals_preserve_lines
        )

    for nid, ninfo in neurons.items():
        unknown_n = set(ninfo.keys()) - ALLOWED_NEURON_KEYS
        if unknown_n:
            errors.append(f"[{nid}] 存在未知神经元字段 (疑似 Schema 分裂): {sorted(unknown_n)}")

        if "test_commands" in ninfo:
            _validate_test_entry(f"[{nid}]", "test_commands", ninfo.get("test_commands"))
        if "test_archetype" in ninfo:
            _validate_test_archetype(f"[{nid}]", ninfo.get("test_archetype"))
        if "artifact_guards" in ninfo:
            artifact_guard_count += _validate_artifact_guards_schema(
                f"[{nid}]", ninfo.get("artifact_guards"), errors
            )

        src_files = ninfo.get("source_files", [])
        if not src_files:
            errors.append(f"[{nid}] 未配置关联源码文件 `source_files`！")
            continue

        existing_source_files: List[str] = []
        for sf in src_files:
            raw_txt = cache.get_raw(sf)
            if raw_txt is None:
                errors.append(f"[{nid}] 关联源码文件不存在: {sf}")
            else:
                existing_source_files.append(sf)

        for sym in ninfo.get("anchor_symbols", []):
            bare = normalize_bare_symbol(sym)
            found = bool(bare) and any(
                bare in cache.get_tokens(sf) for sf in existing_source_files
            )
            if not found:
                for sf in existing_source_files:
                    act_txt = cache.get_active(sf)
                    if act_txt and (
                        _match_symbol_boundary_fast(act_txt, bare) or sym in act_txt
                    ):
                        found = True
                        break
                    _, sf_ext = os.path.splitext(sf)
                    if sf_ext.lower() in STRUCTURED_DOC_EXTS and cache.match_scope_spans(sf, sym):
                        found = True
                        break
            if not found:
                warnings.append(f"[{nid}] 锚点符号 `{sym}` 在有效代码 ({', '.join(src_files)}) 中均未检索到")

        links = ninfo.get("synaptic_links", [])
        if not links:
            errors.append(f"[{nid}] 没有任何 `synaptic_links` 定义")

        for s_idx, s in enumerate(links):
            unknown_s = set(s.keys()) - ALLOWED_SYNAPSE_KEYS
            if unknown_s:
                errors.append(f"[{nid}] 突触 #{s_idx + 1} 存在未知字段: {sorted(unknown_s)}")
            if "test_commands" in s:
                _validate_test_entry(f"[{nid}] 突触 #{s_idx + 1}", "test_commands", s.get("test_commands"))
            if "test_archetype" in s:
                _validate_test_archetype(f"[{nid}] 突触 #{s_idx + 1}", s.get("test_archetype"))
            if "guard_exemption" in s and s.get("guard_exemption") is not None:
                if not isinstance(s.get("guard_exemption"), str):
                    errors.append(f"[{nid}] 突触 #{s_idx + 1} `guard_exemption` 必须为字符串")

            guards = s.get("code_guards", [])
            if not guards:
                warnings.append(f"[{nid}] 突触 '{s.get('domain_archetype')}' 未配置任何 code_guards 物理守卫")

            for g in guards:
                guard_count += 1
                unknown_g = set(g.keys()) - ALLOWED_GUARD_KEYS
                if unknown_g:
                    g_label = g.get("description") or g.get("reason") or g.get("file", "?")
                    errors.append(f"[{nid}] 守卫 '{g_label}' 存在未知字段: {sorted(unknown_g)}")
                    continue

                g_file = g.get("file")
                g_pat = g.get("pattern")
                g_forbid = g.get("forbidden_pattern")
                g_forbids = g.get("forbidden_patterns")
                g_max_matches = g.get("max_matches")
                g_mbg = g.get("must_be_guarded_by")
                g_asc = g.get("anti_short_circuit")
                g_scope = g.get("scope")
                g_desc = g.get("description") or g.get("reason") or g_pat or g_forbid or g_file or "?"

                has_forbids_key = "forbidden_patterns" in g and g_forbids is not None
                has_mbg_key = "must_be_guarded_by" in g and g_mbg is not None
                has_asc_key = "anti_short_circuit" in g and g_asc is not None
                has_max_key = "max_matches" in g and g_max_matches is not None

                if (
                    not isinstance(g_file, str)
                    or not g_file.strip()
                    or (
                        not g_pat
                        and not g_forbid
                        and not has_forbids_key
                        and not has_mbg_key
                        and not has_asc_key
                    )
                ):
                    errors.append(
                        f"[{nid}] 守卫 '{g_desc}' 缺少 `file` 或 "
                        f"`pattern`/`forbidden_pattern`/`forbidden_patterns`/`must_be_guarded_by`/`anti_short_circuit`"
                    )
                    continue

                forbids_list: List[str] = []
                if has_forbids_key:
                    if (
                        not isinstance(g_forbids, list)
                        or not g_forbids
                        or any(not isinstance(fp, str) or not fp for fp in g_forbids)
                    ):
                        errors.append(f"[{nid}] 守卫 '{g_desc}' 的 `forbidden_patterns` 必须为非空字符串数组")
                    else:
                        forbids_list = g_forbids

                valid_max_matches: Optional[int] = None
                if has_max_key:
                    if not isinstance(g_max_matches, int) or isinstance(g_max_matches, bool) or g_max_matches < 0:
                        errors.append(f"[{nid}] 守卫 '{g_desc}' 的 `max_matches` 必须为非负整数")
                    elif not isinstance(g_pat, str) or not g_pat:
                        errors.append(f"[{nid}] 守卫 '{g_desc}' 配置了 `max_matches` 但缺少 `pattern`")
                    else:
                        valid_max_matches = g_max_matches

                mbg_spec: Optional[Tuple[str, str, int, int]] = None
                if has_mbg_key:
                    if not isinstance(g_mbg, dict):
                        errors.append(f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by` 必须为对象 (dict)")
                    else:
                        unknown_mbg = set(g_mbg.keys()) - ALLOWED_MUST_BE_GUARDED_KEYS
                        mbg_ok = True
                        if unknown_mbg:
                            errors.append(
                                f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by` 存在未知字段: {sorted(unknown_mbg)}"
                            )
                            mbg_ok = False
                        mbg_target = g_mbg.get("target_pattern")
                        mbg_guard = g_mbg.get("guard_pattern")
                        if not isinstance(mbg_target, str) or not mbg_target:
                            errors.append(
                                f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by.target_pattern` 必须为非空字符串"
                            )
                            mbg_ok = False
                        if not isinstance(mbg_guard, str) or not mbg_guard:
                            errors.append(
                                f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by.guard_pattern` 必须为非空字符串"
                            )
                            mbg_ok = False
                        raw_win = g_mbg.get("window_lines")
                        if raw_win is not None and (
                            not isinstance(raw_win, int) or isinstance(raw_win, bool) or raw_win < 0
                        ):
                            errors.append(
                                f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by.window_lines` 必须为非负整数"
                            )
                            mbg_ok = False
                        raw_before = g_mbg.get("before_lines")
                        if raw_before is not None:
                            if not isinstance(raw_before, int) or isinstance(raw_before, bool) or raw_before < 0:
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by.before_lines` 必须为非负整数"
                                )
                                mbg_ok = False
                            else:
                                before_lines = raw_before
                        else:
                            before_lines = (
                                raw_win
                                if (isinstance(raw_win, int) and not isinstance(raw_win, bool) and raw_win >= 0)
                                else 12
                            )
                        raw_after = g_mbg.get("after_lines")
                        if raw_after is not None:
                            if not isinstance(raw_after, int) or isinstance(raw_after, bool) or raw_after < 0:
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' 的 `must_be_guarded_by.after_lines` 必须为非负整数"
                                )
                                mbg_ok = False
                            else:
                                after_lines = raw_after
                        else:
                            after_lines = 2
                        if mbg_ok:
                            mbg_spec = (mbg_target, mbg_guard, before_lines, after_lines)

                asc_spec: Optional[
                    Tuple[str, re.Pattern, re.Pattern, Optional[List[re.Pattern]], Optional[int]]
                ] = None
                if has_asc_key:
                    if not isinstance(g_asc, dict) or not g_asc:
                        errors.append(
                            f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit` 必须为非空对象 (dict)"
                        )
                    else:
                        unknown_asc = set(g_asc.keys()) - ALLOWED_ANTI_SHORT_CIRCUIT_KEYS
                        asc_ok = True
                        if unknown_asc:
                            errors.append(
                                f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit` 存在未知字段: {sorted(unknown_asc)}"
                            )
                            asc_ok = False

                        asc_anchor_raw = g_asc.get("anchor_pattern")
                        asc_anchor_re: Optional[re.Pattern] = None
                        if not isinstance(asc_anchor_raw, str) or not asc_anchor_raw.strip():
                            errors.append(
                                f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.anchor_pattern` 必须为非空字符串"
                            )
                            asc_ok = False
                        else:
                            try:
                                asc_anchor_re = cache.compile_regex(asc_anchor_raw, 0)
                            except re.error as re_err:
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.anchor_pattern` 正则错误: {re_err}"
                                )
                                asc_ok = False

                        asc_jump_re: Optional[re.Pattern] = None
                        if "jump_pattern" in g_asc:
                            raw_jump = g_asc.get("jump_pattern")
                            if not isinstance(raw_jump, str) or not raw_jump.strip():
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.jump_pattern` 必须为非空字符串"
                                )
                                asc_ok = False
                            else:
                                try:
                                    asc_jump_re = cache.compile_regex(raw_jump, 0)
                                except re.error as re_err:
                                    errors.append(
                                        f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.jump_pattern` 正则错误: {re_err}"
                                    )
                                    asc_ok = False
                        else:
                            asc_jump_re = cache.compile_regex(
                                DEFAULT_ANTI_SHORT_CIRCUIT_JUMP_PATTERN, 0
                            )

                        asc_allowed_res: Optional[List[re.Pattern]] = None
                        if "allowed_jump_patterns" in g_asc:
                            raw_allowed = g_asc.get("allowed_jump_patterns")
                            if not isinstance(raw_allowed, list):
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.allowed_jump_patterns` 必须为数组 (list)"
                                )
                                asc_ok = False
                            else:
                                compiled_allowed: List[re.Pattern] = []
                                allowed_ok = True
                                for ap_idx, ap in enumerate(raw_allowed):
                                    if not isinstance(ap, str) or not ap.strip():
                                        errors.append(
                                            f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.allowed_jump_patterns[{ap_idx}]` 必须为非空字符串"
                                        )
                                        asc_ok = False
                                        allowed_ok = False
                                    else:
                                        try:
                                            compiled_allowed.append(
                                                cache.compile_regex(ap, re.MULTILINE)
                                            )
                                        except re.error as re_err:
                                            errors.append(
                                                f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.allowed_jump_patterns[{ap_idx}]` 正则错误: {re_err}"
                                            )
                                            asc_ok = False
                                            allowed_ok = False
                                if allowed_ok:
                                    asc_allowed_res = compiled_allowed

                        asc_max_jumps: Optional[int] = None
                        if "max_jumps_before" in g_asc:
                            raw_max_j = g_asc.get("max_jumps_before")
                            if (
                                not isinstance(raw_max_j, int)
                                or isinstance(raw_max_j, bool)
                                or raw_max_j < 0
                            ):
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' 的 `anti_short_circuit.max_jumps_before` 必须为非负整数"
                                )
                                asc_ok = False
                            else:
                                asc_max_jumps = raw_max_j

                        if asc_ok and asc_anchor_re is not None and asc_jump_re is not None:
                            asc_spec = (
                                asc_anchor_raw,
                                asc_anchor_re,
                                asc_jump_re,
                                asc_allowed_res,
                                asc_max_jumps,
                            )

                act_txt = cache.get_active(g_file)
                if act_txt is None:
                    errors.append(f"[{nid}] 守卫目标文件不存在: {g_file}")
                    continue

                target_txt = act_txt
                if g_scope:
                    target_txt = cache.get_scope_text(g_file, g_scope) or ""
                    if not target_txt:
                        errors.append(
                            f"[{nid}] 守卫 '{g_desc}' 指定的作用域 `{g_scope}` 在 `{g_file}` 全文件中未找到！"
                        )
                        continue

                scope_note = f" (作用域 `{g_scope}`)" if g_scope else ""
                try:
                    if valid_max_matches is not None:
                        matches = list(
                            cache.compile_regex(g_pat, re.MULTILINE).finditer(target_txt)
                        )
                        if valid_max_matches == 0:
                            if len(matches) > 0:
                                errors.append(
                                    f"[{nid}] 触发禁用回归模式 (max_matches=0): '{g_desc}' "
                                    f"(模式 `{g_pat}` 在 `{g_file}`{scope_note} 中出现 {len(matches)} 次，上限为 0！)"
                                )
                        else:
                            if len(matches) == 0:
                                errors.append(
                                    f"[{nid}] 物理防线被击穿: '{g_desc}' "
                                    f"(模式 `{g_pat}` 在 `{g_file}`{scope_note} 有效代码中未匹配！)"
                                )
                            elif len(matches) > valid_max_matches:
                                errors.append(
                                    f"[{nid}] 物理防线匹配超限 (max_matches={valid_max_matches}): '{g_desc}' "
                                    f"(模式 `{g_pat}` 在 `{g_file}`{scope_note} 中出现 {len(matches)} 次，超过上限 {valid_max_matches}！)"
                                )
                    elif g_pat and not has_max_key:
                        if not cache.compile_regex(g_pat, re.MULTILINE).search(target_txt):
                            errors.append(
                                f"[{nid}] 物理防线被击穿: '{g_desc}' (模式 `{g_pat}` 在 `{g_file}`{scope_note} 有效代码中未匹配！)"
                            )

                    if g_forbid and cache.compile_regex(g_forbid, re.MULTILINE).search(target_txt):
                        errors.append(
                            f"[{nid}] 触发禁用回归模式: '{g_desc}' (禁用模式 `{g_forbid}` 出现在 `{g_file}`{scope_note} 中！)"
                        )

                    for fp in forbids_list:
                        if cache.compile_regex(fp, re.MULTILINE).search(target_txt):
                            errors.append(
                                f"[{nid}] 触发禁用回归模式: '{g_desc}' (禁用模式 `{fp}` 出现在 `{g_file}`{scope_note} 中！)"
                            )

                    if mbg_spec is not None:
                        mbg_target, mbg_guard, before_lines, after_lines = mbg_spec
                        target_re = cache.compile_regex(mbg_target, 0)
                        guard_re = cache.compile_regex(mbg_guard, re.MULTILINE)
                        lines = (
                            target_txt.splitlines()
                            if g_scope
                            else cache.get_active_lines(g_file)
                        )
                        for line_idx, line_txt in enumerate(lines):
                            if target_re.search(line_txt):
                                lo = max(0, line_idx - before_lines)
                                hi = min(len(lines), line_idx + after_lines + 1)
                                window_text = "\n".join(lines[lo:hi])
                                if not guard_re.search(window_text):
                                    errors.append(
                                        f"[{nid}] 触发无护栏敏感调用: '{g_desc}' "
                                        f"(目标 `{mbg_target}` 在 `{g_file}`{scope_note} 片段第 {line_idx + 1} 行缺乏守卫 "
                                        f"`{mbg_guard}`，窗口 [-{before_lines}, +{after_lines}]！)"
                                    )

                    if asc_spec is not None:
                        asc_anchor_raw, asc_anchor_re, asc_jump_re, asc_allowed_res, asc_max_jumps = asc_spec
                        _, scan_lines = _get_masked_info(g_file)
                        raw_lines = cache.get_raw_lines(g_file)

                        if g_scope:
                            block_ranges = [
                                (max(0, sp.start_line - 1), min(len(raw_lines), sp.end_line))
                                for sp in cache.match_scope_spans(g_file, g_scope)
                            ]
                        else:
                            block_ranges = [(0, len(raw_lines))]

                        for s_idx, e_idx in block_ranges:
                            block_start_line = s_idx + 1
                            orig_lines = raw_lines[s_idx:e_idx]
                            blk_scan_lines = scan_lines[s_idx:e_idx]

                            anchor_idx: Optional[int] = None
                            for idx, s_line in enumerate(blk_scan_lines):
                                if asc_anchor_re.search(s_line):
                                    anchor_idx = idx
                                    break

                            if anchor_idx is None:
                                errors.append(
                                    f"[{nid}] 守卫 '{g_desc}' (`anti_short_circuit`) 缺失锚点 `anchor_pattern` "
                                    f"(`{asc_anchor_raw}`) 于 `{g_file}`{scope_note}！"
                                )
                                continue

                            jump_count = 0
                            for i in range(anchor_idx):
                                if not asc_jump_re.search(blk_scan_lines[i]):
                                    continue
                                jump_count += 1
                                real_line = block_start_line + i
                                orig_line = orig_lines[i].strip()

                                if asc_allowed_res is not None:
                                    win_start = max(0, i - 1)
                                    win_end = min(len(orig_lines), i + 2)
                                    win_text = "\n".join(orig_lines[win_start:win_end])
                                    line_offset = sum(
                                        len(orig_lines[k]) + 1 for k in range(win_start, i)
                                    )
                                    line_end = line_offset + len(orig_lines[i])

                                    is_allowed = False
                                    for allowed_re in asc_allowed_res:
                                        for m in allowed_re.finditer(win_text):
                                            if m.start() < line_end and m.end() > line_offset:
                                                is_allowed = True
                                                break
                                        if is_allowed:
                                            break

                                    if not is_allowed:
                                        errors.append(
                                            f"[{nid}] 未授权前置短路 (Unauthorized Early Short-Circuit): '{g_desc}' "
                                            f"在 `{g_file}`:L{real_line}{scope_note} 出现未授权跳转 `{orig_line}` "
                                            f"(位于锚点 `{asc_anchor_raw}` 之前，未匹配 `allowed_jump_patterns`)"
                                        )

                            if asc_max_jumps is not None and jump_count > asc_max_jumps:
                                errors.append(
                                    f"[{nid}] 前置短路跳转次数超限 (`anti_short_circuit`): '{g_desc}' "
                                    f"在 `{g_file}`{scope_note} 锚点 `{asc_anchor_raw}` 之前出现 {jump_count} 次跳转，"
                                    f"超过上限 `max_jumps_before={asc_max_jumps}`！"
                                )
                except re.error as re_err:
                    errors.append(f"[{nid}] 守卫 '{g_desc}' 正则表达式语法错误: {re_err}")

    synaptic_edges = data.get("synaptic_edges", [])
    if synaptic_edges is not None:
        if not isinstance(synaptic_edges, list):
            errors.append("[ROOT] `synaptic_edges` 必须为数组 (list)")
        else:
            for e_idx, edge in enumerate(synaptic_edges, 1):
                if not isinstance(edge, dict):
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 必须为对象")
                    continue
                bad_ekeys = set(edge.keys()) - ALLOWED_EDGE_KEYS
                if bad_ekeys:
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 存在未知字段: {sorted(bad_ekeys)}")
                src = edge.get("from")
                dst = edge.get("to")
                w = edge.get("weight")
                contract = edge.get("shared_contract")
                if src not in neurons:
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 源神经元不存在: `{src}`")
                if dst not in neurons:
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 目标神经元不存在: `{dst}`")
                if src and dst and src == dst:
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 自环突触边非法: `{src}` -> `{dst}`")
                if not isinstance(w, (int, float)) or not (0.0 < float(w) <= 1.0):
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 耦合权重 `weight` 必须处于 (0.0, 1.0]: 当前 `{w}`")
                if not contract or not isinstance(contract, str):
                    errors.append(f"[SYNAPTIC_EDGE #{e_idx}] 缺少非空 `shared_contract` 状态契约描述")
                if "test_commands" in edge:
                    _validate_test_entry(f"[SYNAPTIC_EDGE #{e_idx}]", "test_commands", edge.get("test_commands"))
                if "test_archetype" in edge:
                    _validate_test_archetype(f"[SYNAPTIC_EDGE #{e_idx}]", edge.get("test_archetype"))

    edge_cnt = len(synaptic_edges) if isinstance(synaptic_edges, list) else 0
    if not quiet:
        print("\n" + "=" * 76)
        print("🔍 [Neuron Audit v3.0] 正在校验 PROJECT_NEURONS.json 拓扑图谱、全域作用域与物理守卫...")
        print("=" * 76)
        for w in warnings:
            print(f"⚠️  {w}")
        for e in errors:
            print(f"❌ {e}")
        print("\n" + "-" * 76)
        if not errors:
            edge_str = f", {edge_cnt} 条跨中枢有向突触" if edge_cnt else ""
            art_str = f", {artifact_guard_count} 道产出物守卫" if artifact_guard_count else ""
            print(
                f"✅ 图谱校验通过！({len(neurons)} 大中枢{edge_str}, {guard_count} 道物理守卫{art_str} | "
                f"0 致命错误, {len(warnings)} 个警告)"
            )
        else:
            print(f"❌ 图谱校验发现 {len(errors)} 个致命错误与 {len(warnings)} 个警告，请立即修复！")
            print("=" * 76 + "\n")
            if exit_on_error:
                sys.exit(1)
            return errors, warnings, guard_count
        print("=" * 76 + "\n")

    return errors, warnings, guard_count


# ==============================================================================
# 6. CLI Commands: --list, --inspect, --touch, --preflight
# ==============================================================================

def cmd_list(data: dict):
    neurons = data.get("neurons", {})
    edges = data.get("synaptic_edges", [])
    total_syn = sum(len(n.get("synaptic_links", [])) for n in neurons.values())
    total_guards = sum(
        len(s.get("code_guards", []))
        for n in neurons.values()
        for s in n.get("synaptic_links", [])
    )
    print("\n" + "=" * 76)
    print(
        f"🧠 {data.get('title', 'Project Neuron Graph')} (v{data.get('version', '3.0')} | "
        f"{len(neurons)} 大中枢 | {total_syn} 领域突触 | {len(edges)} 跨核有向边 | {total_guards} 物理守卫)"
    )
    print("=" * 76)
    for nid, ninfo in neurons.items():
        synapses = ninfo.get("synaptic_links", [])
        rules = {r for s in synapses for r in s.get("associated_rules", [])}
        out_edges = [e["to"] for e in edges if e.get("from") == nid]
        print(f"\n🔹 [{nid}] {ninfo.get('name')}")
        print(f"   📂 关联源码: {', '.join(ninfo.get('source_files', []))}")
        print(f"   🔗 关键锚点: {', '.join(ninfo.get('anchor_symbols', [])[:6])}")
        print(f"   🌐 内部突触: {len(synapses)} 个领域对象 | 锁定规则 ({len(rules)}): {', '.join(sorted(rules)[:10])}")
        if out_edges:
            print(f"   ⚡ 下游传导: -> {', '.join(out_edges)}")
    print("\n" + "-" * 76)
    print("💡 提示: 使用 `--touch <FILE:LINE|SYMBOL>` 推演精准靶心与 1 跳突触扩散半径")
    print("=" * 76 + "\n")


def cmd_inspect(data: dict, query: str):
    neurons = data.get("neurons", {})
    edges = data.get("synaptic_edges", [])
    q_up = query.strip().upper()
    q_low = query.strip().lower()

    matches = []
    for nid, ninfo in neurons.items():
        if q_up in nid.upper() or q_low in ninfo.get("name", "").lower() or q_low in ninfo.get("description", "").lower():
            matches.append((nid, ninfo))
            continue
        if any(q_low in sym.lower() for sym in ninfo.get("anchor_symbols", [])):
            matches.append((nid, ninfo))
            continue
        for s in ninfo.get("synaptic_links", []):
            if any(q_up == r.upper() or q_up in r.upper() for r in s.get("associated_rules", [])):
                matches.append((nid, ninfo))
                break
            if q_low in s.get("domain_archetype", "").lower():
                matches.append((nid, ninfo))
                break

    if not matches:
        print(f"\n[INFO] 未找到与 '{query}' 相关的神经元。尝试输入如 'CORE', 'Rule 1' 等关键词。\n")
        return

    print("\n" + "=" * 80)
    print(f"🔍 神经元深度拓扑诊断: 命中 {len(matches)} 个中枢 (Query: '{query}')")
    print("=" * 80)
    for nid, ninfo in matches:
        print(f"\n🧠 【{nid}】 - {ninfo.get('name')}")
        print(f"   📝 职责描述: {ninfo.get('description')}")
        print(f"   📂 核心源码: {', '.join(ninfo.get('source_files', []))}")
        print(f"   ⚓ 关键锚点: {', '.join(ninfo.get('anchor_symbols', []))}")
        out_edges = [e for e in edges if e.get("from") == nid]
        if out_edges:
            print("   ⚡ 跨中枢有向突触传导 (Outgoing Synaptic Edges):")
            for e in out_edges:
                print(f"      ➔ [{e['to']}] (weight={e['weight']}) 契约: {e['shared_contract']}")
        print("\n   🛡️  领域突触与物理不变量约束:")
        for idx, s in enumerate(ninfo.get("synaptic_links", []), 1):
            rules = ", ".join(s.get("associated_rules", []))
            print(f"      [{idx}] 🏛️  {s.get('domain_archetype')} (关联: {rules})")
            for inv in s.get("invariants", []):
                print(f"          🛡️  {inv}")
            for guard in s.get("code_guards", []):
                scope_tag = f" [scope: {guard['scope']}]" if guard.get("scope") else ""
                print(f"          🔒  守卫: {guard.get('description')} (`{guard.get('file')}`{scope_tag})")
        print("-" * 80)
    print("=" * 80 + "\n")


def cmd_touch(project_root: str, data: dict, touch_target: str):
    target_file: Optional[str] = None
    target_line: Optional[int] = None
    target_sym: Optional[str] = touch_target.strip()
    enclosing_spans: List[SymbolSpan] = []

    if ":" in touch_target and not touch_target.startswith("::"):
        parts = touch_target.rsplit(":", 1)
        if parts[1].isdigit():
            target_file = parts[0].replace("\\", "/")
            target_line = int(parts[1])
            target_sym = None
            content = read_repo_file(project_root, target_file, staged=False)
            if content is not None:
                _, ext = os.path.splitext(target_file)
                enclosing_spans = resolve_enclosing_spans(content, [target_line], ext=ext)
                if enclosing_spans:
                    target_sym = enclosing_spans[0].bare_name
    elif touch_target.lower().endswith(TOUCH_FILE_EXTS):
        target_file = touch_target.replace("\\", "/")
        target_sym = None

    print("\n" + "=" * 80)
    print(f"🎯 神经脉络感知探针 v3.0: 触碰目标 '{touch_target}'")
    if enclosing_spans:
        primary_sp = enclosing_spans[0]
        span_len = primary_sp.end_line - primary_sp.start_line + 1
        print(
            f"   📍 全域语法定位: `{primary_sp.qualified_name}` "
            f"[L{primary_sp.start_line}..L{primary_sp.end_line}, 跨度 {span_len} 行]"
        )
        if len(enclosing_spans) > 1:
            outer = " -> ".join(f"{s.bare_name}(L{s.start_line}..L{s.end_line})" for s in enclosing_spans[1:])
            print(f"   📦 外层宿主作用域: {outer}")
    elif target_sym:
        print(f"   📍 目标符号标识: `{target_sym}`")
    print("=" * 80)

    neurons = data.get("neurons", {})
    file_fanout: Dict[str, int] = {}
    for ninfo in neurons.values():
        for sf in ninfo.get("source_files", []):
            file_fanout[sf] = file_fanout.get(sf, 0) + 1

    candidate_syms = [sp.bare_name for sp in enclosing_spans if sp.kind in ("method", "function")]
    if target_sym and target_sym not in candidate_syms:
        candidate_syms.insert(0, target_sym)

    activated: List[Tuple[str, dict, List[str]]] = []
    guard_scoped_secondary: List[Tuple[str, dict, List[str]]] = []

    if candidate_syms:
        for nid, ninfo in neurons.items():
            src_files = ninfo.get("source_files", [])
            if target_file and not any(target_file.endswith(sf) or sf.endswith(target_file) for sf in src_files):
                continue
            anchor_reasons: List[str] = []
            guard_reasons: List[str] = []
            for sym in candidate_syms:
                for anc in ninfo.get("anchor_symbols", []):
                    if anchor_matches_symbol(anc, sym):
                        anchor_reasons.append(f"anchor:{anc}")
                for syn in ninfo.get("synaptic_links", []):
                    for g in syn.get("code_guards", []):
                        if g.get("scope") and anchor_matches_symbol(g["scope"], sym):
                            guard_reasons.append(f"guard_scope:{g['scope']}")
            if anchor_reasons:
                activated.append((nid, ninfo, sorted(set(anchor_reasons + guard_reasons))))
            elif guard_reasons:
                guard_scoped_secondary.append((nid, ninfo, sorted(set(guard_reasons))))
        if not activated and guard_scoped_secondary:
            activated = guard_scoped_secondary
            guard_scoped_secondary = []

    if not activated and target_file:
        dedicated = []
        shared = []
        for nid, ninfo in neurons.items():
            for sf in ninfo.get("source_files", []):
                if target_file.endswith(sf) or sf.endswith(target_file):
                    if file_fanout.get(sf, 1) <= 2:
                        dedicated.append((nid, ninfo, [f"dedicated_file:{sf}"]))
                    else:
                        shared.append((nid, ninfo, [f"shared_monolith:{sf}"]))
                    break
        if dedicated:
            activated = dedicated
        elif not candidate_syms and shared:
            print(
                f"\n⚠️  [侧抑制拦截提示] `{target_file}` 为跨 {len(shared)} 个神经元共享的巨石文件！"
                f"\n   请指定行号 (`{target_file}:LINE`) 或具体函数名以获取外科手术级精准唤醒："
            )
            for nid, ninfo, _ in shared:
                print(f"   • [{nid}] {ninfo.get('name')}")
            print("=" * 80 + "\n")
            return

    if not activated:
        print("\n🟢 [静默区] 该位置未直接命中高危神经元锚点（侧抑制已屏蔽无关共享文件扇出）。\n")
        return

    active_ids = {nid for nid, _, _ in activated}
    suppressed_cnt = len(neurons) - len(active_ids)
    print(f"\n⚡ 靶心激活中枢: {len(activated)}/{len(neurons)} 个 (侧抑制已静默 {suppressed_cnt} 个无关中枢)")

    touched_set = set(candidate_syms)
    for nid, ninfo, reasons in activated:
        print(f"\n🔥 【{nid}】 {ninfo.get('name')}")
        print(f"   🎯 命中依据: {', '.join(reasons[:6])}")

        direct_synapses = []
        sibling_synapses = []
        for s in ninfo.get("synaptic_links", []):
            is_direct = False
            if not touched_set:
                is_direct = True
            else:
                for g in s.get("code_guards", []):
                    if g.get("scope") and any(anchor_matches_symbol(g["scope"], ts) for ts in touched_set):
                        is_direct = True
                        break
                if not is_direct:
                    blob = " ".join(s.get("invariants", [])) + " " + s.get("domain_archetype", "")
                    if any(compile_symbol_boundary_regex(ts).search(blob) for ts in touched_set):
                        is_direct = True
            if is_direct:
                direct_synapses.append(s)
            else:
                sibling_synapses.append(s)

        if not direct_synapses:
            direct_synapses = ninfo.get("synaptic_links", [])
            sibling_synapses = []

        print(f"\n   🛡️  【直接靶标防线 ({len(direct_synapses)} 组核心突触)】:")
        for s in direct_synapses:
            r_str = ", ".join(s.get("associated_rules", []))
            print(f"      💥 {s.get('domain_archetype')} [{r_str}]")
            for inv in s.get("invariants", []):
                print(f"         ✅ {inv}")

        if sibling_synapses:
            sib_summary = "; ".join(
                f"{s.get('domain_archetype', '').split('(')[0].strip()} ({'/'.join(s.get('associated_rules', []))})"
                for s in sibling_synapses
            )
            print(f"\n   📎 【同中枢邻近防线摘要 ({len(sibling_synapses)} 组)】: {sib_summary}")

    out_edges = find_outgoing_synaptic_edges(data, active_ids, touched_set)
    if out_edges:
        print(f"\n🔗 【1 跳跨中枢有向突触电位预警 (Spreading Activation · {len(out_edges)} 条)】:")
        for e in out_edges[:5]:
            dst_name = neurons.get(e["to"], {}).get("name", e["to"])
            rules_note = f" | 关联: {', '.join(e.get('associated_rules', []))}" if e.get("associated_rules") else ""
            print(
                f"   ⚡ [{e['from']}] ➔ [{e['to']}] (w={e['effective_weight']:.2f}){rules_note}\n"
                f"      ↳ 共享契约 ({dst_name}): {e.get('shared_contract')}"
            )
    print("=" * 80 + "\n")


def parse_unified_zero_diff(diff_text: str):
    changed_files: Set[str] = set()
    changed_lines: Dict[str, List[int]] = {}
    changed_code: Dict[str, List[str]] = {}
    cur_file: Optional[str] = None

    hunk_re = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip().strip('"')
            changed_files.add(cur_file)
            changed_lines.setdefault(cur_file, [])
            changed_code.setdefault(cur_file, [])
        elif line.startswith("+++ /dev/null"):
            cur_file = None
        elif cur_file and line.startswith("@@ "):
            m = hunk_re.match(line)
            if m:
                start = int(m.group(1))
                count = int(m.group(2)) if m.group(2) is not None else 1
                if count <= 0:
                    changed_lines[cur_file].append(max(1, start))
                else:
                    changed_lines[cur_file].extend(range(start, start + min(count, 400)))
        elif cur_file and (line.startswith("+") or line.startswith("-")) and not line.startswith(("+++", "---")):
            if not re.match(r"^[+-]\s*(?:#|//)", line):
                changed_code[cur_file].append(line[1:])

    return changed_files, changed_lines, {k: "\n".join(v) for k, v in changed_code.items()}


# ==============================================================================
# 7. Selective Test Runner (--preflight --run-tests / --run-tests)
# ==============================================================================

def _normalize_test_spec(entry, source: str) -> List[dict]:
    specs: List[dict] = []
    if entry is None:
        return specs
    if isinstance(entry, str):
        s = entry.strip()
        if s:
            specs.append({
                "cmd": s,
                "timeout": None,
                "cwd": None,
                "source": source,
                "run_on_precommit": None,
            })
    elif isinstance(entry, dict):
        cmd_val = entry.get("cmd") if "cmd" in entry else entry.get("command")
        if isinstance(cmd_val, str) and cmd_val.strip():
            raw_timeout = entry.get("timeout")
            if raw_timeout is None:
                raw_timeout = entry.get("timeout_sec")
            raw_rop = entry.get("run_on_precommit")
            rop = raw_rop if isinstance(raw_rop, bool) else None
            specs.append({
                "cmd": cmd_val.strip(),
                "timeout": raw_timeout,
                "cwd": entry.get("cwd"),
                "source": source,
                "run_on_precommit": rop,
            })
    elif isinstance(entry, list):
        for item in entry:
            specs.extend(_normalize_test_spec(item, source))
    return specs


def _resolve_archetype_specs(
    arch_val,
    registry: dict,
    project_root: str,
    source: str,
) -> Tuple[List[dict], List[str]]:
    specs: List[dict] = []
    skipped: List[str] = []
    if arch_val is None:
        return specs, skipped
    names = [arch_val] if isinstance(arch_val, str) else (list(arch_val) if isinstance(arch_val, list) else [])
    for raw_name in names:
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        name = raw_name.strip()
        if isinstance(registry, dict) and name in registry:
            specs.extend(_normalize_test_spec(registry[name], f"{source}:archetype({name})"))
            continue
        norm_rel = name.replace("\\", "/")
        candidate_path = os.path.join(project_root, norm_rel)
        if os.path.isfile(candidate_path) and norm_rel.lower().endswith((".py", ".rb")):
            if norm_rel.lower().endswith(".py"):
                specs.append({
                    "cmd": f'{{python}} "{norm_rel}"',
                    "timeout": None,
                    "cwd": None,
                    "source": f"{source}:file({norm_rel})",
                    "run_on_precommit": None,
                })
            else:
                specs.append({
                    "cmd": f'ruby "{norm_rel}"',
                    "timeout": None,
                    "cwd": None,
                    "source": f"{source}:file({norm_rel})",
                    "run_on_precommit": None,
                })
            continue
        skipped.append(name)
    return specs, skipped


def _collect_tests_from_nodes(
    nodes: List[Tuple[str, dict]],
    data: dict,
    project_root: str,
    precommit_only: bool = False,
    precommit_run_all: bool = False,
) -> Tuple[List[dict], List[str]]:
    registry = data.get("test_registry") or {}
    raw_specs: List[dict] = []
    skipped_raw: List[str] = []

    for label, node in nodes:
        if not isinstance(node, dict):
            continue
        raw_specs.extend(_normalize_test_spec(node.get("test_commands"), label))
        arch_specs, arch_skipped = _resolve_archetype_specs(
            node.get("test_archetype"), registry, project_root, label
        )
        raw_specs.extend(arch_specs)
        skipped_raw.extend(arch_skipped)

    deduped_specs: List[dict] = []
    seen_keys: Set[Tuple[str, Optional[str]]] = set()
    for sp in raw_specs:
        if precommit_only:
            rop = sp.get("run_on_precommit")
            if not (rop is True or (precommit_run_all and rop is not False)):
                continue
        cmd_key = _render_test_command(sp["cmd"])
        cwd_key = str(sp.get("cwd") or "")
        sig = (cmd_key, cwd_key)
        if sig not in seen_keys:
            seen_keys.add(sig)
            deduped_specs.append(sp)

    deduped_skipped: List[str] = []
    seen_skip: Set[str] = set()
    for sk in skipped_raw:
        if sk not in seen_skip:
            seen_skip.add(sk)
            deduped_skipped.append(sk)

    return deduped_specs, deduped_skipped


def _render_test_command(cmd_str: str) -> str:
    py_quoted = f'"{sys.executable}"'
    rendered = re.sub(r'"\{python\}"|\{python\}', lambda _: py_quoted, cmd_str.strip())
    if rendered.startswith("python "):
        rendered = f"{py_quoted} " + rendered[len("python "):]
    return rendered


def _truncate_test_output(output: str, max_lines: int = 35, max_chars: int = 2000) -> str:
    if not output:
        return ""
    lines = output.splitlines()
    was_cut = False
    if len(lines) > max_lines:
        lines = lines[-max_lines:]
        was_cut = True
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[-max_chars:]
        was_cut = True
    return f"... (output truncated)\n{text}" if was_cut else text


def run_collected_tests(
    project_root: str,
    specs: List[dict],
    skipped_archetypes: List[str],
    default_timeout: int = 120,
) -> bool:
    """Execute collected test commands safely with stdin=DEVNULL and timeout. Returns True if all passed."""
    for sk in skipped_archetypes:
        print(f"   [SKIP] 未映射的象征性测试原型标签 `test_archetype`: {sk}")

    if not specs:
        print("ℹ️  [TEST] 当前命中范围未配置可执行测试命令。")
        return True

    print(f"\n🧪 [TEST] 准备执行 {len(specs)} 条关联回归测试 (timeout={default_timeout}s)...")
    all_ok = True
    for idx, sp in enumerate(specs, 1):
        rendered_cmd = _render_test_command(sp["cmd"])
        raw_timeout = sp.get("timeout")
        eff_timeout = float(raw_timeout) if isinstance(raw_timeout, (int, float)) and raw_timeout > 0 else float(default_timeout)
        raw_cwd = sp.get("cwd")
        eff_cwd = (
            raw_cwd if (raw_cwd and os.path.isabs(raw_cwd))
            else (os.path.join(project_root, raw_cwd) if raw_cwd else project_root)
        )
        print(f"   ▶ [{idx}/{len(specs)}] ({sp.get('source', 'graph')}) {rendered_cmd}")
        try:
            res = subprocess.run(
                rendered_cmd,
                shell=True,
                stdin=subprocess.DEVNULL,
                timeout=eff_timeout,
                cwd=eff_cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res.returncode == 0:
                print(f"   ✅ [PASS] ({idx}/{len(specs)})")
            else:
                all_ok = False
                snippet = _truncate_test_output(res.stdout or "")
                print(f"   ❌ [FAIL] ({idx}/{len(specs)}) exit={res.returncode}")
                if snippet:
                    print(snippet)
        except subprocess.TimeoutExpired as exc:
            all_ok = False
            raw_out = exc.stdout if exc.stdout is not None else exc.output
            if isinstance(raw_out, bytes):
                raw_out = raw_out.decode("utf-8", errors="replace")
            snippet = _truncate_test_output(raw_out or "")
            print(f"   ⏰ [TIMEOUT] ({idx}/{len(specs)}) exceeded {eff_timeout}s")
            if snippet:
                print(snippet)
        except OSError as exc:
            all_ok = False
            print(f"   ❌ [FAIL] ({idx}/{len(specs)}) OSError: {exc}")

    return all_ok


def cmd_run_tests(
    project_root: str,
    data: dict,
    test_timeout: int = 120,
    exit_on_error: bool = True,
) -> int:
    print("\n" + "=" * 80)
    print("🧪 神经元图谱全量关联测试运行器 (Neuron Run-Tests)")
    print("=" * 80)
    nodes: List[Tuple[str, dict]] = []
    for nid, ninfo in (data.get("neurons") or {}).items():
        nodes.append((nid, ninfo))
        for s_idx, s in enumerate(ninfo.get("synaptic_links", []), 1):
            nodes.append((f"{nid}.synapse#{s_idx}", s))
    for e_idx, edge in enumerate(data.get("synaptic_edges") or [], 1):
        if isinstance(edge, dict):
            nodes.append((f"edge#{e_idx}({edge.get('from')}->{edge.get('to')})", edge))

    specs, skipped = _collect_tests_from_nodes(nodes, data, project_root)
    ok = run_collected_tests(project_root, specs, skipped, default_timeout=test_timeout)
    print("=" * 80 + "\n")
    if not ok:
        if exit_on_error:
            sys.exit(1)
        return 1
    return 0


# ==============================================================================
# 8. Guard Debt & Anti-Pattern Compliance Scanner (--guard-debt)
# ==============================================================================

_RADAR_RULE_RE = re.compile(
    r"^\|\s*\*\*Rule\s+(\d+)\*\*\s*\|\s*`?([^|`]+)`?\s*\|\s*(.+?)\s*\|"
)
_ARCHIVE_RULE_RE = re.compile(r"^###\s+Rule\s+(\d+)[:\s]+(.+)$")
_HANDOVER_RULE_RE = re.compile(r"^- \*\*Rule\s+(\d+)\b[^:：]*[:：]\s*(.+)$")
_ANTIPATTERN_KW_RE = re.compile(
    r"严禁|禁止|不得|零容忍|禁现|forbidden|prohibit|never ",
    re.IGNORECASE,
)
_EXEMPT_TEXT_RE = re.compile(r"\[guard-exempt:|guard_exemption", re.IGNORECASE)


def _extract_rule_int(rule_token: object) -> Optional[int]:
    m = re.search(r"\b(?:Rule\s*)?(\d+)\b", str(rule_token or ""), re.IGNORECASE)
    return int(m.group(1)) if m else None


def _parse_rules_for_debt(project_root: str, staged: bool = False) -> Tuple[Dict[int, dict], str]:
    """Parse active non-reserved rules from RULES_RADAR_INDEX.md or fallback archives."""
    rules: Dict[int, dict] = {}
    radar_txt = read_repo_file(project_root, "docs/RULES_RADAR_INDEX.md", staged=staged)
    if radar_txt is not None:
        for line in radar_txt.splitlines():
            m = _RADAR_RULE_RE.match(line.strip())
            if not m:
                continue
            r_id = int(m.group(1))
            domain = m.group(2).strip()
            summary = m.group(3).strip()
            if domain.upper() == "RESERVED":
                continue
            rules[r_id] = {"rule_id": r_id, "domain": domain, "summary": summary}
        return rules, "docs/RULES_RADAR_INDEX.md"

    archive_txt = read_repo_file(project_root, "docs/CRITICAL_RULES_ARCHIVE.md", staged=staged)
    if archive_txt is not None:
        for line in archive_txt.splitlines():
            m = _ARCHIVE_RULE_RE.match(line.strip())
            if not m:
                continue
            r_id = int(m.group(1))
            summary = m.group(2).strip()
            if summary.upper().startswith("RESERVED"):
                continue
            rules[r_id] = {"rule_id": r_id, "domain": "ARCHIVE", "summary": summary}
        if rules:
            return rules, "docs/CRITICAL_RULES_ARCHIVE.md"

    handover_txt = read_repo_file(project_root, "PROJECT_HANDOVER.md", staged=staged)
    if handover_txt is not None:
        for line in handover_txt.splitlines():
            m = _HANDOVER_RULE_RE.match(line.strip())
            if not m:
                continue
            r_id = int(m.group(1))
            summary = m.group(2).strip()
            if summary.upper().startswith("RESERVED"):
                continue
            rules[r_id] = {"rule_id": r_id, "domain": "HANDOVER", "summary": summary}
        return rules, "PROJECT_HANDOVER.md"

    return rules, "(none)"


def _guard_is_anti_bypass(g: dict) -> bool:
    return (
        bool(g.get("forbidden_patterns"))
        or (g.get("max_matches") is not None)
        or bool(g.get("must_be_guarded_by"))
        or bool(g.get("anti_short_circuit"))
    )


def _guard_has_negative(g: dict) -> bool:
    return bool(str(g.get("forbidden_pattern") or "").strip()) or _guard_is_anti_bypass(g)


def _guard_has_positive(g: dict) -> bool:
    return bool(str(g.get("pattern") or "").strip()) and g.get("max_matches") != 0


def analyze_guard_debt(
    project_root: str,
    data: dict,
    staged: bool = False,
    since_rule: Optional[int] = None,
) -> dict:
    parsed_rules, rule_source = _parse_rules_for_debt(project_root, staged=staged)
    active_rule_ids = sorted(parsed_rules.keys())
    max_rule = max(active_rule_ids) if active_rule_ids else 0

    total_guards = 0
    positive_only_guards = 0
    negative_only_guards = 0
    dual_guards = 0
    anti_bypass_guards = 0
    naked_guards: List[dict] = []

    direct_guarded_set: Set[int] = set()
    synapse_mapped_set: Set[int] = set()
    edge_mapped_set: Set[int] = set()
    rule_to_links: Dict[int, List[Tuple[str, dict]]] = {}

    for nid, ninfo in (data.get("neurons") or {}).items():
        for s_idx, s in enumerate(ninfo.get("synaptic_links", []), 1):
            guards = s.get("code_guards", []) or []
            s_rules: Set[int] = set()
            for r_tok in s.get("associated_rules", []) or []:
                rid = _extract_rule_int(r_tok)
                if rid is not None:
                    s_rules.add(rid)
                    synapse_mapped_set.add(rid)
                    rule_to_links.setdefault(rid, []).append((nid, s))
                    if guards:
                        direct_guarded_set.add(rid)

            for g_idx, g in enumerate(guards, 1):
                total_guards += 1
                has_pos = _guard_has_positive(g)
                has_neg = _guard_has_negative(g)
                if _guard_is_anti_bypass(g):
                    anti_bypass_guards += 1
                if has_pos and has_neg:
                    dual_guards += 1
                elif has_pos:
                    positive_only_guards += 1
                elif has_neg:
                    negative_only_guards += 1

                if not str(g.get("scope") or "").strip():
                    naked_guards.append({
                        "neuron": nid,
                        "synapse": s.get("domain_archetype", f"#{s_idx}"),
                        "file": g.get("file", ""),
                        "description": g.get("description") or g.get("reason") or f"guard#{g_idx}",
                    })

    for edge in (data.get("synaptic_edges") or []):
        if not isinstance(edge, dict):
            continue
        for r_tok in edge.get("associated_rules", []) or []:
            rid = _extract_rule_int(r_tok)
            if rid is not None:
                edge_mapped_set.add(rid)

    link_mapped_set = synapse_mapped_set | edge_mapped_set
    orphan_rules = [r for r in active_rule_ids if r not in synapse_mapped_set]
    unguarded_rules = [r for r in active_rule_ids if r not in direct_guarded_set]

    interval_breakdown: List[dict] = []
    if max_rule > 0:
        if max_rule <= 50:
            buckets = [(1, max_rule)]
        else:
            buckets = [(s, min(s + 49, max_rule)) for s in range(1, max_rule + 1, 50)]
        for lo, hi in buckets:
            b_rules = [r for r in active_rule_ids if lo <= r <= hi]
            b_mapped = [r for r in b_rules if r in link_mapped_set]
            b_direct = [r for r in b_rules if r in direct_guarded_set]
            b_orphan = [r for r in b_rules if r not in synapse_mapped_set]
            interval_breakdown.append({
                "range": f"{lo}..{hi}",
                "total_rules": len(b_rules),
                "link_mapped": len(b_mapped),
                "direct_guarded": len(b_direct),
                "orphan": len(b_orphan),
                "coverage_ratio": round(len(b_direct) / len(b_rules), 4) if b_rules else 0.0,
            })

    antipattern_violations: List[dict] = []
    for rid in active_rule_ids:
        if since_rule is not None and rid < since_rule:
            continue
        rinfo = parsed_rules[rid]
        summary = rinfo["summary"]
        if not _ANTIPATTERN_KW_RE.search(summary):
            continue
        if _EXEMPT_TEXT_RE.search(summary):
            continue

        links_for_rule = rule_to_links.get(rid, [])
        if any(str(s.get("guard_exemption") or "").strip() for _, s in links_for_rule):
            continue

        has_scoped_forbidden = False
        for _, s in links_for_rule:
            for g in s.get("code_guards", []) or []:
                if str(g.get("scope") or "").strip() and _guard_has_negative(g):
                    has_scoped_forbidden = True
                    break
            if has_scoped_forbidden:
                break

        if not has_scoped_forbidden:
            reason = (
                "未在任何 synaptic_links[].associated_rules 中关联"
                if not links_for_rule
                else "关联突触缺少同时具备非空 `scope` 与负向/反旁路守卫 (`forbidden_pattern`/`forbidden_patterns`/`max_matches`/`must_be_guarded_by`/`anti_short_circuit`) 的规则（且无 `guard_exemption`）"
            )
            antipattern_violations.append({
                "rule_id": rid,
                "rule": f"Rule {rid}",
                "domain": rinfo["domain"],
                "summary": summary[:160],
                "reason": reason,
            })

    forbidden_ratio = round((negative_only_guards + dual_guards) / total_guards, 4) if total_guards else 0.0

    return {
        "rule_source": rule_source,
        "max_rule": max_rule,
        "total_active_rules": len(active_rule_ids),
        "total_guards": total_guards,
        "positive_only_guards": positive_only_guards,
        "negative_only_guards": negative_only_guards,
        "dual_guards": dual_guards,
        "anti_bypass_guards": anti_bypass_guards,
        "forbidden_ratio": forbidden_ratio,
        "naked_guards_count": len(naked_guards),
        "naked_guards": naked_guards,
        "direct_guarded_rules": sorted(r for r in direct_guarded_set if r in parsed_rules),
        "link_mapped_rules": sorted(r for r in link_mapped_set if r in parsed_rules),
        "orphan_rules": orphan_rules,
        "unguarded_rules": unguarded_rules,
        "interval_breakdown": interval_breakdown,
        "since_rule": since_rule,
        "antipattern_violations": antipattern_violations,
    }


def cmd_guard_debt(
    project_root: str,
    data: dict,
    staged: bool = False,
    as_json: bool = False,
    strict_antipattern: bool = False,
    since_rule: Optional[int] = None,
    exit_on_error: bool = True,
) -> int:
    report = analyze_guard_debt(project_root, data, staged=staged, since_rule=since_rule)
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("\n" + "=" * 80)
        print("⚖️  神经元物理守卫债务与反模式合规审计 (--guard-debt)")
        print("=" * 80)
        print(f"📜 规则来源: {report['rule_source']} (有效非保留规则: {report['total_active_rules']} 条, max=Rule {report['max_rule']})")
        print(
            f"🛡️  守卫构成: 总计 {report['total_guards']} 道 | "
            f"仅正向 {report['positive_only_guards']} | 仅负向 {report['negative_only_guards']} | "
            f"双向 {report['dual_guards']} | 反旁路 {report['anti_bypass_guards']} | "
            f"负向占比 {report['forbidden_ratio'] * 100:.1f}%"
        )
        print(f"🪜 裸奔无域守卫 (missing scope): {report['naked_guards_count']} 道")
        for ng in report["naked_guards"][:10]:
            print(f"   • [{ng['neuron']}] {ng['file']} — {ng['description']}")
        if report["naked_guards_count"] > 10:
            print(f"   ... 其余 {report['naked_guards_count'] - 10} 道省略")

        print(
            f"📊 规则覆盖: 直接守卫 {len(report['direct_guarded_rules'])}/{report['total_active_rules']} | "
            f"突触映射 {len(report['link_mapped_rules'])}/{report['total_active_rules']} | "
            f"孤儿规则 {len(report['orphan_rules'])} | 无直连守卫 {len(report['unguarded_rules'])}"
        )
        if report["orphan_rules"]:
            print(f"   🔸 孤儿规则 ID: {', '.join(f'Rule {r}' for r in report['orphan_rules'])}")
        if report["unguarded_rules"]:
            print(f"   🔸 无直接守卫规则 ID: {', '.join(f'Rule {r}' for r in report['unguarded_rules'])}")

        if report["interval_breakdown"]:
            print("📈 区间覆盖统计:")
            for b in report["interval_breakdown"]:
                print(
                    f"   • [{b['range']}] 规则={b['total_rules']} | 映射={b['link_mapped']} | "
                    f"直守={b['direct_guarded']} ({b['coverage_ratio'] * 100:.1f}%) | 孤儿={b['orphan']}"
                )

        violations = report["antipattern_violations"]
        scope_note = f" (Rule >= {since_rule})" if since_rule is not None else ""
        print(f"🚫 反模式负向守卫缺口{scope_note}: {len(violations)} 条")
        for v in violations:
            print(f"   ⚠️  [{v['rule']}] ({v['domain']}) {v['reason']}")
        print("=" * 80 + "\n")

    if strict_antipattern and report["antipattern_violations"]:
        if exit_on_error:
            sys.exit(1)
        return 1
    return 0


def _is_non_bool_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _is_non_bool_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _validate_roi_spec(rtag: str, roi_item: Any, errors: List[str]) -> None:
    if not isinstance(roi_item, dict):
        errors.append(f"{rtag} 必须为对象 (dict)")
        return
    unknown_rk = set(roi_item.keys()) - ALLOWED_ROI_KEYS
    if unknown_rk:
        errors.append(f"{rtag} 存在未知字段: {sorted(unknown_rk)}")
    box = roi_item.get("box")
    if (
        not isinstance(box, list)
        or len(box) != 4
        or not all(_is_non_bool_int(v) for v in box)
    ):
        errors.append(f"{rtag}.box 必须为 4 元整数数组 [x1, y1, x2, y2]")
    else:
        x1, y1, x2, y2 = box
        if x1 < 0 or y1 < 0 or x1 >= x2 or y1 >= y2:
            errors.append(f"{rtag}.box 坐标范围非法: 需满足 0 <= x1 < x2 且 0 <= y1 < y2，当前 {box}")
    max_px = roi_item.get("max_pixels")
    if not _is_non_bool_int(max_px) or max_px < 0:
        errors.append(f"{rtag}.max_pixels 必须为非负整数 (int >= 0)")
    if "alpha_threshold" in roi_item and roi_item["alpha_threshold"] is not None:
        at = roi_item["alpha_threshold"]
        if not _is_non_bool_int(at) or not (0 <= at <= 255):
            errors.append(f"{rtag}.alpha_threshold 必须为 [0, 255] 区间整数")
    if "label" in roi_item and roi_item["label"] is not None:
        if not isinstance(roi_item["label"], str) or not roi_item["label"].strip():
            errors.append(f"{rtag}.label 必须为非空字符串")


def _validate_artifact_guards_schema(owner: str, guards_val: Any, errors: List[str]) -> int:
    """Validate optional root-level or neuron-level `artifact_guards` schema."""
    if guards_val is None:
        return 0
    if not isinstance(guards_val, list):
        errors.append(f"{owner} `artifact_guards` 必须为数组 (list)")
        return 0

    count = 0
    image_only_keys = (
        "min_width",
        "max_width",
        "min_height",
        "max_height",
        "roi_max_opaque_pixels",
        "require_non_blank",
    )

    for idx, g in enumerate(guards_val):
        tag = f"{owner} `artifact_guards[{idx}]`"
        if not isinstance(g, dict):
            errors.append(f"{tag} 必须为对象 (dict)")
            continue
        count += 1

        unknown_k = set(g.keys()) - ALLOWED_ARTIFACT_GUARD_KEYS
        if unknown_k:
            errors.append(f"{tag} 存在未知字段: {sorted(unknown_k)}")

        kind = g.get("kind")
        if not isinstance(kind, str) or kind not in ALLOWED_ARTIFACT_GUARD_KINDS:
            errors.append(
                f"{tag} `kind` 必须为 {sorted(ALLOWED_ARTIFACT_GUARD_KINDS)} 之一，当前: {kind!r}"
            )

        path_val = g.get("path")
        if not isinstance(path_val, str) or not path_val.strip():
            errors.append(f"{tag} 缺少非空字符串 `path`")

        if "rule" in g and g["rule"] is not None:
            rval = g["rule"]
            if isinstance(rval, str):
                if not rval.strip():
                    errors.append(f"{tag} `rule` 不能为空字符串")
            elif isinstance(rval, list):
                if not rval or any(not isinstance(x, str) or not x.strip() for x in rval):
                    errors.append(f"{tag} `rule` 数组元素必须均为非空字符串")
            else:
                errors.append(f"{tag} `rule` 必须为非空字符串或字符串数组")

        if "description" in g and g["description"] is not None:
            if not isinstance(g["description"], str) or not g["description"].strip():
                errors.append(f"{tag} `description` 必须为非空字符串")

        if "optional_if_missing" in g and g["optional_if_missing"] is not None:
            if not isinstance(g["optional_if_missing"], bool):
                errors.append(f"{tag} `optional_if_missing` 必须为布尔值 (bool)")

        for bkey in ("min_bytes", "max_bytes"):
            if bkey in g and g[bkey] is not None:
                if not _is_non_bool_int(g[bkey]) or g[bkey] < 0:
                    errors.append(f"{tag} `{bkey}` 必须为非负整数 (int >= 0)")
        if (
            _is_non_bool_int(g.get("min_bytes"))
            and _is_non_bool_int(g.get("max_bytes"))
            and g["min_bytes"] > g["max_bytes"]
        ):
            errors.append(f"{tag} `min_bytes` ({g['min_bytes']}) 不能大于 `max_bytes` ({g['max_bytes']})")

        if kind == "json_metric":
            bad_img_keys = [k for k in image_only_keys if k in g and g[k] is not None]
            if bad_img_keys:
                errors.append(f"{tag} (`json_metric`) 不支持图像尺寸/像素字段: {bad_img_keys}")
            checks = g.get("checks")
            if checks is None or (isinstance(checks, (list, dict)) and len(checks) == 0):
                errors.append(f"{tag} (`json_metric`) 必须提供非空 `checks`")
            elif isinstance(checks, list):
                for c_idx, chk in enumerate(checks):
                    ctag = f"{tag}.checks[{c_idx}]"
                    if not isinstance(chk, dict):
                        errors.append(f"{ctag} 必须为对象 (dict)")
                        continue
                    bad_ck = set(chk.keys()) - ALLOWED_JSON_CHECK_ITEM_KEYS
                    if bad_ck:
                        errors.append(f"{ctag} 存在未知字段: {sorted(bad_ck)}")
                    c_path = chk.get("path")
                    if not isinstance(c_path, str) or not c_path.strip():
                        errors.append(f"{ctag} 缺少非空字符串 `path`")
                    c_op = chk.get("op")
                    if not isinstance(c_op, str) or c_op not in ALLOWED_METRIC_OPS:
                        errors.append(
                            f"{ctag} `op` 必须为 {sorted(ALLOWED_METRIC_OPS)} 之一，当前: {c_op!r}"
                        )
                    if "value" not in chk:
                        errors.append(f"{ctag} 缺少必填字段 `value`")
                    else:
                        c_val = chk["value"]
                        if c_op in ("lte", "lt", "gte", "gt") and not _is_non_bool_number(c_val):
                            errors.append(f"{ctag} 数值比较算子 `{c_op}` 的 `value` 必须为数值 (int/float)")
                        elif c_op == "in" and not isinstance(c_val, list):
                            errors.append(f"{ctag} 成员算子 `in` 的 `value` 必须为数组 (list)")
                    if "description" in chk and chk["description"] is not None:
                        if not isinstance(chk["description"], str) or not chk["description"].strip():
                            errors.append(f"{ctag} `description` 必须为非空字符串")
            elif isinstance(checks, dict):
                for c_path, op_map in checks.items():
                    ctag = f"{tag}.checks[{c_path!r}]"
                    if not isinstance(c_path, str) or not c_path.strip():
                        errors.append(f"{tag}.checks 键路径必须为非空字符串")
                        continue
                    if not isinstance(op_map, dict) or not op_map:
                        errors.append(f"{ctag} 必须为非空算子映射对象 (如 {{\"lte\": 250}})")
                        continue
                    for c_op, c_val in op_map.items():
                        if c_op not in ALLOWED_METRIC_OPS:
                            errors.append(
                                f"{ctag} 存在不支持的算子 `{c_op}`，仅支持 {sorted(ALLOWED_METRIC_OPS)}"
                            )
                            continue
                        if c_op in ("lte", "lt", "gte", "gt") and not _is_non_bool_number(c_val):
                            errors.append(f"{ctag}.{c_op} 数值比较目标必须为数值 (int/float)")
                        elif c_op == "in" and not isinstance(c_val, list):
                            errors.append(f"{ctag}.in 成员比较目标必须为数组 (list)")
            else:
                errors.append(f"{tag} `checks` 必须为数组 (list) 或字典 (dict)")

        elif kind in ("file_check", "image_check"):
            if "checks" in g and g["checks"] is not None:
                errors.append(f"{tag} (`{kind}`) 不支持 `checks` 字段（仅 `json_metric` 可用）")
            for dkey in ("min_width", "max_width", "min_height", "max_height"):
                if dkey in g and g[dkey] is not None:
                    if not _is_non_bool_int(g[dkey]) or g[dkey] < 1:
                        errors.append(f"{tag} `{dkey}` 必须为正整数 (int >= 1)")
            if (
                _is_non_bool_int(g.get("min_width"))
                and _is_non_bool_int(g.get("max_width"))
                and g["min_width"] > g["max_width"]
            ):
                errors.append(f"{tag} `min_width` ({g['min_width']}) 不能大于 `max_width` ({g['max_width']})")
            if (
                _is_non_bool_int(g.get("min_height"))
                and _is_non_bool_int(g.get("max_height"))
                and g["min_height"] > g["max_height"]
            ):
                errors.append(f"{tag} `min_height` ({g['min_height']}) 不能大于 `max_height` ({g['max_height']})")

            if "require_non_blank" in g and g["require_non_blank"] is not None:
                if not isinstance(g["require_non_blank"], bool):
                    errors.append(f"{tag} `require_non_blank` 必须为布尔值 (bool)")

            if "roi_max_opaque_pixels" in g and g["roi_max_opaque_pixels"] is not None:
                roi_cfg = g["roi_max_opaque_pixels"]
                if isinstance(roi_cfg, dict):
                    _validate_roi_spec(f"{tag}.roi_max_opaque_pixels", roi_cfg, errors)
                elif isinstance(roi_cfg, list):
                    if not roi_cfg:
                        errors.append(f"{tag}.roi_max_opaque_pixels 数组不能为空")
                    for r_idx, r_item in enumerate(roi_cfg):
                        _validate_roi_spec(f"{tag}.roi_max_opaque_pixels[{r_idx}]", r_item, errors)
                else:
                    errors.append(f"{tag}.roi_max_opaque_pixels 必须为对象 (dict) 或对象数组 (list)")

    return count


def _resolve_artifact_path(project_root: str, raw_path: str) -> str:
    """Resolve artifact path placeholders ({project_root}, {temp}) and normalize separators."""
    norm_root = os.path.abspath(project_root)
    norm_temp = os.path.abspath(tempfile.gettempdir())
    expanded = raw_path.strip()
    expanded = expanded.replace("{project_root}", norm_root)
    expanded = expanded.replace("{temp}", norm_temp)
    expanded = expanded.replace("\\", os.sep).replace("/", os.sep)
    if not os.path.isabs(expanded):
        expanded = os.path.join(norm_root, expanded)
    return os.path.normpath(expanded)


def _probe_image_dimensions(file_path: str) -> Optional[Tuple[int, int]]:
    """Zero-dependency binary header parser for PNG (IHDR), JPEG (SOF0..SOF15), and WebP (VP8/VP8L/VP8X)."""
    try:
        with open(file_path, "rb") as f:
            head = f.read(32)
            if len(head) < 12:
                return None

            # 1. PNG (8-byte magic + IHDR chunk)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                if len(head) >= 24 and head[12:16] == b"IHDR":
                    w, h = struct.unpack(">II", head[16:24])
                    return (w, h) if (w > 0 and h > 0) else None
                return None

            # 2. WebP (RIFF....WEBP + VP8 / VP8L / VP8X)
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
                if len(head) < 25:
                    return None
                chunk_id = head[12:16]
                if chunk_id == b"VP8 ":
                    if len(head) >= 30 and head[23:26] == b"\x9d\x01\x2a":
                        raw_w, raw_h = struct.unpack("<HH", head[26:30])
                        w, h = raw_w & 0x3FFF, raw_h & 0x3FFF
                        return (w, h) if (w > 0 and h > 0) else None
                    return None
                if chunk_id == b"VP8L":
                    if head[20] == 0x2F:
                        bits = struct.unpack("<I", head[21:25])[0]
                        w = (bits & 0x3FFF) + 1
                        h = ((bits >> 14) & 0x3FFF) + 1
                        return (w, h) if (w > 0 and h > 0) else None
                    return None
                if chunk_id == b"VP8X":
                    if len(head) >= 30:
                        w = int.from_bytes(head[24:27], "little") + 1
                        h = int.from_bytes(head[27:30], "little") + 1
                        return (w, h) if (w > 0 and h > 0) else None
                    return None
                return None

            # 3. JPEG (SOI 0xFFD8 + marker scan until SOF0..SOF15)
            if head[:2] == b"\xff\xd8":
                sof_markers = {
                    0xC0, 0xC1, 0xC2, 0xC3,
                    0xC5, 0xC6, 0xC7,
                    0xC9, 0xCA, 0xCB,
                    0xCD, 0xCE, 0xCF,
                }
                f.seek(2)
                while True:
                    b = f.read(1)
                    if not b or b[0] != 0xFF:
                        return None
                    while b and b[0] == 0xFF:
                        b = f.read(1)
                    if not b:
                        return None
                    marker = b[0]
                    if marker == 0x00 or marker == 0x01 or marker == 0xD8 or (0xD0 <= marker <= 0xD7):
                        continue
                    if marker == 0xD9 or marker == 0xDA:
                        return None
                    len_bytes = f.read(2)
                    if len(len_bytes) < 2:
                        return None
                    seg_len = struct.unpack(">H", len_bytes)[0]
                    if seg_len < 2:
                        return None
                    if marker in sof_markers:
                        if seg_len < 7:
                            return None
                        sof_payload = f.read(5)
                        if len(sof_payload) < 5:
                            return None
                        h, w = struct.unpack(">HH", sof_payload[1:5])
                        return (w, h) if (w > 0 and h > 0) else None
                    f.seek(seg_len - 2, os.SEEK_CUR)
    except OSError:
        return None
    return None


def _try_import_pil_image():
    """Optional Pillow loader; returns PIL.Image module or None when unavailable."""
    try:
        from PIL import Image  # type: ignore
        return Image
    except Exception:
        return None


def _resolve_json_path(obj: Any, dot_path: str) -> Tuple[bool, Any, str]:
    """Traverse nested dicts and list indices via dot-separated path (e.g. 'items.0.score')."""
    curr = obj
    for seg in dot_path.split("."):
        if isinstance(curr, dict):
            if seg in curr:
                curr = curr[seg]
            else:
                return False, None, f"路径 `{dot_path}` 在键 `{seg}` 处缺失"
        elif isinstance(curr, list):
            if re.fullmatch(r"-?\d+", seg):
                idx = int(seg)
                if -len(curr) <= idx < len(curr):
                    curr = curr[idx]
                else:
                    return False, None, f"路径 `{dot_path}` 的数组下标 `{seg}` 越界 (长度={len(curr)})"
            else:
                return False, None, f"路径 `{dot_path}` 在 `{seg}` 处期望整数数组下标，但当前节点为 list"
        else:
            return False, None, f"路径 `{dot_path}` 在 `{seg}` 处无法继续下钻 (父节点类型={type(curr).__name__})"
    return True, curr, ""


def _compare_metric_value(actual: Any, op: str, expected: Any) -> Tuple[bool, str]:
    """Evaluate generic metric comparison with strict bool-vs-int type safety."""
    if op == "eq":
        if isinstance(actual, bool) != isinstance(expected, bool):
            return (
                False,
                f"类型不匹配: 实际={actual!r} ({type(actual).__name__}), 期望={expected!r} ({type(expected).__name__})",
            )
        ok = actual == expected
    elif op == "ne":
        if isinstance(actual, bool) != isinstance(expected, bool):
            ok = True
        else:
            ok = actual != expected
    elif op in ("lte", "lt", "gte", "gt"):
        if not _is_non_bool_number(actual) or not _is_non_bool_number(expected):
            return (
                False,
                f"算子 `{op}` 类型不匹配: 实际={actual!r} ({type(actual).__name__}), 期望数值={expected!r}",
            )
        if actual != actual or expected != expected:
            return False, f"算子 `{op}` 遇到 NaN 数值: 实际={actual!r}, 期望={expected!r}"
        if op == "lte":
            ok = actual <= expected
        elif op == "lt":
            ok = actual < expected
        elif op == "gte":
            ok = actual >= expected
        else:
            ok = actual > expected
    elif op == "in":
        if not isinstance(expected, (list, tuple, set)):
            return False, f"算子 `in` 期望集合/数组，当前期望值={expected!r}"
        ok = any(
            (isinstance(actual, bool) == isinstance(item, bool)) and actual == item
            for item in expected
        )
    else:
        return False, f"不支持的比较算子 `{op}`"

    if ok:
        return True, ""
    return False, f"实际={actual!r} 不满足 `{op}` {expected!r}"


def _normalize_json_metric_checks(checks: Any) -> List[Tuple[str, str, Any, str]]:
    """Normalize both list-style and dict-style `checks` into [(dot_path, op, expected, desc)]."""
    normalized: List[Tuple[str, str, Any, str]] = []
    if isinstance(checks, list):
        for chk in checks:
            if isinstance(chk, dict):
                normalized.append((
                    str(chk.get("path", "")),
                    str(chk.get("op", "")),
                    chk.get("value"),
                    str(chk.get("description") or ""),
                ))
    elif isinstance(checks, dict):
        for dot_path, op_map in checks.items():
            if isinstance(op_map, dict):
                for op, expected in op_map.items():
                    normalized.append((str(dot_path), str(op), expected, ""))
    return normalized


def collect_artifact_guards(data: dict) -> List[Tuple[str, int, dict]]:
    """Collect root-level and neuron-level artifact guards in deterministic order."""
    collected: List[Tuple[str, int, dict]] = []
    root_guards = data.get("artifact_guards")
    if isinstance(root_guards, list):
        for idx, g in enumerate(root_guards):
            if isinstance(g, dict):
                collected.append(("[ROOT]", idx, g))
    neurons = data.get("neurons")
    if isinstance(neurons, dict):
        for nid, ninfo in neurons.items():
            if not isinstance(ninfo, dict):
                continue
            n_guards = ninfo.get("artifact_guards")
            if isinstance(n_guards, list):
                for idx, g in enumerate(n_guards):
                    if isinstance(g, dict):
                        collected.append((f"[{nid}]", idx, g))
    return collected


def evaluate_artifact_guards(
    project_root: str,
    data: dict,
    strict_artifacts: bool = False,
    quiet: bool = False,
    quiet_when_empty: bool = False,
) -> dict:
    """Evaluate declarative root & neuron `artifact_guards` (json_metric, file_check, image_check)."""
    guards = collect_artifact_guards(data)
    report: Dict[str, Any] = {
        "total": len(guards),
        "passed": 0,
        "failed": 0,
        "skipped_optional": 0,
        "pillow_unavailable_skipped": 0,
        "strict_artifacts": bool(strict_artifacts),
        "errors": [],
        "warnings": [],
        "results": [],
    }

    if not guards:
        if not quiet and not quiet_when_empty:
            print("ℹ️  图谱未配置任何 `artifact_guards`（0 条），跳过产出物契约核验。")
        return report

    pil_image_mod = None
    pil_checked = False

    for owner, idx, g in guards:
        kind = str(g.get("kind") or "")
        raw_path = str(g.get("path") or "")
        rule_val = g.get("rule")
        if isinstance(rule_val, list):
            rule_str = ", ".join(str(x) for x in rule_val)
        else:
            rule_str = str(rule_val) if rule_val is not None else ""
        desc = str(g.get("description") or raw_path or f"guard#{idx}")
        optional_if_missing = g.get("optional_if_missing", True)
        if optional_if_missing is None:
            optional_if_missing = True

        resolved_path = _resolve_artifact_path(project_root, raw_path) if raw_path else ""
        rule_prefix = f"[{rule_str}] " if rule_str else ""
        guard_label = f"{owner} {rule_prefix}{desc} (`{raw_path}`)"

        entry: Dict[str, Any] = {
            "owner": owner,
            "index": idx,
            "rule": rule_str,
            "description": desc,
            "kind": kind,
            "path": raw_path,
            "resolved_path": resolved_path,
            "status": "passed",
            "pillow_unavailable_skipped": False,
            "details": [],
            "errors": [],
            "warnings": [],
        }

        if not resolved_path or not os.path.exists(resolved_path):
            if optional_if_missing and not strict_artifacts:
                entry["status"] = "skipped_optional"
                entry["details"].append("文件尚未生成且 optional_if_missing=true，跳过")
                report["skipped_optional"] += 1
                report["results"].append(entry)
                continue
            reason = (
                "--strict-artifacts 已开启，强制要求产出物存在"
                if strict_artifacts
                else "optional_if_missing=false，强制要求产出物存在"
            )
            msg = f"{guard_label} 产出物缺失: `{resolved_path}` ({reason})"
            entry["status"] = "failed"
            entry["errors"].append(msg)
            report["errors"].append(msg)
            report["failed"] += 1
            report["results"].append(entry)
            continue

        if not os.path.isfile(resolved_path):
            msg = f"{guard_label} 目标路径不是常规文件: `{resolved_path}`"
            entry["status"] = "failed"
            entry["errors"].append(msg)
            report["errors"].append(msg)
            report["failed"] += 1
            report["results"].append(entry)
            continue

        # Common byte-size bounds (applies to file_check / image_check and optionally json_metric)
        try:
            file_size = os.path.getsize(resolved_path)
        except OSError as exc:
            msg = f"{guard_label} 无法读取文件字节大小: {exc}"
            entry["errors"].append(msg)
            file_size = -1

        if file_size >= 0:
            min_bytes = g.get("min_bytes")
            max_bytes = g.get("max_bytes")
            if min_bytes is not None and file_size < min_bytes:
                entry["errors"].append(
                    f"{guard_label} 文件体积过小: 实际 {file_size} B < min_bytes {min_bytes} B"
                )
            if max_bytes is not None and file_size > max_bytes:
                entry["errors"].append(
                    f"{guard_label} 文件体积超限: 实际 {file_size} B > max_bytes {max_bytes} B"
                )
            entry["details"].append(f"size={file_size}B")

        if kind == "json_metric":
            try:
                with open(resolved_path, "r", encoding="utf-8") as jf:
                    payload = json.load(jf)
            except (OSError, json.JSONDecodeError) as exc:
                entry["errors"].append(f"{guard_label} 读取/解析 JSON 失败: {exc}")
                payload = None

            if payload is not None:
                norm_checks = _normalize_json_metric_checks(g.get("checks"))
                if not norm_checks:
                    entry["errors"].append(f"{guard_label} 未配置有效 `checks`")
                for dot_path, op, expected, c_desc in norm_checks:
                    found, actual, path_err = _resolve_json_path(payload, dot_path)
                    c_label = f" ({c_desc})" if c_desc else ""
                    if not found:
                        entry["errors"].append(f"{guard_label} 指标校验失败{c_label}: {path_err}")
                        continue
                    ok, cmp_err = _compare_metric_value(actual, op, expected)
                    if not ok:
                        entry["errors"].append(
                            f"{guard_label} 指标 `{dot_path}` 越界{c_label}: {cmp_err}"
                        )
                    else:
                        entry["details"].append(f"{dot_path}={actual!r} ({op} {expected!r})")

        elif kind in ("file_check", "image_check"):
            need_dims = (
                kind == "image_check"
                or any(
                    g.get(k) is not None
                    for k in ("min_width", "max_width", "min_height", "max_height")
                )
            )
            dims: Optional[Tuple[int, int]] = None
            if need_dims:
                dims = _probe_image_dimensions(resolved_path)
                if dims is None:
                    # Fallback to Pillow for non-PNG/JPEG/WebP formats if available
                    if not pil_checked:
                        pil_image_mod = _try_import_pil_image()
                        pil_checked = True
                    if pil_image_mod is not None:
                        try:
                            with pil_image_mod.open(resolved_path) as im_dim:
                                dims = (int(im_dim.width), int(im_dim.height))
                        except Exception:
                            dims = None
                if dims is None:
                    entry["errors"].append(
                        f"{guard_label} 无法解析图像二进制头宽高（支持 PNG/JPEG/WebP）"
                    )
                else:
                    w, h = dims
                    entry["details"].append(f"dims={w}x{h}")
                    min_w = g.get("min_width")
                    max_w = g.get("max_width")
                    min_h = g.get("min_height")
                    max_h = g.get("max_height")
                    if min_w is not None and w < min_w:
                        entry["errors"].append(f"{guard_label} 图像宽度不足: 实际 {w}px < min_width {min_w}px")
                    if max_w is not None and w > max_w:
                        entry["errors"].append(f"{guard_label} 图像宽度超限: 实际 {w}px > max_width {max_w}px")
                    if min_h is not None and h < min_h:
                        entry["errors"].append(f"{guard_label} 图像高度不足: 实际 {h}px < min_height {min_h}px")
                    if max_h is not None and h > max_h:
                        entry["errors"].append(f"{guard_label} 图像高度超限: 实际 {h}px > max_height {max_h}px")

            roi_cfg = g.get("roi_max_opaque_pixels")
            req_non_blank = bool(g.get("require_non_blank", False))
            if roi_cfg is not None or req_non_blank:
                if not pil_checked:
                    pil_image_mod = _try_import_pil_image()
                    pil_checked = True
                if pil_image_mod is None:
                    entry["pillow_unavailable_skipped"] = True
                    report["pillow_unavailable_skipped"] += 1
                    wmsg = (
                        f"{guard_label} [pillow_unavailable_skipped] 当前 Python 环境未安装 Pillow，"
                        f"已优雅跳过像素级校验（roi_max_opaque_pixels / require_non_blank），"
                        f"二进制头尺寸与字节大小校验已照常生效。"
                    )
                    entry["warnings"].append(wmsg)
                    report["warnings"].append(wmsg)
                else:
                    try:
                        with pil_image_mod.open(resolved_path) as im:
                            rgba = im.convert("RGBA")
                            img_w, img_h = rgba.size

                            if req_non_blank:
                                extrema = rgba.getextrema()
                                a_max = extrema[3][1]
                                is_uniform = all(lo == hi for lo, hi in extrema)
                                if a_max == 0 or is_uniform:
                                    entry["errors"].append(
                                        f"{guard_label} 触发空白/纯单色图拦截 (`require_non_blank=true`): "
                                        f"RGBA extrema={extrema}"
                                    )
                                else:
                                    entry["details"].append("non_blank=ok")

                            if roi_cfg is not None:
                                roi_list = [roi_cfg] if isinstance(roi_cfg, dict) else list(roi_cfg)
                                for r_idx, roi_item in enumerate(roi_list):
                                    x1, y1, x2, y2 = roi_item["box"]
                                    max_px = int(roi_item["max_pixels"])
                                    alpha_th = roi_item.get("alpha_threshold", 16)
                                    if alpha_th is None:
                                        alpha_th = 16
                                    alpha_th = int(alpha_th)
                                    r_label = roi_item.get("label") or f"roi#{r_idx}"

                                    cx1 = max(0, min(x1, img_w))
                                    cy1 = max(0, min(y1, img_h))
                                    cx2 = max(0, min(x2, img_w))
                                    cy2 = max(0, min(y2, img_h))
                                    if cx2 <= cx1 or cy2 <= cy1:
                                        entry["errors"].append(
                                            f"{guard_label} ROI `{r_label}` 区域 {roi_item['box']} "
                                            f"超出图像范围 ({img_w}x{img_h})"
                                        )
                                        continue
                                    crop_alpha = rgba.crop((cx1, cy1, cx2, cy2)).getchannel("A")
                                    hist = crop_alpha.histogram()
                                    thresh_idx = alpha_th if alpha_th > 0 else 1
                                    opaque_px = sum(hist[thresh_idx:])
                                    if opaque_px > max_px:
                                        entry["errors"].append(
                                            f"{guard_label} ROI `{r_label}` {roi_item['box']} 禁区穿帮: "
                                            f"不透明像素={opaque_px} (alpha>={thresh_idx}) > 上限 max_pixels={max_px}"
                                        )
                                    else:
                                        entry["details"].append(
                                            f"{r_label}:opaque={opaque_px}<={max_px}"
                                        )
                    except Exception as exc:
                        entry["errors"].append(f"{guard_label} Pillow 像素级解码校验失败: {exc}")
        else:
            entry["errors"].append(f"{guard_label} 未知产出物守卫类型: `{kind}`")

        if entry["errors"]:
            entry["status"] = "failed"
            report["errors"].extend(entry["errors"])
            report["failed"] += 1
        else:
            entry["status"] = "passed"
            report["passed"] += 1
        report["results"].append(entry)

    if not quiet:
        if quiet_when_empty:
            if report["failed"] > 0:
                print("\n🚨 【产出物基线契约守卫拦截 (`artifact_guards`)】:")
                for err in report["errors"]:
                    print(f"   ❌ {err}")
                for warn in report["warnings"]:
                    print(f"   ⚠️  {warn}")
            elif report["passed"] > 0 or report["warnings"]:
                skip_note = (
                    f", {report['skipped_optional']} 项未生成已跳过"
                    if report["skipped_optional"]
                    else ""
                )
                print(
                    f"📦 【产出物契约门禁通过】: {report['passed']}/{report['total']} 项现存基线核验通过"
                    f"{skip_note}"
                )
                for warn in report["warnings"]:
                    print(f"   ⚠️  {warn}")
        else:
            print("\n" + "=" * 76)
            mode_tag = "STRICT" if strict_artifacts else "STANDARD"
            print(f"📦 [Artifact Guards v3.1] 产出物指标与视觉基线契约审计 (模式: {mode_tag})")
            print("=" * 76)
            for item in report["results"]:
                st = item["status"]
                icon = "✅" if st == "passed" else ("⏭️ " if st == "skipped_optional" else "❌")
                d_str = f" [{', '.join(item['details'])}]" if item["details"] else ""
                print(f"{icon} {item['owner']} ({item['kind']}) {item['description']} -> {item['path']}{d_str}")
                for w in item["warnings"]:
                    print(f"   ⚠️  {w}")
                for e in item["errors"]:
                    print(f"   ❌ {e}")
            print("-" * 76)
            if report["failed"] == 0:
                deg_note = (
                    f", {report['pillow_unavailable_skipped']} 项无 Pillow 优雅降级"
                    if report["pillow_unavailable_skipped"]
                    else ""
                )
                print(
                    f"✅ 产出物契约核验通过！(总计 {report['total']} 项: "
                    f"{report['passed']} 通过, {report['skipped_optional']} 可选跳过, 0 失败{deg_note})"
                )
            else:
                print(
                    f"❌ 产出物契约核验失败！(总计 {report['total']} 项: "
                    f"{report['passed']} 通过, {report['skipped_optional']} 可选跳过, {report['failed']} 失败)"
                )
            print("=" * 76 + "\n")

    return report


def cmd_verify_artifacts(
    project_root: str,
    data: dict,
    strict_artifacts: bool = False,
    as_json: bool = False,
    exit_on_error: bool = True,
) -> int:
    """CLI handler for `--verify-artifacts` / `--strict-artifacts`."""
    schema_errors: List[str] = []
    _validate_artifact_guards_schema("[ROOT]", data.get("artifact_guards"), schema_errors)
    neurons = data.get("neurons")
    if isinstance(neurons, dict):
        for nid, ninfo in neurons.items():
            if isinstance(ninfo, dict) and "artifact_guards" in ninfo:
                _validate_artifact_guards_schema(
                    f"[{nid}]", ninfo.get("artifact_guards"), schema_errors
                )

    if schema_errors:
        if as_json:
            print(json.dumps({
                "total": 0,
                "passed": 0,
                "failed": len(schema_errors),
                "skipped_optional": 0,
                "pillow_unavailable_skipped": 0,
                "strict_artifacts": bool(strict_artifacts),
                "schema_errors": schema_errors,
                "errors": schema_errors,
                "warnings": [],
                "results": [],
            }, ensure_ascii=False, indent=2))
        else:
            print("\n❌ `artifact_guards` Schema 校验失败:")
            for err in schema_errors:
                print(f"   ❌ {err}")
        if exit_on_error:
            sys.exit(1)
        return 1

    report = evaluate_artifact_guards(
        project_root,
        data,
        strict_artifacts=strict_artifacts,
        quiet=as_json,
        quiet_when_empty=False,
    )
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))

    if report["failed"] > 0:
        if exit_on_error:
            sys.exit(1)
        return 1
    return 0


def cmd_preflight(
    project_root: str,
    data: dict,
    staged: bool = False,
    run_tests: bool = False,
    auto_tests: bool = False,
    test_timeout: int = 120,
    exit_on_error: bool = True,
    strict_artifacts: bool = False,
) -> int:
    mode_label = "Git 暂存区 (Staged Index)" if staged else "Git 工作区 (Working Tree)"
    print("\n" + "=" * 80)
    print(f"🚀 神经脉络前置预检审计 (Neuron Preflight v3.0 · 模式: {mode_label})")
    print("=" * 80)

    file_cache = FileAnalysisCache(project_root, staged=staged)
    errors, warnings, guard_count = validate_graph(
        project_root,
        data,
        staged=staged,
        quiet=True,
        exit_on_error=False,
        file_cache=file_cache,
    )
    if errors:
        print("\n🚨 【严重阻断: 神经元图谱 Schema 或核心物理不变量防线已被破坏！】:")
        for e in errors:
            print(f"   ❌ {e}")
        print("   ⚠️  请立即修复被破坏的不变量或图谱定义，严禁带病提交代码！")
        print("=" * 80 + "\n")
        if exit_on_error:
            sys.exit(1)
        return 1

    def _run_preflight_artifact_guards() -> int:
        art_report = evaluate_artifact_guards(
            project_root,
            data,
            strict_artifacts=strict_artifacts,
            quiet=False,
            quiet_when_empty=True,
        )
        if art_report["failed"] > 0:
            print("   ⚠️  请立即修复不达标的产出物/视觉基线后再提交！")
            print("=" * 80 + "\n")
            if exit_on_error:
                sys.exit(1)
            return 1
        return 0

    if staged:
        diff_cmd = ["git", "diff", "--cached", "-U0"]
        names_cmd = ["git", "diff", "--cached", "--name-only"]
    else:
        diff_cmd = ["git", "diff", "HEAD", "-U0"]
        names_cmd = ["git", "status", "--porcelain"]

    res_diff = subprocess.run(diff_cmd, capture_output=True, encoding="utf-8", errors="replace", cwd=project_root)
    diff_files, changed_lines, changed_code = parse_unified_zero_diff(res_diff.stdout)

    if staged:
        res_names = subprocess.run(names_cmd, capture_output=True, encoding="utf-8", errors="replace", cwd=project_root)
        all_changed = sorted({l.strip().strip('"') for l in res_names.stdout.splitlines() if l.strip()} | diff_files)
    else:
        res_status = subprocess.run(names_cmd, capture_output=True, encoding="utf-8", errors="replace", cwd=project_root)
        status_files: Set[str] = set()
        for line in res_status.stdout.splitlines():
            if line.strip():
                p = line[2:].strip().strip('"')
                if " -> " in p:
                    p = p.split(" -> ", 1)[1].strip('"')
                if p:
                    status_files.add(p)
        all_changed = sorted(status_files | diff_files)

    neurons = data.get("neurons", {})
    if not all_changed:
        print(f"\n✨ 当前 {mode_label} 没有任何待审计变更，全图谱 {guard_count} 道物理守卫完好！\n")
        if run_tests:
            print("[INFO] 工作区无变更，跳过神经元选择性回归测试。")
        return _run_preflight_artifact_guards()

    print(f"\n📁 检测到变更文件 ({len(all_changed)} 个): {', '.join(all_changed)}")

    file_neuron_fanout: Dict[str, int] = {}
    for ninfo in neurons.values():
        for sf in ninfo.get("source_files", []):
            file_neuron_fanout[sf] = file_neuron_fanout.get(sf, 0) + 1

    enclosing_by_file: Dict[str, Set[str]] = {}
    enclosing_spans_by_file: Dict[str, List[SymbolSpan]] = {}
    for cf in all_changed:
        _, ext = os.path.splitext(cf)
        if ext.lower() in PREFLIGHT_SYMBOL_EXTS and changed_lines.get(cf):
            txt = file_cache.get_raw(cf)
            if txt:
                spans = resolve_enclosing_spans(
                    txt,
                    changed_lines[cf],
                    ext=ext,
                    preparsed_spans=file_cache.get_spans(cf),
                )
                enclosing_spans_by_file[cf] = spans
                callables = {sp.bare_name for sp in spans if sp.kind in ("method", "function")}
                enclosing_by_file[cf] = callables if callables else {sp.bare_name for sp in spans}

    activated_neurons: Dict[str, dict] = {}
    all_hit_anchors: Set[str] = set()
    for nid, ninfo in neurons.items():
        src_files = ninfo.get("source_files", [])
        anchors = ninfo.get("anchor_symbols", [])
        matching_files = [f for f in all_changed if any(f.endswith(sf) or sf.endswith(f) for sf in src_files)]
        if not matching_files:
            continue

        hit_anchors: Set[str] = set()
        dedicated_file_hit = False
        for mf in matching_files:
            enc_syms = enclosing_by_file.get(mf, set())
            enc_spans = enclosing_spans_by_file.get(mf, [])
            code_delta = changed_code.get(mf, "")
            for sym in anchors:
                if any(anchor_matches_symbol(sym, es) for es in enc_syms):
                    hit_anchors.add(sym)
                elif enc_spans and _match_structured_scope_spans(enc_spans, sym):
                    hit_anchors.add(sym)
                elif code_delta and compile_symbol_boundary_regex(sym).search(code_delta):
                    hit_anchors.add(sym)
            base_sf = next((sf for sf in src_files if mf.endswith(sf) or sf.endswith(mf)), mf)
            if file_neuron_fanout.get(base_sf, 1) <= 2:
                dedicated_file_hit = True

        if hit_anchors or dedicated_file_hit:
            all_hit_anchors.update(hit_anchors)
            activated_neurons[nid] = {
                "info": ninfo,
                "hit_files": matching_files,
                "hit_anchors": sorted(hit_anchors),
            }

    if not activated_neurons:
        print(
            f"\n✅ 本次变更属于非锚点区调整（如版本号/文档/配置），未直接触碰神经元核心函数；"
            f"全图谱 {len(neurons)} 大中枢、{guard_count} 道物理代码守卫已静默核验 100% 通过！\n"
        )
        if run_tests:
            print("[INFO] 未命中核心神经元，跳过神经元选择性回归测试。")
        return _run_preflight_artifact_guards()

    print(f"\n⚡ 外科手术级影响面定位: 精准点亮 {len(activated_neurons)}/{len(neurons)} 个核心神经元中枢")
    print("-" * 80)
    for nid, payload in activated_neurons.items():
        ninfo = payload["info"]
        synapses = ninfo.get("synaptic_links", [])
        rules = sorted({r for s in synapses for r in s.get("associated_rules", [])})
        print(f"\n🧠 【{nid}】 {ninfo.get('name')}")
        print(f"   📂 触发文件: {', '.join(payload['hit_files'])}")
        if payload["hit_anchors"]:
            print(f"   ⚓ 命中函数/锚点: {', '.join(payload['hit_anchors'])}")
        print(f"   📜 关联铁律 ({len(synapses)} 突触): {', '.join(rules)}")
        for s in synapses:
            s_rules = ", ".join(s.get("associated_rules", []))
            print(f"      • 🏛️  {s.get('domain_archetype')} [{s_rules}]")
            if len(activated_neurons) <= 2:
                for inv in s.get("invariants", []):
                    print(f"          🛡️  {inv}")

    out_edges = find_outgoing_synaptic_edges(data, set(activated_neurons.keys()), all_hit_anchors)
    if out_edges:
        print(f"\n🔗 跨中枢有向突触联动提醒 ({len(out_edges)} 条):")
        for e in out_edges[:4]:
            print(f"   ⚡ [{e['from']}] ➔ [{e['to']}] (w={e['effective_weight']:.2f}): {e['shared_contract']}")

    print(
        f"\n🛡️  【神经脉络物理守卫核验通过】: 全图谱 {len(neurons)} 大中枢、{guard_count} 道代码守卫 "
        f"(全域作用域 + 状态机注释剥离) 100% 完好生效！"
    )
    if warnings:
        print(f"ℹ️  附带提示: 存在 {len(warnings)} 条非阻断图谱警告 (运行 `--validate` 查看)。")

    def _collect_hit_test_nodes() -> List[Tuple[str, dict]]:
        t_nodes: List[Tuple[str, dict]] = []
        for nid, payload in activated_neurons.items():
            ninfo = payload["info"]
            t_nodes.append((nid, ninfo))
            for s_idx, s in enumerate(ninfo.get("synaptic_links", []), 1):
                t_nodes.append((f"{nid}.synapse#{s_idx}", s))
        for e in out_edges:
            t_nodes.append((f"edge({e.get('from')}->{e.get('to')})", e))
        return t_nodes

    if run_tests:
        test_nodes = _collect_hit_test_nodes()
        specs, skipped = _collect_tests_from_nodes(test_nodes, data, project_root)
        tests_ok = run_collected_tests(project_root, specs, skipped, default_timeout=test_timeout)
        if not tests_ok:
            print("=" * 80 + "\n")
            if exit_on_error:
                sys.exit(1)
            return 1
    elif auto_tests:
        if os.environ.get("MEMORY_SKIP_PRECOMMIT_TESTS", "").strip().lower() in ("1", "true", "yes"):
            print("⚠️  [MEMORY_SKIP_PRECOMMIT_TESTS=1] 已按环境变量跳过 pre-commit 神经元自动测试（紧急绕过模式）。")
        else:
            test_nodes = _collect_hit_test_nodes()
            precommit_run_all = bool(data.get("precommit_run_tests", False))
            specs, _ = _collect_tests_from_nodes(
                test_nodes,
                data,
                project_root,
                precommit_only=True,
                precommit_run_all=precommit_run_all,
            )
            if specs:
                tests_ok = run_collected_tests(project_root, specs, [], default_timeout=test_timeout)
                if not tests_ok:
                    print("=" * 80 + "\n")
                    if exit_on_error:
                        sys.exit(1)
                    return 1

    if _run_preflight_artifact_guards() != 0:
        return 1

    print("=" * 80 + "\n")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Project Neuron Audit & Biomimetic Probe v3.0")
    parser.add_argument("--project-root", "-d", default=DEFAULT_ROOT, help="项目根目录")
    parser.add_argument("--list", action="store_true", help="列出全部核心神经元清单与有向突触统计")
    parser.add_argument("--inspect", type=str, metavar="QUERY", help="深度检查特定神经元、规则编号或构件关键词")
    parser.add_argument("--touch", type=str, metavar="TARGET", help="模拟触碰代码位置 (例: 'src/engine.py:500' 或 'process_batch')")
    parser.add_argument("--preflight", action="store_true", help="基于 Git 变更精准计算点亮的神经元并校验全图谱守卫")
    parser.add_argument("--validate", action="store_true", help="严格校验神经元 Schema v3.0 白名单与全部代码物理守卫")
    parser.add_argument("--staged", action="store_true", help="仅针对 Git 暂存区 (Staged Index) 快照执行预检或校验")
    parser.add_argument("--guard-debt", action="store_true", help="审计规则负向守卫债务、裸奔守卫与孤儿规则覆盖率")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出 (--guard-debt / --verify-artifacts)")
    parser.add_argument("--strict-antipattern", action="store_true", help="存在未豁免反模式规则缺口时返回退出码 1 (--guard-debt)")
    parser.add_argument("--since-rule", type=int, default=None, metavar="N", help="仅检查 Rule >= N 的反模式合规性 (--guard-debt)")
    parser.add_argument("--verify-artifacts", action="store_true", help="校验图谱中声明的产出物指标与视觉基线契约 (artifact_guards)")
    parser.add_argument("--strict-artifacts", action="store_true", help="严格校验产出物契约：自动启用 --verify-artifacts 并将缺失文件升级为强报错")
    parser.add_argument("--run-tests", action="store_true", help="执行命中神经元（配合 --preflight）或全图谱关联测试")
    parser.add_argument("--auto-tests", action="store_true", help="配合 --preflight 自动执行命中神经元的 run_on_precommit 回归测试")
    parser.add_argument("--test-timeout", type=int, default=120, metavar="SEC", help="单条测试命令超时秒数 (默认 120)")

    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)

    args = parser.parse_args()
    project_root = os.path.abspath(args.project_root)
    data = load_neurons_data(project_root, staged=args.staged)

    exit_code = 0
    ran_any = False

    if args.list:
        cmd_list(data)
        ran_any = True
    if args.inspect:
        cmd_inspect(data, args.inspect)
        ran_any = True
    if args.touch:
        cmd_touch(project_root, data, args.touch)
        ran_any = True
    if args.validate:
        v_errors, _, _ = validate_graph(
            project_root,
            data,
            staged=args.staged,
            quiet=False,
            exit_on_error=False,
        )
        if v_errors:
            exit_code = 1
        ran_any = True
    if args.guard_debt:
        rc = cmd_guard_debt(
            project_root,
            data,
            staged=args.staged,
            as_json=args.json,
            strict_antipattern=args.strict_antipattern,
            since_rule=args.since_rule,
            exit_on_error=False,
        )
        if rc != 0:
            exit_code = 1
        ran_any = True
    if args.preflight:
        rc = cmd_preflight(
            project_root,
            data,
            staged=args.staged,
            run_tests=args.run_tests,
            auto_tests=args.auto_tests,
            test_timeout=args.test_timeout,
            exit_on_error=False,
            strict_artifacts=args.strict_artifacts,
        )
        if rc != 0:
            exit_code = 1
        ran_any = True
    elif args.run_tests:
        rc = cmd_run_tests(
            project_root,
            data,
            test_timeout=args.test_timeout,
            exit_on_error=False,
        )
        if rc != 0:
            exit_code = 1
        ran_any = True

    if args.verify_artifacts or (args.strict_artifacts and not args.preflight):
        rc = cmd_verify_artifacts(
            project_root,
            data,
            strict_artifacts=args.strict_artifacts,
            as_json=args.json,
            exit_on_error=False,
        )
        if rc != 0:
            exit_code = 1
        ran_any = True

    if not ran_any:
        parser.print_help()
        sys.exit(0)
    if exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
