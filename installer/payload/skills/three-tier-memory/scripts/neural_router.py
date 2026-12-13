#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
neural_router.py (v3.0 Thalamus Spreading-Activation Router) - 丘脑突触扩散路由器
==============================================================================
零第三方依赖（100% Python 3.8+ 标准库 + SQLite3 FTS5），提供 CLI 与编程双接口：
1. `neural_wakeup(intent, targets, max_tokens)`:
   靶心定位 -> 有向突触 1 跳电位扩散 (Spreading Activation) -> 无关中枢侧抑制
   (Lateral Inhibition) -> 海马体 `byte_offset` 冷库规则切片 -> 外科手术记忆微胶囊。
2. `slice_rules(rule_ids)`:
   基于 `.memory_cache/hippocampus.db` 记录的精确字节偏移 `O(1)` 毫秒级切出任意
   `Rule N` 冷归档完整详案，零大文件翻阅开销。
3. `locate_symbols(query)`:
   毫秒级返回任意函数/类/模块在十万行源码中的精确定义行号区间 `[Lstart..Lend]`。
==============================================================================
"""

import argparse
import inspect
import json
import os
import re
import sqlite3
import sys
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

from neural_indexer import (  # noqa: E402
    DB_REL_PATH,
    build_hippocampus_index,
    load_neuron_graph_safe,
    tokenize_for_fts,
)
from neuron_audit import (  # noqa: E402
    TOUCH_FILE_EXTS,
    anchor_matches_symbol,
    compile_symbol_boundary_regex,
    detect_unsealed_sensitized_neurons,
    find_outgoing_synaptic_edges,
    find_sensitized_incoming_synaptic_edges,
    normalize_bare_symbol,
)

DEFAULT_ROOT = (
    os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
    if os.path.basename(SCRIPT_DIR) in ("tools", "scripts")
    else os.getcwd()
)

FILE_LINE_MENTION_RE = re.compile(
    r"([A-Za-z0-9_./\\-]+\.(?:rb|py|js|jsx|mjs|cjs|ts|tsx|go|rs|java|cs|c|cpp|cc|h|hpp|swift|kt|html|htm)):(\d+)"
)


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return int(cjk * 0.68 + other * 0.28) + 1


def _open_hippocampus(project_root: str) -> sqlite3.Connection:
    project_root = os.path.abspath(project_root)
    build_hippocampus_index(project_root, force=False, quiet=True)
    db_path = os.path.join(project_root, DB_REL_PATH)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    return con


def _read_cold_byte_slice(project_root: str, archive_file: str, byte_offset: int, byte_len: int) -> str:
    if not archive_file or byte_len <= 0:
        return ""
    fpath = os.path.join(project_root, archive_file.replace("\\", "/"))
    if not os.path.isfile(fpath):
        return ""
    with open(fpath, "rb") as bf:
        bf.seek(max(0, byte_offset))
        chunk = bf.read(byte_len)
    return chunk.decode("utf-8", errors="replace").strip()


def _compress_cold_rule_excerpt(cold_text: str, max_chars: int = 560) -> str:
    """Extract the highest-signal defense lines from a cold rule section within `max_chars`."""
    if not cold_text:
        return ""
    lines = [l.rstrip() for l in cold_text.splitlines() if l.strip()]
    if len(lines) <= 1:
        return cold_text[:max_chars]

    body_lines = lines[1:]
    defense_idx = -1
    for i, l in enumerate(body_lines):
        if any(k in l for k in ("底层防线", "核心防线", "工业级防御", "铁律", "底层架构突破")):
            defense_idx = i
            break

    selected = body_lines[defense_idx:] if defense_idx >= 0 else body_lines
    out: List[str] = []
    used = 0
    for l in selected:
        clean = re.sub(r"^\s+", "  ", l)
        if used + len(clean) + 1 > max_chars:
            remain = max_chars - used
            if remain > 45:
                out.append(clean[:remain].rstrip() + " …")
            break
        out.append(clean)
        used += len(clean) + 1
    return "\n".join(out)


# ==============================================================================
# Core API 1: locate_symbols
# ==============================================================================

def _load_right_brain_safe():
    """Fail-open lazy loader for Right Brain associative engine."""
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import right_brain as _rb  # type: ignore

        return _rb
    except Exception:
        return None


OFFLINE_SYNONYM_DAMPING = 0.55
_MAX_FALLBACK_SYNONYMS_TOTAL = 64
_MAX_FALLBACK_SYNONYMS_PER_CLUSTER = 12
_SYN_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
_SYN_ASCII_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{1,}")
_SYN_SAFE_ASCII_RE = re.compile(r"[a-z0-9_]{2,}")

# Domain-agnostic engineering bilingual fallback clusters used ONLY when right_brain is absent.
_FALLBACK_BILINGUAL_CLUSTERS: Tuple[Tuple[str, ...], ...] = (
    ("pricing", "price", "tier", "quota", "plan", "定价", "价格", "套餐", "权益"),
    ("relay", "handover", "handoff", "checkpoint", "换窗", "接力", "交接", "检查点"),
    ("hang", "freeze", "stuck", "deadlock", "timeout", "卡死", "挂起", "超时", "死锁"),
    ("regression", "degrade", "degradation", "rollback", "退化", "回退", "破坏", "回归"),
    ("perf", "performance", "speedup", "latency", "slow", "提速", "性能", "耗时", "延迟"),
    ("release", "deploy", "pack", "publish", "bundle", "发版", "上线", "打包", "发布"),
    ("visual", "render", "image", "screenshot", "pixel", "视觉", "渲染", "画面", "截图"),
    ("archive", "split", "volume", "compact", "归档", "分卷", "释压", "压缩"),
    ("auth", "security", "permission", "secret", "token", "鉴权", "安全", "权限", "密钥"),
    ("context", "window", "budget", "threshold", "watermark", "上下文", "窗口", "水位", "阈值"),
    ("broadcast", "bulletin", "announcement", "pinned", "广播", "置顶", "公告"),
    ("synonym", "alias", "semantic", "bilingual", "recall", "同义词", "语义", "双语", "召回"),
    ("federation", "federated", "hub", "spoke", "isolation", "联邦", "隔离", "中枢"),
    ("audit", "guard", "validate", "verify", "check", "审计", "守卫", "校验", "门禁"),
    ("index", "indexer", "symbol", "locate", "fts", "索引", "符号", "定位", "检索"),
)


def _clamp_utf8_text(text: str, max_bytes: int) -> str:
    """Safely clamp a UTF-8 string to strictly `<= max_bytes` bytes."""
    if max_bytes <= 0 or not text:
        return ""
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    suffix = "…" if max_bytes >= 4 else ""
    budget = max(0, max_bytes - len(suffix.encode("utf-8")))
    cut = raw[:budget]
    while cut:
        try:
            return cut.decode("utf-8").rstrip() + suffix
        except UnicodeDecodeError:
            cut = cut[:-1]
    return ""


def _extract_synonym_seed_tokens(text: str, fts_tokens: Optional[List[str]] = None) -> List[str]:
    """Build ordered unique seed tokens (FTS tokens + raw CJK runs + ASCII identifiers)."""
    if not text:
        return []
    seeds: List[str] = []
    seen: Set[str] = set()

    def _add(tok: str) -> None:
        s = (tok or "").strip()
        if not s:
            return
        k = s.lower()
        if k not in seen:
            seen.add(k)
            seeds.append(s)

    for tok in (fts_tokens if fts_tokens is not None else tokenize_for_fts(text, is_query=True)):
        _add(tok)
    for m in _SYN_CJK_RUN_RE.finditer(text):
        _add(m.group(0))
    for m in _SYN_ASCII_IDENT_RE.finditer(text):
        _add(m.group(0).lower())
    return seeds


def _fallback_expand_offline_synonyms(
    raw_tokens: List[str],
    project_root: str,
    damping: float = OFFLINE_SYNONYM_DAMPING,
) -> Dict[str, float]:
    """Zero-dependency, zero-network local synonym bridge used when `right_brain` is unavailable."""
    eff_damp = float(damping)
    if not raw_tokens or eff_damp <= 0.0:
        return {}

    orig_set: Set[str] = set()
    cjk_runs: List[str] = []
    for rt in raw_tokens:
        s = str(rt or "").strip()
        if not s:
            continue
        low = s.lower()
        orig_set.add(low)
        stripped = low.strip("._-")
        if stripped:
            orig_set.add(stripped)
        if _SYN_CJK_RUN_RE.fullmatch(s):
            cjk_runs.append(s)
            if len(s) >= 4:
                for i in range(len(s) - 2):
                    orig_set.add(s[i : i + 3])

    if not orig_set:
        return {}

    expanded: Dict[str, float] = {}

    def _apply_cluster(terms: List[str], cap: Optional[int] = None) -> None:
        norm_terms = [str(t).strip().lower() for t in terms if isinstance(t, str) and len(str(t).strip()) >= 2]
        if len(norm_terms) < 2:
            return
        hit = False
        for term in norm_terms:
            if term in orig_set:
                hit = True
                break
            if _SYN_CJK_RUN_RE.fullmatch(term) and any(term in run for run in cjk_runs):
                hit = True
                break
        if not hit:
            return
        added = 0
        for term in norm_terms:
            if len(expanded) >= _MAX_FALLBACK_SYNONYMS_TOTAL:
                return
            if cap is not None and added >= cap:
                return
            if term in orig_set or term in expanded:
                continue
            expanded[term] = eff_damp
            added += 1

    for cluster in _FALLBACK_BILINGUAL_CLUSTERS:
        if len(expanded) >= _MAX_FALLBACK_SYNONYMS_TOTAL:
            break
        _apply_cluster(list(cluster))

    if project_root and len(expanded) < _MAX_FALLBACK_SYNONYMS_TOTAL:
        abs_root = os.path.abspath(os.path.expanduser(project_root))
        graph = load_neuron_graph_safe(abs_root)
        neurons_obj = graph.get("neurons", {})
        if isinstance(neurons_obj, dict):
            for ninfo in neurons_obj.values():
                if not isinstance(ninfo, dict) or len(expanded) >= _MAX_FALLBACK_SYNONYMS_TOTAL:
                    break
                kws = [str(x).strip() for x in (ninfo.get("keywords") or []) if isinstance(x, str) and x.strip()]
                syms = [
                    normalize_bare_symbol(str(x).strip())
                    for x in (ninfo.get("anchor_symbols") or [])
                    if isinstance(x, str) and x.strip()
                ]
                interleaved: List[str] = []
                for i in range(max(len(kws), len(syms))):
                    if i < len(kws):
                        interleaved.append(kws[i])
                    if i < len(syms):
                        interleaved.append(syms[i])
                _apply_cluster(interleaved, cap=_MAX_FALLBACK_SYNONYMS_PER_CLUSTER)

        custom_path = os.path.join(abs_root, "docs", "MEMORY_SYNONYMS.json")
        if os.path.isfile(custom_path) and len(expanded) < _MAX_FALLBACK_SYNONYMS_TOTAL:
            try:
                with open(custom_path, "r", encoding="utf-8") as fh:
                    cdata = json.load(fh)
                if isinstance(cdata, list):
                    for item in cdata:
                        if isinstance(item, list):
                            _apply_cluster(item, cap=_MAX_FALLBACK_SYNONYMS_PER_CLUSTER)
                elif isinstance(cdata, dict):
                    for item in (cdata.get("clusters") or []):
                        if isinstance(item, list):
                            _apply_cluster(item, cap=_MAX_FALLBACK_SYNONYMS_PER_CLUSTER)
                    for ck, cv in cdata.items():
                        if ck in ("$schema", "clusters", "version", "title", "description", "updated_at") or str(ck).startswith("$"):
                            continue
                        if isinstance(cv, list):
                            _apply_cluster([str(ck)] + [str(x) for x in cv], cap=_MAX_FALLBACK_SYNONYMS_PER_CLUSTER)
                        elif isinstance(cv, str) and cv.strip():
                            _apply_cluster([str(ck), cv.strip()], cap=_MAX_FALLBACK_SYNONYMS_PER_CLUSTER)
            except Exception:
                pass

    return expanded


def _expand_offline_synonyms_safe(
    raw_tokens: List[str],
    project_root: str,
    damping: float = OFFLINE_SYNONYM_DAMPING,
) -> Dict[str, float]:
    """Fail-open wrapper delegating to `right_brain.expand_offline_synonyms` with local fallback."""
    eff_damp = float(damping)
    if not raw_tokens or eff_damp <= 0.0:
        return {}
    orig_lower = {str(t or "").strip().lower() for t in raw_tokens if str(t or "").strip()}
    rb = _load_right_brain_safe()
    if rb is not None:
        exp_fn = getattr(rb, "expand_offline_synonyms", None)
        if callable(exp_fn):
            try:
                raw_res = exp_fn(raw_tokens, project_root=project_root, damping=eff_damp)
                if isinstance(raw_res, dict):
                    cleaned: Dict[str, float] = {}
                    for k, v in raw_res.items():
                        ks = str(k or "").strip().lower()
                        if not ks or len(ks) < 2 or ks in orig_lower:
                            continue
                        try:
                            wv = float(v)
                        except (TypeError, ValueError):
                            wv = eff_damp
                        if wv > 0.0:
                            cleaned[ks] = min(wv, eff_damp)
                    return cleaned
            except Exception:
                pass
    return _fallback_expand_offline_synonyms(raw_tokens, project_root=project_root, damping=eff_damp)


def _build_fts_synonym_clauses(
    syn_map: Dict[str, float],
    orig_fts_set: Set[str],
    ascii_only: bool = False,
    limit: int = 24,
) -> List[str]:
    """Translate damped offline synonyms into safe SQLite FTS5 MATCH clauses."""
    if not syn_map or limit <= 0:
        return []
    clauses: List[str] = []
    seen: Set[str] = set()
    for syn_tok in syn_map:
        s = str(syn_tok or "").strip().lower()
        if len(s) < 2:
            continue
        if ascii_only and not s.isascii():
            continue
        clause = ""
        if s.isascii() and _SYN_SAFE_ASCII_RE.fullmatch(s):
            if s in orig_fts_set:
                continue
            clause = f'"{s}"'
        else:
            sub = tokenize_for_fts(s, is_query=True)
            if not sub:
                continue
            if all(t in orig_fts_set for t in sub):
                continue
            if len(sub) == 1:
                clause = f'"{sub[0]}"'
            else:
                clause = "(" + " AND ".join(f'"{t}"' for t in sub[:3]) + ")"
        if clause and clause not in seen:
            seen.add(clause)
            clauses.append(clause)
            if len(clauses) >= limit:
                break
    return clauses


def _match_term_with_synonyms(
    term: str,
    orig_set: Set[str],
    intent_low: str,
    syn_map: Dict[str, float],
) -> Tuple[float, str]:
    """
    Score a neuron keyword or anchor_symbol against original query tokens (`1.0`)
    and damped offline synonyms (`<= 0.55`). Exact original hits always win.
    """
    raw = str(term or "").strip()
    if len(raw) < 2:
        return (0.0, "")
    t_low = raw.lower()
    t_bare = normalize_bare_symbol(raw).lower()

    if t_low in orig_set or (t_bare and t_bare in orig_set):
        return (1.0, raw)
    if _SYN_CJK_RUN_RE.search(t_low):
        if t_low in intent_low:
            return (1.0, raw)
    elif len(t_low) >= 2 and compile_symbol_boundary_regex(t_low).search(intent_low):
        return (1.0, raw)

    if not syn_map:
        return (0.0, "")
    if t_low in syn_map:
        return (min(syn_map[t_low], OFFLINE_SYNONYM_DAMPING), raw)
    if t_bare and t_bare in syn_map:
        return (min(syn_map[t_bare], OFFLINE_SYNONYM_DAMPING), raw)

    term_sub_toks = set(tokenize_for_fts(t_low, is_query=True))
    best_w = 0.0
    best_lbl = ""
    for st, sw in syn_map.items():
        if len(st) < 2:
            continue
        matched = False
        if _SYN_CJK_RUN_RE.fullmatch(st):
            matched = st in t_low
        elif st.isascii():
            matched = st in term_sub_toks
        if matched:
            w = min(float(sw), OFFLINE_SYNONYM_DAMPING)
            if w > best_w:
                best_w = w
                best_lbl = f"{raw}~{st}"
    return (best_w, best_lbl)


def _fetch_federated_hub_broadcast_block(
    project_root: str,
    max_slots: int = 3,
    max_bytes: int = 600,
) -> str:
    """
    Fetch pinned federated `hub_broadcast` block (`<= 3` slots, `<= 600` UTF-8 bytes).
    Standalone non-federated workspaces return `""` with zero overhead and zero side effects.
    """
    rb = _load_right_brain_safe()
    if rb is None:
        return ""
    list_fn = getattr(rb, "list_active_hub_broadcasts", None)
    if not callable(list_fn):
        return ""
    try:
        res = list_fn(project_root, max_slots=max_slots, max_bytes=max_bytes)
        if not isinstance(res, dict) or not bool(res.get("federated")):
            return ""
        formatted = str(res.get("formatted") or "").strip()
        if not formatted:
            return ""
        header = "📡 [联邦全局置顶状态广播]"
        if header not in formatted:
            formatted = f"{header}\n{formatted}"
        if len(formatted.encode("utf-8")) > max_bytes:
            formatted = _clamp_utf8_text(formatted, max_bytes)
        return formatted
    except Exception:
        return ""


def _locate_right_brain_sections(
    project_root: str,
    q: str,
    file_filter: str,
    limit: int,
    has_code_hits: bool,
) -> List[Dict[str, object]]:
    """Fail-open lookup of business `.md`/`.txt` AST sections in Right Brain `doc_sections`."""
    if limit <= 0:
        return []
    rb = _load_right_brain_safe()
    if rb is None:
        return []
    try:
        ff_norm = (file_filter or "").replace("\\", "/").strip()
        ff_low = ff_norm.lower()
        q_low = q.lower()
        explicit_doc = any(ext in ff_low or ext in q_low for ext in (".md", ".txt", ".markdown"))

        scope = rb.resolve_right_brain_scope(project_root)
        db_exists = os.path.isfile(scope["db_path"])
        if explicit_doc or not has_code_hits:
            if rb.discover_business_documents(project_root):
                rb.index_documents(project_root, allow_remote_embed=False)
                db_exists = os.path.isfile(scope["db_path"])
        if not db_exists:
            return []

        results: List[Dict[str, object]] = []
        seen_keys: Set[Tuple[str, int, int]] = set()

        def _add_sec(item: Dict[str, object]) -> None:
            key = (str(item["rel_path"]), int(item["start_line"]), int(item["end_line"]))
            if key not in seen_keys and len(results) < limit:
                seen_keys.add(key)
                results.append(item)

        with rb._open_db(scope["db_path"]) as rcon:
            if ":" in q and not q.startswith("::"):
                parts = q.rsplit(":", 1)
                if parts[1].isdigit():
                    f_part = parts[0].replace("\\", "/")
                    ln = int(parts[1])
                    sec_rows = rcon.execute(
                        """
                        SELECT rel_path, section_title, heading_path, start_line, end_line, summary, dept_id
                        FROM doc_sections
                        WHERE (rel_path = ? OR rel_path LIKE ?) AND start_line <= ? AND end_line >= ?
                        ORDER BY (end_line - start_line) ASC
                        LIMIT ?
                        """,
                        (f_part, f"%{f_part}", ln, ln, limit),
                    ).fetchall()
                    for sr in sec_rows:
                        _add_sec(dict(sr))

            if len(results) < limit:
                sql_ff = "AND rel_path LIKE ?" if ff_norm else ""
                params = [q, f"%{q}%", f"%{q}%"] + ([f"%{ff_norm}%"] if ff_norm else []) + [limit]
                sec_rows = rcon.execute(
                    f"""
                    SELECT rel_path, section_title, heading_path, start_line, end_line, summary, dept_id
                    FROM doc_sections
                    WHERE (section_title = ? OR heading_path LIKE ? OR section_title LIKE ?) {sql_ff}
                    ORDER BY heading_level ASC, rel_path ASC, start_line ASC
                    LIMIT ?
                    """,
                    params,
                ).fetchall()
                for sr in sec_rows:
                    _add_sec(dict(sr))

        if len(results) < limit and (explicit_doc or not has_code_hits):
            rb_res = rb.recall_right_brain(
                project_root=project_root,
                intent=q,
                max_tokens=2000,
                min_score=0.25,
                top_k=max(limit * 2, 6),
                allow_remote_embed=False,
            )
            for hit in rb_res.get("hits", []):
                if hit.get("source_type") != "doc_section":
                    continue
                if ff_low and ff_low not in str(hit.get("rel_path", "")).lower():
                    continue
                _add_sec(
                    {
                        "rel_path": hit["rel_path"],
                        "section_title": hit.get("title", ""),
                        "heading_path": hit["heading_path"],
                        "start_line": hit["start_line"],
                        "end_line": hit["end_line"],
                        "summary": hit.get("summary", ""),
                        "dept_id": hit.get("dept_id", "local"),
                    }
                )

        return results
    except Exception:
        return []


def locate_symbols(
    query: str,
    file_filter: str = "",
    limit: int = 15,
    project_root: str = DEFAULT_ROOT,
) -> str:
    """Locate exact `(file, start_line, end_line, qualified_name, neuron_ids)` for any symbol or file:line."""
    project_root = os.path.abspath(project_root)
    con = _open_hippocampus(project_root)
    q = (query or "").strip()
    if not q:
        con.close()
        return "[INFO] 请提供要查询的函数名、类名或 `file:line` 坐标。"

    rows: List[sqlite3.Row] = []

    if ":" in q and not q.startswith("::"):
        parts = q.rsplit(":", 1)
        if parts[1].isdigit():
            f_part = parts[0].replace("\\", "/")
            ln = int(parts[1])
            rows = con.execute(
                """
                SELECT * FROM code_symbols
                WHERE (file = ? OR file LIKE ?) AND start_line <= ? AND end_line >= ?
                ORDER BY (CASE WHEN kind IN ('method', 'function') THEN 0 ELSE 1 END),
                         (end_line - start_line) ASC
                LIMIT ?
                """,
                (f_part, f"%{f_part}", ln, ln, limit),
            ).fetchall()

    if not rows:
        bare = normalize_bare_symbol(q)
        sql_filter = "AND file LIKE ?" if file_filter else ""
        params_exact = [bare, q] + ([f"%{file_filter}%"] if file_filter else []) + [limit]
        rows = con.execute(
            f"""
            SELECT * FROM code_symbols
            WHERE (bare_name = ? OR qualified_name = ?) {sql_filter}
            ORDER BY (CASE WHEN kind IN ('method', 'function') THEN 0 ELSE 1 END), file ASC, start_line ASC
            LIMIT ?
            """,
            params_exact,
        ).fetchall()

    if not rows:
        toks = tokenize_for_fts(q, is_query=True)
        if toks:
            fts_expr = " OR ".join(f'"{t}"*' for t in toks[:8])
            try:
                rows = con.execute(
                    """
                    SELECT cs.* FROM code_symbols_fts f
                    JOIN code_symbols cs ON cs.id = f.symbol_id
                    WHERE code_symbols_fts MATCH ?
                    ORDER BY bm25(code_symbols_fts) ASC
                    LIMIT ?
                    """,
                    (fts_expr, limit),
                ).fetchall()
            except sqlite3.Error:
                rows = []
        if not rows:
            rows = con.execute(
                "SELECT * FROM code_symbols WHERE bare_name LIKE ? ORDER BY start_line ASC LIMIT ?",
                (f"%{q}%", limit),
            ).fetchall()
        if not rows:
            seed_toks = _extract_synonym_seed_tokens(q, toks)
            syn_map = _expand_offline_synonyms_safe(
                seed_toks, project_root=project_root, damping=OFFLINE_SYNONYM_DAMPING
            )
            syn_sym_clauses = _build_fts_synonym_clauses(
                syn_map, set(toks), ascii_only=True, limit=16
            )
            if syn_sym_clauses:
                syn_expr = " OR ".join(syn_sym_clauses)
                sql_ff = "AND cs.file LIKE ?" if file_filter else ""
                syn_params: List[object] = [syn_expr]
                if file_filter:
                    syn_params.append(f"%{file_filter}%")
                syn_params.append(limit)
                try:
                    rows = con.execute(
                        f"""
                        SELECT cs.* FROM code_symbols_fts f
                        JOIN code_symbols cs ON cs.id = f.symbol_id
                        WHERE code_symbols_fts MATCH ? {sql_ff}
                        ORDER BY (CASE WHEN cs.kind IN ('method', 'function') THEN 0 ELSE 1 END),
                                 bm25(code_symbols_fts) ASC
                        LIMIT ?
                        """,
                        syn_params,
                    ).fetchall()
                except sqlite3.Error:
                    rows = []

    con.close()
    doc_rows: List[Dict[str, object]] = []
    if len(rows) < limit:
        doc_rows = _locate_right_brain_sections(
            project_root=project_root,
            q=q,
            file_filter=file_filter,
            limit=limit - len(rows),
            has_code_hits=bool(rows),
        )

    total_hits = len(rows) + len(doc_rows)
    if total_hits == 0:
        return f"🔍 [Symbol Locator] 未检索到与 `{q}` 匹配的源码符号定义。"

    lines_out = [f"📍 **[Hippocampus Symbol Locator]** 检索 `{q}` 命中 **{total_hits}** 处精确定义区间："]
    for r in rows:
        span_len = r["end_line"] - r["start_line"] + 1
        nids = json.loads(r["neuron_ids"] or "[]")
        n_tag = f" | 🧠 `{', '.join(nids)}`" if nids else ""
        lines_out.append(
            f"- `{r['file']}` **L{r['start_line']}..L{r['end_line']}** ({span_len} 行 · `{r['kind']}`) "
            f"— `{r['qualified_name']}`{n_tag}\n"
            f"  ↳ 签名: `{r['signature']}`"
        )
    for ds in doc_rows:
        s_ln = int(ds["start_line"])
        e_ln = int(ds["end_line"])
        span_len = e_ln - s_ln + 1
        dept = str(ds.get("dept_id") or "")
        dept_tag = f" | 🏢 `{dept}`" if dept and dept != "local" else ""
        summary_snip = str(ds.get("summary") or "").replace("\n", " ")[:120]
        lines_out.append(
            f"- `{ds['rel_path']}` **L{s_ln}..L{e_ln}** ({span_len} 行 · `section · RightBrain`) "
            f"— `{ds['heading_path']}`{dept_tag}\n"
            f"  ↳ 摘要: `{summary_snip}`"
        )
    return "\n".join(lines_out)


# ==============================================================================
# Core API 2: slice_rules
# ==============================================================================

def slice_rules(
    rule_ids: List[int],
    max_chars_per_rule: int = 3600,
    project_root: str = DEFAULT_ROOT,
) -> str:
    """Byte-exact O(1) cold archive rule slicer."""
    project_root = os.path.abspath(project_root)
    if not rule_ids:
        return "[INFO] 请提供至少一个整数铁律编号 (例: `[1, 2]`)。"

    clean_ids: List[int] = []
    for x in rule_ids:
        if isinstance(x, int):
            clean_ids.append(x)
        elif isinstance(x, str):
            for num in re.findall(r"\d+", x):
                clean_ids.append(int(num))

    con = _open_hippocampus(project_root)
    out_blocks: List[str] = []

    for rid in clean_ids[:15]:
        row = con.execute("SELECT * FROM rules_catalog WHERE rule_id = ?", (rid,)).fetchone()
        if row is None:
            out_blocks.append(f"### ❌ Rule {rid}: 未在海马体索引中找到该编号")
            continue
        if row["status"] != "active":
            out_blocks.append(f"### ℹ️ Rule {rid}: {row['radar_summary']}")
            continue

        neurons = json.loads(row["linked_neurons"] or "[]")
        files = json.loads(row["linked_files"] or "[]")
        cold_raw = _read_cold_byte_slice(
            project_root, row["archive_file"], row["byte_offset"], row["byte_len"]
        )
        if max_chars_per_rule > 0 and len(cold_raw) > max_chars_per_rule:
            cold_raw = cold_raw[:max_chars_per_rule].rstrip() + "\n… [已按单条上限截断，完整原文见上方冷归档坐标]"

        header_meta = (
            f"### 📜 Rule {rid}: {row['title']}\n"
            f"- **冷归档精确坐标**: `{row['archive_file']}` **L{row['start_line']}..L{row['end_line']}** "
            f"(`offset={row['byte_offset']}, len={row['byte_len']} B`)\n"
            f"- **关联网格中枢**: `{', '.join(neurons) or '通用'}` | **关联源码**: `{', '.join(files[:6]) or '-'}`"
        )
        body = cold_raw if cold_raw else f"- **雷达摘要**: {row['radar_summary']}"
        out_blocks.append(f"{header_meta}\n\n{body}")

    con.close()
    return "\n\n---\n\n".join(out_blocks)


# ==============================================================================
# Core API 3: neural_wakeup (Thalamus Spreading Activation + Surgical Capsule)
# ==============================================================================

def _wakeup_right_brain_fusion(
    project_root: str,
    intent: str,
    targets: List[str],
    max_tokens: int,
    left_used_tokens: int,
    left_bytes: int,
    has_code_symbols: bool,
    has_active_neurons: bool,
    coupled_neurons: Optional[List[str]] = None,
) -> str:
    """Fail-open Corpus Callosum dynamic quota fusion with Right Brain."""
    rb = _load_right_brain_safe()
    if rb is None:
        return ""
    try:
        has_doc_target = any(
            any(ext in (t or "").lower() for ext in (".md", ".txt", ".markdown"))
            for t in targets
        )
        is_doc_dominant = has_doc_target or (not has_code_symbols)

        scope = rb.resolve_right_brain_scope(project_root)
        db_exists = os.path.isfile(scope["db_path"])
        if has_doc_target or (not has_code_symbols and not has_active_neurons):
            if rb.discover_business_documents(project_root):
                rb.index_documents(project_root, allow_remote_embed=False)
                db_exists = os.path.isfile(scope["db_path"])
        if not db_exists:
            return ""

        avail_tokens = max(0, max_tokens - left_used_tokens - 20)
        if avail_tokens < 60:
            return ""

        if is_doc_dominant:
            rb_tokens = min(2200, max(600, int(max_tokens * 0.55)))
            min_score = 0.25
            top_k = 5
        elif coupled_neurons:
            rb_tokens = min(950, max(360, max_tokens - left_used_tokens))
            min_score = 0.34
            top_k = 4
        else:
            rb_tokens = min(750, max(280, max_tokens - left_used_tokens))
            min_score = 0.34
            top_k = 3

        rb_tokens = min(rb_tokens, avail_tokens)

        max_joint_bytes = 5880 if max_tokens <= 5000 else int(max_tokens * 3.0)
        rem_bytes = max_joint_bytes - left_bytes - 4
        if rem_bytes < 160:
            return ""
        rb_tokens = min(rb_tokens, max(60, int(rem_bytes / 2.6)))

        wake_query = (intent or "").strip()
        if not wake_query and targets:
            wake_query = " ".join(targets)
        if not wake_query and coupled_neurons:
            wake_query = " ".join(coupled_neurons)
        if not wake_query:
            return ""

        call_kwargs: Dict[str, object] = {
            "project_root": project_root,
            "intent": wake_query,
            "targets": targets,
            "max_tokens": rb_tokens,
            "min_score": min_score,
            "top_k": top_k,
        }
        if coupled_neurons:
            try:
                sig = inspect.signature(rb.wakeup_right_brain)
                if "coupled_neurons" in sig.parameters or any(
                    p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
                ):
                    call_kwargs["coupled_neurons"] = list(coupled_neurons)
            except (ValueError, TypeError):
                call_kwargs["coupled_neurons"] = list(coupled_neurons)

        try:
            rb_text = rb.wakeup_right_brain(**call_kwargs)
        except TypeError:
            call_kwargs.pop("coupled_neurons", None)
            rb_text = rb.wakeup_right_brain(**call_kwargs)

        if not rb_text:
            return ""

        rb_lines = rb_text.splitlines()
        while len(rb_lines) > 2:
            cand = "\n".join(rb_lines)
            if (
                len(cand.encode("utf-8")) <= rem_bytes
                and (left_used_tokens + estimate_tokens(cand)) <= max_tokens
            ):
                return cand
            rb_lines.pop()

        cand = "\n".join(rb_lines)
        if len(cand.encode("utf-8")) <= rem_bytes and (left_used_tokens + estimate_tokens(cand)) <= max_tokens:
            return cand
        return ""
    except Exception:
        return ""


def _normalize_synaptic_link(raw_syn: dict) -> dict:
    """Normalize `synaptic_links` and optional `domain_archetypes` entries uniformly."""
    if not isinstance(raw_syn, dict):
        return {}
    archetype = (
        raw_syn.get("domain_archetype")
        or raw_syn.get("archetype")
        or raw_syn.get("title")
        or raw_syn.get("name")
        or ""
    )
    rules_raw = raw_syn.get("associated_rules")
    if rules_raw is None:
        rules_raw = raw_syn.get("rules")
    if isinstance(rules_raw, (int, str)):
        assoc_rules = [str(rules_raw)] if str(rules_raw).strip() else []
    elif isinstance(rules_raw, list):
        assoc_rules = [
            f"Rule {r}" if isinstance(r, int) or (isinstance(r, str) and r.strip().isdigit()) else str(r).strip()
            for r in rules_raw
            if str(r).strip()
        ]
    else:
        assoc_rules = []
    if not assoc_rules and raw_syn.get("rules_summary"):
        for num in re.findall(r"\d+", str(raw_syn.get("rules_summary"))):
            assoc_rules.append(f"Rule {num}")

    invariants = [str(x) for x in (raw_syn.get("invariants") or []) if str(x).strip()]
    if not invariants and raw_syn.get("summary"):
        invariants = [str(raw_syn.get("summary")).strip()]

    out = dict(raw_syn)
    out["domain_archetype"] = str(archetype)
    out["associated_rules"] = assoc_rules
    out["invariants"] = invariants
    out["code_guards"] = list(raw_syn.get("code_guards") or [])
    return out


def _iter_neuron_synaptic_links(ninfo: dict) -> List[dict]:
    """Yield normalized links from both `synaptic_links` and optional `domain_archetypes`."""
    items: List[dict] = []
    for key in ("synaptic_links", "domain_archetypes"):
        raw_list = ninfo.get(key)
        if isinstance(raw_list, list):
            for entry in raw_list:
                norm = _normalize_synaptic_link(entry)
                if norm:
                    items.append(norm)
    return items


def _norm_rel_path(path: str) -> str:
    p = (path or "").replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p


def _files_match(path_a: str, path_b: str) -> bool:
    a = _norm_rel_path(path_a)
    b = _norm_rel_path(path_b)
    if not a or not b:
        return False
    return a == b or a.endswith("/" + b) or b.endswith("/" + a)


def _scope_matches_target(scope_str: str, target_sym: str) -> float:
    """Return match score (>0) if `scope_str` matches `target_sym` by exact/suffix/boundary."""
    sc = (scope_str or "").strip()
    ts = (target_sym or "").strip()
    if not sc or not ts:
        return 0.0
    if sc == ts:
        return 12.0
    if anchor_matches_symbol(sc, ts):
        return 10.0
    for tok in re.split(r"[\s,/|;]+", sc):
        if tok and anchor_matches_symbol(tok, ts):
            return 9.0
    if not any(sep in ts for sep in ("#", ".", "::")) and compile_symbol_boundary_regex(ts).search(sc):
        return 8.0
    return 0.0


def _syn_max_rule_id(syn: dict) -> int:
    """Extract highest rule ID for newest-first tie-breaking."""
    best = 0
    for r_str in syn.get("associated_rules", []):
        for num in re.findall(r"\d+", str(r_str)):
            best = max(best, int(num))
    if syn.get("rules_summary"):
        for num in re.findall(r"\d+", str(syn.get("rules_summary"))):
            best = max(best, int(num))
    return best


def _evaluate_syn_target_match(
    syn: dict,
    target_sym_candidates: Set[str],
    pure_file_targets: Set[str],
    file_line_targets: Set[str],
    resolved_sym_files: Set[str],
) -> Tuple[bool, float, Set[int]]:
    """Determine if a synaptic link / domain_archetype precisely matches explicit `--target`s."""
    best_score = 0.0
    matched_guard_indices: Set[int] = set()
    guards = syn.get("code_guards", [])

    for idx, g in enumerate(guards):
        if not isinstance(g, dict):
            continue
        g_scope = (g.get("scope") or "").strip()
        g_file = _norm_rel_path(g.get("file") or "")
        file_hit_pure = bool(g_file and any(_files_match(g_file, pf) for pf in pure_file_targets))
        file_hit_line = bool(g_file and any(_files_match(g_file, flf) for flf in file_line_targets))
        file_hit_resolved = bool(g_file and any(_files_match(g_file, rf) for rf in resolved_sym_files))

        guard_matched = False
        if g_scope and target_sym_candidates:
            sc_hit = max((_scope_matches_target(g_scope, ts) for ts in target_sym_candidates), default=0.0)
            if sc_hit > 0.0:
                bonus = 2.0 if (file_hit_pure or file_hit_line or file_hit_resolved) else 0.0
                best_score = max(best_score, sc_hit + bonus)
                guard_matched = True

        if not guard_matched and file_hit_pure:
            best_score = max(best_score, 7.5)
            guard_matched = True
        elif not guard_matched and file_hit_line and not g_scope:
            best_score = max(best_score, 7.0)
            guard_matched = True

        if guard_matched:
            matched_guard_indices.add(idx)

    link_syms: List[str] = []
    if syn.get("scope"):
        link_syms.append(str(syn["scope"]))
    for key in ("symbols", "anchor_symbols"):
        vals = syn.get(key)
        if isinstance(vals, list):
            link_syms.extend(str(v) for v in vals if str(v).strip())
    for lsym in link_syms:
        for ts in target_sym_candidates:
            sc = _scope_matches_target(lsym, ts)
            if sc > 0.0:
                best_score = max(best_score, sc)

    if best_score == 0.0 and target_sym_candidates:
        has_scoped_guard = any(isinstance(g, dict) and (g.get("scope") or "").strip() for g in guards)
        if not has_scoped_guard:
            text_blob = " ".join([syn.get("domain_archetype", "")] + [str(x) for x in syn.get("invariants", [])])
            for ts in target_sym_candidates:
                if not any(sep in ts for sep in ("#", ".", "::")) and compile_symbol_boundary_regex(ts).search(text_blob):
                    best_score = max(best_score, 6.0)

    return (best_score > 0.0, best_score, matched_guard_indices)


def neural_wakeup(
    intent: str = "",
    targets: Optional[List[str]] = None,
    max_tokens: int = 4500,
    project_root: str = DEFAULT_ROOT,
    include_right_brain: bool = True,
) -> str:
    """
    Generate a high-purity surgical memory capsule (< 6 KB typical, bounded by `max_tokens`):
    1. Exact symbol coordinates (`StartLine..EndLine`) for touched files/lines/functions;
    2. Lateral-inhibited primary neuron(s) + direct invariants & scoped physical guards;
    3. 1-hop directed synaptic cascade warnings (`synaptic_edges`);
    4. Byte-sliced cold archive defenses for top-ranked associated & FTS-matched rules.
    """
    project_root = os.path.abspath(project_root)
    targets = list(targets or [])
    con = _open_hippocampus(project_root)
    graph = load_neuron_graph_safe(project_root)
    neurons: Dict[str, dict] = graph.get("neurons", {})

    file_fanout: Dict[str, int] = {}
    for ninfo in neurons.values():
        for sf in ninfo.get("source_files", []):
            file_fanout[sf] = file_fanout.get(sf, 0) + 1

    explicit_rule_ids: Set[int] = set()
    resolved_symbols: List[sqlite3.Row] = []
    seen_sym_ids: Set[int] = set()
    touched_files: Set[str] = set()
    touched_sym_bares: Set[str] = set()
    target_sym_candidates: Set[str] = set()
    pure_file_targets: Set[str] = set()
    file_line_targets: Set[str] = set()
    resolved_sym_files: Set[str] = set()
    primary_potentials: Dict[str, float] = {}
    activation_reasons: Dict[str, List[str]] = {}

    def add_potential(nid: str, weight: float, reason: str):
        if nid not in neurons:
            return
        primary_potentials[nid] = max(primary_potentials.get(nid, 0.0), weight)
        activation_reasons.setdefault(nid, [])
        if reason not in activation_reasons[nid]:
            activation_reasons[nid].append(reason)

    explicit_target_set = {t.strip() for t in targets if t and t.strip()}
    all_target_tokens = list(targets)
    if intent:
        for m_fl in FILE_LINE_MENTION_RE.finditer(intent):
            all_target_tokens.append(f"{m_fl.group(1)}:{m_fl.group(2)}")
        for m_rl in re.finditer(r"\bRule\s+(\d+)\b", intent, re.I):
            explicit_rule_ids.add(int(m_rl.group(1)))

    for tgt in all_target_tokens:
        t = tgt.strip()
        if not t:
            continue
        is_explicit_tgt = t in explicit_target_set
        m_rule = re.match(r"^Rule\s*(\d+)$", t, re.I)
        if m_rule:
            explicit_rule_ids.add(int(m_rule.group(1)))
            continue
        if t.upper() in neurons:
            add_potential(t.upper(), 1.0, f"direct_neuron:{t.upper()}")
            continue

        if ":" in t and not t.startswith("::"):
            p0, p1 = t.rsplit(":", 1)
            if p1.isdigit():
                f_rel = p0.replace("\\", "/")
                ln = int(p1)
                touched_files.add(f_rel)
                if is_explicit_tgt:
                    file_line_targets.add(f_rel)
                srows = con.execute(
                    """
                    SELECT * FROM code_symbols
                    WHERE (file = ? OR file LIKE ?) AND start_line <= ? AND end_line >= ?
                    ORDER BY (CASE WHEN kind IN ('method', 'function') THEN 0 ELSE 1 END),
                             (end_line - start_line) ASC
                    """,
                    (f_rel, f"%{f_rel}", ln, ln),
                ).fetchall()
                callables = [r for r in srows if r["kind"] in ("method", "function")]
                chosen = callables if callables else srows[:1]
                for sr in chosen[:2]:
                    if sr["id"] not in seen_sym_ids:
                        seen_sym_ids.add(sr["id"])
                        resolved_symbols.append(sr)
                    touched_sym_bares.add(sr["bare_name"])
                    if is_explicit_tgt:
                        target_sym_candidates.add(sr["bare_name"])
                        if sr["qualified_name"]:
                            target_sym_candidates.add(sr["qualified_name"])
                        resolved_sym_files.add(sr["file"])
                continue

        if t.lower().endswith(TOUCH_FILE_EXTS):
            f_rel = t.replace("\\", "/")
            touched_files.add(f_rel)
            if is_explicit_tgt:
                pure_file_targets.add(f_rel)
            for nid, ninfo in neurons.items():
                for sf in ninfo.get("source_files", []):
                    if f_rel.endswith(sf) or sf.endswith(f_rel):
                        if file_fanout.get(sf, 1) <= 2:
                            add_potential(nid, 0.9, f"dedicated_file:{sf}")
            continue

        bare = normalize_bare_symbol(t)
        touched_sym_bares.add(bare)
        if is_explicit_tgt:
            target_sym_candidates.add(t)
        has_qualifier = any(sep in t for sep in ("#", ".", "::"))
        srows = con.execute(
            """
            SELECT * FROM code_symbols
            WHERE bare_name = ? OR qualified_name = ?
            ORDER BY (CASE WHEN kind IN ('method', 'function') THEN 0 ELSE 1 END), start_line ASC
            LIMIT 4
            """,
            (bare, t),
        ).fetchall()
        for sr in srows:
            if has_qualifier and sr["qualified_name"] and not anchor_matches_symbol(sr["qualified_name"], t):
                continue
            if sr["id"] not in seen_sym_ids:
                seen_sym_ids.add(sr["id"])
                resolved_symbols.append(sr)
            touched_sym_bares.add(sr["bare_name"])
            touched_files.add(sr["file"])
            if is_explicit_tgt:
                resolved_sym_files.add(sr["file"])
                if sr["qualified_name"]:
                    target_sym_candidates.add(sr["qualified_name"])
                elif not has_qualifier:
                    target_sym_candidates.add(sr["bare_name"])

    guard_scope_candidates: List[Tuple[str, str]] = []
    for sym in touched_sym_bares:
        for nid, ninfo in neurons.items():
            for anc in ninfo.get("anchor_symbols", []):
                if anchor_matches_symbol(anc, sym):
                    add_potential(nid, 1.0, f"anchor:{anc}")
            for syn in _iter_neuron_synaptic_links(ninfo):
                for g in syn.get("code_guards", []):
                    if g.get("scope") and anchor_matches_symbol(g["scope"], sym):
                        guard_scope_candidates.append((nid, g["scope"]))

    if not primary_potentials and guard_scope_candidates:
        for nid, sc in guard_scope_candidates:
            add_potential(nid, 0.92, f"guard_scope:{sc}")

    target_matched_by_nid: Dict[str, Dict[int, Tuple[float, Set[int]]]] = {}
    if targets and (target_sym_candidates or pure_file_targets or file_line_targets):
        for nid, ninfo in neurons.items():
            for idx, syn in enumerate(_iter_neuron_synaptic_links(ninfo)):
                is_m, m_score, m_gids = _evaluate_syn_target_match(
                    syn, target_sym_candidates, pure_file_targets, file_line_targets, resolved_sym_files
                )
                if is_m:
                    target_matched_by_nid.setdefault(nid, {})[idx] = (m_score, m_gids)
                    add_potential(nid, 0.96, f"target_matched:{len(target_matched_by_nid[nid])}")

    fts_rule_scores: Dict[int, float] = {}
    orig_fts_rule_ids: Set[int] = set()
    syn_fts_rule_ids: Set[int] = set()
    syn_resolved_sym_bares: Set[str] = set()
    q_toks: List[str] = []
    syn_map: Dict[str, float] = {}
    syn_fts_tok_set: Set[str] = set()

    if intent:
        q_toks = tokenize_for_fts(intent, is_query=True)
        orig_fts_set = set(q_toks)
        raw_syn_tokens = _extract_synonym_seed_tokens(intent, q_toks)
        orig_query_set = {t.lower() for t in raw_syn_tokens if t} | {t.lower() for t in q_toks if t}
        intent_low = intent.lower()
        syn_map = _expand_offline_synonyms_safe(
            raw_syn_tokens, project_root=project_root, damping=OFFLINE_SYNONYM_DAMPING
        )
        for st in syn_map:
            for sub_t in tokenize_for_fts(st, is_query=True):
                if sub_t not in orig_fts_set:
                    syn_fts_tok_set.add(sub_t)

        # Pillar 2B: Match neuron `keywords` & `anchor_symbols` (exact 1.0x strictly > synonym 0.55x)
        for nid, ninfo in neurons.items():
            orig_hits = 0
            orig_anc_hit = False
            sample_orig = ""
            syn_hits = 0
            syn_anc_hit = False
            sample_syn = ""
            for anc in ninfo.get("anchor_symbols", []):
                w, lbl = _match_term_with_synonyms(anc, orig_query_set, intent_low, syn_map)
                if w >= 1.0:
                    orig_hits += 1
                    orig_anc_hit = True
                    if not sample_orig:
                        sample_orig = lbl
                elif w > 0.0:
                    syn_hits += 1
                    syn_anc_hit = True
                    if not sample_syn:
                        sample_syn = lbl
            for kw in ninfo.get("keywords", []):
                w, lbl = _match_term_with_synonyms(kw, orig_query_set, intent_low, syn_map)
                if w >= 1.0:
                    orig_hits += 1
                    if not sample_orig:
                        sample_orig = lbl
                elif w > 0.0:
                    syn_hits += 1
                    if not sample_syn:
                        sample_syn = lbl
            if orig_hits > 0:
                orig_pot = min(
                    0.94,
                    round(0.80 + 0.05 * min(orig_hits - 1, 2) + (0.04 if orig_anc_hit else 0.0), 3),
                )
                add_potential(nid, orig_pot, f"intent_kw:{sample_orig}")
            elif syn_hits > 0:
                base_equiv = min(
                    0.94,
                    0.80 + 0.05 * min(syn_hits - 1, 2) + (0.04 if syn_anc_hit else 0.0),
                )
                syn_pot = round(base_equiv * OFFLINE_SYNONYM_DAMPING, 3)
                add_potential(nid, syn_pot, f"syn_kw:{sample_syn}")

        orig_activated_nids = {nid for nid, pot in primary_potentials.items() if pot >= 0.65}
        r_hits: List[sqlite3.Row] = []

        if q_toks:
            fts_expr = " OR ".join(f'"{tok}"' for tok in q_toks[:24])
            try:
                r_hits = con.execute(
                    """
                    SELECT rc.rule_id, rc.linked_neurons, rc.linked_symbols, bm25(rules_fts) AS rank_val
                    FROM rules_fts
                    JOIN rules_catalog rc ON rc.rule_id = rules_fts.rule_id
                    WHERE rules_fts MATCH ?
                    ORDER BY rank_val ASC
                    LIMIT 14
                    """,
                    (fts_expr,),
                ).fetchall()
                for idx, rh in enumerate(r_hits):
                    rid = rh["rule_id"]
                    score = max(1.0, 6.0 - idx * 0.4)
                    fts_rule_scores[rid] = score
                    orig_fts_rule_ids.add(rid)
                    for nid in json.loads(rh["linked_neurons"] or "[]"):
                        orig_activated_nids.add(nid)
                        cur = primary_potentials.get(nid, 0.0)
                        if cur < 1.0:
                            primary_potentials[nid] = min(0.95, round(cur + 0.24 * (1.0 if idx < 4 else 0.5), 3))
                            activation_reasons.setdefault(nid, [])
                            tag = f"intent_rule:Rule {rid}"
                            if len(activation_reasons[nid]) < 4 and tag not in activation_reasons[nid]:
                                activation_reasons[nid].append(tag)
            except sqlite3.Error:
                pass

        # Pillar 2B: Damped 0.55x offline synonym supplement for `rules_fts` (never outranks original hits)
        if syn_map and len(r_hits) < 14:
            syn_rule_clauses = _build_fts_synonym_clauses(
                syn_map, orig_fts_set, ascii_only=False, limit=24
            )
            if syn_rule_clauses:
                syn_fts_expr = " OR ".join(syn_rule_clauses)
                orig_min_score = min(fts_rule_scores.values()) if fts_rule_scores else None
                try:
                    syn_r_hits = con.execute(
                        """
                        SELECT rc.rule_id, rc.linked_neurons, rc.linked_symbols, bm25(rules_fts) AS rank_val
                        FROM rules_fts
                        JOIN rules_catalog rc ON rc.rule_id = rules_fts.rule_id
                        WHERE rules_fts MATCH ?
                        ORDER BY rank_val ASC
                        LIMIT 14
                        """,
                        (syn_fts_expr,),
                    ).fetchall()
                    syn_rank = 0
                    for srh in syn_r_hits:
                        rid = srh["rule_id"]
                        if rid in fts_rule_scores:
                            continue
                        raw_syn_sc = max(1.0, 6.0 - syn_rank * 0.4) * OFFLINE_SYNONYM_DAMPING
                        if orig_min_score is not None:
                            ceil_sc = max(0.10, (orig_min_score - 0.05) * OFFLINE_SYNONYM_DAMPING) - syn_rank * 0.02
                            syn_sc = max(0.05, round(min(raw_syn_sc, ceil_sc), 3))
                        else:
                            syn_sc = round(raw_syn_sc, 3)
                        fts_rule_scores[rid] = syn_sc
                        syn_fts_rule_ids.add(rid)
                        for nid in json.loads(srh["linked_neurons"] or "[]"):
                            cur = primary_potentials.get(nid, 0.0)
                            syn_pot_cap = 0.95 if nid in orig_activated_nids else round(0.95 * OFFLINE_SYNONYM_DAMPING, 3)
                            if cur < syn_pot_cap:
                                delta = 0.24 * OFFLINE_SYNONYM_DAMPING * (1.0 if syn_rank < 4 else 0.5)
                                primary_potentials[nid] = min(syn_pot_cap, round(cur + delta, 3))
                                activation_reasons.setdefault(nid, [])
                                tag = f"syn_rule:Rule {rid}"
                                if len(activation_reasons[nid]) < 4 and tag not in activation_reasons[nid]:
                                    activation_reasons[nid].append(tag)
                        syn_rank += 1
                except sqlite3.Error:
                    pass

        if q_toks:
            has_ascii_ident = bool(re.search(r"[A-Za-z_]{3,}", intent))
            if has_ascii_ident and len(resolved_symbols) < 5:
                sym_expr = " OR ".join(f'"{tok}"' for tok in q_toks[:18] if tok.isascii())
                if sym_expr:
                    try:
                        s_hits = con.execute(
                            """
                            SELECT cs.* FROM code_symbols_fts f
                            JOIN code_symbols cs ON cs.id = f.symbol_id
                            WHERE code_symbols_fts MATCH ? AND cs.kind IN ('method', 'function')
                            ORDER BY bm25(code_symbols_fts) ASC
                            LIMIT 5
                            """,
                            (sym_expr,),
                        ).fetchall()
                        for sr in s_hits:
                            if sr["id"] not in seen_sym_ids:
                                seen_sym_ids.add(sr["id"])
                                resolved_symbols.append(sr)
                                touched_sym_bares.add(sr["bare_name"])
                    except sqlite3.Error:
                        pass

        # Pillar 2B: Damped offline synonym supplement for `code_symbols_fts` (appended after exact hits)
        if syn_map and len(resolved_symbols) < 5:
            syn_sym_clauses = _build_fts_synonym_clauses(
                syn_map, orig_fts_set, ascii_only=True, limit=18
            )
            if syn_sym_clauses:
                syn_sym_expr = " OR ".join(syn_sym_clauses)
                rem_slots = 5 - len(resolved_symbols)
                try:
                    syn_s_hits = con.execute(
                        """
                        SELECT cs.* FROM code_symbols_fts f
                        JOIN code_symbols cs ON cs.id = f.symbol_id
                        WHERE code_symbols_fts MATCH ? AND cs.kind IN ('method', 'function')
                        ORDER BY bm25(code_symbols_fts) ASC
                        LIMIT ?
                        """,
                        (syn_sym_expr, rem_slots),
                    ).fetchall()
                    for sr in syn_s_hits:
                        if sr["id"] not in seen_sym_ids:
                            seen_sym_ids.add(sr["id"])
                            resolved_symbols.append(sr)
                            syn_resolved_sym_bares.add(sr["bare_name"])
                except sqlite3.Error:
                    pass

    sorted_primaries = sorted(primary_potentials.items(), key=lambda kv: (-kv[1], kv[0]))
    max_primary_cap = 1 if (targets and not intent and sorted_primaries and sorted_primaries[0][1] >= 1.0) else 2
    min_pot = 0.40 if len(neurons) >= 4 else 0.22
    active_primaries = [
        (nid, pot) for nid, pot in sorted_primaries[:max_primary_cap] if pot >= min_pot
    ]
    active_primary_ids = {nid for nid, _ in active_primaries}
    if target_matched_by_nid:
        for nid, pot in sorted_primaries:
            if nid in target_matched_by_nid and nid not in active_primary_ids:
                active_primaries.append((nid, pot))
                active_primary_ids.add(nid)
        active_primaries.sort(
            key=lambda kv: (0 if kv[0] in target_matched_by_nid else 1, -kv[1], kv[0])
        )

    outgoing_edges = find_outgoing_synaptic_edges(graph, active_primary_ids, touched_sym_bares)
    if intent:
        for e in outgoing_edges:
            contract_low = e.get("shared_contract", "").lower()
            orig_overlap = sum(1.0 for tok in q_toks if tok in contract_low)
            syn_overlap = sum(OFFLINE_SYNONYM_DAMPING for tok in syn_fts_tok_set if tok in contract_low)
            if (orig_overlap + syn_overlap) >= 2.0:
                e["effective_weight"] = min(0.99, round(e["effective_weight"] + 0.12, 2))
        outgoing_edges.sort(key=lambda e: (-e["effective_weight"], e.get("to", "")))

    sensitized_map = (
        detect_unsealed_sensitized_neurons(project_root, graph) if active_primary_ids else {}
    )
    incoming_sensitized_edges = (
        find_sensitized_incoming_synaptic_edges(
            graph, active_primary_ids, sensitized_map, touched_sym_bares
        )[:3]
        if (sensitized_map and active_primary_ids)
        else []
    )

    coupled_neuron_ids: List[str] = []
    for nid, _ in active_primaries:
        if nid and nid not in coupled_neuron_ids:
            coupled_neuron_ids.append(nid)
    for out_e in outgoing_edges[:2]:
        dst_nid = out_e.get("to")
        if dst_nid and dst_nid not in coupled_neuron_ids:
            coupled_neuron_ids.append(dst_nid)
    for in_e in incoming_sensitized_edges[:3]:
        src_nid = in_e.get("from")
        if src_nid and src_nid not in coupled_neuron_ids:
            coupled_neuron_ids.append(src_nid)

    rule_scores: Dict[int, float] = {}
    for rid in explicit_rule_ids:
        rule_scores[rid] = rule_scores.get(rid, 0.0) + 12.0
    for rid, sc in fts_rule_scores.items():
        rule_scores[rid] = rule_scores.get(rid, 0.0) + sc

    target_matched_rule_ids: Set[int] = set()
    for nid, pot in active_primaries:
        ninfo = neurons[nid]
        nid_tm = target_matched_by_nid.get(nid, {})
        for idx, syn in enumerate(_iter_neuron_synaptic_links(ninfo)):
            is_tm = idx in nid_tm
            is_direct_syn = is_tm or (not touched_sym_bares)
            if not is_direct_syn:
                for g in syn.get("code_guards", []):
                    if g.get("scope") and any(anchor_matches_symbol(g["scope"], ts) for ts in touched_sym_bares):
                        is_direct_syn = True
            if not is_direct_syn and touched_sym_bares:
                blob = " ".join(syn.get("invariants", []))
                if any(compile_symbol_boundary_regex(ts).search(blob) for ts in touched_sym_bares):
                    is_direct_syn = True
            if not is_direct_syn and intent:
                dom_toks = set(tokenize_for_fts(syn.get("domain_archetype", "") + " " + " ".join(syn.get("invariants", [])), is_query=True))
                q_set = set(tokenize_for_fts(intent, is_query=True))
                if len(dom_toks & q_set) >= 2:
                    is_direct_syn = True
            boost = (7.0 if is_tm else 5.5) * pot if is_direct_syn else 1.2 * pot
            for r_str in syn.get("associated_rules", []):
                for num in re.findall(r"\d+", r_str):
                    rid = int(num)
                    rule_scores[rid] = rule_scores.get(rid, 0.0) + boost
                    if is_tm:
                        target_matched_rule_ids.add(rid)

    if touched_sym_bares:
        for sym in list(touched_sym_bares)[:6]:
            sym_rows = con.execute(
                "SELECT rule_id FROM rules_catalog WHERE status='active' AND linked_symbols LIKE ?",
                (f'%"{sym}"%',),
            ).fetchall()
            for sr in sym_rows:
                rid = sr["rule_id"]
                rule_scores[rid] = rule_scores.get(rid, 0.0) + 4.5

    if syn_resolved_sym_bares:
        damped_sym_boost = round(4.5 * OFFLINE_SYNONYM_DAMPING * 0.45, 3)
        for sym in list(syn_resolved_sym_bares)[:6]:
            if sym in touched_sym_bares:
                continue
            sym_rows = con.execute(
                "SELECT rule_id FROM rules_catalog WHERE status='active' AND linked_symbols LIKE ?",
                (f'%"{sym}"%',),
            ).fetchall()
            for sr in sym_rows:
                rid = sr["rule_id"]
                rule_scores[rid] = rule_scores.get(rid, 0.0) + damped_sym_boost

    for edge in outgoing_edges[:3]:
        for r_str in edge.get("associated_rules", []):
            for num in re.findall(r"\d+", r_str):
                rid = int(num)
                rule_scores[rid] = rule_scores.get(rid, 0.0) + 2.2 * edge["effective_weight"]

    for in_edge in incoming_sensitized_edges[:3]:
        w_in = float(in_edge.get("effective_weight", in_edge.get("weight", 0.5)))
        raw_in_rules = list(in_edge.get("associated_rules") or []) + list(in_edge.get("rule_ids") or [])
        for r_item in raw_in_rules:
            for num in re.findall(r"\d+", str(r_item)):
                rid = int(num)
                rule_scores[rid] = rule_scores.get(rid, 0.0) + 2.0 * w_in

    if orig_fts_rule_ids and syn_fts_rule_ids:
        orig_floor = min(rule_scores[o] for o in orig_fts_rule_ids if o in rule_scores)
        syn_cap = max(0.05, round(orig_floor * OFFLINE_SYNONYM_DAMPING, 3))
        for s_rid in syn_fts_rule_ids:
            if (
                s_rid not in orig_fts_rule_ids
                and s_rid not in explicit_rule_ids
                and s_rid not in target_matched_rule_ids
                and s_rid in rule_scores
                and rule_scores[s_rid] > syn_cap
            ):
                rule_scores[s_rid] = syn_cap

    ranked_rule_ids = [
        rid for rid, _ in sorted(rule_scores.items(), key=lambda kv: (-kv[1], -kv[0]))
    ]

    if len(resolved_symbols) < 5 and ranked_rule_ids:
        placeholders = ",".join("?" for _ in ranked_rule_ids[:4])
        r_sym_rows = con.execute(
            f"SELECT linked_symbols FROM rules_catalog WHERE rule_id IN ({placeholders})",
            ranked_rule_ids[:4],
        ).fetchall()
        cand_methods: List[str] = []
        cand_classes: List[str] = []
        for rr in r_sym_rows:
            for s in json.loads(rr["linked_symbols"] or "[]"):
                target_list = cand_methods if s[:1].islower() else cand_classes
                if s not in target_list:
                    target_list.append(s)
        for s in (cand_methods + cand_classes)[:12]:
            if len(resolved_symbols) >= 5:
                break
            sr = con.execute(
                """
                SELECT * FROM code_symbols
                WHERE bare_name = ?
                ORDER BY (CASE WHEN kind IN ('method', 'function') THEN 0 ELSE 1 END),
                         (end_line - start_line) DESC LIMIT 1
                """,
                (s,),
            ).fetchone()
            if sr and sr["id"] not in seen_sym_ids:
                seen_sym_ids.add(sr["id"])
                resolved_symbols.append(sr)

    hard_byte_budget = 5650 if max_tokens <= 5000 else int(max_tokens * 3.0)
    suppressed_count = max(0, len(neurons) - len(active_primary_ids))
    total_syn_count = min(4, len(outgoing_edges)) + len(incoming_sensitized_edges[:3])

    sections: List[str] = []
    hdr_target = ", ".join(targets) if targets else (intent[:60] if intent else "全景感知")
    sections.append(
        f"## 🧠 [Thalamus Neural Capsule v3.0] 外科手术记忆微胶囊\n"
        f"- **唤醒输入**: `{hdr_target}`"
        + (f" | **意图**: `{intent}`" if intent and targets else "")
        + f"\n- **路由收敛**: 主核 **{len(active_primary_ids)}/{len(neurons)}** (侧抑制静默 {suppressed_count} 核) | "
        f"1跳突触 **{total_syn_count}** 条"
    )

    hub_broadcast_block = _fetch_federated_hub_broadcast_block(
        project_root, max_slots=3, max_bytes=600
    )
    if hub_broadcast_block:
        sections.append(hub_broadcast_block)

    if resolved_symbols:
        sym_lines = ["### 📍 1. 靶标函数精确行号区间 (直传 `read_file` StartLine..EndLine，禁盲扫巨石文件)"]
        for sr in resolved_symbols[:6]:
            span_len = sr["end_line"] - sr["start_line"] + 1
            sym_lines.append(
                f"- `{sr['file']}` **L{sr['start_line']}..L{sr['end_line']}** ({span_len} 行) "
                f"➔ `{sr['qualified_name']}`"
            )
        sections.append("\n".join(sym_lines))

    if active_primaries:
        prim_lines = ["### 🔥 2. 主激活神经元核心不变量与物理守卫"]
        base_tokens_used = estimate_tokens("\n\n".join(sections))
        token_cap_sec2 = max(400, max_tokens - base_tokens_used - 120)

        for nid, pot in active_primaries:
            ninfo = neurons[nid]
            reasons_str = ", ".join(activation_reasons.get(nid, [])[:4])
            prim_lines.append(f"- **[{nid}] {ninfo.get('name')}** (`potential={pot:.2f}`, `{reasons_str}`)")

            nid_tm = target_matched_by_nid.get(nid, {})
            all_syns = _iter_neuron_synaptic_links(ninfo)
            if nid_tm:
                matched_items: List[Tuple[float, float, int, int, dict, Set[int]]] = []
                for idx, syn in enumerate(all_syns):
                    if idx in nid_tm:
                        m_score, m_gids = nid_tm[idx]
                        w_val = float(syn.get("weight", 0.0))
                        max_rid = _syn_max_rule_id(syn)
                        matched_items.append((m_score, w_val, max_rid, idx, syn, m_gids))
                matched_items.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3]))

                for _, _, _, _, syn, m_gids in matched_items:
                    r_tag = ", ".join(syn.get("associated_rules", []))
                    rs_extra = str(syn.get("rules_summary") or "").strip()
                    rs_note = f" ({rs_extra})" if rs_extra and rs_extra not in r_tag else ""
                    block_lines = [f"  - 🏛️ **{syn.get('domain_archetype')}** [`{r_tag}`]{rs_note} *(target_matched)*"]
                    cur_sec2_toks = estimate_tokens("\n".join(prim_lines + block_lines))
                    inv_cap = 3 if cur_sec2_toks < int(token_cap_sec2 * 0.75) else 1
                    for inv in syn.get("invariants", [])[:inv_cap]:
                        block_lines.append(f"    - 🛡️ {inv}")
                    guards = syn.get("code_guards", [])
                    chosen_guards = (
                        [guards[gi] for gi in sorted(m_gids) if gi < len(guards)]
                        if m_gids
                        else guards[:2]
                    )
                    for g in chosen_guards:
                        sc_note = f" (scope: `{g['scope']}`)" if g.get("scope") else ""
                        block_lines.append(f"    - 🔒 守卫: {g.get('description')} [`{g.get('file')}`{sc_note}]")

                    cand_toks = estimate_tokens("\n".join(prim_lines + block_lines))
                    if cand_toks <= token_cap_sec2:
                        prim_lines.extend(block_lines)
                    else:
                        compact_line = f"  - 🏛️ **{syn.get('domain_archetype')}** [`{r_tag}`] *(target_matched)*"
                        if estimate_tokens("\n".join(prim_lines + [compact_line])) <= token_cap_sec2:
                            prim_lines.append(compact_line)
                        else:
                            break
            else:
                scored_syns: List[Tuple[float, dict]] = []
                q_toks_set = set(q_toks) if intent else set()
                for syn in all_syns:
                    sc = 0.0
                    for g in syn.get("code_guards", []):
                        if g.get("scope") and any(anchor_matches_symbol(g["scope"], ts) for ts in touched_sym_bares):
                            sc += 8.0
                    for r_str in syn.get("associated_rules", []):
                        for num in re.findall(r"\d+", r_str):
                            sc += fts_rule_scores.get(int(num), 0.0) * 1.5
                    blob = syn.get("domain_archetype", "") + " " + " ".join(syn.get("invariants", []))
                    if touched_sym_bares and any(compile_symbol_boundary_regex(ts).search(blob) for ts in touched_sym_bares):
                        sc += 4.0
                    if q_toks_set or syn_fts_tok_set:
                        blob_toks = set(tokenize_for_fts(blob, is_query=True))
                        if q_toks_set:
                            sc += float(len(blob_toks & q_toks_set))
                        if syn_fts_tok_set:
                            sc += float(len(blob_toks & syn_fts_tok_set)) * OFFLINE_SYNONYM_DAMPING
                    scored_syns.append((sc, syn))
                scored_syns.sort(key=lambda x: -x[0])

                syn_limit = 2 if len(active_primaries) == 1 else 1
                chosen_syns = [s for sc, s in scored_syns[:syn_limit] if sc > 0] or [s for _, s in scored_syns[:1]]
                for syn in chosen_syns:
                    r_tag = ", ".join(syn.get("associated_rules", []))
                    block_lines = [f"  - 🏛️ **{syn.get('domain_archetype')}** [`{r_tag}`]"]
                    for inv in syn.get("invariants", [])[:2]:
                        block_lines.append(f"    - 🛡️ {inv}")
                    for g in syn.get("code_guards", [])[:1]:
                        sc_note = f" (scope: `{g['scope']}`)" if g.get("scope") else ""
                        block_lines.append(f"    - 🔒 守卫: {g.get('description')} [`{g.get('file')}`{sc_note}]")
                    if target_matched_by_nid and estimate_tokens("\n".join(prim_lines + block_lines)) > token_cap_sec2:
                        break
                    prim_lines.extend(block_lines)

            for g_nid, g_sc in sorted(set(guard_scope_candidates)):
                if g_nid not in active_primary_ids:
                    for syn in _iter_neuron_synaptic_links(neurons[g_nid]):
                        for g in syn.get("code_guards", []):
                            if g.get("scope") == g_sc:
                                prim_lines.append(
                                    f"  - 🔒 **[跨核同函数守卫 · {g_nid}]** {g.get('description')} (scope: `{g_sc}`)"
                                )
        sections.append("\n".join(prim_lines))

    if outgoing_edges or incoming_sensitized_edges:
        edge_lines = ["### ⚡ 3. 跨中枢 1 跳有向突触级联预警 (Spreading Activation)"]
        for in_e in incoming_sensitized_edges[:3]:
            files_str = ", ".join(in_e.get("sensitized_files") or sensitized_map.get(in_e["from"], [])[:3])
            w_val = float(in_e.get("effective_weight", in_e.get("weight", 0.5)))
            raw_r = [str(x) for x in (in_e.get("associated_rules") or in_e.get("rule_ids") or [])]
            norm_r = [r if r.lower().startswith("rule") else f"Rule {r}" for r in raw_r]
            r_note = f" [`{', '.join(norm_r)}`]" if norm_r else ""
            edge_lines.append(
                f"- ⚡ [在途上游突触传导] [{in_e['from']}] (在途已改: {files_str}) ➔ [{in_e['to']}] "
                f"(`w={w_val:.2f}`){r_note}: {in_e.get('shared_contract', '')}"
            )
        for e in outgoing_edges[:4]:
            r_note = f" [`{', '.join(e.get('associated_rules', []))}`]" if e.get("associated_rules") else ""
            edge_lines.append(
                f"- **[{e['from']}] ➔ [{e['to']}]** (`w={e['effective_weight']:.2f}`){r_note}: {e['shared_contract']}"
            )
        sections.append("\n".join(edge_lines))

    cur_capsule = "\n\n".join(sections)
    cur_bytes = len(cur_capsule.encode("utf-8"))
    rule_lines = ["### 📜 4. 海马体冷库铁律精准切片 (`byte_offset` 直切)"]
    added_rules = 0

    rb_reserve_bytes = 140
    if include_right_brain and max_tokens <= 5000:
        rb_mod = _load_right_brain_safe()
        if rb_mod is not None:
            try:
                rb_scope = rb_mod.resolve_right_brain_scope(project_root)
                if os.path.isfile(rb_scope["db_path"]):
                    rb_reserve_bytes = 860 if coupled_neuron_ids else 620
            except Exception:
                pass

    for rid in ranked_rule_ids[:max(6, len(target_matched_rule_ids))]:
        rrow = con.execute("SELECT * FROM rules_catalog WHERE rule_id = ? AND status = 'active'", (rid,)).fetchone()
        if not rrow:
            continue
        cold_raw = _read_cold_byte_slice(
            project_root, rrow["archive_file"], rrow["byte_offset"], rrow["byte_len"]
        )
        excerpt = _compress_cold_rule_excerpt(cold_raw, max_chars=420)
        loc_tag = (
            f"`{rrow['archive_file']}:L{rrow['start_line']}..L{rrow['end_line']}`"
            if rrow["archive_file"]
            else "`热雷达`"
        )
        entry = (
            f"- **Rule {rid}: {rrow['title']}** ({loc_tag})\n"
            + (f"{excerpt}" if excerpt else f"  - {rrow['radar_summary']}")
        )
        entry_bytes = len(entry.encode("utf-8")) + 2
        if added_rules >= 2 and (cur_bytes + entry_bytes > hard_byte_budget - rb_reserve_bytes):
            break
        if cur_bytes + entry_bytes > hard_byte_budget - 60:
            compact_entry = f"- **Rule {rid}** ({loc_tag}): {rrow['radar_summary']}"
            if cur_bytes + len(compact_entry.encode("utf-8")) <= hard_byte_budget - 40:
                rule_lines.append(compact_entry)
                cur_bytes += len(compact_entry.encode("utf-8")) + 2
                added_rules += 1
            break
        rule_lines.append(entry)
        cur_bytes += entry_bytes
        added_rules += 1

    if added_rules > 0:
        sections.append("\n".join(rule_lines))

    con.close()
    left_text = "\n\n".join(sections)
    if include_right_brain:
        rb_section = _wakeup_right_brain_fusion(
            project_root=project_root,
            intent=intent,
            targets=targets,
            max_tokens=max_tokens,
            left_used_tokens=estimate_tokens(left_text),
            left_bytes=len(left_text.encode("utf-8")),
            has_code_symbols=bool(resolved_symbols),
            has_active_neurons=bool(active_primaries),
            coupled_neurons=coupled_neuron_ids or None,
        )
        if rb_section:
            sections.append(rb_section)

    final_text = "\n\n".join(sections)
    final_bytes = len(final_text.encode("utf-8"))
    final_tokens = estimate_tokens(final_text)
    footer = (
        f"\n\n---\n"
        f"💡 *Capsule Telemetry: `{final_bytes:,} Bytes` (`{final_bytes / 1024:.2f} KB` | `~{final_tokens} Tokens`, "
        f"cap `{max_tokens} Tokens`). 如需某条铁律完整数学推导，请调 `slice_rules([RuleID])`。*"
    )
    return final_text + footer


# ==============================================================================
# CLI Entrypoint
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Thalamus Spreading-Activation Neural Router v3.0")
    parser.add_argument("--project-root", "-d", default=DEFAULT_ROOT, help="项目根目录")
    sub = parser.add_subparsers(dest="cmd", help="路由子命令")

    p_wake = sub.add_parser("wakeup", help="执行丘脑突触扩散唤醒，生成外科手术记忆胶囊")
    p_wake.add_argument("--intent", "-i", default="", help="自然语言或技术意图描述")
    p_wake.add_argument("--target", "-t", action="append", default=[], help="目标文件:行号、函数名或 Rule ID (可多次指定)")
    p_wake.add_argument("--max-tokens", type=int, default=4500, help="Token 预算上限 (默认 4500)")
    p_wake.add_argument("--no-right-brain", action="store_true", help="仅运行左脑路由，禁用右脑联合唤醒")

    p_slice = sub.add_parser("slice-rules", help="按海马体字节偏移毫秒级切出指定 Rule 冷归档原文")
    p_slice.add_argument("rules", nargs="+", help="Rule 编号列表 (例: 1 2 或 'Rule 10')")
    p_slice.add_argument("--max-chars", type=int, default=3600, help="单条最大字符数 (0=不限)")

    p_loc = sub.add_parser("locate-symbols", help="在全库符号表中毫秒级定位函数/类精确起止行号")
    p_loc.add_argument("query", help="函数名、类名、关键词或 file:line")
    p_loc.add_argument("--file", default="", help="可选文件名过滤")
    p_loc.add_argument("--limit", type=int, default=15, help="最大返回条数")

    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)

    args = parser.parse_args()
    root = os.path.abspath(args.project_root)

    if args.cmd == "wakeup":
        print(
            neural_wakeup(
                intent=args.intent,
                targets=args.target,
                max_tokens=args.max_tokens,
                project_root=root,
                include_right_brain=not args.no_right_brain,
            )
        )
    elif args.cmd == "slice-rules":
        print(slice_rules(rule_ids=args.rules, max_chars_per_rule=args.max_chars, project_root=root))
    elif args.cmd == "locate-symbols":
        print(locate_symbols(query=args.query, file_filter=args.file, limit=args.limit, project_root=root))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
