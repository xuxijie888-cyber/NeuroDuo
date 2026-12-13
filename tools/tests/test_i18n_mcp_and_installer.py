#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for Stage 1 i18n upgrades:
  1. tools/neural_mcp_server.py (7 MCP tools & parameter bilingual descriptions + LF mirror parity)
  2. installer/install.py (--lang {auto,en,zh}, locale auto-detection, bilingual --help, EN/ZH CLI outputs)
"""

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import neural_mcp_server  # noqa: E402

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ASCII_WORD_RE = re.compile(r"[A-Za-z]{3,}")


def _load_installer_module():
    install_py = REPO_ROOT / "installer" / "install.py"
    spec = importlib.util.spec_from_file_location("ttm_installer_i18n_test", str(install_py))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestNeuralMcpServerI18n(unittest.TestCase):
    def _assert_bilingual_description(self, desc: str, label: str) -> None:
        self.assertIsInstance(desc, str, f"{label}: description must be str")
        self.assertIn(" | ", desc, f"{label}: missing ' | ' bilingual separator: {desc!r}")
        en_part, zh_part = desc.split(" | ", 1)
        self.assertTrue(
            ASCII_WORD_RE.search(en_part),
            f"{label}: English prefix missing ASCII words: {en_part!r}",
        )
        self.assertFalse(
            CJK_RE.search(en_part),
            f"{label}: English prefix must precede Chinese without CJK chars: {en_part!r}",
        )
        self.assertTrue(
            CJK_RE.search(zh_part),
            f"{label}: Chinese suffix missing CJK chars: {zh_part!r}",
        )

    def test_mcp_7_tools_and_all_parameters_are_bilingual(self) -> None:
        neutral_root = "/workspace/demo-project"
        tools = neural_mcp_server.build_tools_schema(neutral_root)
        expected_names = {
            "neural_wakeup",
            "slice_rules",
            "locate_symbols",
            "right_brain_memorize",
            "right_brain_recall",
            "right_brain_federation",
            "memory_seal",
        }
        self.assertEqual(len(tools), 7)
        self.assertEqual({t["name"] for t in tools}, expected_names)

        # Also validate tools/list JSON-RPC response structure
        resp = neural_mcp_server.handle_request(
            {"jsonrpc": "2.0", "id": 42, "method": "tools/list", "params": {}},
            neutral_root,
        )
        self.assertIsNotNone(resp)
        self.assertEqual(len(resp["result"]["tools"]), 7)

        checked_count = 0
        for tool in tools:
            tname = tool["name"]
            self._assert_bilingual_description(tool["description"], f"tool:{tname}")
            checked_count += 1
            props = tool.get("inputSchema", {}).get("properties", {})
            self.assertTrue(props, f"tool:{tname} must define properties")
            for pname, pschema in props.items():
                self._assert_bilingual_description(
                    pschema["description"], f"tool:{tname}.prop:{pname}"
                )
                checked_count += 1
                if "anyOf" in pschema:
                    for idx, variant in enumerate(pschema["anyOf"]):
                        if "description" in variant:
                            self._assert_bilingual_description(
                                variant["description"],
                                f"tool:{tname}.prop:{pname}.anyOf[{idx}]",
                            )
                            checked_count += 1
                        for sub_name, sub_schema in variant.get("properties", {}).items():
                            self._assert_bilingual_description(
                                sub_schema["description"],
                                f"tool:{tname}.prop:{pname}.anyOf[{idx}].{sub_name}",
                            )
                            checked_count += 1

        # 7 tools + top-level props + memory_seal card nested props
        self.assertGreaterEqual(checked_count, 50)

    def test_mcp_mirror_byte_identical_pure_lf(self) -> None:
        src = REPO_ROOT / "tools" / "neural_mcp_server.py"
        dst = (
            REPO_ROOT
            / "installer"
            / "payload"
            / "skills"
            / "three-tier-memory"
            / "scripts"
            / "neural_mcp_server.py"
        )
        src_bytes = src.read_bytes()
        dst_bytes = dst.read_bytes()
        self.assertEqual(src_bytes, dst_bytes, "MCP server mirror must be byte-identical")
        self.assertNotIn(b"\r\n", src_bytes, "tools/neural_mcp_server.py must use pure LF")
        self.assertNotIn(b"\r\n", dst_bytes, "payload mirror neural_mcp_server.py must use pure LF")


class TestInstallerI18n(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.inst = _load_installer_module()
        cls.install_py = REPO_ROOT / "installer" / "install.py"

    def test_version_anchor_unchanged(self) -> None:
        self.assertEqual(self.inst.INSTALLER_VERSION, "v3.1.5")

    def test_detect_installer_lang_env_and_explicit_priority(self) -> None:
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("TTM_LANG", "LC_ALL", "LC_MESSAGES", "LANG")
        }

        with mock.patch.dict(os.environ, {**clean_env, "LANG": "en_US.UTF-8"}, clear=True):
            self.assertEqual(self.inst.detect_installer_lang("auto"), "en")
            self.assertEqual(self.inst.detect_installer_lang(None), "en")
            self.assertEqual(self.inst.detect_installer_lang("zh"), "zh")
            self.assertEqual(self.inst.detect_installer_lang("ZH"), "zh")

        with mock.patch.dict(os.environ, {**clean_env, "LANG": "zh_CN.UTF-8"}, clear=True):
            self.assertEqual(self.inst.detect_installer_lang("auto"), "zh")
            self.assertEqual(self.inst.detect_installer_lang(None), "zh")
            self.assertEqual(self.inst.detect_installer_lang("en"), "en")
            self.assertEqual(self.inst.detect_installer_lang("EN"), "en")

        with mock.patch.dict(
            os.environ,
            {**clean_env, "TTM_LANG": "en", "LANG": "zh_CN.UTF-8"},
            clear=True,
        ):
            self.assertEqual(self.inst.detect_installer_lang("auto"), "en")

        with mock.patch.dict(
            os.environ,
            {**clean_env, "LC_ALL": "zh_TW.UTF-8", "LANG": "en_US.UTF-8"},
            clear=True,
        ):
            self.assertEqual(self.inst.detect_installer_lang("auto"), "zh")

        with mock.patch.dict(
            os.environ,
            {**clean_env, "LC_MESSAGES": "en_GB.UTF-8", "LANG": "zh_CN.UTF-8"},
            clear=True,
        ):
            self.assertEqual(self.inst.detect_installer_lang("auto"), "en")

    def test_set_installer_lang_and_msg_helper(self) -> None:
        self.inst._set_installer_lang("en")
        self.assertEqual(self.inst._msg("中文", "English"), "English")
        self.inst._set_installer_lang("zh")
        self.assertEqual(self.inst._msg("中文", "English"), "中文")
        self.inst._set_installer_lang("en")

    def test_cli_help_bilingual_with_lang_option(self) -> None:
        res = subprocess.run(
            [sys.executable, "-B", str(self.install_py), "--help"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        out = re.sub(r"\s+", " ", res.stdout)
        self.assertIn("v3.1.5", out)
        self.assertIn("--lang", out)
        self.assertIn("{auto,en,zh}", out)
        self.assertIn("Universal Multi-Agent Installer", out)
        self.assertIn("跨平台一键多智能体安装器", out)
        self.assertIn("Output language:", out)
        self.assertIn("输出语言", out)

    def test_cli_sandbox_install_and_uninstall_en_zh_and_auto(self) -> None:
        base_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("TTM_LANG", "LC_ALL", "LC_MESSAGES", "LANG")
        }
        base_env["PYTHONDONTWRITEBYTECODE"] = "1"

        with tempfile.TemporaryDirectory(prefix="ttm_i18n_sandbox_") as tmpdir:
            # 1) Explicit --lang en install + uninstall
            res_en = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(self.install_py),
                    "--home",
                    tmpdir,
                    "--agents",
                    "claude",
                    "--yes",
                    "--no-context-monitor",
                    "--lang",
                    "en",
                ],
                env=base_env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            self.assertEqual(res_en.returncode, 0, res_en.stderr)
            self.assertIn("Install / Upgrade", res_en.stdout)
            self.assertIn("Targets: claude", res_en.stdout)
            self.assertIn("Done! Deployed version: v3.1.5", res_en.stdout)
            self.assertFalse(
                CJK_RE.search(res_en.stdout),
                f"--lang en install output must not contain CJK chars:\n{res_en.stdout}",
            )

            res_en_un = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(self.install_py),
                    "--home",
                    tmpdir,
                    "--agents",
                    "claude",
                    "--yes",
                    "--uninstall",
                    "--lang",
                    "en",
                ],
                env=base_env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            self.assertEqual(res_en_un.returncode, 0, res_en_un.stderr)
            self.assertIn("Uninstall", res_en_un.stdout)
            self.assertIn("Removed skill directory", res_en_un.stdout)
            self.assertIn("non-destructive uninstall complete", res_en_un.stdout)
            self.assertFalse(
                CJK_RE.search(res_en_un.stdout),
                f"--lang en uninstall output must not contain CJK chars:\n{res_en_un.stdout}",
            )

            # 2) Explicit --lang zh install
            res_zh = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(self.install_py),
                    "--home",
                    tmpdir,
                    "--agents",
                    "claude",
                    "--yes",
                    "--no-context-monitor",
                    "--lang",
                    "zh",
                ],
                env=base_env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            self.assertEqual(res_zh.returncode, 0, res_zh.stderr)
            self.assertIn("一键部署 (Install / Upgrade)", res_zh.stdout)
            self.assertIn("目标智能体: claude", res_zh.stdout)
            self.assertIn("操作全部完成！已部署版本: v3.1.5", res_zh.stdout)

            # 3) --lang auto with LANG=en_US.UTF-8 -> pure English output
            env_en = dict(base_env)
            env_en["LANG"] = "en_US.UTF-8"
            res_auto_en = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(self.install_py),
                    "--home",
                    tmpdir,
                    "--agents",
                    "claude",
                    "--yes",
                    "--no-context-monitor",
                    "--lang",
                    "auto",
                ],
                env=env_en,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            self.assertEqual(res_auto_en.returncode, 0, res_auto_en.stderr)
            self.assertIn("Done! Deployed version: v3.1.5", res_auto_en.stdout)
            self.assertFalse(
                CJK_RE.search(res_auto_en.stdout),
                f"--lang auto + LANG=en_US.UTF-8 must not contain CJK chars:\n{res_auto_en.stdout}",
            )

    def test_cli_invalid_agent_error_respects_lang_en(self) -> None:
        res = subprocess.run(
            [
                sys.executable,
                "-B",
                str(self.install_py),
                "--agents",
                "nonexistent_agent",
                "--yes",
                "--lang",
                "en",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
        self.assertEqual(res.returncode, 2)
        self.assertIn("Argument error:", res.stderr)
        self.assertIn("Unsupported --agents target", res.stderr)
        self.assertFalse(CJK_RE.search(res.stderr))


if __name__ == "__main__":
    unittest.main()
