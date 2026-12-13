#!/usr/bin/env python3
"""Unit tests for Stage 4A anti-regression guards, --guard-debt scanner, and --preflight --run-tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
AUDIT_SCRIPT = os.path.join(TOOLS_DIR, "neuron_audit.py")
MIRROR_AUDIT_SCRIPT = os.path.join(
    REPO_ROOT,
    "installer",
    "payload",
    "skills",
    "three-tier-memory",
    "scripts",
    "neuron_audit.py",
)

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import neuron_audit as na  # noqa: E402


def _write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def _run_cli(args: list[str], cwd: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, AUDIT_SCRIPT, *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        cwd=cwd or REPO_ROOT,
    )


def _init_git_repo(root: str) -> None:
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test Runner"],
    ):
        subprocess.run(cmd, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True)


def _commit_all(root: str, msg: str = "init") -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True)
    subprocess.run(["git", "commit", "-m", msg], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True)


class TestSchemaAndMirrorSync(unittest.TestCase):
    def test_mirror_is_byte_identical(self) -> None:
        with open(AUDIT_SCRIPT, "rb") as f1, open(MIRROR_AUDIT_SCRIPT, "rb") as f2:
            self.assertEqual(f1.read(), f2.read())

    def test_backward_compatible_v3011_and_new_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _write_text(
                os.path.join(tmp, "src", "core.py"),
                "def alpha_fn():\n    return 1\n\ndef beta_fn():\n    return 2\n",
            )
            graph = {
                "version": "3.0.11",
                "test_registry": {
                    "unit_alpha": "{python} -c \"print('ok')\"",
                    "unit_dict": {"cmd": "python -c \"print('dict_ok')\"", "timeout": 10},
                    "unit_list": ["{python} -c \"print('a')\"", {"command": "{python} -c \"print('b')\""}],
                },
                "neurons": {
                    "NEURON_A": {
                        "name": "Alpha",
                        "source_files": ["src/core.py"],
                        "anchor_symbols": ["alpha_fn"],
                        "test_commands": ["{python} -c \"print('n_cmd')\""],
                        "test_archetype": ["unit_alpha", "legacy_unmapped_label"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "CoreContract",
                                "associated_rules": ["Rule 1"],
                                "invariants": ["must return 1"],
                                "test_archetype": "unit_dict",  # str like test2
                                "test_commands": "{python} -c \"print('s_cmd')\"",
                                "guard_exemption": "AST checked externally",
                                "code_guards": [
                                    {
                                        "file": "src/core.py",
                                        "scope": "alpha_fn",
                                        "pattern": r"return\s+1",
                                        "forbidden_pattern": r"return\s+999",
                                        "description": "dual guard",
                                    }
                                ],
                            }
                        ],
                    },
                    "NEURON_B": {
                        "name": "Beta",
                        "source_files": ["src/core.py"],
                        "anchor_symbols": ["beta_fn"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "BetaContract",
                                "associated_rules": ["Rule 2"],
                                "test_archetype": "spec/models/beta_spec.rb",  # unmapped symbolic string
                                "code_guards": [],
                            }
                        ],
                    },
                },
                "synaptic_edges": [
                    {
                        "from": "NEURON_A",
                        "to": "NEURON_B",
                        "weight": 0.8,
                        "shared_contract": "alpha -> beta",
                        "associated_rules": ["Rule 2"],
                        "test_commands": ["{python} -c \"print('edge_cmd')\""],
                        "test_archetype": "unit_list",
                    }
                ],
            }
            errors, warnings, guard_count = na.validate_graph(tmp, graph, quiet=True)
            self.assertEqual(errors, [])
            self.assertEqual(guard_count, 1)
            self.assertTrue(any("未配置任何 code_guards" in w for w in warnings))

    def test_invalid_new_schema_fields_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _write_text(os.path.join(tmp, "src", "core.py"), "def fn():\n    return 1\n")
            graph = {
                "test_registry": {"bad": {"timeout": -5}},
                "neurons": {
                    "NEURON_A": {
                        "source_files": ["src/core.py"],
                        "anchor_symbols": ["fn"],
                        "test_commands": 12345,
                        "synaptic_links": [
                            {
                                "domain_archetype": "X",
                                "associated_rules": ["Rule 1"],
                                "test_archetype": 99,
                                "guard_exemption": 42,
                                "code_guards": [],
                            }
                        ],
                    }
                },
            }
            errors, _, _ = na.validate_graph(tmp, graph, quiet=True)
            joined = "\n".join(errors)
            self.assertIn("test_registry", joined)
            self.assertIn("test_commands", joined)
            self.assertIn("test_archetype", joined)
            self.assertIn("guard_exemption", joined)


class TestGuardDebtScanner(unittest.TestCase):
    def _build_sample_repo(self, tmp: str) -> dict:
        _write_text(
            os.path.join(tmp, "src", "app.py"),
            "def f1():\n    return 1\n\ndef f2():\n    return 2\n",
        )
        radar = "\n".join(
            [
                "| 规则编号 | 神经域标签 | 单行高密度避坑雷达摘要 | 冷归档 |",
                "| :--- | :--- | :--- | :--- |",
                "| **Rule 1** | `CORE` | 严禁跳过双核校验 (`v3.0`) | `a.md` |",
                "| **Rule 2** | `RESERVED` | 预留槽位 | `a.md` |",
                "| **Rule 3** | `AUTH` | Forbidden plain token without scope (`v3.0`) | `a.md` |",
                "| **Rule 4** | `CACHE` | Never bypass cache key (`v3.0`) | `a.md` |",
                "| **Rule 5** | `SYNC` | 常规同步建议 (`v3.0`) | `a.md` |",
                "| **Rule 6** | `EXEMPT_TEXT` | 禁止硬编码 [guard-exempt: runtime verified] | `a.md` |",
                "| **Rule 55** | `LATE` | 不得遗漏晚期规则负向守卫 (`v3.0`) | `a.md` |",
            ]
        )
        _write_text(os.path.join(tmp, "docs", "RULES_RADAR_INDEX.md"), radar)
        graph = {
            "neurons": {
                "N1": {
                    "name": "N1",
                    "source_files": ["src/app.py"],
                    "anchor_symbols": ["f1", "f2"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "Rule1Dual",
                            "associated_rules": ["Rule 1"],
                            "code_guards": [
                                {
                                    "file": "src/app.py",
                                    "scope": "f1",
                                    "pattern": r"return\s+1",
                                    "forbidden_pattern": r"bad_call",
                                    "description": "dual scoped guard",
                                }
                            ],
                        },
                        {
                            "domain_archetype": "Rule3NakedPos",
                            "associated_rules": ["Rule 3"],
                            "code_guards": [
                                {
                                    "file": "src/app.py",
                                    "pattern": r"def f2",
                                    "description": "naked positive guard",
                                }
                            ],
                        },
                        {
                            "domain_archetype": "Rule4ExemptLink",
                            "associated_rules": ["Rule 4"],
                            "guard_exemption": "Covered by dynamic integration test",
                            "code_guards": [],
                        },
                    ],
                }
            },
            "synaptic_edges": [
                {
                    "from": "N1",
                    "to": "N1",
                    "weight": 0.5,
                    "shared_contract": "test",
                    "associated_rules": ["Rule 5"],
                }
            ],
        }
        _write_text(os.path.join(tmp, "docs", "PROJECT_NEURONS.json"), json.dumps(graph))
        return graph

    def test_guard_debt_json_metrics_intervals_and_antipattern(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._build_sample_repo(tmp)
            res = _run_cli(["-d", tmp, "--guard-debt", "--json"])
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
            report = json.loads(res.stdout)

            self.assertEqual(report["rule_source"], "docs/RULES_RADAR_INDEX.md")
            self.assertEqual(report["max_rule"], 55)
            # Rule 2 is RESERVED, so 6 active rules: 1, 3, 4, 5, 6, 55
            self.assertEqual(report["total_active_rules"], 6)
            self.assertEqual(report["total_guards"], 2)
            self.assertEqual(report["dual_guards"], 1)
            self.assertEqual(report["positive_only_guards"], 1)
            self.assertEqual(report["negative_only_guards"], 0)
            self.assertEqual(report["forbidden_ratio"], 0.5)
            self.assertEqual(report["naked_guards_count"], 1)

            self.assertEqual(report["direct_guarded_rules"], [1, 3])
            self.assertEqual(report["link_mapped_rules"], [1, 3, 4, 5])
            # Rule 5 is only on synaptic_edges, so it's still orphan from synaptic_links
            self.assertEqual(report["orphan_rules"], [5, 6, 55])
            self.assertEqual(report["unguarded_rules"], [4, 5, 6, 55])

            # max_rule = 55 > 50 -> buckets 1..50 and 51..55
            self.assertEqual(len(report["interval_breakdown"]), 2)
            self.assertEqual(report["interval_breakdown"][0]["range"], "1..50")
            self.assertEqual(report["interval_breakdown"][1]["range"], "51..55")

            # Violations: Rule 3 (naked pos-only, has "Forbidden") & Rule 55 (orphan, has "不得")
            # Rule 1 is compliant (dual+scoped); Rule 4 has guard_exemption; Rule 5 no antipattern kw; Rule 6 has [guard-exempt:
            viol_ids = [v["rule_id"] for v in report["antipattern_violations"]]
            self.assertEqual(viol_ids, [3, 55])

    def test_strict_antipattern_and_since_rule_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._build_sample_repo(tmp)
            # Human-readable diagnostic mode exits 0 even with violations
            res_diag = _run_cli(["-d", tmp, "--guard-debt"])
            self.assertEqual(res_diag.returncode, 0, res_diag.stdout)
            self.assertIn("Rule 3", res_diag.stdout)

            # Strict mode exits 1
            res_strict = _run_cli(["-d", tmp, "--guard-debt", "--strict-antipattern"])
            self.assertEqual(res_strict.returncode, 1, res_strict.stdout)

            # --since-rule 56 filters out both Rule 3 and Rule 55 -> exits 0
            res_since = _run_cli(["-d", tmp, "--guard-debt", "--strict-antipattern", "--since-rule", "56"])
            self.assertEqual(res_since.returncode, 0, res_since.stdout)

    def test_interval_single_bucket_when_max_rule_le_50(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._build_sample_repo(tmp)
            radar = "\n".join(
                [
                    "| **Rule 1** | `CORE` | 正常规则 | `a.md` |",
                    "| **Rule 10** | `CORE` | 常规同步 | `a.md` |",
                ]
            )
            _write_text(os.path.join(tmp, "docs", "RULES_RADAR_INDEX.md"), radar)
            res = _run_cli(["-d", tmp, "--guard-debt", "--json"])
            self.assertEqual(res.returncode, 0)
            report = json.loads(res.stdout)
            self.assertEqual(len(report["interval_breakdown"]), 1)
            self.assertEqual(report["interval_breakdown"][0]["range"], "1..10")

    def test_fallbacks_archive_and_handover(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _write_text(os.path.join(tmp, "src", "app.py"), "def f1():\n    return 1\n")
            _write_text(
                os.path.join(tmp, "docs", "CRITICAL_RULES_ARCHIVE.md"),
                "### Rule 1: 严禁跳过校验\n\n### Rule 2: 普通提示\n",
            )
            _write_text(
                os.path.join(tmp, "docs", "PROJECT_NEURONS.json"),
                json.dumps({"neurons": {"N1": {"source_files": ["src/app.py"], "anchor_symbols": ["f1"], "synaptic_links": [{"domain_archetype": "D", "associated_rules": ["Rule 1"], "code_guards": []}]}}}),
            )
            res = _run_cli(["-d", tmp, "--guard-debt", "--json"])
            self.assertEqual(res.returncode, 0)
            r1 = json.loads(res.stdout)
            self.assertEqual(r1["rule_source"], "docs/CRITICAL_RULES_ARCHIVE.md")
            self.assertEqual([v["rule_id"] for v in r1["antipattern_violations"]], [1])

            os.remove(os.path.join(tmp, "docs", "CRITICAL_RULES_ARCHIVE.md"))
            _write_text(
                os.path.join(tmp, "PROJECT_HANDOVER.md"),
                "- **Rule 7 (SYNC)**: 严禁遗忘同步\n",
            )
            res2 = _run_cli(["-d", tmp, "--guard-debt", "--json"])
            self.assertEqual(res2.returncode, 0)
            r2 = json.loads(res2.stdout)
            self.assertEqual(r2["rule_source"], "PROJECT_HANDOVER.md")
            self.assertEqual([v["rule_id"] for v in r2["antipattern_violations"]], [7])


class TestSelectiveAndStandaloneRunTests(unittest.TestCase):
    def _setup_git_test_repo(self, tmp: str) -> None:
        _init_git_repo(tmp)
        _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_op():\n    return 1\n")
        _write_text(os.path.join(tmp, "src", "beta.py"), "def beta_op():\n    return 2\n")
        _write_text(os.path.join(tmp, "src", "gamma.py"), "def gamma_op():\n    return 3\n")
        _write_text(os.path.join(tmp, "README.md"), "# Demo\n")
        _write_text(
            os.path.join(tmp, "tests", "record_alpha.py"),
            "import os, sys\nwith open('hit.log', 'a', encoding='utf-8') as f:\n    f.write('alpha:' + sys.stdin.read() + '\\n')\n",
        )
        _write_text(
            os.path.join(tmp, "tests", "record_beta.py"),
            "with open('hit.log', 'a', encoding='utf-8') as f:\n    f.write('beta\\n')\n",
        )
        _write_text(
            os.path.join(tmp, "tests", "record_edge.py"),
            "with open('hit.log', 'a', encoding='utf-8') as f:\n    f.write('edge\\n')\n",
        )
        _write_text(
            os.path.join(tmp, "tests", "record_gamma.py"),
            "with open('hit.log', 'a', encoding='utf-8') as f:\n    f.write('gamma\\n')\n",
        )
        graph = {
            "test_registry": {
                "arch_alpha": "{python} tests/record_alpha.py",
                "arch_edge": {"cmd": "python tests/record_edge.py", "timeout": 15},
            },
            "neurons": {
                "ALPHA": {
                    "name": "Alpha",
                    "source_files": ["src/alpha.py"],
                    "anchor_symbols": ["alpha_op"],
                    "test_archetype": "arch_alpha",
                    "test_commands": ["{python} tests/record_alpha.py"],  # duplicate -> deduped!
                    "synaptic_links": [
                        {
                            "domain_archetype": "AlphaSyn",
                            "associated_rules": ["Rule 1"],
                            "test_archetype": "unmapped_symbolic_archetype",
                            "code_guards": [
                                {
                                    "file": "src/alpha.py",
                                    "scope": "alpha_op",
                                    "pattern": r"return\s+\d+",
                                    "description": "alpha returns int",
                                }
                            ],
                        }
                    ],
                },
                "BETA": {
                    "name": "Beta",
                    "source_files": ["src/beta.py"],
                    "anchor_symbols": ["beta_op"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "BetaSyn",
                            "associated_rules": ["Rule 2"],
                            "test_archetype": "tests/record_beta.py",  # direct .py file path
                            "code_guards": [],
                        }
                    ],
                },
                "GAMMA": {
                    "name": "Gamma",
                    "source_files": ["src/gamma.py"],
                    "anchor_symbols": ["gamma_op"],
                    "test_commands": "{python} tests/record_gamma.py",
                    "synaptic_links": [
                        {
                            "domain_archetype": "GammaSyn",
                            "associated_rules": ["Rule 3"],
                            "code_guards": [],
                        }
                    ],
                },
            },
            "synaptic_edges": [
                {
                    "from": "ALPHA",
                    "to": "BETA",
                    "weight": 0.9,
                    "shared_contract": "alpha feeds beta",
                    "test_archetype": "arch_edge",
                }
            ],
        }
        _write_text(os.path.join(tmp, "docs", "PROJECT_NEURONS.json"), json.dumps(graph))
        _commit_all(tmp)

    def test_preflight_run_tests_clean_and_non_hit_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._setup_git_test_repo(tmp)
            # 1. Clean tree
            res_clean = _run_cli(["-d", tmp, "--preflight", "--run-tests"])
            self.assertEqual(res_clean.returncode, 0, res_clean.stdout)
            self.assertIn("[INFO]", res_clean.stdout)

            # 2. Doc-only change -> no neuron hit
            _write_text(os.path.join(tmp, "README.md"), "# Updated\n")
            res_doc = _run_cli(["-d", tmp, "--preflight", "--run-tests"])
            self.assertEqual(res_doc.returncode, 0, res_doc.stdout)
            self.assertIn("[INFO]", res_doc.stdout)
            self.assertFalse(os.path.exists(os.path.join(tmp, "hit.log")))

    def test_preflight_selective_tests_dedup_stdin_and_edge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._setup_git_test_repo(tmp)
            _write_text(os.path.join(tmp, "src", "alpha.py"), "def alpha_op():\n    return 42\n")
            res = _run_cli(["-d", tmp, "--preflight", "--run-tests"])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[SKIP]", res.stdout)
            self.assertIn("unmapped_symbolic_archetype", res.stdout)

            with open(os.path.join(tmp, "hit.log"), "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
            # ALPHA + outgoing edge(ALPHA->BETA) run; deduped alpha runs only once; BETA & GAMMA do NOT run
            self.assertEqual(lines, ["alpha:", "edge"])

    def test_standalone_run_tests_runs_all_mapped_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._setup_git_test_repo(tmp)
            res = _run_cli(["-d", tmp, "--run-tests"])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            with open(os.path.join(tmp, "hit.log"), "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
            self.assertEqual(lines, ["alpha:", "beta", "gamma", "edge"])

    def test_failing_and_timeout_tests_exit_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._setup_git_test_repo(tmp)
            # Failing command on GAMMA
            _write_text(
                os.path.join(tmp, "tests", "record_gamma.py"),
                "import sys\nfor i in range(60):\n    print(f'line-{i}')\nsys.exit(2)\n",
            )
            _write_text(os.path.join(tmp, "src", "gamma.py"), "def gamma_op():\n    return 99\n")
            res_fail = _run_cli(["-d", tmp, "--preflight", "--run-tests"])
            self.assertEqual(res_fail.returncode, 1, res_fail.stdout)
            self.assertIn("[FAIL]", res_fail.stdout)
            self.assertIn("output truncated", res_fail.stdout)
            self.assertIn("line-59", res_fail.stdout)
            self.assertNotIn("line-0\n", res_fail.stdout)

            # Timeout command on GAMMA
            _write_text(
                os.path.join(tmp, "tests", "record_gamma.py"),
                "import time\ntime.sleep(5)\n",
            )
            res_to = _run_cli(["-d", tmp, "--preflight", "--run-tests", "--test-timeout", "1"])
            self.assertEqual(res_to.returncode, 1, res_to.stdout)
            self.assertIn("[TIMEOUT]", res_to.stdout)


if __name__ == "__main__":
    unittest.main()
