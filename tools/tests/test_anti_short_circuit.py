#!/usr/bin/env python3
"""Unit tests for v3.0.14 P0 #144: cross-language `anti_short_circuit` code_guard."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import neuron_audit as na  # noqa: E402


def _write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def _make_graph(
    rel_file: str,
    guard: dict,
    anchor_symbol: str = "process_entities",
) -> dict:
    return {
        "version": "3.0.14",
        "neurons": {
            "NEURON_CORE": {
                "name": "Core Guarded Path",
                "source_files": [rel_file],
                "anchor_symbols": [anchor_symbol],
                "synaptic_links": [
                    {
                        "domain_archetype": "Anti-Short-Circuit Gate",
                        "associated_rules": ["Rule 1"],
                        "invariants": ["No unauthorized early jump before anchor"],
                        "code_guards": [guard],
                    }
                ],
            }
        },
        "synaptic_edges": [],
    }


class TestAntiShortCircuitGuard(unittest.TestCase):
    def test_1_ruby_scope_allows_whitelisted_early_jumps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/exporter.rb"
            code = (
                "module Exporter\n"
                "  def self.process_entities(entities)\n"
                "    return if entities.nil?\n"
                "    entities.each do |entity|\n"
                "      next unless entity.valid?\n"
                "      emit_geometry(entity)\n"
                "    end\n"
                "  end\n"
                "end\n"
            )
            _write_text(os.path.join(tmp, rel_file), code)
            guard = {
                "file": rel_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bemit_geometry\b",
                    "allowed_jump_patterns": [
                        r"return\s+if\s+entities\.nil\?",
                        r"next\s+unless\s+entity\.valid\?",
                    ],
                },
                "description": "allow nil and invalid guards before emit_geometry",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(errs, [])

    def test_2_ruby_blocks_unauthorized_jump_with_exact_real_line_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/exporter.rb"
            # Place `def process_entities` at exact line 20 and unauthorized `next if area < 16.0` at exact line 25
            header = "\n".join(f"# padding line {i}" for i in range(1, 20)) + "\n"
            body = (
                "def process_entities(entities)\n"       # line 20
                "  return if entities.nil?\n"            # line 21
                "  entities.each do |entity|\n"          # line 22
                "    next unless entity.valid?\n"        # line 23
                "    area = entity.area\n"               # line 24
                "    next if area < 16.0\n"              # line 25 -> VIOLATION!
                "    emit_geometry(entity)\n"            # line 26 -> anchor
                "  end\n"                                # line 27
                "end\n"                                  # line 28
            )
            _write_text(os.path.join(tmp, rel_file), header + body)
            guard = {
                "file": rel_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bemit_geometry\b",
                    "allowed_jump_patterns": [
                        r"return\s+if\s+entities\.nil\?",
                        r"next\s+unless\s+entity\.valid\?",
                    ],
                },
                "description": "forbid area threshold short-circuit",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("未授权前置短路 (Unauthorized Early Short-Circuit)", errs[0])
            self.assertIn("L25", errs[0])
            self.assertIn("next if area < 16.0", errs[0])
            self.assertIn(rel_file, errs[0])

    def test_3_python_and_typescript_cross_language_pass_and_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Python: pass & block
            py_file = "src/pipeline.py"
            py_guard = {
                "file": py_file,
                "scope": "run_step",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bcommit_result\(",
                    "allowed_jump_patterns": [r"if\s+not\s+items:\s*return"],
                },
                "description": "python pipeline guard",
            }
            _write_text(
                os.path.join(tmp, py_file),
                "def run_step(items):\n"
                "    if not items:\n"
                "        return\n"
                "    for item in items:\n"
                "        commit_result(item)\n",
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(py_file, py_guard, "run_step"), quiet=True)
            self.assertEqual(errs, [])

            _write_text(
                os.path.join(tmp, py_file),
                "def run_step(items):\n"
                "    for item in items:\n"
                "        if item.skip:\n"
                "            continue\n"
                "        commit_result(item)\n",
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(py_file, py_guard, "run_step"), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("L4", errs[0])
            self.assertIn("continue", errs[0])

            # TypeScript: pass & block
            ts_file = "src/pipeline.ts"
            ts_guard = {
                "file": ts_file,
                "scope": "dispatchJob",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bexecuteCore\(",
                    "allowed_jump_patterns": [r"if\s*\(!payload\)\s*return\b"],
                },
                "description": "ts pipeline guard",
            }
            _write_text(
                os.path.join(tmp, ts_file),
                "export function dispatchJob(payload: unknown): void {\n"
                "  if (!payload) return;\n"
                "  executeCore(payload);\n"
                "}\n",
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(ts_file, ts_guard, "dispatchJob"), quiet=True)
            self.assertEqual(errs, [])

            _write_text(
                os.path.join(tmp, ts_file),
                "export function dispatchJob(payload: { bad?: boolean }): void {\n"
                "  if (!payload) return;\n"
                "  if (payload.bad) throw new Error('bad');\n"
                "  executeCore(payload);\n"
                "}\n",
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(ts_file, ts_guard, "dispatchJob"), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("L3", errs[0])
            self.assertIn("throw new Error('bad');", errs[0])

    def test_4_comments_and_string_literals_zero_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Python comments + single/double/triple-quoted strings
            py_file = "src/strings_and_comments.py"
            _write_text(
                os.path.join(tmp, py_file),
                "def process_entities(items):\n"
                "    # return early if items is empty\n"
                '    msg1 = "do not return early"\n'
                "    msg2 = 'next if area < 10'\n"
                '    doc = """\n'
                "    continue\n"
                "    break\n"
                '    raise ValueError("return")\n'
                '    """\n'
                "    return_value = len(msg1 + msg2 + doc)\n"
                "    commit_core(return_value)\n",
            )
            py_guard = {
                "file": py_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bcommit_core\(",
                    "allowed_jump_patterns": [],
                },
                "description": "zero false positive in python strings/comments",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(py_file, py_guard), quiet=True)
            self.assertEqual(errs, [])

            # TypeScript comments (//, /* ... */) + single/double/template backtick strings
            ts_file = "src/strings_and_comments.ts"
            _write_text(
                os.path.join(tmp, ts_file),
                "export function processEntities(): void {\n"
                "  // next return continue break\n"
                "  /* throw new Error('block comment')\n"
                "     return; */\n"
                '  const a = "do not return early";\n'
                "  const b = 'next if skipped';\n"
                "  const c = `multiline\n"
                "    throw continue break return\n"
                "  `;\n"
                "  commitCore(a, b, c);\n"
                "}\n",
            )
            ts_guard = {
                "file": ts_file,
                "scope": "processEntities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bcommitCore\(",
                    "allowed_jump_patterns": [],
                },
                "description": "zero false positive in ts strings/comments",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(ts_file, ts_guard, "processEntities"), quiet=True)
            self.assertEqual(errs, [])

            # Ruby comments + strings
            rb_file = "src/strings_and_comments.rb"
            _write_text(
                os.path.join(tmp, rb_file),
                "def process_entities(items)\n"
                "  # return next break\n"
                "=begin\n"
                "  return if false\n"
                "=end\n"
                '  a = "do not return early"\n'
                "  b = 'next if area < 16.0'\n"
                "  commit_core(a, b)\n"
                "end\n",
            )
            rb_guard = {
                "file": rb_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bcommit_core\(",
                    "allowed_jump_patterns": [],
                },
                "description": "zero false positive in ruby strings/comments",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(rb_file, rb_guard), quiet=True)
            self.assertEqual(errs, [])

    def test_5_no_scope_full_file_mode_and_reason_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/script.py"
            _write_text(
                os.path.join(tmp, rel_file),
                "def process_entities(x):\n"
                "    if x < 0:\n"
                "        raise ValueError('neg')\n"
                "    run_anchor(x)\n",
            )
            guard = {
                "file": rel_file,
                "anti_short_circuit": {
                    "anchor_pattern": r"\brun_anchor\(",
                    "allowed_jump_patterns": [],
                },
                "reason": "must reach run_anchor without unapproved raises",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("L3", errs[0])
            self.assertIn("must reach run_anchor without unapproved raises", errs[0])

            # Passing case without scope
            _write_text(
                os.path.join(tmp, rel_file),
                "def process_entities(x):\n"
                "    val = abs(x)\n"
                "    run_anchor(val)\n"
                "    return val\n",  # jump AFTER anchor must be ignored
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(errs, [])

    def test_6_max_jumps_before_boundary_and_overflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/jumps.py"
            guard = {
                "file": rel_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bmain_work\(",
                    "max_jumps_before": 1,
                },
                "description": "at most 1 jump before main_work",
            }

            # 1 jump == max_jumps_before -> PASS
            _write_text(
                os.path.join(tmp, rel_file),
                "def process_entities(a, b):\n"
                "    if a is None:\n"
                "        return\n"
                "    main_work(a, b)\n",
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(errs, [])

            # 2 jumps > max_jumps_before -> FAIL
            _write_text(
                os.path.join(tmp, rel_file),
                "def process_entities(a, b):\n"
                "    if a is None:\n"
                "        return\n"
                "    if b is None:\n"
                "        return\n"
                "    main_work(a, b)\n",
            )
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("max_jumps_before=1", errs[0])
            self.assertIn("2", errs[0])

    def test_7_missing_anchor_pattern_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/no_anchor.py"
            _write_text(
                os.path.join(tmp, rel_file),
                "def process_entities():\n"
                "    # commit_core() inside comment does not count\n"
                '    s = "commit_core()"\n'
                "    return s\n",
            )
            guard = {
                "file": rel_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bcommit_core\(",
                    "allowed_jump_patterns": [],
                },
                "description": "anchor must exist in real code",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("anti_short_circuit", errs[0])
            self.assertIn("anchor_pattern", errs[0])

    def test_8_invalid_schema_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/valid.py"
            _write_text(os.path.join(tmp, rel_file), "def process_entities():\n    pass\n")

            bad_configs = [
                # Missing anchor_pattern
                {"allowed_jump_patterns": []},
                # Empty dict
                {},
                # Unknown subkey
                {"anchor_pattern": r"pass", "unknown_opt": 1},
                # Invalid regex in anchor_pattern
                {"anchor_pattern": r"[unclosed"},
                # Invalid regex in jump_pattern
                {"anchor_pattern": r"pass", "jump_pattern": r"(unclosed"},
                # max_jumps_before = -1
                {"anchor_pattern": r"pass", "max_jumps_before": -1},
                # max_jumps_before = True (bool)
                {"anchor_pattern": r"pass", "max_jumps_before": True},
                # allowed_jump_patterns with non-str element
                {"anchor_pattern": r"pass", "allowed_jump_patterns": [123]},
                # allowed_jump_patterns not a list
                {"anchor_pattern": r"pass", "allowed_jump_patterns": r"return"},
                # allowed_jump_patterns invalid regex
                {"anchor_pattern": r"pass", "allowed_jump_patterns": [r"[bad"]},
            ]

            for bad_asc in bad_configs:
                guard = {
                    "file": rel_file,
                    "scope": "process_entities",
                    "anti_short_circuit": bad_asc,
                    "reason": f"bad schema {bad_asc!r}",
                }
                errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
                self.assertGreaterEqual(len(errs), 1, f"Expected error for {bad_asc!r}")

    def test_9_adjacent_whitelisted_jump_does_not_leak_to_next_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel_file = "src/adjacent.rb"
            _write_text(
                os.path.join(tmp, rel_file),
                "def process_entities(entities)\n"
                "  return if entities.nil?\n"
                "  next if area < 16.0\n"
                "  emit_geometry(entities)\n"
                "end\n",
            )
            guard = {
                "file": rel_file,
                "scope": "process_entities",
                "anti_short_circuit": {
                    "anchor_pattern": r"\bemit_geometry\b",
                    "allowed_jump_patterns": [r"return\s+if\s+entities\.nil\?"],
                },
                "description": "adjacent line overlap isolation",
            }
            errs, _, _ = na.validate_graph(tmp, _make_graph(rel_file, guard), quiet=True)
            self.assertEqual(len(errs), 1)
            self.assertIn("L3", errs[0])
            self.assertIn("next if area < 16.0", errs[0])

    def test_guard_debt_recognizes_anti_short_circuit_as_anti_bypass(self) -> None:
        guard = {
            "file": "src/a.py",
            "scope": "fn",
            "anti_short_circuit": {"anchor_pattern": r"go\(", "allowed_jump_patterns": []},
            "reason": "no early return",
        }
        self.assertTrue(na._guard_is_anti_bypass(guard))
        self.assertTrue(na._guard_has_negative(guard))


if __name__ == "__main__":
    unittest.main()
