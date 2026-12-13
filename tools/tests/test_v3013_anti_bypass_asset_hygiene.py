#!/usr/bin/env python3
"""Unit tests for v3.0.13 (Stage 5A + 5B):
1. Mirror parity & pure-LF hook checks
2. Declarative asset_hygiene_guards (workspace + --staged + git rm --cached + formats)
3. Anti-bypass code_guards (forbidden_patterns, max_matches, must_be_guarded_by),
   --guard-debt integration, and composable CLI (--validate --guard-debt --strict-antipattern)
4. --preflight --staged --auto-tests selective pre-commit test runner, timeout_sec,
   precommit_run_tests project switch, and MEMORY_SKIP_PRECOMMIT_TESTS=1 bypass.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
NEURON_AUDIT_SCRIPT = os.path.join(TOOLS_DIR, "neuron_audit.py")
MEMORY_AUDIT_SCRIPT = os.path.join(TOOLS_DIR, "memory_audit.py")
PRECOMMIT_HOOK = os.path.join(TOOLS_DIR, "githooks", "pre-commit")

MIRROR_NEURON_AUDIT = os.path.join(
    REPO_ROOT, "installer", "payload", "skills", "three-tier-memory", "scripts", "neuron_audit.py"
)
MIRROR_MEMORY_AUDIT = os.path.join(
    REPO_ROOT, "installer", "payload", "skills", "three-tier-memory", "scripts", "verify_memory_health.py"
)
MIRROR_PRECOMMIT = os.path.join(
    REPO_ROOT, "installer", "payload", "skills", "three-tier-memory", "templates", "pre-commit.template"
)

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import memory_audit as ma  # noqa: E402
import neuron_audit as na  # noqa: E402


def _write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def _write_json(path: str, obj: object) -> None:
    _write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _run_script(
    script: str,
    args: list[str],
    cwd: str | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 30,
) -> subprocess.CompletedProcess:
    run_env = os.environ.copy()
    if env:
        run_env.update(env)
    return subprocess.run(
        [sys.executable, script, *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        cwd=cwd or REPO_ROOT,
        env=run_env,
    )


def _init_git_repo(root: str) -> None:
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test Runner"],
    ):
        subprocess.run(cmd, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=20)


def _commit_all(root: str, msg: str = "init") -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=20)
    subprocess.run(
        ["git", "commit", "-m", msg], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=20
    )


def _git_add(root: str, *rel_paths: str) -> None:
    subprocess.run(
        ["git", "add", *rel_paths], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=20
    )


def _scaffold_minimal_memory_repo(root: str, asset_hygiene_guards: list[dict] | None = None) -> None:
    """Create a minimal valid 3-tier memory project inside `root` for full CLI memory_audit tests."""
    pad_lines = "\n".join(f"- 架构基线占位说明条目 {i:02d}：受控模块与目录边界隔离。" for i in range(1, 56))
    _write_text(
        os.path.join(root, "PROJECT_HANDOVER.md"),
        "# Demo Project Handover (v1.0.0)\n\n"
        "- 当前版本: `v1.0.0` (Rule 1)\n"
        "- 铁律雷达: `docs/RULES_RADAR_INDEX.md`\n"
        "- 铁律全档: `docs/CRITICAL_RULES_ARCHIVE.md`\n"
        "- 演进日志: `docs/CHANGELOG_ARCHIVE.md`\n\n"
        "## 一、项目定位与核心技术架构\n\n"
        "本项目为隔离测试沙箱，验证声明式资产防污染门禁与三层记忆闭环。\n\n"
        f"{pad_lines}\n\n"
        "## 二、底层工程铁律精炼速查清单\n\n"
        "- **Rule 1**: 资产目录严禁混入批量污染数据。\n\n"
        "## 三、近期核心版本演进精要\n\n"
        "- **v1.0.0**: 建立隔离测试基线与资产卫生门禁。\n\n"
        "## 四、当前全局状态与下一步推进路线\n\n"
        "- 当前状态: 门禁基线全部就绪。\n"
        "- 下一步: 按需扩展资产卫生规则。\n\n"
        "## 五、新会话无缝交接引导词\n\n"
        "```\n"
        "请读取 PROJECT_HANDOVER.md 恢复工程上下文，随后继续推进资产防污染验证。\n"
        "```\n",
    )
    _write_text(
        os.path.join(root, "docs", "RULES_RADAR_INDEX.md"),
        "# 全量铁律单行雷达索引 (v1.0.0)\n\n"
        "| Rule | 领域 | 摘要 |\n"
        "|---|---|---|\n"
        "| **Rule 1** | `ASSET` | 资产目录严禁混入批量污染数据 |\n",
    )
    _write_text(
        os.path.join(root, "docs", "CRITICAL_RULES_ARCHIVE.md"),
        "# 铁律全档 (v1.0.0)\n\n"
        "### Rule 1: 资产防污染\n"
        "资产文件必须受声明式卫生门禁保护。\n",
    )
    _write_text(
        os.path.join(root, "docs", "CHANGELOG_ARCHIVE.md"),
        "# 演进日志\n\n"
        "## v1.0.0\n"
        "- 初始化。\n",
    )
    _write_text(
        os.path.join(root, "src", "core.py"),
        "def load_schemes():\n    return []\n",
    )
    graph: dict = {
        "version": "1.0.0",
        "neurons": {
            "NEURON_CORE": {
                "name": "Core",
                "source_files": ["src/core.py"],
                "anchor_symbols": ["load_schemes"],
                "synaptic_links": [
                    {
                        "domain_archetype": "Asset Hygiene",
                        "associated_rules": ["Rule 1"],
                        "invariants": ["No polluted schemes"],
                        "code_guards": [
                            {
                                "file": "src/core.py",
                                "scope": "load_schemes",
                                "pattern": r"return \[\]",
                                "forbidden_pattern": r"DarkScheme",
                                "description": "no dark scheme literal",
                            }
                        ],
                    }
                ],
            }
        },
        "synaptic_edges": [],
    }
    if asset_hygiene_guards is not None:
        graph["asset_hygiene_guards"] = asset_hygiene_guards
    _write_json(os.path.join(root, "docs", "PROJECT_NEURONS.json"), graph)


class TestMirrorParityAndLineEndings(unittest.TestCase):
    def test_memory_audit_mirror_byte_identical(self) -> None:
        with open(MEMORY_AUDIT_SCRIPT, "rb") as f1, open(MIRROR_MEMORY_AUDIT, "rb") as f2:
            self.assertEqual(f1.read(), f2.read())

    def test_neuron_audit_mirror_byte_identical(self) -> None:
        with open(NEURON_AUDIT_SCRIPT, "rb") as f1, open(MIRROR_NEURON_AUDIT, "rb") as f2:
            self.assertEqual(f1.read(), f2.read())

    def test_precommit_hook_mirror_byte_identical_and_pure_lf(self) -> None:
        with open(PRECOMMIT_HOOK, "rb") as f1, open(MIRROR_PRECOMMIT, "rb") as f2:
            b1 = f1.read()
            b2 = f2.read()
        self.assertEqual(b1, b2)
        self.assertNotIn(b"\r", b1, "pre-commit hook must use pure LF line endings")


class TestAssetHygieneGuards(unittest.TestCase):
    def _scheme_guard(self) -> list[dict]:
        return [
            {
                "name": "layer_schemes",
                "file": "assets/saved_layer_schemes.json",
                "format": "json_array",
                "required": True,
                "max_bytes": 16384,
                "max_items": 20,
                "unique_key": "name",
                "forbidden_value_patterns": [
                    {"field": "name", "pattern": r"^DarkScheme", "max_matches": 0}
                ],
            }
        ]

    def test_109_dark_scheme_records_blocked_in_workspace_and_staged_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _init_git_repo(tmp)
            _scaffold_minimal_memory_repo(tmp, asset_hygiene_guards=self._scheme_guard())
            clean_schemes = [{"name": "ArchPlan"}, {"name": "MepPlan"}]
            _write_json(os.path.join(tmp, "assets", "saved_layer_schemes.json"), clean_schemes)
            _commit_all(tmp, "clean baseline")

            # Baseline passes in both workspace and staged modes
            res_ws_ok = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp])
            self.assertEqual(res_ws_ok.returncode, 0, res_ws_ok.stdout + res_ws_ok.stderr)
            res_st_ok = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp, "--staged"])
            self.assertEqual(res_st_ok.returncode, 0, res_st_ok.stdout + res_st_ok.stderr)

            # Pollute with 109 DarkScheme records and stage
            polluted = [{"name": f"DarkScheme_{i:03d}"} for i in range(1, 110)]
            _write_json(os.path.join(tmp, "assets", "saved_layer_schemes.json"), polluted)
            _git_add(tmp, "assets/saved_layer_schemes.json")

            res_ws_fail = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp])
            self.assertNotEqual(res_ws_fail.returncode, 0)
            self.assertIn("DarkScheme", res_ws_fail.stdout)

            res_st_fail = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp, "--staged"])
            self.assertNotEqual(res_st_fail.returncode, 0)
            self.assertIn("DarkScheme", res_st_fail.stdout)

    def test_clean_staged_vs_dirty_disk_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _init_git_repo(tmp)
            _scaffold_minimal_memory_repo(tmp, asset_hygiene_guards=self._scheme_guard())
            _write_json(os.path.join(tmp, "assets", "saved_layer_schemes.json"), [{"name": "CleanOne"}])
            _commit_all(tmp, "clean")

            # Stage another clean change, then pollute ONLY working tree on disk
            _write_json(
                os.path.join(tmp, "assets", "saved_layer_schemes.json"),
                [{"name": "CleanOne"}, {"name": "CleanTwo"}],
            )
            _git_add(tmp, "assets/saved_layer_schemes.json")
            polluted = [{"name": f"DarkScheme_{i}"} for i in range(109)]
            _write_json(os.path.join(tmp, "assets", "saved_layer_schemes.json"), polluted)

            # Staged snapshot is clean -> --staged PASSES
            res_staged = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp, "--staged"])
            self.assertEqual(res_staged.returncode, 0, res_staged.stdout + res_staged.stderr)

            # Working tree is polluted -> workspace mode FAILS
            res_ws = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp])
            self.assertNotEqual(res_ws.returncode, 0)

    def test_git_rm_cached_of_required_file_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _init_git_repo(tmp)
            _scaffold_minimal_memory_repo(tmp, asset_hygiene_guards=self._scheme_guard())
            _write_json(os.path.join(tmp, "assets", "saved_layer_schemes.json"), [{"name": "KeepMe"}])
            _commit_all(tmp, "init")

            subprocess.run(
                ["git", "rm", "--cached", "assets/saved_layer_schemes.json"],
                cwd=tmp,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                check=True,
                timeout=20,
            )

            # File still exists on disk, so workspace passes, but --staged must block missing required asset
            res_ws = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp])
            self.assertEqual(res_ws.returncode, 0, res_ws.stdout + res_ws.stderr)

            res_st = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp, "--staged"])
            self.assertNotEqual(res_st.returncode, 0)
            self.assertIn("saved_layer_schemes.json", res_st.stdout)

    def test_absent_asset_hygiene_guards_cli_backward_compatible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _init_git_repo(tmp)
            _scaffold_minimal_memory_repo(tmp, asset_hygiene_guards=None)
            _commit_all(tmp, "no hygiene field")

            res_ws = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp])
            self.assertEqual(res_ws.returncode, 0, res_ws.stdout + res_ws.stderr)
            res_st = _run_script(MEMORY_AUDIT_SCRIPT, ["--project-root", tmp, "--staged"])
            self.assertEqual(res_st.returncode, 0, res_st.stdout + res_st.stderr)

    def test_max_bytes_max_items_unique_key_json_object_text_and_optional(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # 1) max_bytes
            _write_text(os.path.join(tmp, "assets", "big.txt"), "x" * 120)
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {"asset_hygiene_guards": [{"name": "sz", "file": "assets/big.txt", "format": "text", "max_bytes": 50}]},
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 0))
            self.assertTrue(any("超过上限" in e for e in errs))

            # 2) max_items
            _write_json(os.path.join(tmp, "assets", "arr.json"), [{"id": "a"}, {"id": "b"}, {"id": "c"}])
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {"name": "cnt", "file": "assets/arr.json", "format": "json_array", "max_items": 2}
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 0))
            self.assertTrue(any("数组条目数" in e for e in errs))

            # 3) unique_key: duplicate & empty
            _write_json(os.path.join(tmp, "assets", "dup.json"), [{"id": "k1"}, {"id": "k1"}])
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {"name": "dup", "file": "assets/dup.json", "format": "json_array", "unique_key": "id"}
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 0))
            self.assertTrue(errs)

            _write_json(os.path.join(tmp, "assets", "emptyk.json"), [{"id": "k1"}, {"id": "   "}])
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {"name": "emptyk", "file": "assets/emptyk.json", "format": "json_array", "unique_key": "id"}
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 0))
            self.assertTrue(errs)

            # 4) json_object pass & forbidden pattern fail & wrong type fail
            _write_json(os.path.join(tmp, "assets", "cfg.json"), {"mode": "safe", "tag": "clean"})
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {
                            "name": "obj_ok",
                            "file": "assets/cfg.json",
                            "format": "json_object",
                            "forbidden_value_patterns": [{"field": "tag", "pattern": r"^BAD"}],
                        }
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 1))
            self.assertEqual(errs, [])

            _write_json(os.path.join(tmp, "assets", "cfg_bad.json"), {"mode": "safe", "tag": "BAD_TOKEN"})
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {
                            "name": "obj_bad",
                            "file": "assets/cfg_bad.json",
                            "format": "json_object",
                            "forbidden_value_patterns": [{"field": "tag", "pattern": r"^BAD"}],
                        }
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 0))
            self.assertTrue(errs)

            # 5) text format pass & fail
            _write_text(os.path.join(tmp, "assets", "note.txt"), "hello world\nNO_LEAKS\n")
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {
                            "name": "txt_ok",
                            "file": "assets/note.txt",
                            "format": "text",
                            "forbidden_value_patterns": [{"pattern": r"SECRET_KEY"}],
                        }
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 1))
            self.assertEqual(errs, [])

            _write_text(os.path.join(tmp, "assets", "note_bad.txt"), "prefix SECRET_KEY=123\n")
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {
                            "name": "txt_bad",
                            "file": "assets/note_bad.txt",
                            "format": "text",
                            "forbidden_value_patterns": [{"pattern": r"SECRET_KEY"}],
                        }
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 0))
            self.assertTrue(errs)

            # 6) optional required: false passes when missing
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(
                tmp,
                {
                    "asset_hygiene_guards": [
                        {"name": "opt", "file": "assets/nonexistent.json", "format": "json_array", "required": False}
                    ]
                },
                False,
                errs,
                warns,
            )
            self.assertEqual((tot, ok), (1, 1))
            self.assertEqual(errs, [])

            # 7) absent asset_hygiene_guards backward compatibility
            errs, warns = [], []
            tot, ok = ma.audit_asset_hygiene_guards(tmp, {"version": "3.0.12", "neurons": {}}, False, errs, warns)
            self.assertEqual((tot, ok), (0, 0))
            self.assertEqual(errs, [])


class TestAntiBypassGuardsAndComposableCLI(unittest.TestCase):
    def _base_graph(self, code_guards: list[dict], extra_root: dict | None = None) -> dict:
        graph = {
            "version": "3.0.13",
            "neurons": {
                "NEURON_SYNC": {
                    "name": "Sync Hub",
                    "source_files": ["src/sync.py"],
                    "anchor_symbols": ["sync_pipeline"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "Anti-Bypass Gate",
                            "associated_rules": ["Rule 1"],
                            "invariants": ["Single guarded sync path"],
                            "code_guards": code_guards,
                        }
                    ],
                }
            },
            "synaptic_edges": [],
        }
        if extra_root:
            graph.update(extra_root)
        return graph

    def test_schema_accepts_new_root_and_test_registry_fields_and_rejects_bad_types(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _write_text(os.path.join(tmp, "src", "sync.py"), "def sync_pipeline():\n    return True\n")
            good_graph = self._base_graph(
                [{"file": "src/sync.py", "scope": "sync_pipeline", "pattern": r"return True"}],
                extra_root={
                    "precommit_run_tests": True,
                    "asset_hygiene_guards": [{"name": "ok", "file": "src/sync.py"}],
                    "test_registry": {
                        "fast_unit": {
                            "cmd": "{python} -c \"print('ok')\"",
                            "run_on_precommit": True,
                            "timeout_sec": 15,
                        }
                    },
                },
            )
            errs, _, _ = na.validate_graph(tmp, good_graph, quiet=True)
            self.assertEqual(errs, [])

            bad_graph = self._base_graph(
                [{"file": "src/sync.py", "scope": "sync_pipeline", "pattern": r"return True", "max_matches": True}],
                extra_root={
                    "precommit_run_tests": "yes",
                    "asset_hygiene_guards": [{"name": "missing_file"}],
                    "test_registry": {
                        "bad_test": {"cmd": "echo hi", "run_on_precommit": "true", "timeout_sec": -1}
                    },
                },
            )
            errs, _, _ = na.validate_graph(tmp, bad_graph, quiet=True)
            self.assertGreaterEqual(len(errs), 5)

    def test_forbidden_patterns_array_blocks_any_hit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src", "sync.py")
            guard = {
                "file": "src/sync.py",
                "scope": "sync_pipeline",
                "forbidden_patterns": [r"\beval\(", r"\bexec\(", r"bypass_lock\("],
                "description": "forbid dynamic exec or lock bypass",
            }
            graph = self._base_graph([guard])

            _write_text(src_path, "def sync_pipeline():\n    # bypass_lock() in comment is ignored\n    return 1\n")
            errs, _, _ = na.validate_graph(tmp, graph, quiet=True)
            self.assertEqual(errs, [])

            _write_text(src_path, "def sync_pipeline():\n    bypass_lock()\n    return 1\n")
            errs, _, _ = na.validate_graph(tmp, graph, quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("bypass_lock", errs[0])

    def test_max_matches_blocks_duplicate_else_branch_bypass_and_zero_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src", "sync.py")
            guard_one = {
                "file": "src/sync.py",
                "scope": "sync_pipeline",
                "pattern": r"\bcommit_sync\(",
                "max_matches": 1,
                "description": "single commit_sync call only",
            }
            graph_one = self._base_graph([guard_one])

            # 1 match -> PASS
            _write_text(src_path, "def sync_pipeline(flag):\n    if flag:\n        commit_sync()\n")
            errs, _, _ = na.validate_graph(tmp, graph_one, quiet=True)
            self.assertEqual(errs, [])

            # 2 matches (duplicate sync bypass in else branch) -> FAIL
            _write_text(
                src_path,
                "def sync_pipeline(flag):\n"
                "    if flag:\n"
                "        commit_sync()\n"
                "    else:\n"
                "        commit_sync()\n",
            )
            errs, _, _ = na.validate_graph(tmp, graph_one, quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("max_matches=1", errs[0])

            # 0 matches with max_matches=1 -> FAIL
            _write_text(src_path, "def sync_pipeline(flag):\n    return flag\n")
            errs, _, _ = na.validate_graph(tmp, graph_one, quiet=True)
            self.assertEqual(len(errs), 1)

            # max_matches=0: 0 matches -> PASS; 1 match -> FAIL
            guard_zero = {
                "file": "src/sync.py",
                "scope": "sync_pipeline",
                "pattern": r"\braw_write\(",
                "max_matches": 0,
                "description": "no raw_write allowed",
            }
            graph_zero = self._base_graph([guard_zero])
            _write_text(src_path, "def sync_pipeline():\n    return safe_write()\n")
            errs, _, _ = na.validate_graph(tmp, graph_zero, quiet=True)
            self.assertEqual(errs, [])

            _write_text(src_path, "def sync_pipeline():\n    return raw_write()\n")
            errs, _, _ = na.validate_graph(tmp, graph_zero, quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("max_matches=0", errs[0])

    def test_must_be_guarded_by_blocks_second_unguarded_call_and_custom_window(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src", "sync.py")
            guard = {
                "file": "src/sync.py",
                "scope": "sync_pipeline",
                "must_be_guarded_by": {
                    "target_pattern": r"\bwrite_secret\(",
                    "guard_pattern": r"\bassert_authorized\(",
                    "before_lines": 2,
                    "after_lines": 0,
                },
                "description": "every write_secret must have assert_authorized within 2 lines before",
            }
            graph = self._base_graph([guard])

            # Both calls guarded -> PASS
            _write_text(
                src_path,
                "def sync_pipeline(mode):\n"
                "    if mode == 'a':\n"
                "        assert_authorized()\n"
                "        write_secret('a')\n"
                "    else:\n"
                "        assert_authorized()\n"
                "        x = 1\n"
                "        write_secret('b')\n",
            )
            errs, _, _ = na.validate_graph(tmp, graph, quiet=True)
            self.assertEqual(errs, [])

            # 1st call guarded, 2nd call unguarded (too far from 1st guard) -> FAIL
            _write_text(
                src_path,
                "def sync_pipeline(mode):\n"
                "    if mode == 'a':\n"
                "        assert_authorized()\n"
                "        write_secret('a')\n"
                "    else:\n"
                "        a = 1\n"
                "        b = 2\n"
                "        c = 3\n"
                "        write_secret('b')\n",
            )
            errs, _, _ = na.validate_graph(tmp, graph, quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("assert_authorized", errs[0])

            # Custom after_lines: guard placed 1 line AFTER target passes when after_lines=1, fails when after_lines=0
            _write_text(
                src_path,
                "def sync_pipeline():\n"
                "    write_secret('x')\n"
                "    audit_log()\n",
            )
            g_after_fail = self._base_graph([
                {
                    "file": "src/sync.py",
                    "scope": "sync_pipeline",
                    "must_be_guarded_by": {
                        "target_pattern": r"\bwrite_secret\(",
                        "guard_pattern": r"\baudit_log\(",
                        "before_lines": 0,
                        "after_lines": 0,
                    },
                }
            ])
            errs, _, _ = na.validate_graph(tmp, g_after_fail, quiet=True)
            self.assertEqual(len(errs), 1)

            g_after_ok = self._base_graph([
                {
                    "file": "src/sync.py",
                    "scope": "sync_pipeline",
                    "must_be_guarded_by": {
                        "target_pattern": r"\bwrite_secret\(",
                        "guard_pattern": r"\baudit_log\(",
                        "before_lines": 0,
                        "after_lines": 1,
                    },
                }
            ])
            errs, _, _ = na.validate_graph(tmp, g_after_ok, quiet=True)
            self.assertEqual(errs, [])

    def test_guard_debt_recognizes_all_three_anti_bypass_guards_and_combined_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _write_text(
                os.path.join(tmp, "docs", "RULES_RADAR_INDEX.md"),
                "# Rules\n\n"
                "| Rule | Domain | Summary |\n"
                "|---|---|---|\n"
                "| **Rule 1** | `SYNC` | 严禁使用危险动态调用 |\n"
                "| **Rule 2** | `SYNC` | 禁止 else 分支重复同步旁路 |\n"
                "| **Rule 3** | `SYNC` | 严禁无鉴权调用敏感写接口 |\n",
            )
            _write_text(
                os.path.join(tmp, "src", "sync.py"),
                "def sync_pipeline():\n"
                "    assert_auth()\n"
                "    write_secret()\n"
                "    commit_sync()\n",
            )
            graph = {
                "version": "3.0.13",
                "neurons": {
                    "NEURON_SYNC": {
                        "name": "Sync",
                        "source_files": ["src/sync.py"],
                        "anchor_symbols": ["sync_pipeline"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "Forbid Array",
                                "associated_rules": ["Rule 1"],
                                "invariants": ["no eval/exec"],
                                "code_guards": [
                                    {
                                        "file": "src/sync.py",
                                        "scope": "sync_pipeline",
                                        "forbidden_patterns": [r"\beval\(", r"\bexec\("],
                                        "description": "forbid eval exec",
                                    }
                                ],
                            },
                            {
                                "domain_archetype": "Max Matches",
                                "associated_rules": ["Rule 2"],
                                "invariants": ["single commit_sync"],
                                "code_guards": [
                                    {
                                        "file": "src/sync.py",
                                        "scope": "sync_pipeline",
                                        "pattern": r"\bcommit_sync\(",
                                        "max_matches": 1,
                                        "description": "single commit_sync",
                                    }
                                ],
                            },
                            {
                                "domain_archetype": "Must Be Guarded",
                                "associated_rules": ["Rule 3"],
                                "invariants": ["auth before write_secret"],
                                "code_guards": [
                                    {
                                        "file": "src/sync.py",
                                        "scope": "sync_pipeline",
                                        "must_be_guarded_by": {
                                            "target_pattern": r"\bwrite_secret\(",
                                            "guard_pattern": r"\bassert_auth\(",
                                        },
                                        "description": "guarded write_secret",
                                    }
                                ],
                            },
                        ],
                    }
                },
                "synaptic_edges": [],
            }
            _write_json(os.path.join(tmp, "docs", "PROJECT_NEURONS.json"), graph)

            report = na.analyze_guard_debt(tmp, graph)
            self.assertEqual(report["anti_bypass_guards"], 3)
            self.assertEqual(report["negative_only_guards"], 2)  # forbidden_patterns + must_be_guarded_by
            self.assertEqual(report["dual_guards"], 1)           # pattern + max_matches=1
            self.assertEqual(report["positive_only_guards"], 0)
            self.assertEqual(report["antipattern_violations"], [])

            # Combined CLI: BOTH pass -> exit 0 and BOTH outputs appear
            res_both_ok = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--validate", "--guard-debt", "--strict-antipattern"],
            )
            self.assertEqual(res_both_ok.returncode, 0, res_both_ok.stdout + res_both_ok.stderr)
            self.assertIn("Neuron Audit v3.0", res_both_ok.stdout)
            self.assertIn("--guard-debt", res_both_ok.stdout)
            self.assertIn("反旁路 3", res_both_ok.stdout)

            # Combined CLI: --validate FAILS while --guard-debt PASSES -> exit 1 (BOTH still execute!)
            _write_text(
                os.path.join(tmp, "src", "sync.py"),
                "def sync_pipeline():\n"
                "    assert_auth()\n"
                "    write_secret()\n"
                "    commit_sync()\n"
                "    commit_sync()\n",  # breaks max_matches=1
            )
            res_val_fail = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--validate", "--guard-debt", "--strict-antipattern"],
            )
            self.assertEqual(res_val_fail.returncode, 1)
            self.assertIn("max_matches=1", res_val_fail.stdout)
            self.assertIn("--guard-debt", res_val_fail.stdout)

            # Combined CLI: --validate PASSES while --guard-debt --strict-antipattern FAILS -> exit 1
            _write_text(
                os.path.join(tmp, "src", "sync.py"),
                "def sync_pipeline():\n"
                "    assert_auth()\n"
                "    write_secret()\n"
                "    commit_sync()\n",
            )
            # Remove scope from Rule 1's guard so validate passes, strict-antipattern fails
            graph["neurons"]["NEURON_SYNC"]["synaptic_links"][0]["code_guards"][0].pop("scope")
            _write_json(os.path.join(tmp, "docs", "PROJECT_NEURONS.json"), graph)

            res_debt_fail = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--validate", "--guard-debt", "--strict-antipattern"],
            )
            self.assertEqual(res_debt_fail.returncode, 1)
            self.assertIn("图谱校验通过", res_debt_fail.stdout)
            self.assertIn("反模式负向守卫缺口", res_debt_fail.stdout)


class TestPreflightStagedAutoTests(unittest.TestCase):
    def _build_two_neuron_repo(
        self,
        root: str,
        precommit_run_tests: bool = False,
        alpha_precommit_cmd: str | None = None,
        alpha_timeout_sec: float | None = None,
    ) -> dict[str, str]:
        _init_git_repo(root)
        markers = {
            "alpha_pre": os.path.join(root, ".markers", "alpha_pre.txt"),
            "alpha_untagged": os.path.join(root, ".markers", "alpha_untagged.txt"),
            "alpha_false": os.path.join(root, ".markers", "alpha_false.txt"),
            "beta_pre": os.path.join(root, ".markers", "beta_pre.txt"),
        }

        def _touch_cmd(marker_path: str) -> str:
            esc = marker_path.replace("\\", "\\\\")
            return (
                f'{{python}} -c "import os; os.makedirs(os.path.dirname({esc!r}), exist_ok=True); '
                f'open({esc!r}, \'w\').write(\'ran\')"'
            )

        _write_text(os.path.join(root, "src", "alpha.py"), "def alpha_fn():\n    return 1\n")
        _write_text(os.path.join(root, "src", "beta.py"), "def beta_fn():\n    return 2\n")
        _write_text(os.path.join(root, "README.md"), "# Demo\n")

        alpha_pre_entry: dict = {
            "cmd": alpha_precommit_cmd or _touch_cmd(markers["alpha_pre"]),
            "run_on_precommit": True,
        }
        if alpha_timeout_sec is not None:
            alpha_pre_entry["timeout_sec"] = alpha_timeout_sec

        graph: dict = {
            "version": "3.0.13",
            "precommit_run_tests": precommit_run_tests,
            "test_registry": {
                "t_alpha_pre": alpha_pre_entry,
                "t_alpha_untagged": {"cmd": _touch_cmd(markers["alpha_untagged"])},
                "t_alpha_false": {"cmd": _touch_cmd(markers["alpha_false"]), "run_on_precommit": False},
                "t_beta_pre": {"cmd": _touch_cmd(markers["beta_pre"]), "run_on_precommit": True},
            },
            "neurons": {
                "NEURON_ALPHA": {
                    "name": "Alpha",
                    "source_files": ["src/alpha.py"],
                    "anchor_symbols": ["alpha_fn"],
                    "test_archetype": ["t_alpha_pre", "t_alpha_untagged", "t_alpha_false"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "Alpha Guard",
                            "associated_rules": ["Rule 1"],
                            "invariants": ["alpha_fn exists"],
                            "code_guards": [
                                {
                                    "file": "src/alpha.py",
                                    "scope": "alpha_fn",
                                    "pattern": r"return \d+",
                                }
                            ],
                        }
                    ],
                },
                "NEURON_BETA": {
                    "name": "Beta",
                    "source_files": ["src/beta.py"],
                    "anchor_symbols": ["beta_fn"],
                    "test_archetype": ["t_beta_pre"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "Beta Guard",
                            "associated_rules": ["Rule 2"],
                            "invariants": ["beta_fn exists"],
                            "code_guards": [
                                {
                                    "file": "src/beta.py",
                                    "scope": "beta_fn",
                                    "pattern": r"return \d+",
                                }
                            ],
                        }
                    ],
                },
            },
            "synaptic_edges": [],
        }
        _write_json(os.path.join(root, "docs", "PROJECT_NEURONS.json"), graph)
        _commit_all(root, "init")
        return markers

    def test_auto_tests_runs_only_hit_neuron_precommit_tagged_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            markers = self._build_two_neuron_repo(tmp, precommit_run_tests=False)

            # Stage a change to src/alpha.py ONLY
            _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_fn():\n    return 42\n")
            _git_add(tmp, "src/alpha.py")

            res = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--preflight", "--staged", "--auto-tests"],
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue(os.path.isfile(markers["alpha_pre"]), "hit neuron run_on_precommit=true test must run")
            self.assertFalse(os.path.isfile(markers["alpha_untagged"]), "untagged test must NOT run")
            self.assertFalse(os.path.isfile(markers["alpha_false"]), "run_on_precommit=false test must NOT run")
            self.assertFalse(os.path.isfile(markers["beta_pre"]), "unhit neuron test must NOT run")

    def test_doc_only_staged_change_skips_tests_silently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            markers = self._build_two_neuron_repo(tmp, precommit_run_tests=True)

            _write_text(os.path.join(tmp, "README.md"), "# Demo updated\n")
            _git_add(tmp, "README.md")

            res = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--preflight", "--staged", "--auto-tests"],
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            for name, mpath in markers.items():
                self.assertFalse(os.path.isfile(mpath), f"doc-only change must not run {name}")
            self.assertNotIn("[TEST]", res.stdout)

    def test_auto_tests_blocks_on_failure_and_timeout_sec(self) -> None:
        # 1) Failure -> exit 1
        with tempfile.TemporaryDirectory() as tmp:
            self._build_two_neuron_repo(
                tmp,
                alpha_precommit_cmd='{python} -c "import sys; print(\'boom\'); sys.exit(1)"',
            )
            _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_fn():\n    return 99\n")
            _git_add(tmp, "src/alpha.py")

            res = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--preflight", "--staged", "--auto-tests"],
            )
            self.assertEqual(res.returncode, 1)
            self.assertIn("[FAIL]", res.stdout)

        # 2) timeout_sec -> [TIMEOUT] and exit 1
        with tempfile.TemporaryDirectory() as tmp:
            self._build_two_neuron_repo(
                tmp,
                alpha_precommit_cmd='{python} -c "import time; time.sleep(5)"',
                alpha_timeout_sec=1,
            )
            _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_fn():\n    return 77\n")
            _git_add(tmp, "src/alpha.py")

            res = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--preflight", "--staged", "--auto-tests"],
                timeout=15,
            )
            self.assertEqual(res.returncode, 1)
            self.assertIn("[TIMEOUT]", res.stdout)

    def test_precommit_run_tests_project_level_mode_and_env_bypass(self) -> None:
        # 1) precommit_run_tests=True includes untagged tests of hit neuron, still skips run_on_precommit=False
        with tempfile.TemporaryDirectory() as tmp:
            markers = self._build_two_neuron_repo(tmp, precommit_run_tests=True)
            _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_fn():\n    return 55\n")
            _git_add(tmp, "src/alpha.py")

            res = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--preflight", "--staged", "--auto-tests"],
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue(os.path.isfile(markers["alpha_pre"]))
            self.assertTrue(os.path.isfile(markers["alpha_untagged"]))
            self.assertFalse(os.path.isfile(markers["alpha_false"]))
            self.assertFalse(os.path.isfile(markers["beta_pre"]))

        # 2) MEMORY_SKIP_PRECOMMIT_TESTS=1 bypasses failing precommit test with warning
        with tempfile.TemporaryDirectory() as tmp:
            self._build_two_neuron_repo(
                tmp,
                alpha_precommit_cmd='{python} -c "import sys; sys.exit(1)"',
            )
            _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_fn():\n    return 88\n")
            _git_add(tmp, "src/alpha.py")

            res = _run_script(
                NEURON_AUDIT_SCRIPT,
                ["--project-root", tmp, "--preflight", "--staged", "--auto-tests"],
                env={"MEMORY_SKIP_PRECOMMIT_TESTS": "1"},
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("MEMORY_SKIP_PRECOMMIT_TESTS", res.stdout)


if __name__ == "__main__":
    unittest.main()
