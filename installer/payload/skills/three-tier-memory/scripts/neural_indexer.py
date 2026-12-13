#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
neural_indexer.py (v3.0 Hippocampus Engine) - 海马体全量符号与铁律切片自动索引器
==============================================================================
零第三方依赖（100% Python 3.8+ 标准库 + SQLite3 FTS5），毫秒级增量/全量扫描：
1. `code_symbols`：全库源码模块/类/方法精确起止行号 `(start_line, end_line)` 与所属神经元；
2. `rules_catalog`：全部铁律的热雷达摘要 + 冷归档分卷精确 `(archive_file, start_line,
   end_line, byte_offset, byte_len)` 字节级切片坐标；
3. 自动突触织网：正则提取每条铁律中的源码文件名、函数/类名与动态神经元词表，自动将未手工写入
   `PROJECT_NEURONS.json` 的孤儿规则挂接至对应源码文件与神经元中枢；
4. 中英/代码混合 FTS5 倒排索引（CJK 双字切分 + 标识符词根拆分），支撑 `neural_router.py`
   与 MCP Server 毫秒级突触唤醒。
==============================================================================
"""

import argparse
import fnmatch
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from typing import Dict, List, Optional, Set, Tuple

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from neuron_audit import (  # noqa: E402
    BRACE_EXTS,
    SymbolSpan,
    normalize_bare_symbol,
    parse_code_symbols,
)

DEFAULT_ROOT = (
    os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
    if os.path.basename(SCRIPT_DIR) in ("tools", "scripts")
    else os.getcwd()
)

DB_REL_PATH = ".memory_cache/hippocampus.db"
INDEXABLE_CODE_EXTS = {".rb", ".py", ".html", ".htm"} | BRACE_EXTS
INDEXABLE_STRUCTURED_DOC_EXTS = {
    ".md", ".mdc", ".json", ".yaml", ".yml", ".toml", ".ps1", ".sh", ".sql",
}
INDEXABLE_ALL_EXTS = INDEXABLE_CODE_EXTS | INDEXABLE_STRUCTURED_DOC_EXTS
EXCLUDED_DOC_REL_PREFIXES = (
    "docs/rules/",
    "docs/changelogs/",
    "docs/chat_archive/",
    ".memory_cache/",
    "dist/",
    "node_modules/",
    "__pycache__/",
)
EXCLUDED_DOC_FILENAMES = {
    "docs/RULES_RADAR_INDEX.md",
    "docs/CRITICAL_RULES_ARCHIVE.md",
    "docs/CHANGELOG_ARCHIVE.md",
}
_EXCLUDED_PATH_SEGMENTS = {
    ".git", ".memory_cache", "__pycache__", "node_modules", "dist",
    "build", "target", ".venv", "venv", "python_embed", "python_libs",
    "temp_scratch", "releases",
}
CJK_STOP_SPLIT_RE = re.compile(r"[的与和及或是在把被将对从向到于并及其之了着过而但若当使让由按经为中上下内外交给]")
ASCII_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_?!]*|\d+")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
BACKTICK_IDENT_RE = re.compile(r"`([A-Za-z_@$][A-Za-z0-9_?!.:#]*)`")
BARE_SNAKE_IDENT_RE = re.compile(r"\b([a-z][a-z0-9_]{3,}[?!]?|[A-Z][A-Za-z0-9]+(?:#[a-z_][a-z0-9_?!]*)?)\b")


# ==============================================================================
# 1. CJK + Code Hybrid Tokenizer for SQLite FTS5
# ==============================================================================

def split_code_identifier(ident: str) -> List[str]:
    clean = ident.strip("`@$:")
    parts = [clean.lower()]
    sub = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", clean)
    for tok in re.split(r"[_\-./:#]+|\s+", sub):
        t = tok.strip("?!").lower()
        if len(t) >= 2 and t not in parts:
            parts.append(t)
    return parts


def tokenize_for_fts(text: str, is_query: bool = False) -> List[str]:
    """Generate hybrid ASCII + CJK bigram tokens for FTS5 indexing and BM25 querying."""
    if not text:
        return []
    tokens: List[str] = []
    seen: Set[str] = set()

    def add_tok(t: str):
        if t and t not in seen:
            seen.add(t)
            tokens.append(t)

    for m in ASCII_TOKEN_RE.finditer(text):
        raw = m.group(0)
        for sub in split_code_identifier(raw):
            add_tok(sub)

    for m in CJK_RUN_RE.finditer(text):
        chunk_full = m.group(0)
        sub_runs = CJK_STOP_SPLIT_RE.split(chunk_full) if is_query else [chunk_full]
        for run in sub_runs:
            L = len(run)
            if L == 0:
                continue
            if L == 1:
                if not is_query:
                    add_tok(run)
            else:
                for i in range(L - 1):
                    bg = run[i:i + 2]
                    if is_query and CJK_STOP_SPLIT_RE.search(bg):
                        continue
                    add_tok(bg)
    return tokens


# ==============================================================================
# 2. Tracked Source Files & Neuron Affinity Discovery
# ==============================================================================

def _is_excluded_index_path(rel_path: str) -> bool:
    """Return True if `rel_path` belongs to memory archives/caches or ignored build/vendor directories."""
    norm = rel_path.replace("\\", "/").lstrip("./")
    if not norm:
        return True
    if norm in EXCLUDED_DOC_FILENAMES:
        return True
    for pref in EXCLUDED_DOC_REL_PREFIXES:
        if norm.startswith(pref):
            return True
    parts = norm.split("/")
    if any(seg in _EXCLUDED_PATH_SEGMENTS for seg in parts[:-1]):
        return True
    return False


def _load_gitignore_patterns(project_root: str) -> Tuple[Set[str], List[str]]:
    """Parse `.gitignore` directory and glob patterns for non-git `os.walk` fallback."""
    exact_dirs: Set[str] = set()
    globs: List[str] = []
    gi_path = os.path.join(project_root, ".gitignore")
    if not os.path.isfile(gi_path):
        return exact_dirs, globs
    try:
        with open(gi_path, "r", encoding="utf-8", errors="ignore") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or line.startswith("!"):
                    continue
                pat = line.lstrip("./").rstrip("/")
                if not pat:
                    continue
                if "/" not in pat and not any(ch in pat for ch in "*?["):
                    exact_dirs.add(pat)
                globs.append(pat)
    except OSError:
        pass
    return exact_dirs, globs


def _matches_gitignore_glob(rel_path: str, name: str, globs: List[str]) -> bool:
    for pat in globs:
        if "/" in pat:
            if fnmatch.fnmatch(rel_path, pat) or rel_path.startswith(pat + "/"):
                return True
        else:
            if fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_path, pat):
                return True
    return False


def list_repo_source_files(project_root: str) -> List[str]:
    files: List[str] = []
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-files"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=project_root,
        )
        if res.returncode == 0 and res.stdout.strip():
            for line in res.stdout.splitlines():
                rel = line.strip().strip('"').replace("\\", "/")
                if not rel or _is_excluded_index_path(rel):
                    continue
                _, ext = os.path.splitext(rel)
                if ext.lower() in INDEXABLE_ALL_EXTS and os.path.isfile(os.path.join(project_root, rel)):
                    files.append(rel)
            return sorted(set(files))
    except OSError:
        pass

    gi_dirs, gi_globs = _load_gitignore_patterns(project_root)
    ignore_dirs = _EXCLUDED_PATH_SEGMENTS | gi_dirs
    for root, dirs, fnames in os.walk(project_root):
        rel_root = os.path.relpath(root, project_root).replace("\\", "/")
        if rel_root == ".":
            rel_root = ""
        kept_dirs: List[str] = []
        for d in dirs:
            if d in ignore_dirs:
                continue
            rel_dir = f"{rel_root}/{d}" if rel_root else d
            if any((rel_dir + "/").startswith(pref) for pref in EXCLUDED_DOC_REL_PREFIXES):
                continue
            if gi_globs and _matches_gitignore_glob(rel_dir, d, gi_globs):
                continue
            kept_dirs.append(d)
        dirs[:] = kept_dirs
        for fn in fnames:
            _, ext = os.path.splitext(fn)
            if ext.lower() not in INDEXABLE_ALL_EXTS:
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, project_root).replace("\\", "/")
            if _is_excluded_index_path(rel):
                continue
            if gi_globs and _matches_gitignore_glob(rel, fn, gi_globs):
                continue
            files.append(rel)
    return sorted(set(files))


def load_neuron_graph_safe(project_root: str) -> dict:
    p = os.path.join(project_root, "docs", "PROJECT_NEURONS.json")
    if not os.path.isfile(p):
        return {"neurons": {}, "synaptic_edges": []}
    try:
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            return json.load(f)
    except Exception:
        return {"neurons": {}, "synaptic_edges": []}


# ==============================================================================
# 3. Hot/Radar Summaries & Cold Rule Byte-Exact Slice Parser
# ==============================================================================

def parse_radar_summaries(project_root: str) -> Dict[int, Tuple[str, str, str]]:
    """
    Return dict[rule_id -> (title, radar_summary, domain_tag)] harvested from
    `docs/RULES_RADAR_INDEX.md` (preferred v3.0) and `PROJECT_HANDOVER.md`.
    """
    catalog: Dict[int, Tuple[str, str, str]] = {}

    radar_path = os.path.join(project_root, "docs", "RULES_RADAR_INDEX.md")
    if os.path.isfile(radar_path):
        with open(radar_path, "r", encoding="utf-8", errors="ignore") as f:
            cur_domain = "通用工程铁律"
            for line in f:
                s = line.strip()
                hm = re.match(r"^#{2,3}\s+(?:\d+\.\s*)?(.+)$", s)
                if hm:
                    cur_domain = hm.group(1).strip()
                    continue
                tm = re.match(r"^\|\s*\*\*?Rule\s+(\d+)\*\*?\s*\|\s*([^|]+)\|\s*([^|]+)\|", s)
                if tm:
                    rid = int(tm.group(1))
                    dom = tm.group(2).strip().strip("`")
                    if dom.upper() == "RESERVED":
                        continue
                    summary = tm.group(3).strip()
                    title = summary.split("：", 1)[0].split(":", 1)[0].split("—", 1)[0].strip()[:100]
                    catalog[rid] = (title, summary, dom or cur_domain)
                    continue
                bm = re.match(r"^-\s*\*\*Rule\s+(\d+)\s*[:：]\s*([^*]+)\*\*[:：\s]*(.*)$", s)
                if bm:
                    rid = int(bm.group(1))
                    title = bm.group(2).strip()
                    rest = bm.group(3).strip()
                    summary = f"{title}：{rest}" if rest else title
                    catalog[rid] = (title, summary, cur_domain)

    handover_path = os.path.join(project_root, "PROJECT_HANDOVER.md")
    if os.path.isfile(handover_path):
        with open(handover_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
        cur_domain = "核心工程铁律"
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            hm = re.match(r"^###\s+(?:\d+\.\s*)?(.+?)(?:\s*\(\d+\s*条\))?$", line)
            if hm:
                cur_domain = hm.group(1).strip()
                i += 1
                continue
            bm = re.match(r"^-\s*\*\*Rule\s+([0-9~&\s]+?)\s*[:：]\s*(.+?)\*\*(?:[:：\s]*(.*))?$", line)
            if bm:
                raw_ids = bm.group(1)
                title = bm.group(2).strip()
                inline_tail = (bm.group(3) or "").strip()
                if "详见冷记忆归档" in inline_tail or "早期与中期铁律全景" in title:
                    i += 1
                    continue
                detail_lines = [inline_tail] if inline_tail else []
                if i + 1 < len(lines) and lines[i + 1].startswith("  - "):
                    sub = re.sub(r"^\s*-\s*\*?机理与防线\*?[:：]?\s*", "", lines[i + 1]).strip()
                    detail_lines.append(sub)
                summary = f"{title} — {' '.join(detail_lines)}".strip(" —")

                ids_to_set: List[int] = []
                for rng in re.finditer(r"(\d+)\s*[~]\s*(\d+)", raw_ids):
                    a, b = int(rng.group(1)), int(rng.group(2))
                    if b - a <= 10:
                        ids_to_set.extend(range(a, b + 1))
                for num in re.findall(r"\d+", raw_ids):
                    v = int(num)
                    if v not in ids_to_set:
                        ids_to_set.append(v)

                for rid in ids_to_set:
                    if rid not in catalog:
                        catalog[rid] = (title, summary, cur_domain)
            i += 1

    return catalog


def parse_cold_archive_slices(project_root: str) -> Dict[int, dict]:
    """
    Scan `docs/rules/RULES_*.md` and `docs/CRITICAL_RULES_ARCHIVE.md` in binary mode
    to extract byte-exact slices `(archive_file, start_line, end_line, byte_offset, byte_len, title, body)`.
    """
    shard_glob = sorted(glob.glob(os.path.join(project_root, "docs", "rules", "*.md")))
    main_arc = os.path.join(project_root, "docs", "CRITICAL_RULES_ARCHIVE.md")
    archive_paths = shard_glob + ([main_arc] if os.path.isfile(main_arc) else [])

    slices: Dict[int, dict] = {}

    for fpath in archive_paths:
        rel_path = os.path.relpath(fpath, project_root).replace("\\", "/")
        with open(fpath, "rb") as bf:
            raw_bytes = bf.read()
        raw_lines = raw_bytes.splitlines(keepends=True)
        n_lines = len(raw_lines)
        offsets = [0] * (n_lines + 1)
        for idx, bline in enumerate(raw_lines):
            offsets[idx + 1] = offsets[idx] + len(bline)

        decoded_lines = [b.decode("utf-8", errors="replace").rstrip("\r\n") for b in raw_lines]
        is_001_100 = "RULES_001_100" in os.path.basename(fpath)

        headers: List[Tuple[int, List[int], str, bool]] = []
        for idx, dline in enumerate(decoded_lines):
            ln = idx + 1
            if is_001_100:
                m_num = re.match(r"^(\d+)\.\s+\*\*(.+?)\*\*[:：\s]*(.*)$", dline)
                if m_num:
                    rid = int(m_num.group(1))
                    if 1 <= rid <= 100:
                        headers.append((ln, [rid], m_num.group(2).strip(), False))
                        continue

            m_hdr = re.match(r"^\s*(#{2,4})\s+Rule\s+([0-9~&\-\s,、]+?)(?:(\s+深化.*?)|[:：\s]+(.+))?$", dline)
            if m_hdr:
                hashes = m_hdr.group(1)
                raw_ids = m_hdr.group(2).strip()
                deepen = m_hdr.group(3) or ""
                rest_title = (m_hdr.group(4) or deepen or "").strip()
                ids: List[int] = []
                skip_overview = False
                for rng in re.finditer(r"(\d+)\s*[~\-]\s*(\d+)", raw_ids):
                    a, b = int(rng.group(1)), int(rng.group(2))
                    if b - a > 15:
                        skip_overview = True
                    else:
                        ids.extend(range(a, b + 1))
                if skip_overview:
                    continue
                for num in re.findall(r"\d+", raw_ids):
                    v = int(num)
                    if v not in ids:
                        ids.append(v)
                if ids and len(hashes) >= 3:
                    is_deep = "深化" in dline or "补充" in dline
                    headers.append((ln, ids, rest_title.lstrip(":：- "), is_deep))

        for h_idx, (s_ln, rids, h_title, is_deep) in enumerate(headers):
            if h_idx + 1 < len(headers):
                e_ln = headers[h_idx + 1][0] - 1
            else:
                e_ln = n_lines
            while e_ln > s_ln and decoded_lines[e_ln - 1].strip() in ("", "---"):
                e_ln -= 1

            b_off = offsets[s_ln - 1]
            b_len = offsets[e_ln] - b_off
            body_txt = "\n".join(decoded_lines[s_ln - 1:e_ln])

            for rid in rids:
                if rid in slices and is_deep:
                    prev = slices[rid]
                    if prev["archive_file"] == rel_path and s_ln > prev["end_line"]:
                        new_end = e_ln
                        prev["end_line"] = new_end
                        prev["byte_len"] = offsets[new_end] - prev["byte_offset"]
                        prev["body"] = "\n".join(decoded_lines[prev["start_line"] - 1:new_end])
                        continue
                slices[rid] = {
                    "archive_file": rel_path,
                    "start_line": s_ln,
                    "end_line": e_ln,
                    "byte_offset": b_off,
                    "byte_len": b_len,
                    "title": h_title,
                    "body": body_txt,
                }

    return slices


def distill_cold_summary(title: str, body: str) -> str:
    """Create a crisp 1-line radar summary when a rule was only in cold archive."""
    for line in body.splitlines()[1:]:
        s = line.strip()
        if "铁律" in s or "底层防线" in s or "核心防线" in s:
            cleaned = re.sub(r"^[-*\d.\s]+|\*\*.*?\*\*[:：]?\s*", "", s).strip()
            if len(cleaned) >= 12:
                return f"{title} — {cleaned[:180]}"
    first_bullet = ""
    for line in body.splitlines()[1:]:
        s = re.sub(r"^[-*\d.\s]+", "", line.strip())
        if len(s) >= 10:
            first_bullet = s[:160]
            break
    return f"{title} — {first_bullet}".strip(" —")[:220]


# ==============================================================================
# 4. Universal Orphan-Rule -> Symbol / File / Neuron Synaptic Weaver
# ==============================================================================

DEFAULT_DOMAIN_AFFINITY = {
    "NEURON_HLR_CULLING": ["消隐", "hlr", "遮挡", "射线", "raytest", "tv_grid", "视锥", "剪影", "轮廓", "共面", "软边", "高模", "扫描线"],
    "NEURON_SECTION_CUT": ["剖切", "截面", "section_cut", "section_hatch", "切口", "active_section_plane", "hatch"],
    "NEURON_BLOCK_ASSEMBLY": ["图块", "成块", "嵌套块", "非等比", "装配体", "xref", "bypass", "cad块", "lwpolyline", "bulge", "多段线", "块签名", "point3d"],
    "NEURON_DIMENSION_ENGINE": ["尺寸", "标注", "标高", "净空", "dim-", "dimension", "字高", "起止符"],
    "NEURON_MATERIAL_SHADING": ["材质", "贴图", "纹理", "吸管", "浮标", "法线翻转", "aci", "truecolor", "染色", "foregroundcolor", "前景色"],
    "NEURON_PDF_VECTOR_PAINTER": ["pdf", "矢量", "奇偶填充", "dctdecode", "图册", "混合渲染"],
    "NEURON_DETAIL_MASK": ["大样", "遮罩", "孔洞", "组合图纸", "立面索引", "剖切符号", "母图索引", "独显", "detail"],
    "NEURON_LEADER_ENGINE": ["引线", "leader", "箭头", "词库", "mtext", "多联"],
    "NEURON_TITLEBLOCK_AND_IPC_BRIDGE": ["图框", "图签", "目录", "cef", "htmldialog", "win32", "ascii", "ctb", "ltscale", "pat", "dxf_bridge", "独占锁", "json", "bom", "前端"],
}


def compute_dynamic_neuron_vocab(neurons: dict) -> Dict[str, Set[str]]:
    """Build universal per-neuron token vocabulary from PROJECT_NEURONS.json for arbitrary projects."""
    vocab: Dict[str, Set[str]] = {}
    for nid, ninfo in neurons.items():
        parts = [ninfo.get("name", ""), ninfo.get("description", "")]
        parts.extend(ninfo.get("anchor_symbols", []))
        parts.extend(ninfo.get("keywords", []))
        for syn in ninfo.get("synaptic_links", []):
            parts.append(syn.get("domain_archetype", ""))
            parts.extend(syn.get("invariants", [])[:2])
        toks = set(tokenize_for_fts(" ".join(parts), is_query=True))
        vocab[nid] = {t for t in toks if len(t) >= 2}
    return vocab


def build_hippocampus_index(project_root: str, force: bool = False, quiet: bool = False) -> dict:
    t0 = time.perf_counter()
    project_root = os.path.abspath(project_root)
    cache_dir = os.path.join(project_root, ".memory_cache")
    os.makedirs(cache_dir, exist_ok=True)
    db_path = os.path.join(project_root, DB_REL_PATH)

    src_files = list_repo_source_files(project_root)
    doc_files = [
        p for p in (
            [os.path.join(project_root, "PROJECT_HANDOVER.md"),
             os.path.join(project_root, "docs", "RULES_RADAR_INDEX.md"),
             os.path.join(project_root, "docs", "CRITICAL_RULES_ARCHIVE.md"),
             os.path.join(project_root, "docs", "PROJECT_NEURONS.json")]
            + sorted(glob.glob(os.path.join(project_root, "docs", "rules", "*.md")))
        )
        if os.path.isfile(p)
    ]

    tracked_fingerprints: Dict[str, Tuple[int, int, str]] = {}
    for rel in src_files:
        fp = os.path.join(project_root, rel)
        st = os.stat(fp)
        tracked_fingerprints[rel] = (st.st_mtime_ns, st.st_size, "code")
    for fp in doc_files:
        rel = os.path.relpath(fp, project_root).replace("\\", "/")
        st = os.stat(fp)
        tracked_fingerprints[rel] = (st.st_mtime_ns, st.st_size, "doc")

    if not force and os.path.isfile(db_path):
        try:
            con = sqlite3.connect(db_path)
            rows = con.execute("SELECT rel_path, mtime_ns, size_bytes FROM meta_files").fetchall()
            cached_map = {r[0]: (r[1], r[2]) for r in rows}
            cur_map = {k: (v[0], v[1]) for k, v in tracked_fingerprints.items()}
            if cached_map == cur_map:
                sym_cnt = con.execute("SELECT COUNT(*) FROM code_symbols").fetchone()[0]
                rule_cnt = con.execute("SELECT COUNT(*) FROM rules_catalog WHERE status='active'").fetchone()[0]
                con.close()
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return {
                    "rebuilt": False,
                    "db_path": db_path,
                    "elapsed_ms": round(elapsed_ms, 2),
                    "source_files": len(src_files),
                    "code_symbols": sym_cnt,
                    "active_rules": rule_cnt,
                }
            con.close()
        except Exception:
            pass

    graph = load_neuron_graph_safe(project_root)
    neurons = graph.get("neurons", {})
    dynamic_neuron_vocab = compute_dynamic_neuron_vocab(neurons)

    file_fanout: Dict[str, int] = {}
    dedicated_file_neurons: Dict[str, List[str]] = {}
    symbol_to_neurons: Dict[str, Set[str]] = {}
    explicit_rule_neurons: Dict[int, Set[str]] = {}

    for nid, ninfo in neurons.items():
        for sf in ninfo.get("source_files", []):
            file_fanout[sf] = file_fanout.get(sf, 0) + 1
        for anc in ninfo.get("anchor_symbols", []):
            symbol_to_neurons.setdefault(normalize_bare_symbol(anc), set()).add(nid)
        for syn in ninfo.get("synaptic_links", []):
            for r_str in syn.get("associated_rules", []):
                for num in re.findall(r"\d+", r_str):
                    explicit_rule_neurons.setdefault(int(num), set()).add(nid)
            for g in syn.get("code_guards", []):
                if g.get("scope"):
                    symbol_to_neurons.setdefault(normalize_bare_symbol(g["scope"]), set()).add(nid)

    for nid, ninfo in neurons.items():
        for sf in ninfo.get("source_files", []):
            if file_fanout.get(sf, 1) <= 2:
                dedicated_file_neurons.setdefault(sf, []).append(nid)

    all_symbol_rows: List[tuple] = []
    known_bare_symbols: Dict[str, List[Tuple[str, List[str]]]] = {}
    total_code_lines = 0

    for rel in src_files:
        fpath = os.path.join(project_root, rel)
        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        total_code_lines += len(content.splitlines())
        _, ext = os.path.splitext(rel)
        spans: List[SymbolSpan] = parse_code_symbols(content, ext=ext)

        for sp in spans:
            nids = set(symbol_to_neurons.get(sp.bare_name, set()))
            if not nids and rel in dedicated_file_neurons:
                nids.update(dedicated_file_neurons[rel])
            nid_list = sorted(nids)
            known_bare_symbols.setdefault(sp.bare_name, []).append((rel, nid_list))
            fts_toks = " ".join(tokenize_for_fts(f"{sp.bare_name} {sp.qualified_name} {rel} {sp.signature}"))
            all_symbol_rows.append((
                rel,
                sp.name,
                sp.bare_name,
                sp.qualified_name,
                sp.kind,
                sp.start_line,
                sp.end_line,
                sp.parent_scope,
                sp.signature,
                json.dumps(nid_list, ensure_ascii=False),
                fts_toks,
            ))

    radar_map = parse_radar_summaries(project_root)
    cold_map = parse_cold_archive_slices(project_root)
    max_rule_id = max(list(radar_map.keys()) + list(cold_map.keys()) + [0])

    src_basenames = {os.path.basename(sf): sf for sf in src_files}
    rule_rows: List[tuple] = []
    orphan_bridged_count = 0
    explicit_count = 0

    for rid in range(1, max_rule_id + 1):
        r_info = radar_map.get(rid)
        c_info = cold_map.get(rid)

        if r_info is None and c_info is None:
            rule_rows.append((
                rid,
                f"Rule {rid}",
                "reserved_gap",
                f"[历史跳号预留] Rule {rid}",
                f"历史编号区间未单独分配（相邻规则详见 Rule {rid - 1} / Rule {rid + 1}）",
                "历史预留",
                "",
                0,
                0,
                0,
                0,
                "[]",
                "[]",
                "[]",
                0,
                f"rule {rid}",
            ))
            continue

        c_title = c_info["title"] if c_info else ""
        c_body = c_info["body"] if c_info else ""
        if r_info:
            title, radar_summary, domain_tag = r_info
        else:
            title = c_title
            radar_summary = distill_cold_summary(c_title, c_body)
            domain_tag = "冷库归档铁律"

        archive_file = c_info["archive_file"] if c_info else ""
        s_line = c_info["start_line"] if c_info else 0
        e_line = c_info["end_line"] if c_info else 0
        b_off = c_info["byte_offset"] if c_info else 0
        b_len = c_info["byte_len"] if c_info else 0

        combined_txt = f"{title}\n{radar_summary}\n{c_body}"

        linked_files: Set[str] = set()
        for bname, full_rel in src_basenames.items():
            if bname in combined_txt:
                linked_files.add(full_rel)

        linked_syms: Set[str] = set()
        bridged_neurons: Set[str] = set(explicit_rule_neurons.get(rid, set()))
        is_explicit = 1 if bridged_neurons else 0
        if is_explicit:
            explicit_count += 1

        candidate_idents: Set[str] = set()
        for m in BACKTICK_IDENT_RE.finditer(combined_txt):
            candidate_idents.add(normalize_bare_symbol(m.group(1)))
        for m in BARE_SNAKE_IDENT_RE.finditer(combined_txt):
            candidate_idents.add(normalize_bare_symbol(m.group(1)))

        for ident in candidate_idents:
            if len(ident) < 3:
                continue
            if ident in known_bare_symbols:
                linked_syms.add(ident)
                for f_rel, f_nids in known_bare_symbols[ident]:
                    linked_files.add(f_rel)
                    bridged_neurons.update(f_nids)
            elif ident in symbol_to_neurons:
                linked_syms.add(ident)
                bridged_neurons.update(symbol_to_neurons[ident])

        for lf in list(linked_files):
            if lf in dedicated_file_neurons:
                bridged_neurons.update(dedicated_file_neurons[lf])

        if not bridged_neurons and neurons:
            low_blob = combined_txt.lower()
            rule_toks = set(tokenize_for_fts(combined_txt[:800], is_query=True))
            scored_n: List[Tuple[float, str]] = []
            for nid, ninfo in neurons.items():
                kw_list = list(ninfo.get("keywords", [])) + DEFAULT_DOMAIN_AFFINITY.get(nid, [])
                hits = float(sum(2 for kw in kw_list if kw.lower() in low_blob))
                dyn_overlap = len(rule_toks & dynamic_neuron_vocab.get(nid, set()))
                score = hits + dyn_overlap * 0.5
                min_thresh = 1.5 if kw_list else 1.0
                if score >= min_thresh:
                    scored_n.append((score, nid))
            scored_n.sort(reverse=True)
            if scored_n:
                top_score = scored_n[0][0]
                for sc, nid in scored_n[:2]:
                    if sc >= max(1.0, top_score * 0.7):
                        bridged_neurons.add(nid)
                        if not linked_files and neurons[nid].get("source_files"):
                            linked_files.add(neurons[nid]["source_files"][0])

        if not is_explicit and bridged_neurons:
            orphan_bridged_count += 1

        fts_blob = " ".join(tokenize_for_fts(
            f"Rule {rid} {title} {radar_summary} {' '.join(linked_syms)} {' '.join(linked_files)} {c_body[:2500]}"
        ))

        rule_rows.append((
            rid,
            f"Rule {rid}",
            "active",
            title,
            radar_summary,
            domain_tag,
            archive_file,
            s_line,
            e_line,
            b_off,
            b_len,
            json.dumps(sorted(linked_files), ensure_ascii=False),
            json.dumps(sorted(linked_syms)[:25], ensure_ascii=False),
            json.dumps(sorted(bridged_neurons), ensure_ascii=False),
            is_explicit,
            fts_blob,
        ))

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.executescript(
        """
        PRAGMA journal_mode = WAL;
        PRAGMA synchronous = NORMAL;

        DROP TABLE IF EXISTS meta_files;
        DROP TABLE IF EXISTS code_symbols;
        DROP TABLE IF EXISTS code_symbols_fts;
        DROP TABLE IF EXISTS rules_catalog;
        DROP TABLE IF EXISTS rules_fts;

        CREATE TABLE meta_files (
            rel_path TEXT PRIMARY KEY,
            mtime_ns INTEGER NOT NULL,
            size_bytes INTEGER NOT NULL,
            kind TEXT NOT NULL
        );

        CREATE TABLE code_symbols (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file TEXT NOT NULL,
            symbol TEXT NOT NULL,
            bare_name TEXT NOT NULL,
            qualified_name TEXT NOT NULL,
            kind TEXT NOT NULL,
            start_line INTEGER NOT NULL,
            end_line INTEGER NOT NULL,
            parent_scope TEXT NOT NULL,
            signature TEXT NOT NULL,
            neuron_ids TEXT NOT NULL
        );
        CREATE INDEX idx_sym_bare ON code_symbols(bare_name);
        CREATE INDEX idx_sym_file_lines ON code_symbols(file, start_line, end_line);

        CREATE VIRTUAL TABLE code_symbols_fts USING fts5(
            symbol_id UNINDEXED,
            bare_name,
            qualified_name,
            file,
            fts_tokens,
            tokenize='unicode61'
        );

        CREATE TABLE rules_catalog (
            rule_id INTEGER PRIMARY KEY,
            rule_label TEXT NOT NULL,
            status TEXT NOT NULL,
            title TEXT NOT NULL,
            radar_summary TEXT NOT NULL,
            domain_tag TEXT NOT NULL,
            archive_file TEXT NOT NULL,
            start_line INTEGER NOT NULL,
            end_line INTEGER NOT NULL,
            byte_offset INTEGER NOT NULL,
            byte_len INTEGER NOT NULL,
            linked_files TEXT NOT NULL,
            linked_symbols TEXT NOT NULL,
            linked_neurons TEXT NOT NULL,
            explicit_in_graph INTEGER NOT NULL
        );

        CREATE VIRTUAL TABLE rules_fts USING fts5(
            rule_id UNINDEXED,
            rule_label,
            title,
            fts_tokens,
            tokenize='unicode61'
        );
        """
    )

    cur.executemany(
        "INSERT INTO meta_files(rel_path, mtime_ns, size_bytes, kind) VALUES (?, ?, ?, ?)",
        [(k, v[0], v[1], v[2]) for k, v in tracked_fingerprints.items()],
    )

    for row in all_symbol_rows:
        cur.execute(
            """
            INSERT INTO code_symbols(
                file, symbol, bare_name, qualified_name, kind,
                start_line, end_line, parent_scope, signature, neuron_ids
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            row[:10],
        )
        sid = cur.lastrowid
        cur.execute(
            "INSERT INTO code_symbols_fts(symbol_id, bare_name, qualified_name, file, fts_tokens) VALUES (?, ?, ?, ?, ?)",
            (sid, row[2], row[3], row[0], row[10]),
        )

    for rrow in rule_rows:
        cur.execute(
            """
            INSERT INTO rules_catalog(
                rule_id, rule_label, status, title, radar_summary, domain_tag,
                archive_file, start_line, end_line, byte_offset, byte_len,
                linked_files, linked_symbols, linked_neurons, explicit_in_graph
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rrow[:15],
        )
        if rrow[2] == "active":
            cur.execute(
                "INSERT INTO rules_fts(rule_id, rule_label, title, fts_tokens) VALUES (?, ?, ?, ?)",
                (rrow[0], rrow[1], rrow[3], rrow[15]),
            )

    con.commit()
    active_rules_cnt = cur.execute("SELECT COUNT(*) FROM rules_catalog WHERE status='active'").fetchone()[0]
    bridged_total = cur.execute(
        "SELECT COUNT(*) FROM rules_catalog WHERE status='active' AND linked_neurons != '[]'"
    ).fetchone()[0]
    con.close()

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    stats = {
        "rebuilt": True,
        "db_path": db_path,
        "db_size_kb": round(os.path.getsize(db_path) / 1024.0, 1),
        "elapsed_ms": round(elapsed_ms, 1),
        "source_files": len(src_files),
        "total_code_lines": total_code_lines,
        "code_symbols": len(all_symbol_rows),
        "max_rule_id": max_rule_id,
        "active_rules": active_rules_cnt,
        "explicit_graph_rules": explicit_count,
        "auto_bridged_orphan_rules": orphan_bridged_count,
        "total_neuron_linked_rules": bridged_total,
    }

    if not quiet:
        print("\n" + "=" * 76)
        print("🧬 [Hippocampus Indexer v3.0] 海马体全量符号与铁律切片索引编译完成")
        print("=" * 76)
        print(f"  📦 索引数据库: {stats['db_path']} ({stats['db_size_kb']} KB | 耗时 {stats['elapsed_ms']} ms)")
        print(f"  💻 源码全扫描: {stats['source_files']} 个文件 | {stats['total_code_lines']:,} 行源码 | {stats['code_symbols']:,} 个精确符号区间")
        print(
            f"  📜 铁律全入库: Active {stats['active_rules']} 条 (Max Rule {stats['max_rule_id']}) | "
            f"图谱显式绑定 {stats['explicit_graph_rules']} 条 + 自动织网孤儿规则 {stats['auto_bridged_orphan_rules']} 条 "
            f"=> 神经元覆盖 {stats['total_neuron_linked_rules']}/{stats['active_rules']} "
            f"({(stats['total_neuron_linked_rules'] / max(1, stats['active_rules']) * 100):.1f}%)"
        )
        print("=" * 76 + "\n")
    return stats


def main():
    parser = argparse.ArgumentParser(description="Hippocampus Code Symbol & Rule Slice Auto-Indexer v3.0")
    parser.add_argument("--project-root", "-d", default=DEFAULT_ROOT, help="项目根目录")
    parser.add_argument("--force", "-f", action="store_true", help="强制全量重编译索引")
    parser.add_argument("--quiet", "-q", action="store_true", help="静默增量检查")
    args = parser.parse_args()

    res = build_hippocampus_index(args.project_root, force=args.force, quiet=args.quiet)
    if not res["rebuilt"] and not args.quiet:
        print(
            f"⚡ [Hippocampus Cache Hit] 索引已是最新 ({res['elapsed_ms']} ms) — "
            f"{res['code_symbols']:,} 符号区间, {res['active_rules']} 条活跃铁律。"
        )


if __name__ == "__main__":
    main()
