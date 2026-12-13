#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for `--target` multi-guard full expansion and unsynced memory drift gate."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO_ROOT = os.path.abspath(os.path.join(TOOLS_DIR, ".."))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import memory_audit as ma  # noqa: E402
import neural_indexer as ni  # noqa: E402
import neural_router as nr  # noqa: E402


def _write(root: str, rel: str, content: str) -> str:
    path = os.path.join(root, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    return path


def _run_git(root: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
        timeout=10,
        check=True,
    )


def _seed_valid_v3_docs(root: str, version: str = "1.0.0", max_rule: int = 4) -> None:
    radar_rows = "\n".join(
        f"| **Rule {i}** | `CORE` | 规则 {i} 雷达摘要 | `docs/CRITICAL_RULES_ARCHIVE.md` |"
        for i in range(1, max_rule + 1)
    )
    _write(
        root,
        "docs/RULES_RADAR_INDEX.md",
        f"# 全量铁律单行雷达索引 (v{version} · Rule 1 ~ Rule {max_rule})\n\n"
        f"| 编号 | 域 | 单行避坑雷达 | 冷档案 |\n"
        f"|---|---|---|---|\n"
        f"{radar_rows}\n",
    )

    rule_sections = "\n\n".join(
        f"### Rule {i}: 规则 {i} 详案\n- 核心防线: 规则 {i} 防线内容。\n"
        for i in range(1, max_rule + 1)
    )
    _write(
        root,
        "docs/CRITICAL_RULES_ARCHIVE.md",
        f"# 冷记忆铁律详案 (Rule 1 ~ Rule {max_rule})\n\n{rule_sections}\n",
    )

    _write(
        root,
        "docs/CHANGELOG_ARCHIVE.md",
        f"# 版本演进日志 (v0.1.0 ~ v{version})\n\n### [v{version}] 基线初始化\n- 初始化。\n",
    )

    handover_rules = "\n".join(f"- **Rule {i}**: 规则 {i} 摘要" for i in range(1, max_rule + 1))
    padding = "\n".join(f"- 架构说明条目 {k}" for k in range(1, 70))
    _write(
        root,
        "PROJECT_HANDOVER.md",
        f"# 项目工程交接全景备忘录 (v{version})\n\n"
        f"> 已交付基线：v{version}\n\n"
        f"## 一、项目定位与核心技术架构\n- 核心定位说明。\n\n"
        f"## 二、{max_rule} 大底层工程铁律精炼速查清单\n{handover_rules}\n\n"
        f"## 三、近期核心版本演进精要\n{padding}\n\n"
        f"## 四、当前全局状态与下一步推进路线\n- 稳态。\n\n"
        f"## 五、新会话无缝交接引导词\n"
        f"请读取 PROJECT_HANDOVER.md 恢复工程上下文\n\n"
        f"```text\n"
        f"基线 v{version}，已固化的 {max_rule} 大底层工程铁律如下。\n"
        f"请读取 PROJECT_HANDOVER.md 恢复工程上下文。\n"
        f"```\n",
    )


class TestWakeupTargetAndDrift(unittest.TestCase):
    def test_target_wakeup_expands_all_synaptic_links_and_preserves_intent_throttle(self) -> None:
        with tempfile.TemporaryDirectory() as ws:
            _seed_valid_v3_docs(ws, version="1.0.0", max_rule=105)
            _write(
                ws,
                "src/material.py",
                "class AutoMaterialLeaderEngine:\n"
                "    def extract_material_candidate(self, payload):\n"
                "        return payload.get('items', [])\n\n"
                "    def unrelated_helper(self):\n"
                "        return 1\n",
            )
            neurons_doc = {
                "version": "3.0",
                "neurons": {
                    "NEURON_MAT_PRIMARY": {
                        "name": "材料候选提取核心",
                        "source_files": ["src/material.py"],
                        "anchor_symbols": ["extract_material_candidate"],
                        "keywords": ["材料", "候选", "提取"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "原型一_早期的材料去重契约",
                                "associated_rules": ["Rule 101"],
                                "invariants": ["提取材料候选时必须先做归一化去重"],
                                "code_guards": [
                                    {
                                        "file": "src/material.py",
                                        "scope": "extract_material_candidate",
                                        "pattern": "items",
                                        "description": "守卫一: 归一化去重",
                                    }
                                ],
                            },
                            {
                                "domain_archetype": "原型二_空载荷降级契约",
                                "associated_rules": ["Rule 102"],
                                "invariants": ["空载荷返回空列表不得抛异常"],
                                "code_guards": [
                                    {
                                        "file": "src/material.py",
                                        "scope": "AutoMaterialLeaderEngine#extract_material_candidate",
                                        "pattern": "get",
                                        "description": "守卫二: 空载荷安全降级",
                                    }
                                ],
                            },
                            {
                                "domain_archetype": "原型三_单位换算防溢出契约",
                                "associated_rules": ["Rule 103"],
                                "invariants": ["材料尺寸单位必须统一为毫米"],
                                "code_guards": [
                                    {
                                        "file": "src/material.py",
                                        "scope": "extract_material_candidate",
                                        "pattern": "payload",
                                        "description": "守卫三: 毫米换算边界",
                                    }
                                ],
                            },
                            {
                                "domain_archetype": "无关背景原型_辅助函数",
                                "associated_rules": ["Rule 105"],
                                "invariants": ["unrelated_helper 保持纯函数"],
                                "code_guards": [
                                    {
                                        "file": "src/material.py",
                                        "scope": "unrelated_helper",
                                        "pattern": "return",
                                        "description": "无关守卫",
                                    }
                                ],
                            },
                        ],
                    },
                    "NEURON_MAT_CROSS": {
                        "name": "材料权限审计外围",
                        "source_files": ["src/audit.py"],
                        "anchor_symbols": ["audit_material"],
                        "keywords": ["权限"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "原型四_跨核同函数权限审计契约",
                                "associated_rules": ["Rule 104"],
                                "invariants": ["候选提取结果必须经过只读权限过滤"],
                                "code_guards": [
                                    {
                                        "file": "src/material.py",
                                        "scope": "AutoMaterialLeaderEngine#extract_material_candidate",
                                        "pattern": "extract_material_candidate",
                                        "description": "守卫四: 跨核权限过滤",
                                    }
                                ],
                            }
                        ],
                    },
                },
                "synaptic_edges": [],
            }
            _write(ws, "docs/PROJECT_NEURONS.json", json.dumps(neurons_doc, ensure_ascii=False, indent=2))
            ni.build_hippocampus_index(ws, force=True, quiet=True)

            # 1) Bare symbol target -> all 4 matched prototypes across both neurons must expand
            cap_bare = nr.neural_wakeup(targets=["extract_material_candidate"], project_root=ws, include_right_brain=False)
            for expected in (
                "原型一_早期的材料去重契约",
                "原型二_空载荷降级契约",
                "原型三_单位换算防溢出契约",
                "原型四_跨核同函数权限审计契约",
                "Rule 101",
                "Rule 102",
                "Rule 103",
                "Rule 104",
            ):
                self.assertIn(expected, cap_bare)
            self.assertNotIn("无关背景原型_辅助函数", cap_bare)

            # 2) Qualified Class#method target -> all 4 matched prototypes also expand
            cap_qual = nr.neural_wakeup(
                targets=["AutoMaterialLeaderEngine#extract_material_candidate"],
                project_root=ws,
                include_right_brain=False,
            )
            for expected in (
                "原型一_早期的材料去重契约",
                "原型二_空载荷降级契约",
                "原型三_单位换算防溢出契约",
                "原型四_跨核同函数权限审计契约",
            ):
                self.assertIn(expected, cap_qual)

            # 3) Pure intent (no --target) -> keeps Top-1/Top-2 throttling
            cap_intent = nr.neural_wakeup(
                intent="梳理材料候选提取与归一化去重逻辑",
                targets=[],
                project_root=ws,
                include_right_brain=False,
            )
            self.assertLessEqual(cap_intent.count("🏛️ **"), 2)

    def test_target_wakeup_supports_domain_archetypes_structure(self) -> None:
        with tempfile.TemporaryDirectory() as ws:
            _seed_valid_v3_docs(ws, version="1.0.0", max_rule=204)
            neurons_doc = {
                "version": "3.0",
                "neurons": {
                    "NEURON_DOMAIN_ARCH": {
                        "name": "兼容域原型中枢",
                        "source_files": ["src/engine.py"],
                        "anchor_symbols": ["target_fn"],
                        "keywords": ["target_fn"],
                        "domain_archetypes": [
                            {
                                "title": "域原型A_输入校验",
                                "rules": [201],
                                "summary": "输入必须非空",
                                "code_guards": [{"file": "src/engine.py", "scope": "target_fn", "description": "G1"}],
                            },
                            {
                                "title": "域原型B_并发锁",
                                "rules": ["Rule 202"],
                                "summary": "必须持锁写入",
                                "code_guards": [{"file": "src/engine.py", "scope": "MyClass#target_fn", "description": "G2"}],
                            },
                            {
                                "title": "域原型C_幂等重放",
                                "rules": [203],
                                "summary": "重复请求幂等",
                                "code_guards": [{"file": "src/engine.py", "scope": "target_fn", "description": "G3"}],
                            },
                            {
                                "title": "域原型D_审计落盘",
                                "rules_summary": "Rule 204",
                                "summary": "落盘前必须校验",
                                "code_guards": [{"file": "src/engine.py", "scope": "MyClass#target_fn", "description": "G4"}],
                            },
                        ],
                    }
                },
                "synaptic_edges": [],
            }
            _write(ws, "docs/PROJECT_NEURONS.json", json.dumps(neurons_doc, ensure_ascii=False, indent=2))
            ni.build_hippocampus_index(ws, force=True, quiet=True)

            cap = nr.neural_wakeup(targets=["target_fn"], project_root=ws, include_right_brain=False)
            for expected in (
                "域原型A_输入校验",
                "域原型B_并发锁",
                "域原型C_幂等重放",
                "域原型D_审计落盘",
                "Rule 201",
                "Rule 202",
                "Rule 203",
                "Rule 204",
            ):
                self.assertIn(expected, cap)

    def test_unsynced_memory_drift_warning_strict_and_reset(self) -> None:
        with tempfile.TemporaryDirectory() as ws:
            # Non-git directory safe degradation
            self.assertEqual(
                ma.check_unsynced_memory_drift(ws),
                {"checked": False, "drift_commits": 0, "threshold": 3, "sync_sha": "", "warned": False},
            )

            _run_git(ws, "init")
            _run_git(ws, "config", "user.name", "Test Bot")
            _run_git(ws, "config", "user.email", "test@example.com")

            _seed_valid_v3_docs(ws, version="1.0.0", max_rule=4)
            neurons_doc = {
                "version": "3.0",
                "neurons": {
                    "NEURON_A": {
                        "name": "中枢A",
                        "source_files": ["PROJECT_HANDOVER.md"],
                        "anchor_symbols": [],
                        "keywords": ["A"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "基础契约",
                                "associated_rules": ["Rule 1"],
                                "invariants": ["保持稳态"],
                                "code_guards": [],
                            }
                        ],
                    }
                },
                "synaptic_edges": [],
            }
            _write(ws, "docs/PROJECT_NEURONS.json", json.dumps(neurons_doc, ensure_ascii=False, indent=2))
            _run_git(ws, "add", ".")
            _run_git(ws, "commit", "-m", "chore: initial memory sync")

            self.assertEqual(ma.check_unsynced_memory_drift(ws)["drift_commits"], 0)

            # 4 consecutive commits touching only docs/PROJECT_NEURONS.json (> threshold 3)
            for idx in range(1, 5):
                neurons_doc["neurons"]["NEURON_A"]["keywords"] = ["A", f"k{idx}"]
                _write(ws, "docs/PROJECT_NEURONS.json", json.dumps(neurons_doc, ensure_ascii=False, indent=2))
                _run_git(ws, "add", "docs/PROJECT_NEURONS.json")
                _run_git(ws, "commit", "-m", f"feat: guard update {idx}")

            info_drift = ma.check_unsynced_memory_drift(ws)
            self.assertTrue(info_drift["checked"])
            self.assertEqual(info_drift["drift_commits"], 4)
            self.assertTrue(info_drift["warned"])

            audit_script = os.path.join(TOOLS_DIR, "memory_audit.py")
            res_default = subprocess.run(
                [sys.executable, audit_script, "-d", ws],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                stdin=subprocess.DEVNULL,
                timeout=10,
            )
            self.assertEqual(res_default.returncode, 0, msg=res_default.stdout + res_default.stderr)
            self.assertIn("[记忆漂移预警]", res_default.stdout)

            res_strict = subprocess.run(
                [sys.executable, audit_script, "-d", ws, "--strict-drift"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                stdin=subprocess.DEVNULL,
                timeout=10,
            )
            self.assertNotEqual(res_strict.returncode, 0)
            self.assertIn("[记忆漂移预警]", res_strict.stdout)

            # Sync memory docs (update RULES_RADAR_INDEX.md) -> drift resets to 0
            _seed_valid_v3_docs(ws, version="1.0.1", max_rule=4)
            _run_git(ws, "add", "docs/RULES_RADAR_INDEX.md", "docs/CHANGELOG_ARCHIVE.md", "PROJECT_HANDOVER.md")
            _run_git(ws, "commit", "-m", "docs: sync memory system")

            info_reset = ma.check_unsynced_memory_drift(ws)
            self.assertEqual(info_reset["drift_commits"], 0)
            self.assertFalse(info_reset["warned"])

            res_strict_after = subprocess.run(
                [sys.executable, audit_script, "-d", ws, "--strict-drift"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                stdin=subprocess.DEVNULL,
                timeout=10,
            )
            self.assertEqual(res_strict_after.returncode, 0, msg=res_strict_after.stdout + res_strict_after.stderr)
            self.assertNotIn("[记忆漂移预警]", res_strict_after.stdout)

    def test_mirror_scripts_byte_identical(self) -> None:
        pairs = [
            (
                os.path.join(REPO_ROOT, "tools", "neural_router.py"),
                os.path.join(REPO_ROOT, "installer", "payload", "skills", "three-tier-memory", "scripts", "neural_router.py"),
            ),
            (
                os.path.join(REPO_ROOT, "tools", "memory_audit.py"),
                os.path.join(REPO_ROOT, "installer", "payload", "skills", "three-tier-memory", "scripts", "verify_memory_health.py"),
            ),
        ]
        for src, dst in pairs:
            with open(src, "rb") as fs, open(dst, "rb") as fd:
                self.assertEqual(fs.read(), fd.read(), msg=f"Mirror mismatch: {src} != {dst}")


if __name__ == "__main__":
    unittest.main()
