#!/usr/bin/env python3
"""Unit tests for Stage 2A-2: FileAnalysisCache, O(1) anchor matching & preflight cache sharing."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from unittest import mock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import neuron_audit as na  # noqa: E402


def _write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


class TestFileAnalysisCacheAndPerf(unittest.TestCase):
    def test_cache_hit_counts_and_lazy_span_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scoped_src = (
                "# header comment\n"
                "def guard_gate(flag):\n"
                "    if not flag:\n"
                "        return False\n"
                "    ensure_ready()\n"
                "    run_kernel(flag)\n"
                "    return True\n"
                "\n"
                "def helper_fn():\n"
                "    return guard_gate(True)\n"
            )
            unscoped_src = (
                "# plain module without any scoped guard\n"
                "CONST_FLAG = 42\n"
                "def plain_worker():\n"
                "    return CONST_FLAG\n"
            )
            _write_text(os.path.join(tmp, "src", "scoped_mod.py"), scoped_src)
            _write_text(os.path.join(tmp, "src", "unscoped_mod.py"), unscoped_src)

            data = {
                "version": "3.0.14",
                "neurons": {
                    "NEURON_SCOPED": {
                        "name": "Scoped Neuron",
                        "source_files": ["src/scoped_mod.py", "src\\scoped_mod.py"],
                        "anchor_symbols": ["guard_gate", "helper_fn", "ensure_ready"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "Scoped Checks",
                                "associated_rules": ["Rule 1"],
                                "invariants": ["Scoped checks reuse cache"],
                                "code_guards": [
                                    {
                                        "file": "src/scoped_mod.py",
                                        "scope": "guard_gate",
                                        "pattern": r"run_kernel",
                                        "description": "must call run_kernel",
                                    },
                                    {
                                        "file": "src\\scoped_mod.py",
                                        "scope": "guard_gate",
                                        "must_be_guarded_by": {
                                            "target_pattern": r"run_kernel",
                                            "guard_pattern": r"ensure_ready",
                                            "before_lines": 3,
                                            "after_lines": 0,
                                        },
                                        "description": "run_kernel guarded by ensure_ready",
                                    },
                                    {
                                        "file": "src/scoped_mod.py",
                                        "scope": "guard_gate",
                                        "anti_short_circuit": {
                                            "anchor_pattern": r"ensure_ready\(",
                                            "allowed_jump_patterns": [r"if not flag:\n\s*return False"],
                                        },
                                        "description": "anti short circuit before ensure_ready",
                                    },
                                    {
                                        "file": "src/scoped_mod.py",
                                        "scope": "helper_fn",
                                        "pattern": r"guard_gate",
                                        "description": "helper delegates to guard_gate",
                                    },
                                ],
                            }
                        ],
                    },
                    "NEURON_UNSCOPED": {
                        "name": "Unscoped Neuron",
                        "source_files": ["src/unscoped_mod.py"],
                        "anchor_symbols": ["CONST_FLAG", "plain_worker"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "Unscoped Checks",
                                "associated_rules": ["Rule 2"],
                                "invariants": ["No parse_code_symbols for unscoped files"],
                                "code_guards": [
                                    {
                                        "file": "src/unscoped_mod.py",
                                        "pattern": r"CONST_FLAG\s*=\s*42",
                                        "forbidden_pattern": r"eval\(",
                                        "description": "unscoped check",
                                    },
                                    {
                                        "file": "src\\unscoped_mod.py",
                                        "pattern": r"plain_worker",
                                        "description": "mixed slash reuse",
                                    },
                                ],
                            }
                        ],
                    },
                },
            }

            read_counts: Counter = Counter()
            strip_counts: Counter = Counter()
            parse_counts: Counter = Counter()
            mask_counts: Counter = Counter()

            orig_read = na.read_repo_file
            orig_strip = na.strip_comment_lines
            orig_parse = na.parse_code_symbols
            orig_mask = na._mask_string_literals_preserve_lines

            def spy_read(project_root: str, rel_path: str, staged: bool = False):
                read_counts[rel_path.replace("\\", "/")] += 1
                return orig_read(project_root, rel_path, staged=staged)

            def spy_strip(content: str, ext: str = ""):
                tag = "scoped" if "guard_gate" in content else "unscoped"
                strip_counts[tag] += 1
                return orig_strip(content, ext=ext)

            def spy_parse(content: str, ext: str = "", prestripped_active=None):
                tag = "scoped" if "guard_gate" in content else "unscoped"
                parse_counts[tag] += 1
                return orig_parse(content, ext=ext, prestripped_active=prestripped_active)

            def spy_mask(content: str, ext: str = ""):
                tag = "scoped" if "guard_gate" in content else "unscoped"
                mask_counts[tag] += 1
                return orig_mask(content, ext=ext)

            with (
                mock.patch.object(na, "read_repo_file", side_effect=spy_read),
                mock.patch.object(na, "strip_comment_lines", side_effect=spy_strip),
                mock.patch.object(na, "parse_code_symbols", side_effect=spy_parse),
                mock.patch.object(na, "_mask_string_literals_preserve_lines", side_effect=spy_mask),
            ):
                cache = na.FileAnalysisCache(tmp)
                errors, warnings, guard_count = na.validate_graph(
                    tmp, data, quiet=True, exit_on_error=False, file_cache=cache
                )
                self.assertEqual(errors, [])
                self.assertEqual(warnings, [])
                self.assertEqual(guard_count, 6)

                # Re-query with mixed path separators; cache must absorb all calls.
                self.assertIsNotNone(cache.get_raw("src\\scoped_mod.py"))
                self.assertIsNotNone(cache.get_active("src\\scoped_mod.py"))
                self.assertTrue(cache.get_spans("src\\scoped_mod.py"))
                self.assertTrue(cache.get_scope_text("src\\scoped_mod.py", "guard_gate"))
                self.assertTrue(cache.get_masked_info("src\\scoped_mod.py")[0])

                # Missing file None caching prevents duplicate disk reads.
                self.assertIsNone(cache.get_raw("src/missing.py"))
                self.assertIsNone(cache.get_raw("src\\missing.py"))
                self.assertIsNone(cache.get_active("src/missing.py"))

                # Regex cache isolates flags and returns cached Pattern instances.
                r1 = cache.compile_regex(r"foo", na.re.MULTILINE)
                r2 = cache.compile_regex(r"foo", na.re.MULTILINE)
                r3 = cache.compile_regex(r"foo", 0)
                self.assertIs(r1, r2)
                self.assertIsNot(r1, r3)

            self.assertEqual(read_counts["src/scoped_mod.py"], 1)
            self.assertEqual(read_counts["src/unscoped_mod.py"], 1)
            self.assertEqual(read_counts["src/missing.py"], 1)
            self.assertEqual(strip_counts["scoped"], 1)
            self.assertEqual(strip_counts["unscoped"], 1)
            self.assertEqual(parse_counts["scoped"], 1)
            self.assertEqual(parse_counts["unscoped"], 0)
            self.assertEqual(mask_counts["scoped"], 1)
            self.assertEqual(mask_counts["unscoped"], 0)

    def test_semantic_equivalence_multiline_comments_and_html_script(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            py_src = (
                'def alpha():\n'
                '    """triple docstring spanning lines\n'
                '    def fake_inside_doc():\n'
                '        pass\n'
                '    """\n'
                '    return 1\n'
                '\n'
                'class Worker:\n'
                '    def beta(self):\n'
                '        return alpha()\n'
            )
            js_src = (
                '/* multiline block comment\n'
                'function fakeJs() {\n'
                '  return 0;\n'
                '}\n'
                '*/\n'
                'function realJs(x) {\n'
                '  /* inline */ return x + 1;\n'
                '}\n'
                'class Engine {\n'
                '  runStep() { return realJs(2); }\n'
                '}\n'
            )
            rb_src = (
                '=begin\n'
                'def fake_rb\n'
                '  42\n'
                'end\n'
                '=end\n'
                'module Core\n'
                '  class Service\n'
                '    def valid?(v)\n'
                '      !v.nil?\n'
                '    end\n'
                '  end\n'
                'end\n'
            )
            html_src = (
                '<html>\n'
                '<!-- function fakeHtmlComment() {} -->\n'
                '<body>\n'
                '<script>\n'
                '/* function fakeInsideScript() {} */\n'
                'function renderDashboard(el) {\n'
                '  return el ? 1 : 0;\n'
                '}\n'
                '</script>\n'
                '</body>\n'
                '</html>\n'
            )
            files = {
                "a.py": (py_src, ["alpha", "Worker.beta", "beta", "fake_inside_doc"]),
                "b.js": (js_src, ["realJs", "Engine.runStep", "runStep", "fakeJs"]),
                "c.rb": (rb_src, ["valid?", "Service#valid?", "Core::Service#valid?", "fake_rb"]),
                "d.html": (html_src, ["renderDashboard", "fakeHtmlComment", "fakeInsideScript"]),
            }
            for rel, (content, _) in files.items():
                _write_text(os.path.join(tmp, rel), content)

            cache = na.FileAnalysisCache(tmp)
            for rel, (content, scopes) in files.items():
                _, ext = os.path.splitext(rel)
                expected_spans = na.parse_code_symbols(content, ext=ext)
                actual_spans = cache.get_spans(rel)
                self.assertEqual(actual_spans, expected_spans, msg=f"spans mismatch for {rel}")

                expected_active = na.strip_comment_lines(content, ext=ext)
                self.assertEqual(cache.get_active(rel), expected_active)

                for sc in scopes:
                    exp_matched = na._match_scope_spans(expected_spans, sc)
                    act_matched = cache.match_scope_spans(rel, sc)
                    self.assertEqual(act_matched, exp_matched, msg=f"match_scope_spans mismatch {rel}:{sc}")

                    exp_text = "\n\n".join(
                        na.extract_scope_blocks(
                            expected_active, sc, ext=ext, preparsed_spans=expected_spans
                        )
                    )
                    act_text = cache.get_scope_text(rel, sc)
                    self.assertEqual(act_text, exp_text, msg=f"scope_text mismatch {rel}:{sc}")

    def test_anti_short_circuit_trailing_blank_lines_alignment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Trailing blank lines + string literal containing "return" + real unauthorized jump
            src = (
                "def pipeline(x):\n"
                '    msg = "return early in string"\n'
                "    if x < 0:\n"
                "        return -1\n"
                "    commit_anchor(x)\n"
                "    return x\n"
                "\n"
                "\n"
                "\n"
            )
            _write_text(os.path.join(tmp, "mod.py"), src)
            data = {
                "version": "3.0.14",
                "neurons": {
                    "NEURON_ASC": {
                        "name": "ASC Alignment",
                        "source_files": ["mod.py"],
                        "anchor_symbols": ["pipeline"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "ASC",
                                "associated_rules": ["Rule 21"],
                                "invariants": ["No early jump before commit_anchor"],
                                "code_guards": [
                                    {
                                        "file": "mod.py",
                                        "scope": "pipeline",
                                        "anti_short_circuit": {
                                            "anchor_pattern": r"commit_anchor\(",
                                            "allowed_jump_patterns": [],
                                        },
                                        "description": "strict asc",
                                    }
                                ],
                            }
                        ],
                    }
                },
            }
            cache = na.FileAnalysisCache(tmp)
            errors, warnings, _ = na.validate_graph(
                tmp, data, quiet=True, exit_on_error=False, file_cache=cache
            )
            self.assertEqual(warnings, [])
            self.assertEqual(len(errors), 1)
            self.assertIn("mod.py`:L4", errors[0])
            raw_lines = cache.get_raw_lines("mod.py")
            _, scan_lines = cache.get_masked_info("mod.py")
            self.assertGreaterEqual(len(scan_lines), len(raw_lines))

    def test_anchor_boundary_fast_equivalence_matrix(self) -> None:
        cases = [
            ("a!=foo", "foo", True),
            ("foo:bar", "foo", True),
            ("Foo::bar", "bar", False),
            ("Foo::bar", "Foo", True),
            ("def method?(x)\nend", "method?", True),
            ("self.foo()", "foo", True),
            ("bar_baz = 1", "bar", False),
            ("my_bar = 1", "bar", False),
            ("bar? = 1", "bar", False),
            ("bar!()", "bar", False),
            ("bar=1", "bar", False),
            ("@bar = 1", "bar", False),
            ("$bar = 1", "bar", False),
            ("a=a=a", "a=a", True),
            ("foo_bar; a!=foo", "foo", True),
            ("foo_bar; foo:baz", "foo", True),
            ("prefix_save!()", "save!", False),
            ("obj.save!()", "save!", True),
        ]
        for text, bare, expected in cases:
            regex_hit = bool(na.compile_symbol_boundary_regex(bare).search(text))
            self.assertEqual(regex_hit, expected, msg=f"regex baseline check failed for ({text!r}, {bare!r})")

            fast_hit = na._match_symbol_boundary_fast(text, bare)
            self.assertEqual(fast_hit, regex_hit, msg=f"fast boundary mismatch for ({text!r}, {bare!r})")

            tokens = set(na._ANCHOR_TOKEN_RE.findall(text))
            two_stage_hit = (bare in tokens) or na._match_symbol_boundary_fast(text, bare)
            self.assertEqual(two_stage_hit, regex_hit, msg=f"two-stage mismatch for ({text!r}, {bare!r})")
            if bare in tokens:
                self.assertTrue(regex_hit, msg=f"Pass 1 false positive on ({text!r}, {bare!r})")

        # Verify validate_graph keeps verbatim `sym in act_txt` fallback (e.g. qualified Foo::bar)
        with tempfile.TemporaryDirectory() as tmp:
            _write_text(
                os.path.join(tmp, "sample.rb"),
                "module Foo\n  def self.run\n    Foo::bar\n    a!=foo\n  end\nend\n",
            )
            data = {
                "version": "3.0.14",
                "neurons": {
                    "NEURON_SYM": {
                        "name": "Symbol Equivalence",
                        "source_files": ["sample.rb"],
                        "anchor_symbols": ["Foo::bar", "foo", "totally_absent_sym"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "Sym",
                                "associated_rules": ["Rule 1"],
                                "invariants": ["Check"],
                                "code_guards": [
                                    {"file": "sample.rb", "pattern": r"Foo::bar", "description": "exists"}
                                ],
                            }
                        ],
                    }
                },
            }
            errors, warnings, _ = na.validate_graph(tmp, data, quiet=True, exit_on_error=False)
            self.assertEqual(errors, [])
            self.assertEqual(len(warnings), 1)
            self.assertIn("totally_absent_sym", warnings[0])

    def test_cmd_preflight_reuses_file_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = (
                "def critical_entry(x):\n"
                "    return x + 1\n"
            )
            _write_text(os.path.join(tmp, "src", "app.py"), src)
            data = {
                "version": "3.0.14",
                "neurons": {
                    "NEURON_APP": {
                        "name": "App Core",
                        "source_files": ["src/app.py"],
                        "anchor_symbols": ["critical_entry"],
                        "synaptic_links": [
                            {
                                "domain_archetype": "App",
                                "associated_rules": ["Rule 1"],
                                "invariants": ["Keep + 1"],
                                "code_guards": [
                                    {
                                        "file": "src/app.py",
                                        "scope": "critical_entry",
                                        "pattern": r"return x \+ 1",
                                        "description": "return x + 1",
                                    }
                                ],
                            }
                        ],
                    }
                },
            }

            fake_diff = (
                "diff --git a/src/app.py b/src/app.py\n"
                "--- a/src/app.py\n"
                "+++ b/src/app.py\n"
                "@@ -2,1 +2,1 @@\n"
                "+    return x + 1\n"
            )
            fake_status = " M src/app.py\n"

            def fake_subprocess_run(cmd, *args, **kwargs):
                if "diff" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, stdout=fake_diff, stderr="")
                return subprocess.CompletedProcess(cmd, 0, stdout=fake_status, stderr="")

            read_counts: Counter = Counter()
            strip_counts = 0
            parse_counts = 0
            orig_read = na.read_repo_file
            orig_strip = na.strip_comment_lines
            orig_parse = na.parse_code_symbols

            def spy_read(project_root: str, rel_path: str, staged: bool = False):
                read_counts[rel_path.replace("\\", "/")] += 1
                return orig_read(project_root, rel_path, staged=staged)

            def spy_strip(content: str, ext: str = ""):
                nonlocal strip_counts
                strip_counts += 1
                return orig_strip(content, ext=ext)

            def spy_parse(content: str, ext: str = "", prestripped_active=None):
                nonlocal parse_counts
                parse_counts += 1
                return orig_parse(content, ext=ext, prestripped_active=prestripped_active)

            with (
                mock.patch.object(na.subprocess, "run", side_effect=fake_subprocess_run),
                mock.patch.object(na, "read_repo_file", side_effect=spy_read),
                mock.patch.object(na, "strip_comment_lines", side_effect=spy_strip),
                mock.patch.object(na, "parse_code_symbols", side_effect=spy_parse),
            ):
                rc = na.cmd_preflight(tmp, data, staged=False, exit_on_error=False)

            self.assertEqual(rc, 0)
            self.assertEqual(read_counts["src/app.py"], 1)
            self.assertEqual(strip_counts, 1)
            self.assertEqual(parse_counts, 1)

    def test_mirror_byte_identical_and_lf_only(self) -> None:
        src_path = os.path.join(REPO_ROOT, "tools", "neuron_audit.py")
        mirror_path = os.path.join(
            REPO_ROOT,
            "installer",
            "payload",
            "skills",
            "three-tier-memory",
            "scripts",
            "neuron_audit.py",
        )
        with open(src_path, "rb") as f:
            src_bytes = f.read()
        with open(mirror_path, "rb") as f:
            mirror_bytes = f.read()
        self.assertEqual(src_bytes, mirror_bytes)
        self.assertNotIn(b"\r\n", src_bytes)


if __name__ == "__main__":
    unittest.main()
