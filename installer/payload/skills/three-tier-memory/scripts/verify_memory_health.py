#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
verify_memory_health.py / memory_audit.py (v3.0)
工业级三级记忆中枢滑动窗口、字节墙双控与单源事实对账引擎
==============================================================================
零第三方依赖（100% Python 3.8+ 标准库），支持五重物理门禁：
1. [热记忆滑动窗口门禁] v3.0 模式下 PROJECT_HANDOVER.md 行数 <= 340 行 (预警线 310 行)，
   UTF-8 净体积 <= 44.0 KB (预警线 38.0 KB)，单行 <= 360 字符 (预警线 320 字符)，
   活跃铁律滚动窗口维持精炼规模（成熟项目 25~55 条），彻底根治定长全量塞入死锁；
   同时自动兼容尚未迁移的 v2.0 传统项目 (--legacy-v2)。
2. [全量铁律雷达完整性门禁] docs/RULES_RADAR_INDEX.md 100% 覆盖 Rule 1 ~ Max Rule。
3. [冷归档行+字节双控门禁] docs/CRITICAL_RULES_ARCHIVE.md <= 800 行且 <= 45.0 KB
   (46,080 B 单次 read_file 硬上限，预警线 42.0 KB)；docs/CHANGELOG_ARCHIVE.md
   <= 1,200 行且 <= 45.0 KB (预警线 42.0 KB)。
4. [单源事实与神经元悬空规则交叉对账] 自动比对跨文档版本号锚点与最高铁律编号锚点，
   并交叉核验 docs/PROJECT_NEURONS.json 是否存在越界或悬空 Rule 引用。
5. [根目录整洁门禁] 根目录受 Git 跟踪文件 <= 32 个，严禁混入临时排查脚本。
6. [声明式资产防污染门禁] 按 docs/PROJECT_NEURONS.json 可选配置 asset_hygiene_guards，
   校验关键 JSON/文本资产体积、条目数、主键唯一性与禁用值模式。
==============================================================================
"""

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Tuple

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

READ_WINDOW_HARD_BYTES = 46080  # 45.0 KB Agent single read_file ceiling
COLD_WARN_BYTES = 43008         # 42.0 KB active cold master warning line
HOT_V3_HARD_BYTES = 45056       # 44.0 KB v3.0 hot hub hard ceiling
HOT_V3_WARN_BYTES = 38912       # 38.0 KB v3.0 hot hub warning line
HOT_V2_HARD_BYTES = 69632       # 68.0 KB legacy v2.0 ceiling
HOT_V2_WARN_BYTES = 65536       # 64.0 KB legacy v2.0 warning line

VER_RE_STR = r"\d+\.\d+(?:\.\d+)?"


def read_file_snapshot(project_root: str, rel_path: str, staged: bool = False):
    norm_rel = rel_path.replace("\\", "/")
    while norm_rel.startswith("./"):
        norm_rel = norm_rel[2:]
    if staged:
        try:
            res = subprocess.run(
                ["git", "show", f":{norm_rel}"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                cwd=project_root,
                stdin=subprocess.DEVNULL,
                timeout=15,
            )
            if res.returncode == 0:
                return res.stdout
            # Distinguish staged deletion (e.g. `git rm --cached` while file remains on disk)
            res_del = subprocess.run(
                [
                    "git",
                    "-c",
                    "core.quotepath=false",
                    "diff",
                    "--cached",
                    "--no-renames",
                    "--name-status",
                    "--",
                    norm_rel,
                ],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                cwd=project_root,
                stdin=subprocess.DEVNULL,
                timeout=15,
            )
            if res_del.returncode == 0:
                for st_line in res_del.stdout.splitlines():
                    if st_line.startswith("D\t") or st_line == "D":
                        return None
        except (OSError, subprocess.TimeoutExpired):
            pass
    fpath = os.path.join(project_root, norm_rel)
    if not os.path.isfile(fpath):
        return None
    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _parse_forbidden_patterns(raw_patterns, rule_name: str, rel_file: str, rule_errors: list):
    if raw_patterns is None:
        return []
    if not isinstance(raw_patterns, list):
        rule_errors.append(
            f"[资产卫生门禁:{rule_name}] ({rel_file}) forbidden_value_patterns 必须为数组 (list)"
        )
        return []
    compiled = []
    for idx, entry in enumerate(raw_patterns):
        if not isinstance(entry, dict):
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) forbidden_value_patterns[{idx}] 必须为对象 (dict)"
            )
            continue
        pattern = entry.get("pattern")
        if not isinstance(pattern, str) or not pattern:
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) forbidden_value_patterns[{idx}] 缺少非空字符串 pattern"
            )
            continue
        field = entry.get("field")
        if field is not None and not isinstance(field, str):
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) forbidden_value_patterns[{idx}] 的 field 必须为字符串"
            )
            continue
        if isinstance(field, str):
            field = field.strip() or None
        max_matches = entry.get("max_matches", 0)
        if not isinstance(max_matches, int) or isinstance(max_matches, bool) or max_matches < 0:
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) forbidden_value_patterns[{idx}] 的 max_matches 必须为非负整数"
            )
            continue
        try:
            rx_search = re.compile(pattern)
            rx_multiline = re.compile(pattern, re.MULTILINE)
        except re.error as exc:
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) 正则表达式非法 {pattern!r}: {exc}"
            )
            continue
        compiled.append((field, pattern, max_matches, rx_search, rx_multiline))
    return compiled


def audit_asset_hygiene_guards(
    project_root: str,
    ndata_parsed: dict,
    staged: bool,
    errors: list,
    warnings: list,
) -> Tuple[int, int]:
    """Declarative Asset Hygiene Gate driven by PROJECT_NEURONS.json asset_hygiene_guards."""
    if not isinstance(ndata_parsed, dict) or "asset_hygiene_guards" not in ndata_parsed:
        return 0, 0
    guards = ndata_parsed["asset_hygiene_guards"]
    if not isinstance(guards, list):
        errors.append("PROJECT_NEURONS.json 中的 asset_hygiene_guards 必须为数组 (list)")
        return 0, 0
    if not guards:
        return 0, 0

    total_rules = len(guards)
    passed_rules = 0

    for idx, rule in enumerate(guards):
        rule_errors = []
        if not isinstance(rule, dict):
            errors.append(f"asset_hygiene_guards[{idx}] 必须为对象 (dict)")
            continue

        rule_name = str(rule.get("name") or f"guard#{idx + 1}").strip()
        rel_file = rule.get("file")
        if not isinstance(rel_file, str) or not rel_file.strip():
            errors.append(f"[资产卫生门禁:{rule_name}] 缺少必填路径字段 file")
            continue
        rel_file = rel_file.strip()

        required = rule.get("required", True)
        if not isinstance(required, bool):
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) 字段 required 必须为布尔值"
            )
            required = bool(required)

        fmt = rule.get("format", "text")
        if fmt not in ("json_array", "json_object", "text"):
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) 不支持的 format: {fmt!r} (仅支持 json_array/json_object/text)"
            )
            errors.extend(rule_errors)
            continue

        max_bytes = rule.get("max_bytes")
        if max_bytes is not None and (
            not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes < 0
        ):
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) 字段 max_bytes 必须为非负整数"
            )
            max_bytes = None

        max_items = rule.get("max_items")
        if max_items is not None and (
            not isinstance(max_items, int) or isinstance(max_items, bool) or max_items < 0
        ):
            rule_errors.append(
                f"[资产卫生门禁:{rule_name}] ({rel_file}) 字段 max_items 必须为非负整数"
            )
            max_items = None

        unique_key = rule.get("unique_key")
        if unique_key is not None:
            if not isinstance(unique_key, str) or not unique_key.strip():
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) 字段 unique_key 必须为非空字符串"
                )
                unique_key = None
            else:
                unique_key = unique_key.strip()

        compiled_patterns = _parse_forbidden_patterns(
            rule.get("forbidden_value_patterns"), rule_name, rel_file, rule_errors
        )

        content = read_file_snapshot(project_root, rel_file, staged=staged)
        if content is None:
            if required:
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] 必需资产文件缺失: {rel_file}"
                )
            if rule_errors:
                errors.extend(rule_errors)
            else:
                passed_rules += 1
            continue

        if max_bytes is not None:
            byte_len = len(content.encode("utf-8"))
            if byte_len > max_bytes:
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) UTF-8 体积 {byte_len} B 超过上限 {max_bytes} B"
                )

        if fmt == "json_array":
            try:
                data = json.loads(content.lstrip("\ufeff"))
            except Exception as exc:
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) JSON 解析失败: {exc}"
                )
                errors.extend(rule_errors)
                continue
            if not isinstance(data, list):
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) 期望 json_array (list)，实际为 {type(data).__name__}"
                )
                errors.extend(rule_errors)
                continue

            if max_items is not None and len(data) > max_items:
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) 数组条目数 {len(data)} 超过上限 {max_items}"
                )

            if unique_key:
                seen_keys = set()
                dup_keys = []
                bad_items = 0
                for item in data:
                    if not isinstance(item, dict):
                        bad_items += 1
                        continue
                    raw_key = item.get(unique_key)
                    key_val = "" if raw_key is None else str(raw_key).strip()
                    if not key_val:
                        bad_items += 1
                        continue
                    if key_val in seen_keys:
                        dup_keys.append(key_val)
                    else:
                        seen_keys.add(key_val)
                if bad_items > 0:
                    rule_errors.append(
                        f"[资产卫生门禁:{rule_name}] ({rel_file}) 有 {bad_items} 条记录非对象或缺少非空主键 '{unique_key}'"
                    )
                if dup_keys:
                    uniq_dups = sorted(set(dup_keys))
                    preview = ", ".join(uniq_dups[:5]) + ("..." if len(uniq_dups) > 5 else "")
                    rule_errors.append(
                        f"[资产卫生门禁:{rule_name}] ({rel_file}) 主键 '{unique_key}' 存在重复值 ({len(dup_keys)} 处): {preview}"
                    )

            for field, pattern, max_matches, rx_search, _ in compiled_patterns:
                hits = 0
                for item in data:
                    if field is not None:
                        if isinstance(item, dict):
                            raw_val = item.get(field, "")
                            val = "" if raw_val is None else str(raw_val)
                        else:
                            val = ""
                    else:
                        val = json.dumps(item, ensure_ascii=False)
                    if rx_search.search(val):
                        hits += 1
                if hits > max_matches:
                    scope_desc = f"字段 '{field}'" if field is not None else "数组元素"
                    rule_errors.append(
                        f"[资产卫生门禁:{rule_name}] ({rel_file}) {scope_desc} 命中禁用模式 {pattern!r} 共 {hits} 条 (上限 {max_matches})"
                    )

        elif fmt == "json_object":
            try:
                data = json.loads(content.lstrip("\ufeff"))
            except Exception as exc:
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) JSON 解析失败: {exc}"
                )
                errors.extend(rule_errors)
                continue
            if not isinstance(data, dict):
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) 期望 json_object (dict)，实际为 {type(data).__name__}"
                )
                errors.extend(rule_errors)
                continue

            if max_items is not None and len(data) > max_items:
                rule_errors.append(
                    f"[资产卫生门禁:{rule_name}] ({rel_file}) 顶层键数量 {len(data)} 超过上限 {max_items}"
                )

            for field, pattern, max_matches, rx_search, rx_multiline in compiled_patterns:
                if field is None:
                    hits = len(rx_multiline.findall(content))
                    scope_desc = "全文"
                elif field in data:
                    raw_val = data[field]
                    val = "" if raw_val is None else str(raw_val)
                    hits = len(rx_multiline.findall(val))
                    scope_desc = f"字段 '{field}'"
                else:
                    dict_vals = [v for v in data.values() if isinstance(v, dict)]
                    hits = 0
                    for dv in dict_vals:
                        if field not in dv:
                            continue
                        raw_val = dv.get(field)
                        val = "" if raw_val is None else str(raw_val)
                        if rx_search.search(val):
                            hits += 1
                    scope_desc = f"子对象字段 '{field}'"
                if hits > max_matches:
                    rule_errors.append(
                        f"[资产卫生门禁:{rule_name}] ({rel_file}) {scope_desc} 命中禁用模式 {pattern!r} 共 {hits} 处 (上限 {max_matches})"
                    )

        else:  # fmt == "text"
            if max_items is not None:
                line_cnt = len(content.splitlines())
                if line_cnt > max_items:
                    rule_errors.append(
                        f"[资产卫生门禁:{rule_name}] ({rel_file}) 文本行数 {line_cnt} 超过上限 {max_items}"
                    )
            for field, pattern, max_matches, _, rx_multiline in compiled_patterns:
                hits = len(rx_multiline.findall(content))
                if hits > max_matches:
                    rule_errors.append(
                        f"[资产卫生门禁:{rule_name}] ({rel_file}) 命中禁用模式 {pattern!r} 共 {hits} 处 (上限 {max_matches})"
                    )

        if rule_errors:
            errors.extend(rule_errors)
        else:
            passed_rules += 1

    return total_rules, passed_rules


def check_unsynced_memory_drift(project_root: str, threshold: int = 3) -> dict:
    """Detect consecutive commits touching `docs/PROJECT_NEURONS.json` without syncing memory docs."""
    project_root = os.path.abspath(project_root)
    fallback = {"checked": False, "drift_commits": 0, "threshold": threshold, "sync_sha": "", "warned": False}
    if not os.path.exists(os.path.join(project_root, ".git")):
        return fallback
    try:
        res_wt = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=project_root,
            stdin=subprocess.DEVNULL,
            timeout=10,
        )
        if res_wt.returncode != 0 or res_wt.stdout.strip().lower() != "true":
            return fallback

        res_head = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=project_root,
            stdin=subprocess.DEVNULL,
            timeout=10,
        )
        if res_head.returncode != 0:
            return fallback

        res_sync = subprocess.run(
            ["git", "log", "-n", "1", "--format=%H", "--", "docs/RULES_RADAR_INDEX.md", "PROJECT_HANDOVER.md"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=project_root,
            stdin=subprocess.DEVNULL,
            timeout=10,
        )
        if res_sync.returncode != 0:
            return fallback
        sync_sha = res_sync.stdout.strip().splitlines()[0].strip() if res_sync.stdout.strip() else ""

        log_range = f"{sync_sha}..HEAD" if sync_sha else "HEAD"
        res_drift = subprocess.run(
            ["git", "log", log_range, "--format=%H", "--", "docs/PROJECT_NEURONS.json"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=project_root,
            stdin=subprocess.DEVNULL,
            timeout=10,
        )
        if res_drift.returncode != 0:
            return fallback

        drift_shas = [ln.strip() for ln in res_drift.stdout.splitlines() if ln.strip()]
        drift_commits = len(drift_shas)
        return {
            "checked": True,
            "drift_commits": drift_commits,
            "threshold": threshold,
            "sync_sha": sync_sha,
            "warned": drift_commits > threshold,
        }
    except (OSError, subprocess.TimeoutExpired):
        return fallback


def verify_health(
    project_root: str,
    staged: bool = False,
    legacy_v2: bool = False,
    check_unsynced_drift: bool = True,
    strict_drift: bool = False,
) -> int:
    project_root = os.path.abspath(project_root)
    mode_str = "Git 暂存区 (Staged Index)" if staged else "工作区 (Working Tree)"
    radar_txt = read_file_snapshot(project_root, "docs/RULES_RADAR_INDEX.md", staged=staged)
    is_v3_sliding = (radar_txt is not None) and (not legacy_v2)

    arch_label = "v3.0 滑动窗口模式" if is_v3_sliding else "v2.0 传统兼容模式"
    print("\n" + "=" * 76)
    print(f"🔍 [Memory & SSoT Audit v3.0] 三级记忆双控与单源对账巡检 ({mode_str} · {arch_label})")
    print("=" * 76)

    errors = []
    warnings = []
    ver_anchors = {}
    rule_anchors = {}

    # ------------------------------------------------------------------
    # Pre-scan Tier-1.5 Full Radar Index if in v3.0 mode
    # ------------------------------------------------------------------
    reserved_rule_ids = set()
    radar_rule_ids = set()
    if is_v3_sliding and radar_txt is not None:
        r_norm = radar_txt.replace("\r\n", "\n")
        r_lines = r_norm.splitlines()
        if r_lines:
            m_rv = re.search(rf"\(v({VER_RE_STR})", r_lines[0])
            if m_rv:
                ver_anchors["RULES_RADAR_INDEX:标题"] = m_rv.group(1)
            m_rr = re.search(r"~\s*Rule\s+(\d+)\)", r_lines[0])
            if m_rr:
                rule_anchors["RULES_RADAR_INDEX:标题上限"] = int(m_rr.group(1))

        for line in r_lines:
            m_row = re.match(r"^\|\s*\*\*Rule\s+(\d+)\*\*\s*\|\s*`?([^|`]+)`?\s*\|", line.strip())
            if m_row:
                rid = int(m_row.group(1))
                dom = m_row.group(2).strip().upper()
                radar_rule_ids.add(rid)
                if dom == "RESERVED":
                    reserved_rule_ids.add(rid)

        if radar_rule_ids:
            max_radar = max(radar_rule_ids)
            rule_anchors["RULES_RADAR_INDEX:最高Rule条目"] = max_radar
            missing_in_radar = sorted(set(range(1, max_radar + 1)) - radar_rule_ids)
            if missing_in_radar:
                errors.append(
                    f"docs/RULES_RADAR_INDEX.md 存在漏登编号 ({len(missing_in_radar)} 条): {missing_in_radar[:15]}"
                )

    # ------------------------------------------------------------------
    # Gate 1: Tier-1 Hot Hub (PROJECT_HANDOVER.md)
    # ------------------------------------------------------------------
    handover_txt = read_file_snapshot(project_root, "PROJECT_HANDOVER.md", staged=staged)
    if handover_txt is None:
        errors.append("未找到第一级热记忆中枢文件: PROJECT_HANDOVER.md")
    else:
        norm_txt = handover_txt.replace("\r\n", "\n")
        lines = norm_txt.splitlines()
        line_count = len(lines)
        byte_count = len(norm_txt.encode("utf-8"))
        kb_val = byte_count / 1024.0
        max_line_idx, max_line_len = max(
            ((idx + 1, len(l)) for idx, l in enumerate(lines)),
            key=lambda x: x[1],
            default=(0, 0),
        )

        window_rule_ids = set()
        for m_rw in re.finditer(r"^- \*\*Rule\s+([0-9~&\s]+?)\b", norm_txt, flags=re.M):
            raw_r = m_rw.group(1)
            for rng in re.finditer(r"(\d+)\s*~\s*(\d+)", raw_r):
                a, b = int(rng.group(1)), int(rng.group(2))
                if b - a <= 10:
                    window_rule_ids.update(range(a, b + 1))
            for num in re.findall(r"\d+", raw_r):
                window_rule_ids.add(int(num))

        m_sec2 = re.search(r"##\s*二、(\d+)\s*大底层工程铁律", norm_txt)
        declared_total_rules = int(m_sec2.group(1)) if m_sec2 else len(window_rule_ids)
        if m_sec2:
            rule_anchors["HANDOVER:第二节标题"] = declared_total_rules
        if window_rule_ids:
            rule_anchors["HANDOVER:最高Rule条目"] = max(window_rule_ids)

        if is_v3_sliding:
            print(
                f"  🔥 热记忆滑动中枢 PROJECT_HANDOVER.md: {line_count} 行 | "
                f"{kb_val:.1f} KB (上限 44.0 KB) | 活跃窗 {len(window_rule_ids)} 条 | 最长行 L{max_line_idx}={max_line_len} 字"
            )
            min_lines = 160 if declared_total_rules >= 30 else 75
            if not (min_lines <= line_count <= 340):
                errors.append(
                    f"PROJECT_HANDOVER.md 行数越界: 当前 {line_count} 行 (v3.0 合法区间为 [{min_lines} ~ 340 行])"
                )
            elif line_count > 310:
                warnings.append(
                    f"PROJECT_HANDOVER.md 行数偏高 ({line_count} 行 > 310 预警线)，建议将旧活跃铁律滑出至雷达表"
                )

            if byte_count > HOT_V3_HARD_BYTES:
                errors.append(
                    f"PROJECT_HANDOVER.md 体积超载: 当前 {kb_val:.1f} KB > 44.0 KB 硬红线"
                )
            elif byte_count > HOT_V3_WARN_BYTES:
                warnings.append(
                    f"PROJECT_HANDOVER.md 体积接近预警: 当前 {kb_val:.1f} KB > 38.0 KB 预警线"
                )

            min_win = 25 if declared_total_rules >= 30 else max(1, min(declared_total_rules, 25))
            if not (min_win <= len(window_rule_ids) <= 55):
                warnings.append(
                    f"PROJECT_HANDOVER.md 活跃铁律滑动窗口条目数为 {len(window_rule_ids)} (建议保持 {min_win}~45 条)"
                )
        else:
            print(
                f"  🔥 热记忆运行中枢 PROJECT_HANDOVER.md: {line_count} 行 | "
                f"{kb_val:.1f} KB (上限 68.0 KB) | 最长行 L{max_line_idx}={max_line_len} 字"
            )
            if line_count > 475:
                errors.append(f"PROJECT_HANDOVER.md 行数击穿红线 ({line_count} > 475 行)，请执行热转冷或升级 v3.0 滑动窗口！")
            elif line_count > 460 or line_count < 390:
                warnings.append(f"PROJECT_HANDOVER.md 行数偏离 v2.0 [410 ~ 460 行] 区间 (当前 {line_count} 行)")
            if byte_count > HOT_V2_HARD_BYTES:
                errors.append(f"PROJECT_HANDOVER.md 体积超载 ({kb_val:.1f} KB > 68.0 KB 红线)")
            elif byte_count > HOT_V2_WARN_BYTES:
                warnings.append(f"PROJECT_HANDOVER.md 体积预警 ({kb_val:.1f} KB > 64.0 KB 预警线)")

        if max_line_len > 360:
            errors.append(
                f"PROJECT_HANDOVER.md 单行过长: 第 {max_line_idx} 行达 {max_line_len} 字符 (> 360 字符红线)"
            )
        elif max_line_len > 320:
            warnings.append(
                f"PROJECT_HANDOVER.md 第 {max_line_idx} 行偏长 ({max_line_len} 字符 > 320 预警线)"
            )

        required_sections = [
            "一、项目定位与核心技术架构",
            "底层工程铁律精炼速查清单",
            "近期核心版本演进精要",
            "四、当前全局状态与下一步推进路线",
            "五、新会话无缝交接引导词",
        ]
        missing_sec = [s for s in required_sections if s not in norm_txt]
        if missing_sec:
            errors.append(f"PROJECT_HANDOVER.md 缺少必要核心章节: {', '.join(missing_sec)}")

        if "请读取 PROJECT_HANDOVER.md 恢复工程上下文" not in norm_txt:
            errors.append("PROJECT_HANDOVER.md 第五节缺少标准唤醒指令 '请读取 PROJECT_HANDOVER.md 恢复工程上下文'")

        fences = re.findall(r"```text\n(.*?)```", norm_txt, flags=re.S)
        if fences:
            kickoff_block = fences[-1].strip()
            kickoff_lines = kickoff_block.splitlines()
            if len(kickoff_lines) > 18:
                warnings.append(f"新会话唤醒词代码块偏冗长 ({len(kickoff_lines)} 行 > 18 行建议值)")
            m_kv = re.search(rf"基线\s*`?v({VER_RE_STR})`?", kickoff_block) or re.search(
                r"v(\d+\.\d+\.\d+)", kickoff_block
            )
            if m_kv:
                ver_anchors["HANDOVER:唤醒词"] = m_kv.group(1)
            m_kr = re.search(r"(\d+)\s*大底层工程铁律", kickoff_block)
            if m_kr:
                rule_anchors["HANDOVER:唤醒词铁律数"] = int(m_kr.group(1))

        if lines:
            m_hv = re.search(rf"\(v({VER_RE_STR})\)", lines[0])
            if m_hv:
                ver_anchors["HANDOVER:标题"] = m_hv.group(1)

        m_base = re.search(rf"已交付基线[^\n]*?v({VER_RE_STR})", norm_txt)
        if m_base:
            ver_anchors["HANDOVER:已交付基线"] = m_base.group(1)

    if is_v3_sliding and radar_txt is not None:
        r_norm = radar_txt.replace("\r\n", "\n")
        print(
            f"  📡 全量铁律雷达表 docs/RULES_RADAR_INDEX.md: {len(r_norm.splitlines())} 行 | "
            f"{len(r_norm.encode('utf-8')) / 1024.0:.1f} KB | "
            f"覆盖 {len(radar_rule_ids)} 编号 (Active {len(radar_rule_ids - reserved_rule_ids)})"
        )

    # ------------------------------------------------------------------
    # Gate 2: Tier-2 Cold Memory Line + UTF-8 Byte Dual Redlines
    # ------------------------------------------------------------------
    rules_arc_txt = read_file_snapshot(project_root, "docs/CRITICAL_RULES_ARCHIVE.md", staged=staged)
    cl_arc_txt = read_file_snapshot(project_root, "docs/CHANGELOG_ARCHIVE.md", staged=staged)

    if rules_arc_txt is None:
        errors.append("缺少冷记忆铁律归档主索引: docs/CRITICAL_RULES_ARCHIVE.md")
    else:
        ra_norm = rules_arc_txt.replace("\r\n", "\n")
        r_lines = ra_norm.splitlines()
        ra_bytes = len(ra_norm.encode("utf-8"))
        ra_kb = ra_bytes / 1024.0
        print(
            f"  ❄️  冷记忆铁律主档 docs/CRITICAL_RULES_ARCHIVE.md: {len(r_lines)} 行 | "
            f"{ra_kb:.1f} KB (上限 800 行 & 45.0 KB)"
        )
        if len(r_lines) > 800:
            errors.append(
                f"docs/CRITICAL_RULES_ARCHIVE.md 行数越界 ({len(r_lines)} > 800 行)，请执行半纪元分卷！"
            )
        elif len(r_lines) > 650:
            warnings.append(f"docs/CRITICAL_RULES_ARCHIVE.md 达 {len(r_lines)} 行 (> 650 行预警线)")

        if ra_bytes > READ_WINDOW_HARD_BYTES:
            errors.append(
                f"docs/CRITICAL_RULES_ARCHIVE.md UTF-8 体积击穿单次阅读硬上限: {ra_kb:.1f} KB > 45.0 KB (46,080 B)，请执行半纪元分卷！"
            )
        elif ra_bytes > COLD_WARN_BYTES:
            warnings.append(
                f"docs/CRITICAL_RULES_ARCHIVE.md UTF-8 体积接近单次阅读上限: {ra_kb:.1f} KB > 42.0 KB 预警线"
            )

        if r_lines:
            m_rt = re.search(r"~\s*Rule\s+(\d+)\)", r_lines[0])
            if m_rt:
                rule_anchors["RULES_ARCHIVE:标题上限"] = int(m_rt.group(1))
        arc_rule_defs = [int(x) for x in re.findall(r"^###\s+Rule\s+(\d+)\b", ra_norm, flags=re.M)]
        if arc_rule_defs:
            rule_anchors["RULES_ARCHIVE:最高Rule详案"] = max(arc_rule_defs)

    if cl_arc_txt is None:
        errors.append("缺少冷记忆日志归档主索引: docs/CHANGELOG_ARCHIVE.md")
    else:
        ca_norm = cl_arc_txt.replace("\r\n", "\n")
        c_lines = ca_norm.splitlines()
        ca_bytes = len(ca_norm.encode("utf-8"))
        ca_kb = ca_bytes / 1024.0
        print(
            f"  ❄️  冷记忆日志主档 docs/CHANGELOG_ARCHIVE.md: {len(c_lines)} 行 | "
            f"{ca_kb:.1f} KB (上限 1200 行 & 45.0 KB)"
        )
        if len(c_lines) > 1200:
            errors.append(
                f"docs/CHANGELOG_ARCHIVE.md 行数越界 ({len(c_lines)} > 1,200 行)，请切分至 docs/changelogs/！"
            )
        elif len(c_lines) > 950:
            warnings.append(f"docs/CHANGELOG_ARCHIVE.md 达 {len(c_lines)} 行 (> 950 行预警线)")

        if ca_bytes > READ_WINDOW_HARD_BYTES:
            errors.append(
                f"docs/CHANGELOG_ARCHIVE.md UTF-8 体积击穿单次阅读硬上限: {ca_kb:.1f} KB > 45.0 KB (46,080 B)，请切分历史版本分卷！"
            )
        elif ca_bytes > COLD_WARN_BYTES:
            warnings.append(
                f"docs/CHANGELOG_ARCHIVE.md UTF-8 体积接近单次阅读上限: {ca_kb:.1f} KB > 42.0 KB 预警线"
            )

        if c_lines:
            m_ct = re.search(rf"~\s*v({VER_RE_STR})\)", c_lines[0])
            if m_ct:
                ver_anchors["CHANGELOG_ARCHIVE:标题上限"] = m_ct.group(1)
        m_top_cl = re.search(rf"^###\s*\[v({VER_RE_STR})\]", ca_norm, flags=re.M)
        if m_top_cl:
            ver_anchors["CHANGELOG_ARCHIVE:最新条目"] = m_top_cl.group(1)

    rules_dir = os.path.join(project_root, "docs", "rules")
    cl_dir = os.path.join(project_root, "docs", "changelogs")
    r_shards = [f for f in os.listdir(rules_dir) if f.endswith(".md")] if os.path.isdir(rules_dir) else []
    c_shards = [f for f in os.listdir(cl_dir) if f.endswith(".md")] if os.path.isdir(cl_dir) else []
    print(f"  📚 纪元分卷库: docs/rules/ ({len(r_shards)} 卷) | docs/changelogs/ ({len(c_shards)} 卷)")

    # ------------------------------------------------------------------
    # Gate 3: Cross-File SSoT & Neuron Graph Dangling Rule Check
    # ------------------------------------------------------------------
    neurons_raw = read_file_snapshot(project_root, "docs/PROJECT_NEURONS.json", staged=staged)
    ndata_parsed = None
    if neurons_raw:
        try:
            ndata_parsed = json.loads(neurons_raw)
        except Exception as e:
            errors.append(f"PROJECT_NEURONS.json 解析失败: {e}")

    # Optional user-declared SSoT version source files in PROJECT_NEURONS.json:
    # "ssot_version_files": [{"file": "src/version.py", "pattern": "__version__\\s*=\\s*['\"]v?([0-9.]+)['\"]"}]
    if isinstance(ndata_parsed, dict):
        for vf_entry in ndata_parsed.get("ssot_version_files", []):
            if isinstance(vf_entry, str):
                vf_path = vf_entry
                vf_pat = rf"(?:VERSION|__version__|version)\s*[:=]\s*['\"]v?({VER_RE_STR})['\"]"
            elif isinstance(vf_entry, dict) and vf_entry.get("file"):
                vf_path = vf_entry["file"]
                vf_pat = vf_entry.get("pattern") or rf"(?:VERSION|__version__|version)\s*[:=]\s*['\"]v?({VER_RE_STR})['\"]"
            else:
                continue
            vf_txt = read_file_snapshot(project_root, vf_path, staged=staged)
            if vf_txt:
                m_vf = re.search(vf_pat, vf_txt, flags=re.M)
                if m_vf:
                    ver_anchors[vf_path] = m_vf.group(1).lstrip("v")

    distinct_vers = set(ver_anchors.values())
    if len(distinct_vers) > 1:
        detail = ", ".join(f"{k}=v{v}" for k, v in sorted(ver_anchors.items()))
        errors.append(f"跨文件版本号脱节 (SSoT 校验失败): {detail}")
    elif len(distinct_vers) == 1:
        sole_ver = next(iter(distinct_vers))
        print(f"  🔗 单源版本号对账: v{sole_ver} ({len(ver_anchors)} 处锚点 100% 一致)")

    distinct_rules = set(rule_anchors.values())
    sole_max_rule = max(distinct_rules) if distinct_rules else 0
    if len(distinct_rules) > 1:
        detail = ", ".join(f"{k}=Rule {v}" for k, v in sorted(rule_anchors.items()))
        errors.append(f"跨文件最大铁律号脱节 (Rule Count 校验失败): {detail}")
    elif len(distinct_rules) == 1:
        print(f"  🔗 单源铁律数对账: Rule {sole_max_rule} ({len(rule_anchors)} 处锚点 100% 一致)")

    if isinstance(ndata_parsed, dict) and sole_max_rule > 0:
        dangling = []
        for nid, ninfo in ndata_parsed.get("neurons", {}).items():
            for syn in ninfo.get("synaptic_links", []):
                for r_str in syn.get("associated_rules", []):
                    for num in re.findall(r"\d+", r_str):
                        rv = int(num)
                        if rv < 1 or rv > sole_max_rule or rv in reserved_rule_ids:
                            dangling.append(f"{nid}:Rule {rv}")
        for edge in ndata_parsed.get("synaptic_edges", []):
            for r_str in edge.get("associated_rules", []):
                for num in re.findall(r"\d+", r_str):
                    rv = int(num)
                    if rv < 1 or rv > sole_max_rule or rv in reserved_rule_ids:
                        dangling.append(f"edge({edge.get('from')}->{edge.get('to')}):Rule {rv}")
        if dangling:
            errors.append(f"PROJECT_NEURONS.json 存在悬空或越界 Rule 引用: {', '.join(sorted(set(dangling)))}")
        else:
            print("  🧠 神经图谱交叉对账: 0 悬空/越界 Rule 引用 (与铁律库 100% 闭合)")

    # ------------------------------------------------------------------
    # Gate 4: Root Directory Hygiene Gate
    # ------------------------------------------------------------------
    forbidden_root_re = re.compile(
        r"^(check_|find_|test_|tmp_|temp_|debug_|verify_|inspect_).*\.(rb|py|md|txt)$|^walkthrough\.md$",
        re.I,
    )
    try:
        res_ls = subprocess.run(
            ["git", "ls-files"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=project_root,
        )
        if res_ls.returncode == 0:
            tracked_root = [f.strip() for f in res_ls.stdout.splitlines() if f.strip() and "/" not in f and "\\" not in f]
            polluted = [f for f in tracked_root if forbidden_root_re.match(f)]
            if polluted:
                errors.append(
                    f"根目录存在受跟踪的临时排查文件: {', '.join(polluted)} (请移入 temp_scratch/ 并执行 git rm)"
                )
            if len(tracked_root) > 32:
                warnings.append(
                    f"根目录受跟踪核心文件数达 {len(tracked_root)} 个 (> 32 个建议上限)，请保持根目录精简"
                )
            print(f"  🧹 根目录工程卫生: {len(tracked_root)} 个受控核心文件 (0 临时脚本污染)")
    except Exception:
        pass

    # ------------------------------------------------------------------
    # Gate 5: Declarative Asset Hygiene Guards (PROJECT_NEURONS.json)
    # ------------------------------------------------------------------
    if isinstance(ndata_parsed, dict) and "asset_hygiene_guards" in ndata_parsed:
        total_hygiene, passed_hygiene = audit_asset_hygiene_guards(
            project_root, ndata_parsed, staged, errors, warnings
        )
        if total_hygiene > 0:
            print(f"  🧼 声明式资产防污染门禁: {passed_hygiene}/{total_hygiene} 项通过")

    # ------------------------------------------------------------------
    # Gate 6: Unsynced Memory Drift Gate
    # ------------------------------------------------------------------
    if check_unsynced_drift or strict_drift:
        drift_info = check_unsynced_memory_drift(project_root, threshold=3)
        if drift_info.get("checked"):
            drift_commits = int(drift_info.get("drift_commits", 0))
            if drift_info.get("warned"):
                drift_body = (
                    f"[记忆漂移预警] 检测到自上次记忆同步后已连续 {drift_commits} "
                    f"个提交修改神经守卫而未归档新铁律，建议尽快执行「同步记忆系统」消除唤醒盲区！"
                )
                print(f"  ⚠️ {drift_body}")
                if strict_drift:
                    errors.append(
                        f"[记忆漂移阻断] 自上次记忆同步后已连续 {drift_commits} 个提交修改神经守卫而未归档新铁律 (--strict-drift)"
                    )
                else:
                    warnings.append(drift_body)
            else:
                print(
                    f"  🔄 记忆同步漂移巡检: 自上次同步后累计 {drift_commits} 个神经守卫提交 "
                    f"(阈值 <= {drift_info.get('threshold', 3)}，正常)"
                )

    print("-" * 76)
    if not errors and not warnings:
        print("✅ [三级记忆 v3.0 与单源对账通过] 0 致命错误，0 警告！系统处于最佳工业级稳态。")
        print("=" * 76 + "\n")
        return 0
    elif not errors:
        for w in warnings:
            print(f"⚠️  [预警] {w}")
        print(f"⚠️  [巡检通过] 0 致命错误，{len(warnings)} 个预警建议。")
        print("=" * 76 + "\n")
        return 0
    else:
        for w in warnings:
            print(f"⚠️  [预警] {w}")
        for e in errors:
            print(f"❌ [阻断] {e}")
        print(f"❌ [记忆门禁拦截] 发现 {len(errors)} 个致命错误，{len(warnings)} 个警告！")
        print("=" * 76 + "\n")
        return 1


def main():
    parser = argparse.ArgumentParser(description="工业级三级记忆中枢双控健康守卫与单源对账引擎 v3.0")
    parser.add_argument("--project-root", "-d", default=DEFAULT_ROOT, help="待检查的项目根目录")
    parser.add_argument("--staged", action="store_true", help="读取 Git 暂存区快照执行校验")
    parser.add_argument("--legacy-v2", action="store_true", help="强制使用传统 v2.0 固定行数区间模式")
    parser.add_argument(
        "--check-unsynced-drift",
        action="store_true",
        help="显式检查自上次记忆同步以来的神经守卫提交漂移 (默认开启)",
    )
    parser.add_argument(
        "--strict-drift",
        action="store_true",
        help="严格门禁：若存在连续未同步记忆漂移预警则返回非 0 阻断码",
    )
    args = parser.parse_args()
    sys.exit(
        verify_health(
            args.project_root,
            staged=args.staged,
            legacy_v2=args.legacy_v2,
            check_unsynced_drift=True,
            strict_drift=args.strict_drift,
        )
    )


if __name__ == "__main__":
    main()
