#!/usr/bin/env python3
"""
Lossless 3-Tier Memory - Single-Card Atomic Seal & Ledger Engine (v3.1.0)

One-shot transactional ledger writer that seals a structured closing card across:
  1. docs/CRITICAL_RULES_ARCHIVE.md  (Tier-2 cold rules + <=42KB half-epoch auto-split)
  2. docs/CHANGELOG_ARCHIVE.md       (Tier-2 cold changelog + <=42KB half-epoch auto-split)
  3. docs/RULES_RADAR_INDEX.md       (Tier-1.5 full single-line radar matrix + shard link sync)
  4. PROJECT_HANDOVER.md             (Tier-1 hot sliding window <=45 rules / <=340L / <=44KB)
  5. docs/PROJECT_NEURONS.json       (optional SSoT version & updated_at sync)
  6. ssot_version_files & optional extra version anchor files

Guarantees:
  - Pre-flight 42.0 KB / 45.0 KB UTF-8 byte-wall check (blocks or auto-splits).
  - Pure in-memory byte snapshots + atomic LF writes + 100% automatic rollback
    if either memory_audit (--strict-drift) or neuron_audit (--validate) fails.
  - Post-gate dual-brain sync: neural_indexer.py -q (--force on split) and
    right_brain.py index_documents + memorize_node(..., collapse_relays=True).
  - 100% domain-agnostic, Python 3.8+ standard library only.
"""

import argparse
import importlib.util
import inspect
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

READ_WINDOW_HARD_BYTES = 46080  # 45.0 KB hard ceiling
COLD_WARN_BYTES = 43008         # 42.0 KB active cold master warning / split threshold
HOT_V3_HARD_BYTES = 45056       # 44.0 KB v3.0 hot hub hard ceiling
HOT_V3_MAX_LINES = 340
HOT_V3_MAX_ACTIVE_RULES = 45
RULES_ARCHIVE_SAFE_LINES = 780
CHANGELOG_ARCHIVE_SAFE_LINES = 1150

VER_RE_STR = r"\d+\.\d+(?:\.\d+)?"
DEFAULT_SSOT_VER_PATTERN = rf"(?:VERSION|__version__|version)\s*[:=]\s*['\"]v?({VER_RE_STR})['\"]"

REQUIRED_CARD_FIELDS = (
    "rule_title",
    "neuron",
    "radar_line",
    "rule_body",
    "changelog_title",
    "changelog_body",
    "handover_bullet",
)


def _norm_lf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _ensure_trailing_lf(text: str) -> str:
    norm = _norm_lf(text)
    return norm if norm.endswith("\n") else norm + "\n"


def _utf8_bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def _rel_posix(abs_path: str, project_root: str) -> str:
    try:
        rel = os.path.relpath(abs_path, project_root)
    except ValueError:
        rel = abs_path
    return rel.replace("\\", "/")


def _discover_project_root(explicit_root: Optional[str] = None) -> str:
    if explicit_root:
        return os.path.abspath(explicit_root)
    cur = os.path.abspath(os.getcwd())
    for _ in range(8):
        if os.path.isfile(os.path.join(cur, "PROJECT_HANDOVER.md")) or os.path.isfile(
            os.path.join(cur, "docs", "RULES_RADAR_INDEX.md")
        ):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    if os.path.basename(SCRIPT_DIR) in ("tools", "scripts"):
        cand = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
        if os.path.isfile(os.path.join(cand, "PROJECT_HANDOVER.md")):
            return cand
    return os.path.abspath(os.getcwd())


def _extract_project_title(first_line: str, fallback: str) -> str:
    m = re.match(r"^#\s+(.+?)\s+-\s+", first_line.strip())
    if m:
        return m.group(1).strip()
    return fallback


def _sanitize_domain_tag(neuron: str, explicit_tag: Optional[str] = None) -> str:
    raw = str(explicit_tag or "").strip()
    if not raw:
        raw = str(neuron or "").strip()
        if raw.upper().startswith("NEURON_") and len(raw) > 7:
            raw = raw[7:]
    raw = raw.replace("|", "/").replace("`", "").strip()
    return raw.upper() if raw else "CORE"


def _parse_rule_id(raw_rule_id: Any) -> Optional[int]:
    if raw_rule_id is None:
        return None
    if isinstance(raw_rule_id, bool):
        raise ValueError("rule_id must be a positive integer or 'Rule N'")
    if isinstance(raw_rule_id, int):
        if raw_rule_id <= 0:
            raise ValueError("rule_id must be >= 1")
        return raw_rule_id
    s = str(raw_rule_id).strip()
    if not s:
        return None
    m = re.fullmatch(r"(?:rule\s*)?(\d+)", s, flags=re.I)
    if not m:
        raise ValueError(f"invalid rule_id format: {raw_rule_id!r}")
    val = int(m.group(1))
    if val <= 0:
        raise ValueError("rule_id must be >= 1")
    return val


def _parse_version(raw_ver: Any) -> Optional[str]:
    if raw_ver is None:
        return None
    s = str(raw_ver).strip()
    if not s:
        return None
    m = re.fullmatch(rf"v?({VER_RE_STR})", s, flags=re.I)
    if not m:
        raise ValueError(f"invalid version format: {raw_ver!r}")
    return m.group(1)


def _detect_current_version(
    handover_txt: str,
    radar_txt: str,
    changelog_txt: str,
    neurons_data: Optional[Dict[str, Any]],
) -> str:
    if handover_txt:
        first_line = _norm_lf(handover_txt).splitlines()[0] if handover_txt.splitlines() else ""
        m = re.search(rf"\(v({VER_RE_STR})\)", first_line)
        if m:
            return m.group(1)
    if radar_txt:
        first_line = _norm_lf(radar_txt).splitlines()[0] if radar_txt.splitlines() else ""
        m = re.search(rf"\(v({VER_RE_STR})", first_line)
        if m:
            return m.group(1)
    if changelog_txt:
        m = re.search(rf"^###\s*\[v({VER_RE_STR})\]", _norm_lf(changelog_txt), flags=re.M)
        if m:
            return m.group(1)
    if isinstance(neurons_data, dict) and neurons_data.get("version"):
        v = str(neurons_data["version"]).strip().lstrip("vV")
        if re.fullmatch(VER_RE_STR, v):
            return v
    return "1.0.0"


def _collect_existing_rule_ids(radar_txt: str, rules_arc_txt: str) -> List[int]:
    ids = set()
    if radar_txt:
        for line in _norm_lf(radar_txt).splitlines():
            m = re.match(r"^\|\s*\*\*Rule\s+(\d+)\*\*\s*\|\s*`?([^|`]+)`?\s*\|", line.strip())
            if m:
                ids.add(int(m.group(1)))
    if rules_arc_txt:
        for num in re.findall(r"^###\s+Rule\s+(\d+)\b", _norm_lf(rules_arc_txt), flags=re.M):
            ids.add(int(num))
    return sorted(ids)


def _parse_rules_archive(text: str) -> Tuple[str, List[Tuple[int, str]]]:
    norm = _norm_lf(text)
    matches = list(re.finditer(r"^###\s+Rule\s+(\d+)\b", norm, flags=re.M))
    if not matches:
        return norm.rstrip("\n"), []
    preamble = norm[: matches[0].start()].rstrip("\n")
    entries: List[Tuple[int, str]] = []
    for idx, m in enumerate(matches):
        rid = int(m.group(1))
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(norm)
        block = norm[start:end].strip("\n")
        entries.append((rid, block))
    return preamble, entries


def _parse_changelog_archive(text: str) -> Tuple[str, List[Tuple[str, str]]]:
    norm = _norm_lf(text)
    matches = list(re.finditer(rf"^###\s*\[v({VER_RE_STR})\]", norm, flags=re.M))
    if not matches:
        return norm.rstrip("\n"), []
    preamble = norm[: matches[0].start()].rstrip("\n")
    entries: List[Tuple[str, str]] = []
    for idx, m in enumerate(matches):
        ver = m.group(1)
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(norm)
        block = norm[start:end].strip("\n")
        entries.append((ver, block))
    return preamble, entries


def _update_rules_preamble(
    preamble: str,
    active_min: int,
    new_max_rule: int,
    current_ver: str,
    target_ver: str,
    version_changed: bool,
    new_shard_bullets: Sequence[str] = (),
) -> str:
    lines = _norm_lf(preamble).splitlines()
    if lines:
        lines[0] = re.sub(
            r"\(Rule\s+\d+\s*~\s*Rule\s+\d+\)",
            f"(Rule {active_min} ~ Rule {new_max_rule})",
            lines[0],
        )
    out_lines: List[str] = []
    inserted_shards = False
    for line in lines:
        updated = line
        if version_changed and current_ver:
            updated = re.sub(
                rf"(归档与字节水位红线\s*\()v{re.escape(current_ver)}(\))",
                rf"\g<1>v{target_ver}\g<2>",
                updated,
            )
        updated = re.sub(
            r"(全量单行雷达总表\s*\(Rule\s+1\s*~\s*)Rule\s+\d+(\))",
            rf"\g<1>Rule {new_max_rule}\g<2>",
            updated,
        )
        if re.search(r"当前活跃纪元\s*\(Rule\s+\d+\s*~\s*Rule\s+\d+\)", updated):
            if new_shard_bullets and not inserted_shards:
                out_lines.extend(new_shard_bullets)
                inserted_shards = True
            updated = re.sub(
                r"(当前活跃纪元\s*\()Rule\s+\d+\s*~\s*Rule\s+\d+(\))",
                rf"\g<1>Rule {active_min} ~ Rule {new_max_rule}\g<2>",
                updated,
            )
        out_lines.append(updated)

    if new_shard_bullets and not inserted_shards:
        # Insert after index header or before last divider
        insert_pos = len(out_lines)
        for idx, ln in enumerate(out_lines):
            if ln.strip().startswith("## 当前活跃纪元详案"):
                insert_pos = idx
                break
        out_lines[insert_pos:insert_pos] = list(new_shard_bullets) + [""]

    return "\n".join(out_lines).rstrip("\n")


def _assemble_archive(preamble: str, entries: Sequence[Tuple[Any, str]]) -> str:
    body = "\n\n".join(b.strip("\n") for _, b in entries)
    if preamble.strip() and body:
        return _ensure_trailing_lf(preamble.rstrip("\n") + "\n\n" + body)
    if body:
        return _ensure_trailing_lf(body)
    return _ensure_trailing_lf(preamble)


def _pick_unique_shard_path(
    target_dir: str,
    base_name: str,
    reserved_paths: set,
) -> Tuple[str, str]:
    filename = f"{base_name}.md"
    abs_path = os.path.join(target_dir, filename)
    suffix = 2
    while os.path.exists(abs_path) or os.path.normcase(os.path.abspath(abs_path)) in reserved_paths:
        filename = f"{base_name}_p{suffix}.md"
        abs_path = os.path.join(target_dir, filename)
        suffix += 1
    reserved_paths.add(os.path.normcase(os.path.abspath(abs_path)))
    return filename, abs_path


def _build_rule_shard_content(project_title: str, batch: Sequence[Tuple[int, str]]) -> str:
    min_id = batch[0][0]
    max_id = batch[-1][0]
    header = (
        f"# {project_title} - 底层工程血泪规则历史纪元分卷 (Rule {min_id} ~ Rule {max_id})\n\n"
        f"> **历史固化分卷**：本文件收纳已封存的历史工程铁律详案 (`Rule {min_id} ~ Rule {max_id}`)，严格控制在 `< 42.0 KB` 单次读取窗口内。\n"
        f"> - 返回全量雷达总表：[RULES_RADAR_INDEX.md](../RULES_RADAR_INDEX.md)\n"
        f"> - 返回当前活跃主档：[CRITICAL_RULES_ARCHIVE.md](../CRITICAL_RULES_ARCHIVE.md)\n\n"
        f"---\n\n"
    )
    body = "\n\n".join(b.strip("\n") for _, b in batch)
    return _ensure_trailing_lf(header + body)


def _chunk_entries_under_limit(
    entries: Sequence[Tuple[Any, str]],
    builder,
    byte_limit: int,
    line_limit: int,
) -> Optional[List[List[Tuple[Any, str]]]]:
    chunks: List[List[Tuple[Any, str]]] = []
    cur: List[Tuple[Any, str]] = []
    for item in entries:
        candidate = cur + [item]
        txt = builder(candidate)
        if _utf8_bytes(txt) < byte_limit and len(txt.splitlines()) <= line_limit:
            cur = candidate
        else:
            if not cur:
                return None
            chunks.append(cur)
            cur = [item]
            single_txt = builder(cur)
            if _utf8_bytes(single_txt) >= byte_limit or len(single_txt.splitlines()) > line_limit:
                return None
    if cur:
        chunks.append(cur)
    return chunks


def _plan_rules_archive(
    project_root: str,
    rules_arc_txt: str,
    rule_id: int,
    rule_title: str,
    rule_body: str,
    new_max_rule: int,
    current_ver: str,
    target_ver: str,
    version_changed: bool,
    auto_split: bool,
) -> Tuple[Optional[str], Dict[str, str], Dict[int, str], List[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Return (new_master_text, shard_writes, moved_rule_to_rel_shard, split_events, exceed_info)."""
    preamble, entries = _parse_rules_archive(rules_arc_txt)
    project_title = _extract_project_title(
        preamble.splitlines()[0] if preamble.splitlines() else "",
        os.path.basename(project_root),
    )

    title_clean = rule_title.strip()
    if re.search(r"\((?:CRITICAL|HIGH|MEDIUM|LOW|v\d+\.\d+)", title_clean):
        heading = f"### Rule {rule_id}: {title_clean}"
    else:
        heading = f"### Rule {rule_id}: {title_clean} (CRITICAL·v{target_ver})"
    new_block = f"{heading}\n{_norm_lf(rule_body).strip()}"
    entries.append((rule_id, new_block))

    active_min = entries[0][0]
    upd_preamble = _update_rules_preamble(
        preamble,
        active_min=active_min,
        new_max_rule=new_max_rule,
        current_ver=current_ver,
        target_ver=target_ver,
        version_changed=version_changed,
    )
    candidate = _assemble_archive(upd_preamble, entries)
    proj_bytes = _utf8_bytes(candidate)
    proj_lines = len(candidate.splitlines())

    if proj_bytes <= COLD_WARN_BYTES and proj_lines <= RULES_ARCHIVE_SAFE_LINES:
        return candidate, {}, {}, [], None

    if not auto_split:
        return (
            None,
            {},
            {},
            [],
            {
                "file": "docs/CRITICAL_RULES_ARCHIVE.md",
                "projected_bytes": proj_bytes,
                "limit_bytes": COLD_WARN_BYTES,
                "projected_lines": proj_lines,
                "limit_lines": RULES_ARCHIVE_SAFE_LINES,
            },
        )

    if len(entries) < 2:
        return (
            None,
            {},
            {},
            [],
            {
                "file": "docs/CRITICAL_RULES_ARCHIVE.md",
                "projected_bytes": proj_bytes,
                "limit_bytes": COLD_WARN_BYTES,
                "projected_lines": proj_lines,
                "limit_lines": RULES_ARCHIVE_SAFE_LINES,
                "reason": "cannot split single rule entry below 42.0 KB",
            },
        )

    rules_dir = os.path.join(project_root, "docs", "rules")
    start_split = max(1, len(entries) // 2)
    for split_idx in range(start_split, len(entries)):
        archived = entries[:split_idx]
        remaining = entries[split_idx:]
        batches = _chunk_entries_under_limit(
            archived,
            lambda b: _build_rule_shard_content(project_title, b),
            COLD_WARN_BYTES,
            RULES_ARCHIVE_SAFE_LINES,
        )
        if not batches:
            continue

        reserved: set = set()
        shard_writes: Dict[str, str] = {}
        moved_map: Dict[int, str] = {}
        shard_bullets: List[str] = []
        split_events: List[Dict[str, Any]] = []

        for batch in batches:
            b_min, b_max = batch[0][0], batch[-1][0]
            fname, abs_p = _pick_unique_shard_path(rules_dir, f"RULES_EPOCH_{b_min}_{b_max}", reserved)
            rel_p = f"docs/rules/{fname}"
            s_txt = _build_rule_shard_content(project_title, batch)
            shard_writes[abs_p] = s_txt
            for rid, _ in batch:
                moved_map[rid] = rel_p
            shard_bullets.append(
                f"- **已归档历史纪元 (Rule {b_min} ~ Rule {b_max})**：详见 [{fname}](rules/{fname})"
            )
            split_events.append(
                {
                    "kind": "rules",
                    "shard_path": rel_p,
                    "range": f"Rule {b_min} ~ Rule {b_max}",
                    "rule_ids": [rid for rid, _ in batch],
                    "bytes": _utf8_bytes(s_txt),
                    "lines": len(s_txt.splitlines()),
                }
            )

        new_pre = _update_rules_preamble(
            preamble,
            active_min=remaining[0][0],
            new_max_rule=new_max_rule,
            current_ver=current_ver,
            target_ver=target_ver,
            version_changed=version_changed,
            new_shard_bullets=shard_bullets,
        )
        new_master = _assemble_archive(new_pre, remaining)
        if _utf8_bytes(new_master) < COLD_WARN_BYTES and len(new_master.splitlines()) <= RULES_ARCHIVE_SAFE_LINES:
            return new_master, shard_writes, moved_map, split_events, None

    return (
        None,
        {},
        {},
        [],
        {
            "file": "docs/CRITICAL_RULES_ARCHIVE.md",
            "projected_bytes": proj_bytes,
            "limit_bytes": COLD_WARN_BYTES,
            "projected_lines": proj_lines,
            "limit_lines": RULES_ARCHIVE_SAFE_LINES,
            "reason": "auto-split could not bring active master and shards under 42.0 KB",
        },
    )


def _update_changelog_preamble(
    preamble: str,
    oldest_ver: str,
    newest_ver: str,
    current_ver: str,
    target_ver: str,
    version_changed: bool,
    new_shard_bullets: Sequence[str] = (),
) -> str:
    lines = _norm_lf(preamble).splitlines()
    if lines:
        if re.search(rf"\(v{VER_RE_STR}\s*~\s*v{VER_RE_STR}\)", lines[0]):
            lines[0] = re.sub(
                rf"\(v{VER_RE_STR}\s*~\s*v{VER_RE_STR}\)",
                f"(v{oldest_ver} ~ v{newest_ver})",
                lines[0],
            )
        elif re.search(rf"\(v{VER_RE_STR}\)", lines[0]):
            lines[0] = re.sub(
                rf"\(v{VER_RE_STR}\)",
                f"(v{oldest_ver} ~ v{newest_ver})",
                lines[0],
            )

    out_lines: List[str] = []
    inserted_shards = False
    for line in lines:
        updated = line
        if version_changed and current_ver:
            updated = re.sub(
                rf"(归档与字节水位红线\s*\()v{re.escape(current_ver)}(\))",
                rf"\g<1>v{target_ver}\g<2>",
                updated,
            )
        if re.search(rf"当前活跃演进主档\s*\(`?v{VER_RE_STR}\s*~\s*v{VER_RE_STR}`?\)", updated):
            if new_shard_bullets and not inserted_shards:
                out_lines.extend(new_shard_bullets)
                inserted_shards = True
            updated = re.sub(
                rf"(当前活跃演进主档\s*\(`?)v{VER_RE_STR}\s*~\s*v{VER_RE_STR}(`?\))",
                rf"\g<1>v{oldest_ver} ~ v{newest_ver}\g<2>",
                updated,
            )
        out_lines.append(updated)

    if new_shard_bullets and not inserted_shards:
        insert_pos = len(out_lines)
        for idx, ln in enumerate(out_lines):
            if ln.strip().startswith("## 近代版本详细演进记录"):
                insert_pos = idx
                break
        for idx in range(insert_pos - 1, -1, -1):
            if out_lines[idx].strip() == "---":
                insert_pos = idx
                break
        out_lines[insert_pos:insert_pos] = list(new_shard_bullets) + [""]

    return "\n".join(out_lines).rstrip("\n")


def _build_changelog_shard_content(project_title: str, batch: Sequence[Tuple[str, str]]) -> str:
    # batch is newest-first
    v_new = batch[0][0]
    v_old = batch[-1][0]
    header = (
        f"# {project_title} - 历史版本演进归档分卷 (v{v_old} ~ v{v_new})\n\n"
        f"> **历史固化分卷**：本文件收纳已封存的历史版本详细演进日志 (`v{v_old} ~ v{v_new}`)，严格控制在 `< 42.0 KB` 单次读取窗口内。\n"
        f"> - 返回当前活跃主档：[CHANGELOG_ARCHIVE.md](../CHANGELOG_ARCHIVE.md)\n\n"
        f"---\n\n"
    )
    body = "\n\n".join(b.strip("\n") for _, b in batch)
    return _ensure_trailing_lf(header + body)


def _plan_changelog_archive(
    project_root: str,
    changelog_txt: str,
    rule_id: int,
    changelog_title: str,
    changelog_body: str,
    date_str: str,
    current_ver: str,
    target_ver: str,
    version_changed: bool,
    auto_split: bool,
) -> Tuple[Optional[str], Dict[str, str], List[Dict[str, Any]], Optional[Dict[str, Any]]]:
    preamble, entries = _parse_changelog_archive(changelog_txt)
    project_title = _extract_project_title(
        preamble.splitlines()[0] if preamble.splitlines() else "",
        os.path.basename(project_root),
    )

    cl_title_clean = changelog_title.strip()
    if f"Rule {rule_id}" not in cl_title_clean:
        cl_title_clean = f"{cl_title_clean} (Rule {rule_id})"
    new_block = (
        f"### [v{target_ver}] - {date_str}\n"
        f"#### {cl_title_clean}\n"
        f"{_norm_lf(changelog_body).strip()}"
    )
    entries.insert(0, (target_ver, new_block))

    newest_ver = entries[0][0]
    oldest_ver = entries[-1][0]
    upd_preamble = _update_changelog_preamble(
        preamble,
        oldest_ver=oldest_ver,
        newest_ver=newest_ver,
        current_ver=current_ver,
        target_ver=target_ver,
        version_changed=version_changed,
    )
    candidate = _assemble_archive(upd_preamble, entries)
    proj_bytes = _utf8_bytes(candidate)
    proj_lines = len(candidate.splitlines())

    if proj_bytes <= COLD_WARN_BYTES and proj_lines <= CHANGELOG_ARCHIVE_SAFE_LINES:
        return candidate, {}, [], None

    if not auto_split:
        return (
            None,
            {},
            [],
            {
                "file": "docs/CHANGELOG_ARCHIVE.md",
                "projected_bytes": proj_bytes,
                "limit_bytes": COLD_WARN_BYTES,
                "projected_lines": proj_lines,
                "limit_lines": CHANGELOG_ARCHIVE_SAFE_LINES,
            },
        )

    if len(entries) < 2:
        return (
            None,
            {},
            [],
            {
                "file": "docs/CHANGELOG_ARCHIVE.md",
                "projected_bytes": proj_bytes,
                "limit_bytes": COLD_WARN_BYTES,
                "projected_lines": proj_lines,
                "limit_lines": CHANGELOG_ARCHIVE_SAFE_LINES,
                "reason": "cannot split single changelog entry below 42.0 KB",
            },
        )

    cl_dir = os.path.join(project_root, "docs", "changelogs")
    start_keep = max(1, len(entries) // 2)
    for keep_count in range(start_keep, 0, -1):
        remaining = entries[:keep_count]
        archived = entries[keep_count:]
        batches = _chunk_entries_under_limit(
            archived,
            lambda b: _build_changelog_shard_content(project_title, b),
            COLD_WARN_BYTES,
            CHANGELOG_ARCHIVE_SAFE_LINES,
        )
        if not batches:
            continue

        reserved: set = set()
        shard_writes: Dict[str, str] = {}
        shard_bullets: List[str] = []
        split_events: List[Dict[str, Any]] = []

        for batch in batches:
            v_new = batch[0][0]
            v_old = batch[-1][0]
            if v_old == v_new:
                slug = f"{v_old.replace('.', '_')}_{date_str.replace('-', '')}"
            else:
                slug = f"{v_old.replace('.', '_')}_to_{v_new.replace('.', '_')}"
            fname, abs_p = _pick_unique_shard_path(cl_dir, f"CHANGELOG_EPOCH_{slug}", reserved)
            rel_p = f"docs/changelogs/{fname}"
            s_txt = _build_changelog_shard_content(project_title, batch)
            shard_writes[abs_p] = s_txt
            shard_bullets.append(
                f"- **已归档历史分卷 (`v{v_old} ~ v{v_new}`)**: 详见 [{fname}](changelogs/{fname})"
            )
            split_events.append(
                {
                    "kind": "changelogs",
                    "shard_path": rel_p,
                    "range": f"v{v_old} ~ v{v_new}",
                    "entries": len(batch),
                    "bytes": _utf8_bytes(s_txt),
                    "lines": len(s_txt.splitlines()),
                }
            )

        new_pre = _update_changelog_preamble(
            preamble,
            oldest_ver=remaining[-1][0],
            newest_ver=remaining[0][0],
            current_ver=current_ver,
            target_ver=target_ver,
            version_changed=version_changed,
            new_shard_bullets=shard_bullets,
        )
        new_master = _assemble_archive(new_pre, remaining)
        if _utf8_bytes(new_master) < COLD_WARN_BYTES and len(new_master.splitlines()) <= CHANGELOG_ARCHIVE_SAFE_LINES:
            return new_master, shard_writes, split_events, None

    return (
        None,
        {},
        [],
        {
            "file": "docs/CHANGELOG_ARCHIVE.md",
            "projected_bytes": proj_bytes,
            "limit_bytes": COLD_WARN_BYTES,
            "projected_lines": proj_lines,
            "limit_lines": CHANGELOG_ARCHIVE_SAFE_LINES,
            "reason": "auto-split could not bring active master and shards under 42.0 KB",
        },
    )


def _plan_radar_index(
    radar_txt: str,
    rule_id: int,
    domain_tag: str,
    radar_line: str,
    new_max_rule: int,
    target_ver: str,
    moved_rule_to_shard: Dict[int, str],
) -> str:
    lines = _norm_lf(radar_txt).splitlines()
    if lines:
        lines[0] = re.sub(rf"\(v{VER_RE_STR}", f"(v{target_ver}", lines[0], count=1)
        lines[0] = re.sub(r"~\s*Rule\s+\d+\)", f"~ Rule {new_max_rule})", lines[0], count=1)

    updated_lines: List[str] = []
    last_table_idx = -1
    for line in lines:
        m_row = re.match(r"^\|\s*\*\*Rule\s+(\d+)\*\*\s*\|", line.strip())
        if m_row:
            rid = int(m_row.group(1))
            if rid in moved_rule_to_shard:
                new_col = f"| `{moved_rule_to_shard[rid]}` |"
                line = re.sub(r"\|\s*`?[^|`]+`?\s*\|\s*$", new_col, line)
            last_table_idx = len(updated_lines)
        elif line.strip().startswith("|") and line.strip().endswith("|"):
            last_table_idx = len(updated_lines)
        updated_lines.append(line)

    radar_clean = re.sub(r"\s+", " ", str(radar_line).strip())
    radar_clean = re.sub(r"(?<!\\)\|", r"\\|", radar_clean)
    if not re.search(rf"v{VER_RE_STR}", radar_clean):
        radar_clean = f"{radar_clean} (`v{target_ver}`)"
    new_row = f"| **Rule {rule_id}** | `{domain_tag}` | {radar_clean} | `docs/CRITICAL_RULES_ARCHIVE.md` |"

    if last_table_idx >= 0:
        updated_lines.insert(last_table_idx + 1, new_row)
    else:
        updated_lines.append(new_row)

    return _ensure_trailing_lf("\n".join(updated_lines))


def _extract_rule_ids_from_bullet(line: str) -> List[int]:
    m = re.match(r"^- \*\*Rule\s+([0-9~&\s]+?)\b", line)
    if not m:
        return []
    raw_r = m.group(1)
    ids = set()
    for rng in re.finditer(r"(\d+)\s*~\s*(\d+)", raw_r):
        a, b = int(rng.group(1)), int(rng.group(2))
        if b - a <= 10:
            ids.update(range(a, b + 1))
    for num in re.findall(r"\d+", raw_r):
        ids.add(int(num))
    return sorted(ids)


def _format_handover_bullet(raw_bullet: Any, rule_id: int, target_ver: str) -> str:
    if isinstance(raw_bullet, (list, tuple)):
        text = " ".join(str(x).strip() for x in raw_bullet if str(x).strip())
    else:
        text = str(raw_bullet or "").strip()
    text = re.sub(r"\s+", " ", text)
    if re.match(r"^- \*\*Rule\s+\d+\b", text):
        return text
    if text.startswith("- "):
        text = text[2:].strip()
    return f"- **Rule {rule_id} (`v{target_ver}`)**：{text}"


def _plan_handover(
    handover_txt: str,
    rule_id: int,
    new_max_rule: int,
    handover_bullet: Any,
    changelog_title: str,
    handover_changelog_bullet: Optional[str],
    date_str: str,
    current_ver: str,
    target_ver: str,
    version_changed: bool,
) -> Tuple[str, List[int]]:
    norm = _norm_lf(handover_txt)
    lines = norm.splitlines()

    # 1. Title line + top architecture version refs
    if lines:
        lines[0] = re.sub(rf"\(v{VER_RE_STR}\)", f"(v{target_ver})", lines[0], count=1)

    sec2_idx = -1
    sec3_idx = -1
    sec4_idx = -1
    sec5_idx = -1
    for i, ln in enumerate(lines):
        if sec2_idx < 0 and re.match(r"^##\s*二、", ln):
            sec2_idx = i
        elif sec3_idx < 0 and re.match(r"^##\s*三、", ln):
            sec3_idx = i
        elif sec4_idx < 0 and re.match(r"^##\s*四、", ln):
            sec4_idx = i
        elif sec5_idx < 0 and re.match(r"^##\s*五、", ln):
            sec5_idx = i

    if version_changed and current_ver:
        top_limit = sec2_idx if sec2_idx > 0 else min(len(lines), 60)
        for i in range(1, top_limit):
            lines[i] = re.sub(
                rf"(?<![0-9.])v{re.escape(current_ver)}(?![0-9.])",
                f"v{target_ver}",
                lines[i],
            )

    # 2. Section II heading & active sliding window bullets
    if sec2_idx >= 0:
        lines[sec2_idx] = re.sub(
            r"(##\s*二、)\d+(\s*大底层工程铁律)",
            rf"\g<1>{new_max_rule}\g<2>",
            lines[sec2_idx],
        )

    sec2_end = sec3_idx if sec3_idx > sec2_idx >= 0 else len(lines)
    rule_bullet_indices = [
        i
        for i in range(max(0, sec2_idx), sec2_end)
        if re.match(r"^- \*\*Rule\s+[0-9~&\s]+?\b", lines[i])
    ]
    formatted_bullet = _format_handover_bullet(handover_bullet, rule_id, target_ver)

    if rule_bullet_indices:
        insert_at = rule_bullet_indices[-1] + 1
        lines.insert(insert_at, formatted_bullet)
    else:
        win_hdr_idx = -1
        for i in range(max(0, sec2_idx), sec2_end):
            if lines[i].lstrip().startswith("#") and (
                "最近活跃铁律滚动窗口" in lines[i] or "Active Sliding Window" in lines[i]
            ):
                win_hdr_idx = i
                break
        if win_hdr_idx >= 0:
            lines.insert(win_hdr_idx + 1, formatted_bullet)
        elif sec3_idx > 0:
            lines.insert(sec3_idx, formatted_bullet)
        else:
            lines.append(formatted_bullet)

    # Recompute section boundaries after insertion
    def _find_sec_bounds(cur_lines: List[str]) -> Tuple[int, int, int, int]:
        s2 = s3 = s4 = s5 = -1
        for idx, ln in enumerate(cur_lines):
            if s2 < 0 and re.match(r"^##\s*二、", ln):
                s2 = idx
            elif s3 < 0 and re.match(r"^##\s*三、", ln):
                s3 = idx
            elif s4 < 0 and re.match(r"^##\s*四、", ln):
                s4 = idx
            elif s5 < 0 and re.match(r"^##\s*五、", ln):
                s5 = idx
        return s2, s3, s4, s5

    sec2_idx, sec3_idx, sec4_idx, sec5_idx = _find_sec_bounds(lines)

    # 3. Section III heading & recent major version bullet
    if sec3_idx >= 0:
        if re.search(rf"~\s*v{VER_RE_STR}\)", lines[sec3_idx]):
            lines[sec3_idx] = re.sub(
                rf"(~\s*)v{VER_RE_STR}(\))",
                rf"\g<1>v{target_ver}\g<2>",
                lines[sec3_idx],
            )
        elif version_changed and re.search(rf"v{VER_RE_STR}\)", lines[sec3_idx]):
            lines[sec3_idx] = re.sub(
                rf"(v{VER_RE_STR})(\))",
                rf"\g<1> ~ v{target_ver}\g<2>",
                lines[sec3_idx],
            )

        sec3_end = sec4_idx if sec4_idx > sec3_idx else len(lines)
        ver_bullet_indices = [
            i for i in range(sec3_idx + 1, sec3_end) if re.match(rf"^- \*\*v{VER_RE_STR}\b", lines[i])
        ]
        if handover_changelog_bullet:
            cl_summary_line = re.sub(r"\s+", " ", str(handover_changelog_bullet).strip())
            if not cl_summary_line.startswith("- "):
                cl_summary_line = f"- **v{target_ver} (Rule {rule_id} · {date_str})**：{cl_summary_line}"
        else:
            title_one = re.sub(r"\s+", " ", str(changelog_title).strip())
            prefix = f"- **v{target_ver} (Rule {rule_id} · {date_str})**："
            max_title_len = max(40, 290 - len(prefix))
            if len(title_one) > max_title_len:
                title_one = title_one[: max_title_len - 1].rstrip() + "…"
            cl_summary_line = prefix + title_one

        if ver_bullet_indices:
            top_v_idx = ver_bullet_indices[0]
            m_top_v = re.match(rf"^- \*\*v({VER_RE_STR})\b", lines[top_v_idx])
            if version_changed or not m_top_v or m_top_v.group(1) != target_ver:
                lines.insert(top_v_idx, cl_summary_line)
            else:
                # Same version: update Rule range in top bullet if not already mentioning rule_id
                if f"Rule {rule_id}" not in lines[top_v_idx]:
                    lines[top_v_idx] = re.sub(
                        r"\(Rule\s+(\d+)(?:\s*~\s*(?:Rule\s+)?\d+)?",
                        lambda m: f"(Rule {m.group(1)}~{rule_id}",
                        lines[top_v_idx],
                        count=1,
                    )
        else:
            insert_s3 = sec3_idx + 1
            while insert_s3 < sec3_end and (
                not lines[insert_s3].strip() or lines[insert_s3].lstrip().startswith(">")
            ):
                insert_s3 += 1
            lines.insert(insert_s3, cl_summary_line)

    sec2_idx, sec3_idx, sec4_idx, sec5_idx = _find_sec_bounds(lines)

    # 4. Section IV delivered baseline anchor
    if version_changed:
        s4_start = sec4_idx if sec4_idx >= 0 else 0
        s4_end = sec5_idx if sec5_idx > s4_start else len(lines)
        for i in range(s4_start, s4_end):
            if "已交付基线" in lines[i]:
                if current_ver and re.search(rf"v{re.escape(current_ver)}(?![0-9.])", lines[i]):
                    lines[i] = re.sub(
                        rf"v{re.escape(current_ver)}(?![0-9.])",
                        f"v{target_ver}",
                        lines[i],
                    )
                else:
                    lines[i] = re.sub(
                        rf"(已交付基线[^\n]*?)v{VER_RE_STR}",
                        rf"\g<1>v{target_ver}",
                        lines[i],
                        count=1,
                    )
                break

    # 5. Enforce sliding window (<= 45 active rules, <= 340 lines, <= 44.0 KB)
    evicted_rules: List[int] = []
    min_win = 25 if new_max_rule >= 30 else 1

    while True:
        sec2_idx, sec3_idx, sec4_idx, sec5_idx = _find_sec_bounds(lines)
        sec2_end = sec3_idx if sec3_idx > sec2_idx >= 0 else len(lines)
        bullet_indices = [
            i
            for i in range(max(0, sec2_idx), sec2_end)
            if re.match(r"^- \*\*Rule\s+[0-9~&\s]+?\b", lines[i])
        ]
        cur_text = "\n".join(lines) + "\n"
        cur_bytes = _utf8_bytes(cur_text)
        cur_line_cnt = len(lines)
        over_window = len(bullet_indices) > HOT_V3_MAX_ACTIVE_RULES
        over_limits = cur_line_cnt > HOT_V3_MAX_LINES or cur_bytes > HOT_V3_HARD_BYTES
        if (over_window or over_limits) and len(bullet_indices) > min_win:
            drop_idx = bullet_indices[0]
            evicted_rules.extend(_extract_rule_ids_from_bullet(lines[drop_idx]))
            lines.pop(drop_idx)
            continue
        # If still over line/byte limits after hitting min_win, trim oldest Section III bullet if > 5 remain
        if over_limits and sec3_idx >= 0:
            sec3_end = sec4_idx if sec4_idx > sec3_idx else len(lines)
            s3_bullets = [
                i for i in range(sec3_idx + 1, sec3_end) if re.match(rf"^- \*\*v{VER_RE_STR}\b", lines[i])
            ]
            if len(s3_bullets) > 5:
                lines.pop(s3_bullets[-1])
                continue
        break

    # Update Active Sliding Window header range
    sec2_idx, sec3_idx, sec4_idx, sec5_idx = _find_sec_bounds(lines)
    sec2_end = sec3_idx if sec3_idx > sec2_idx >= 0 else len(lines)
    final_bullet_indices = [
        i
        for i in range(max(0, sec2_idx), sec2_end)
        if re.match(r"^- \*\*Rule\s+[0-9~&\s]+?\b", lines[i])
    ]
    if final_bullet_indices:
        first_ids = _extract_rule_ids_from_bullet(lines[final_bullet_indices[0]])
        win_min = first_ids[0] if first_ids else 1
        for i in range(max(0, sec2_idx), sec2_end):
            if (
                ("Active Sliding Window" in lines[i] or "最近活跃铁律滚动窗口" in lines[i])
                and re.search(r"Rule\s+\d+\s*~\s*Rule\s+\d+", lines[i])
            ):
                lines[i] = re.sub(
                    r"Rule\s+\d+\s*~\s*Rule\s+\d+",
                    f"Rule {win_min} ~ Rule {new_max_rule}",
                    lines[i],
                )
                break

    joined = _ensure_trailing_lf("\n".join(lines))

    # 6. Section V kickoff prompt (last ```text ... ``` fenced block)
    fence_matches = list(re.finditer(r"```text\n(.*?)```", joined, flags=re.S))
    if fence_matches:
        fm = fence_matches[-1]
        block = fm.group(1)
        new_block = re.sub(r"(\d+)(\s*大底层工程铁律)", rf"{new_max_rule}\g<2>", block)
        new_block = re.sub(
            r"\(Rule\s+1\s*~\s*Rule\s+\d+\)",
            f"(Rule 1 ~ Rule {new_max_rule})",
            new_block,
        )
        if version_changed:
            if re.search(rf"基线\s*`?v{VER_RE_STR}`?", new_block):
                new_block = re.sub(
                    rf"(基线\s*`?)v{VER_RE_STR}(`?)",
                    rf"\g<1>v{target_ver}\g<2>",
                    new_block,
                    count=1,
                )
            elif re.search(r"v\d+\.\d+\.\d+", new_block):
                new_block = re.sub(r"v\d+\.\d+\.\d+", f"v{target_ver}", new_block, count=1)
        joined = joined[: fm.start(1)] + new_block + joined[fm.end(1) :]

    return _ensure_trailing_lf(joined), evicted_rules


def _replace_version_by_pattern(
    txt: str,
    pattern: str,
    target_ver: str,
    replace_all: bool = False,
) -> Tuple[str, bool]:
    norm = _norm_lf(txt)
    changed = False

    def _sub_match(m: re.Match) -> str:
        nonlocal changed
        if m.lastindex and m.lastindex >= 1:
            g1 = m.group(1)
            rep_g1 = f"v{target_ver}" if g1.startswith("v") else (f"V{target_ver}" if g1.startswith("V") else target_ver)
            if rep_g1 != g1:
                changed = True
            rel_s = m.start(1) - m.start(0)
            rel_e = m.end(1) - m.start(0)
            full = m.group(0)
            return full[:rel_s] + rep_g1 + full[rel_e:]
        return m.group(0)

    count = 0 if replace_all else 1
    out = re.sub(pattern, _sub_match, norm, count=count, flags=re.M)
    return out, changed


def _plan_version_anchor_files(
    project_root: str,
    neurons_data: Optional[Dict[str, Any]],
    current_ver: str,
    target_ver: str,
    extra_version_files: Optional[List[Dict[str, str]]] = None,
    card: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    targets: List[Dict[str, Any]] = []
    if isinstance(neurons_data, dict):
        for entry in neurons_data.get("ssot_version_files", []):
            if isinstance(entry, str):
                targets.append({"file": entry, "pattern": DEFAULT_SSOT_VER_PATTERN})
            elif isinstance(entry, dict) and entry.get("file"):
                targets.append(
                    {
                        "file": entry["file"],
                        "pattern": entry.get("pattern") or DEFAULT_SSOT_VER_PATTERN,
                        "replace_all": bool(entry.get("replace_all", False)),
                    }
                )

    for src_list in (
        extra_version_files or [],
        (card or {}).get("sync_extra_version_files") or [],
    ):
        for entry in src_list:
            if isinstance(entry, str):
                targets.append({"file": entry, "pattern": None, "replace_all": False})
            elif isinstance(entry, dict) and entry.get("file"):
                targets.append(
                    {
                        "file": entry["file"],
                        "pattern": entry.get("pattern"),
                        "replace_all": bool(entry.get("replace_all", False)),
                    }
                )

    if (card or {}).get("sync_router_rule_files", True):
        router_rule_rel = ".agents/rules/neural-memory-router.md"
        if os.path.isfile(os.path.join(project_root, router_rule_rel)):
            targets.append(
                {
                    "file": router_rule_rel,
                    "pattern": rf"^#[^\n]*\(v({re.escape(current_ver)})\)",
                    "replace_all": False,
                }
            )

    updates: Dict[str, str] = {}
    seen_paths = set()
    for item in targets:
        rel_f = str(item["file"]).replace("\\", "/")
        abs_f = os.path.abspath(os.path.join(project_root, rel_f))
        norm_key = os.path.normcase(abs_f)
        if norm_key in seen_paths or not os.path.isfile(abs_f):
            continue
        seen_paths.add(norm_key)

        try:
            with open(abs_f, "r", encoding="utf-8", errors="replace") as f:
                orig = f.read()
        except OSError:
            continue

        pat = item.get("pattern")
        replace_all = bool(item.get("replace_all", False))
        if pat:
            new_txt, changed = _replace_version_by_pattern(orig, pat, target_ver, replace_all=replace_all)
        else:
            new_txt, changed = _replace_version_by_pattern(
                orig, DEFAULT_SSOT_VER_PATTERN, target_ver, replace_all=replace_all
            )
            if not changed and current_ver:
                new_txt, changed = _replace_version_by_pattern(
                    orig,
                    rf"\(v({re.escape(current_ver)})\)",
                    target_ver,
                    replace_all=replace_all,
                )

        if changed:
            updates[abs_f] = _ensure_trailing_lf(new_txt)

    return updates


def _atomic_write_bytes(abs_path: str, data: bytes) -> None:
    parent = os.path.dirname(abs_path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".seal_tmp_", dir=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp_path, abs_path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


def _locate_tool_script(project_root: str, names: Sequence[str]) -> Optional[str]:
    for base in (os.path.join(project_root, "tools"), SCRIPT_DIR):
        for name in names:
            cand = os.path.join(base, name)
            if os.path.isfile(cand):
                return cand
    return None


def _run_subprocess(cmd: List[str], cwd: str, timeout: int = 60) -> Tuple[int, str, str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    res = subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        timeout=timeout,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return res.returncode, res.stdout or "", res.stderr or ""


def _tail_text(stdout: str, stderr: str, max_chars: int = 1200) -> str:
    combined = "\n".join(p.strip() for p in (stdout, stderr) if p and p.strip())
    if len(combined) <= max_chars:
        return combined
    return "..." + combined[-max_chars:]


def _sync_right_brain(
    project_root: str,
    rule_id: int,
    rule_title: str,
    radar_line: str,
    changelog_title: str,
    domain_tag: str,
    target_ver: str,
    card: Dict[str, Any],
) -> Dict[str, Any]:
    rb_path = _locate_tool_script(project_root, ("right_brain.py",))
    if not rb_path:
        return {"ok": False, "skipped": True, "reason": "right_brain.py not found"}
    try:
        spec = importlib.util.spec_from_file_location("_seal_right_brain", rb_path)
        if not spec or not spec.loader:
            return {"ok": False, "skipped": False, "error": "failed to create module spec for right_brain.py"}
        rb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rb)

        idx_res = rb.index_documents(project_root)

        mem_title = str(card.get("memorize_title") or "").strip() or f"Rule {rule_id}: {rule_title} (v{target_ver})"
        mem_summary = (
            str(card.get("memorize_summary") or "").strip()
            or f"{radar_line.strip()}\n{changelog_title.strip()}"
        )

        raw_tags = card.get("tags")
        tags: List[str] = []
        if isinstance(raw_tags, str):
            tags.extend(t.strip() for t in raw_tags.split(",") if t.strip())
        elif isinstance(raw_tags, (list, tuple)):
            tags.extend(str(t).strip() for t in raw_tags if str(t).strip())
        for auto_tag in ("memory_seal", f"rule_{rule_id}", f"v{target_ver}", domain_tag.lower()):
            if auto_tag not in tags:
                tags.append(auto_tag)

        sig = inspect.signature(rb.memorize_node)
        params = sig.parameters
        kwargs: Dict[str, Any] = {
            "project_root": project_root,
            "title": mem_title,
            "summary": mem_summary,
            "tags": tags,
        }
        if "node_kind" in params:
            kwargs["node_kind"] = "semantic"
        if "collapse_relays" in params:
            kwargs["collapse_relays"] = True

        mem_res = rb.memorize_node(**kwargs)
        return {
            "ok": True,
            "skipped": False,
            "scanned_files": idx_res.get("scanned_files") if isinstance(idx_res, dict) else None,
            "updated_files": idx_res.get("updated_files") if isinstance(idx_res, dict) else None,
            "total_sections": idx_res.get("total_sections") if isinstance(idx_res, dict) else None,
            "memorized_id": (mem_res.get("node_id") or mem_res.get("id")) if isinstance(mem_res, dict) else None,
            "collapsed_relays": mem_res.get("collapsed_relays") if isinstance(mem_res, dict) else None,
        }
    except Exception as exc:
        return {"ok": False, "skipped": False, "error": str(exc)}


def seal_memory_card(
    project_root: str,
    card: Dict[str, Any],
    dry_run: bool = False,
    auto_split: bool = False,
    skip_right_brain: bool = False,
    extra_version_files: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Atomically seal a single structured closing card across all 3-tier memory ledgers."""
    project_root = _discover_project_root(project_root)

    if not isinstance(card, dict):
        return {
            "ok": False,
            "dry_run": dry_run,
            "rolled_back": False,
            "error_code": "INVALID_CARD",
            "error": "card must be a JSON object",
        }

    missing_fields = [
        k for k in REQUIRED_CARD_FIELDS if not card.get(k) or not str(card.get(k)).strip()
    ]
    if missing_fields:
        return {
            "ok": False,
            "dry_run": dry_run,
            "rolled_back": False,
            "error_code": "INVALID_CARD",
            "missing_fields": missing_fields,
            "error": f"missing required card fields: {', '.join(missing_fields)}",
        }

    # Core memory files must exist
    handover_path = os.path.join(project_root, "PROJECT_HANDOVER.md")
    radar_path = os.path.join(project_root, "docs", "RULES_RADAR_INDEX.md")
    rules_arc_path = os.path.join(project_root, "docs", "CRITICAL_RULES_ARCHIVE.md")
    changelog_path = os.path.join(project_root, "docs", "CHANGELOG_ARCHIVE.md")
    neurons_path = os.path.join(project_root, "docs", "PROJECT_NEURONS.json")

    missing_docs = [
        _rel_posix(p, project_root)
        for p in (handover_path, radar_path, rules_arc_path, changelog_path)
        if not os.path.isfile(p)
    ]
    if missing_docs:
        return {
            "ok": False,
            "dry_run": dry_run,
            "rolled_back": False,
            "error_code": "MISSING_MEMORY_FILES",
            "error": f"required 3-tier memory files not found: {', '.join(missing_docs)}",
        }

    try:
        explicit_rule_id = _parse_rule_id(card.get("rule_id"))
        explicit_version = _parse_version(card.get("version"))
    except ValueError as exc:
        return {
            "ok": False,
            "dry_run": dry_run,
            "rolled_back": False,
            "error_code": "INVALID_CARD",
            "error": str(exc),
        }

    with open(handover_path, "r", encoding="utf-8", errors="replace") as f:
        handover_orig = f.read()
    with open(radar_path, "r", encoding="utf-8", errors="replace") as f:
        radar_orig = f.read()
    with open(rules_arc_path, "r", encoding="utf-8", errors="replace") as f:
        rules_arc_orig = f.read()
    with open(changelog_path, "r", encoding="utf-8", errors="replace") as f:
        changelog_orig = f.read()

    neurons_data: Optional[Dict[str, Any]] = None
    if os.path.isfile(neurons_path):
        try:
            with open(neurons_path, "r", encoding="utf-8", errors="replace") as f:
                parsed = json.load(f)
            if isinstance(parsed, dict):
                neurons_data = parsed
        except Exception:
            # Leave corrupted PROJECT_NEURONS.json untouched so physical gates detect & rollback
            neurons_data = None

    existing_rule_ids = _collect_existing_rule_ids(radar_orig, rules_arc_orig)
    current_max_rule = max(existing_rule_ids) if existing_rule_ids else 0
    if explicit_rule_id is not None:
        if explicit_rule_id in existing_rule_ids:
            return {
                "ok": False,
                "dry_run": dry_run,
                "rolled_back": False,
                "error_code": "DUPLICATE_RULE_ID",
                "error": f"Rule {explicit_rule_id} already exists in memory archives",
                "rule_id": explicit_rule_id,
            }
        rule_id = explicit_rule_id
    else:
        rule_id = current_max_rule + 1
    new_max_rule = max(current_max_rule, rule_id)

    current_ver = _detect_current_version(handover_orig, radar_orig, changelog_orig, neurons_data)
    target_ver = explicit_version if explicit_version is not None else current_ver
    version_changed = target_ver != current_ver
    date_str = str(card.get("date") or "").strip() or datetime.now().strftime("%Y-%m-%d")

    rule_title = str(card["rule_title"]).strip()
    neuron_raw = str(card["neuron"]).strip()
    domain_tag = _sanitize_domain_tag(neuron_raw, card.get("domain_tag"))
    radar_line = str(card["radar_line"]).strip()
    rule_body = str(card["rule_body"]).strip()
    changelog_title = str(card["changelog_title"]).strip()
    changelog_body = str(card["changelog_body"]).strip()
    handover_bullet = card["handover_bullet"]
    handover_cl_bullet = card.get("handover_changelog_bullet")

    neuron_in_graph = bool(
        isinstance(neurons_data, dict)
        and isinstance(neurons_data.get("neurons"), dict)
        and neuron_raw in neurons_data["neurons"]
    )

    # ------------------------------------------------------------------
    # Step 1: Plan updates & 42.0 KB byte-wall pre-check (+ auto-split)
    # ------------------------------------------------------------------
    exceeded_files: List[Dict[str, Any]] = []
    split_events: List[Dict[str, Any]] = []
    planned_writes: Dict[str, str] = {}

    new_rules_txt, rule_shards, moved_rule_map, rule_splits, rule_exceed = _plan_rules_archive(
        project_root=project_root,
        rules_arc_txt=rules_arc_orig,
        rule_id=rule_id,
        rule_title=rule_title,
        rule_body=rule_body,
        new_max_rule=new_max_rule,
        current_ver=current_ver,
        target_ver=target_ver,
        version_changed=version_changed,
        auto_split=auto_split,
    )
    if rule_exceed:
        exceeded_files.append(rule_exceed)

    new_cl_txt, cl_shards, cl_splits, cl_exceed = _plan_changelog_archive(
        project_root=project_root,
        changelog_txt=changelog_orig,
        rule_id=rule_id,
        changelog_title=changelog_title,
        changelog_body=changelog_body,
        date_str=date_str,
        current_ver=current_ver,
        target_ver=target_ver,
        version_changed=version_changed,
        auto_split=auto_split,
    )
    if cl_exceed:
        exceeded_files.append(cl_exceed)

    if exceeded_files:
        detail = ", ".join(
            f"{e['file']} ({e['projected_bytes']} B > {e['limit_bytes']} B)" for e in exceeded_files
        )
        return {
            "ok": False,
            "dry_run": dry_run,
            "rolled_back": False,
            "error_code": "BYTE_WALL_EXCEEDED",
            "error": f"cold archive byte/line wall exceeded (rerun with --auto-split): {detail}",
            "exceeded_files": exceeded_files,
            "rule_id": rule_id,
            "version": target_ver,
            "previous_version": current_ver,
            "version_changed": version_changed,
        }

    assert new_rules_txt is not None and new_cl_txt is not None
    planned_writes[rules_arc_path] = new_rules_txt
    planned_writes.update(rule_shards)
    planned_writes[changelog_path] = new_cl_txt
    planned_writes.update(cl_shards)
    split_events.extend(rule_splits)
    split_events.extend(cl_splits)

    planned_writes[radar_path] = _plan_radar_index(
        radar_txt=radar_orig,
        rule_id=rule_id,
        domain_tag=domain_tag,
        radar_line=radar_line,
        new_max_rule=new_max_rule,
        target_ver=target_ver,
        moved_rule_to_shard=moved_rule_map,
    )

    new_handover_txt, evicted_rules = _plan_handover(
        handover_txt=handover_orig,
        rule_id=rule_id,
        new_max_rule=new_max_rule,
        handover_bullet=handover_bullet,
        changelog_title=changelog_title,
        handover_changelog_bullet=handover_cl_bullet,
        date_str=date_str,
        current_ver=current_ver,
        target_ver=target_ver,
        version_changed=version_changed,
    )
    planned_writes[handover_path] = new_handover_txt

    if isinstance(neurons_data, dict) and (version_changed or explicit_version is not None):
        updated_neurons = dict(neurons_data)
        old_nv = str(updated_neurons.get("version") or "")
        updated_neurons["version"] = f"v{target_ver}" if old_nv.startswith("v") else target_ver
        updated_neurons["updated_at"] = date_str
        planned_writes[neurons_path] = _ensure_trailing_lf(
            json.dumps(updated_neurons, ensure_ascii=False, indent=2)
        )

    if version_changed or explicit_version is not None:
        ver_updates = _plan_version_anchor_files(
            project_root=project_root,
            neurons_data=neurons_data,
            current_ver=current_ver,
            target_ver=target_ver,
            extra_version_files=extra_version_files,
            card=card,
        )
        planned_writes.update(ver_updates)

    # Build file preview stats
    planned_stats: List[Dict[str, Any]] = []
    for abs_p in sorted(planned_writes.keys()):
        new_content = planned_writes[abs_p]
        after_bytes = _utf8_bytes(new_content)
        after_lines = len(new_content.splitlines())
        if os.path.isfile(abs_p):
            with open(abs_p, "rb") as _fh:
                raw_before = _fh.read()
            before_bytes = len(raw_before)
            before_lines = len(_norm_lf(raw_before.decode("utf-8", errors="replace")).splitlines())
            action = "modify"
        else:
            before_bytes = 0
            before_lines = 0
            action = "create"
        planned_stats.append(
            {
                "path": _rel_posix(abs_p, project_root),
                "action": action,
                "before_bytes": before_bytes,
                "after_bytes": after_bytes,
                "delta_bytes": after_bytes - before_bytes,
                "before_lines": before_lines,
                "after_lines": after_lines,
            }
        )

    base_summary: Dict[str, Any] = {
        "dry_run": dry_run,
        "project_root": project_root,
        "rule_id": rule_id,
        "version": target_ver,
        "previous_version": current_ver,
        "version_changed": version_changed,
        "neuron": neuron_raw,
        "domain_tag": domain_tag,
        "neuron_in_graph": neuron_in_graph,
        "splits": split_events,
        "handover_evicted_rules": evicted_rules,
        "planned_files": planned_stats,
    }

    if dry_run:
        return {
            "ok": True,
            "rolled_back": False,
            **base_summary,
        }

    # ------------------------------------------------------------------
    # Step 2: In-memory raw byte snapshots + atomic LF writes
    # ------------------------------------------------------------------
    snapshots: Dict[str, bytes] = {}
    created_files: List[str] = []
    created_dirs: List[str] = []

    for abs_p in planned_writes:
        if os.path.isfile(abs_p):
            with open(abs_p, "rb") as f:
                snapshots[abs_p] = f.read()
        else:
            created_files.append(abs_p)
            parent = os.path.dirname(abs_p)
            walk = parent
            missing_chain: List[str] = []
            while walk and not os.path.isdir(walk):
                missing_chain.append(walk)
                nxt = os.path.dirname(walk)
                if nxt == walk:
                    break
                walk = nxt
            for d in reversed(missing_chain):
                if d not in created_dirs:
                    created_dirs.append(d)

    def _rollback() -> List[str]:
        rb_errors: List[str] = []
        for path_k, raw_b in snapshots.items():
            try:
                _atomic_write_bytes(path_k, raw_b)
            except Exception as exc:
                rb_errors.append(f"restore {path_k}: {exc}")
        for path_c in created_files:
            try:
                if os.path.isfile(path_c):
                    os.remove(path_c)
            except Exception as exc:
                rb_errors.append(f"remove {path_c}: {exc}")
        for d_c in reversed(created_dirs):
            try:
                if os.path.isdir(d_c) and not os.listdir(d_c):
                    os.rmdir(d_c)
            except OSError:
                pass
        return rb_errors

    try:
        for abs_p, content in planned_writes.items():
            _atomic_write_bytes(abs_p, content.encode("utf-8"))
    except Exception as exc:
        rb_errs = _rollback()
        return {
            "ok": False,
            "rolled_back": True,
            "rollback_errors": rb_errs,
            "error_code": "WRITE_FAILED",
            "error": f"atomic write failed: {exc}",
            **base_summary,
        }

    # ------------------------------------------------------------------
    # Step 3: Mandatory dual physical gates + 100% rollback on failure
    # ------------------------------------------------------------------
    gate_results: Dict[str, Any] = {}
    gate_errors: List[str] = []

    mem_audit_script = _locate_tool_script(project_root, ("memory_audit.py", "verify_memory_health.py"))
    if not mem_audit_script:
        gate_errors.append("memory_audit.py / verify_memory_health.py not found")
        gate_results["memory_audit"] = {"ok": False, "error": "script not found"}
    else:
        try:
            rc, out, err = _run_subprocess(
                [sys.executable, "-B", mem_audit_script, "--project-root", project_root, "--strict-drift"],
                cwd=project_root,
                timeout=60,
            )
            if rc != 0 and "unrecognized arguments: --strict-drift" in err:
                rc, out, err = _run_subprocess(
                    [sys.executable, "-B", mem_audit_script, "--project-root", project_root],
                    cwd=project_root,
                    timeout=60,
                )
            gate_results["memory_audit"] = {
                "ok": rc == 0,
                "returncode": rc,
                "script": _rel_posix(mem_audit_script, project_root),
                "output_tail": _tail_text(out, err),
            }
            if rc != 0:
                gate_errors.append(f"memory_audit failed (rc={rc}): {_tail_text(out, err, 400)}")
        except Exception as exc:
            gate_results["memory_audit"] = {"ok": False, "error": str(exc)}
            gate_errors.append(f"memory_audit exception: {exc}")

    if os.path.isfile(neurons_path):
        neu_audit_script = _locate_tool_script(project_root, ("neuron_audit.py",))
        if not neu_audit_script:
            gate_errors.append("neuron_audit.py not found while docs/PROJECT_NEURONS.json exists")
            gate_results["neuron_audit"] = {"ok": False, "error": "script not found"}
        else:
            try:
                rc, out, err = _run_subprocess(
                    [sys.executable, "-B", neu_audit_script, "--project-root", project_root, "--validate"],
                    cwd=project_root,
                    timeout=60,
                )
                gate_results["neuron_audit"] = {
                    "ok": rc == 0,
                    "returncode": rc,
                    "script": _rel_posix(neu_audit_script, project_root),
                    "output_tail": _tail_text(out, err),
                }
                if rc != 0:
                    gate_errors.append(f"neuron_audit failed (rc={rc}): {_tail_text(out, err, 400)}")
            except Exception as exc:
                gate_results["neuron_audit"] = {"ok": False, "error": str(exc)}
                gate_errors.append(f"neuron_audit exception: {exc}")
    else:
        gate_results["neuron_audit"] = {"ok": True, "skipped": True, "reason": "no PROJECT_NEURONS.json"}

    if gate_errors:
        rb_errs = _rollback()
        return {
            "ok": False,
            "rolled_back": True,
            "rollback_errors": rb_errs,
            "error_code": "GATE_FAILED",
            "error": "; ".join(gate_errors),
            "gate_errors": gate_errors,
            "gates": gate_results,
            **base_summary,
        }

    # ------------------------------------------------------------------
    # Step 4: Dual-brain refresh (left hippocampus + right brain)
    # ------------------------------------------------------------------
    did_split = bool(split_events)
    left_brain_res: Dict[str, Any] = {"ok": False, "forced": did_split}
    indexer_script = _locate_tool_script(project_root, ("neural_indexer.py",))
    if indexer_script:
        try:
            idx_cmd = [sys.executable, "-B", indexer_script, "--project-root", project_root, "-q"]
            if did_split:
                idx_cmd.append("--force")
            rc, out, err = _run_subprocess(idx_cmd, cwd=project_root, timeout=60)
            left_brain_res = {
                "ok": rc == 0,
                "forced": did_split,
                "returncode": rc,
                "script": _rel_posix(indexer_script, project_root),
                "output_tail": _tail_text(out, err, 400),
            }
        except Exception as exc:
            left_brain_res = {"ok": False, "forced": did_split, "error": str(exc)}
    else:
        left_brain_res = {"ok": False, "skipped": True, "forced": did_split, "reason": "neural_indexer.py not found"}

    if skip_right_brain:
        right_brain_res: Dict[str, Any] = {"ok": True, "skipped": True}
    else:
        right_brain_res = _sync_right_brain(
            project_root=project_root,
            rule_id=rule_id,
            rule_title=rule_title,
            radar_line=radar_line,
            changelog_title=changelog_title,
            domain_tag=domain_tag,
            target_ver=target_ver,
            card=card,
        )

    return {
        "ok": True,
        "rolled_back": False,
        "gates": gate_results,
        "left_brain": left_brain_res,
        "right_brain": right_brain_res,
        **base_summary,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Lossless 3-Tier Memory Single-Card Atomic Seal & Ledger Engine (v3.1.0)"
    )
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--card", help="Path to structured JSON closing card file")
    src.add_argument("--json", dest="json_str", help="Inline JSON string of structured closing card")
    p.add_argument("--project-root", "-d", default=None, help="Target project root directory")
    p.add_argument("--dry-run", action="store_true", help="Preview file changes & byte stats without writing disk")
    p.add_argument(
        "--auto-split",
        action="store_true",
        help="Automatically split active cold archives into half-epoch shards when exceeding 42.0 KB",
    )
    p.add_argument(
        "--skip-right-brain",
        action="store_true",
        help="Skip right_brain.py document reindex and semantic crystallization",
    )
    p.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    try:
        if args.card:
            with open(args.card, "r", encoding="utf-8") as f:
                card_obj = json.load(f)
        else:
            card_obj = json.loads(args.json_str)
    except Exception as exc:
        out = {
            "ok": False,
            "rolled_back": False,
            "error_code": "INVALID_JSON",
            "error": f"failed to parse closing card JSON: {exc}",
        }
        print(json.dumps(out, ensure_ascii=False, indent=2 if args.pretty else None))
        return 1

    res = seal_memory_card(
        project_root=args.project_root or _discover_project_root(None),
        card=card_obj,
        dry_run=args.dry_run,
        auto_split=args.auto_split,
        skip_right_brain=args.skip_right_brain,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2 if args.pretty else None))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
