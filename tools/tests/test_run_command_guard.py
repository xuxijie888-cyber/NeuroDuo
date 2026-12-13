#!/usr/bin/env python3
"""Unit tests for PreToolUse(run_command) Windows non-TTY stdin deadlock guard & 180s watchdog."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import unittest


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
HOOK_SCRIPT = os.path.join(TOOLS_DIR, "context_guard_hook.py")
PAYLOAD_HOOK_SCRIPT = os.path.join(
    REPO_ROOT,
    "installer",
    "payload",
    "skills",
    "three-tier-memory",
    "scripts",
    "context_guard_hook.py",
)

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import context_guard_hook as cgh  # noqa: E402


def _make_run_cmd_payload(cmd: str, **extra_args: object) -> dict:
    args = {"CommandLine": cmd, "WaitMsBeforeAsync": 5000}
    args.update(extra_args)
    return {
        "conversationId": "test-conv-run-cmd",
        "toolCall": {
            "name": "run_command",
            "args": args,
        },
    }


class TestRunCommandHangGuard(unittest.TestCase):
    """Covers all 9 acceptance scenarios for P0 Ticket #56."""

    def test_1_real_incident_rg_command_denied(self) -> None:
        cmd = 'rg -n -g *.rb "def .*rebuild_axis_grid_for_scale"'
        reason = cgh.inspect_run_command_for_hang_risk(cmd)
        self.assertIsNotNone(reason)
        self.assertIn("Select-String", reason or "")

        res = cgh.handle_run_command_pre_tool_use(_make_run_cmd_payload(cmd))
        self.assertEqual(res.get("decision"), "deny")
        self.assertTrue(res.get("reason"))

        # Direct handle_pre_tool_use dispatch compatibility
        res2 = cgh.handle_pre_tool_use(_make_run_cmd_payload(cmd), {"used_tokens": 0, "budget": 256_000})
        self.assertEqual(res2.get("decision"), "deny")

    def test_2_rg_variants_deny_and_safe_allow(self) -> None:
        for risky in (
            'rg.exe "foo"',
            r"C:\bin\rg.exe -n bar",
            r'& "C:\Program Files\ripgrep\rg.exe" -n bar',
            'FOO=1 rg -n "hello"',
            "rg -n -v foo",
        ):
            with self.subTest(risky=risky):
                res = cgh.handle_run_command_pre_tool_use(_make_run_cmd_payload(risky))
                self.assertEqual(res.get("decision"), "deny", f"Expected deny for: {risky}")

        for safe in (
            "rg -n foo < NUL",
            "rg -n foo <NUL",
            "rg -n foo < NUL:",
            "rg -n foo < /dev/null",
            "rg -n foo </dev/null",
            "rg -n foo 0<NUL",
            "rg --version",
            "rg -V",
            "rg --help",
            "rg -h",
            "rg --type-list",
            "echo x | rg x",
            "git status | rg py",
        ):
            with self.subTest(safe=safe):
                self.assertIsNone(cgh.inspect_run_command_for_hang_risk(safe), f"Unexpected deny for: {safe}")

    def test_3_grep_and_findstr_bare_vs_with_path(self) -> None:
        for risky in (
            'grep -rn "foo"',
            'grep -rn -e "foo"',
            'grep --include="*.py" -n "foo"',
            'grep --exclude-dir .git -rn "foo"',
            'grep -A 3 -B 2 "foo"',
            'grep -rn "foo" > out.txt',
            'egrep -n "foo|bar"',
            'fgrep "foo"',
            'findstr /s /n "foo"',
            'findstr /s /c:"hello world"',
            "findstr /g:patterns.txt",
        ):
            with self.subTest(risky=risky):
                self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk(risky), f"Expected deny for: {risky}")

        for safe in (
            'grep -n "foo" a.py',
            'grep -e "foo" a.py',
            'grep --color auto -n "foo" a.py',
            'grep -rn "foo" < /dev/null',
            "grep --version",
            "echo x | grep x",
            'findstr /n "foo" a.py',
            'findstr /c:"hello world" a.py',
            'findstr "/s" a.py',
            "findstr /?",
            "echo x | findstr x",
            'Select-String -Path "*.rb" -Pattern "rebuild"',
        ):
            with self.subTest(safe=safe):
                self.assertIsNone(cgh.inspect_run_command_for_hang_risk(safe), f"Unexpected deny for: {safe}")

    def test_4_interactive_blocking_commands(self) -> None:
        for risky in (
            "pause",
            "PAUSE",
            "echo done && pause",
            'Read-Host "enter"',
            '$ans = read-host "continue?"',
            "more a.txt",
            "more.com a.txt",
            "cmd /k dir",
            'cmd.exe /D /K "echo hi"',
        ):
            with self.subTest(risky=risky):
                self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk(risky), f"Expected deny for: {risky}")

        for safe in (
            "cmd /c echo ok",
            "cmd /c echo /k",
            "echo hi | more",
            "more a.txt < NUL",
        ):
            with self.subTest(safe=safe):
                self.assertIsNone(cgh.inspect_run_command_for_hang_risk(safe), f"Unexpected deny for: {safe}")

    def test_5_interactive_git_commit_vs_non_interactive(self) -> None:
        for risky in (
            "git commit",
            "git commit -a",
            "git commit --amend",
            "git -C repo commit",
            "git -c user.name=Bot commit -a",
            "git commit -t template.txt",
        ):
            with self.subTest(risky=risky):
                self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk(risky), f"Expected deny for: {risky}")

        for safe in (
            'git commit -m "ok"',
            'git commit -am "fix rg pause Read-Host"',
            'git commit --message="ok"',
            "git commit -F msg.txt",
            "git commit --file=msg.txt",
            "git commit --amend --no-edit",
            "git commit -C HEAD",
            "git commit --reuse-message=HEAD",
            "git commit --fixup=HEAD",
            "git commit --squash=HEAD",
            "git commit --dry-run",
            "git commit --help",
            "git commit -h",
            'git -C repo commit -m "ok"',
        ):
            with self.subTest(safe=safe):
                self.assertIsNone(cgh.inspect_run_command_for_hang_risk(safe), f"Unexpected deny for: {safe}")

    def test_6_chained_commands_and_quoted_keywords(self) -> None:
        self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk("cd src && rg -n foo"))
        self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk("echo start; findstr /s /n foo"))
        self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk("cd src & rg -n foo"))
        self.assertIsNotNone(cgh.inspect_run_command_for_hang_risk("(cd src && rg -n foo)"))

        self.assertIsNone(cgh.inspect_run_command_for_hang_risk("python -c \"print('rg pause more')\""))
        self.assertIsNone(cgh.inspect_run_command_for_hang_risk('echo "rg -n foo && pause | Read-Host"'))
        self.assertIsNone(cgh.inspect_run_command_for_hang_risk('git commit -m "fix rg pause more cmd /k"'))

    def test_7_watchdog_timeout_overwrite(self) -> None:
        # Missing timeout -> inject 180s
        res_default = cgh.handle_run_command_pre_tool_use(_make_run_cmd_payload("echo hello"))
        self.assertEqual(
            res_default,
            {"decision": "allow", "overwrite": {"NotificationTimeoutSeconds": 180}},
        )

        # Non-positive timeout -> inject 180s
        res_zero = cgh.handle_run_command_pre_tool_use(
            _make_run_cmd_payload("echo hello", NotificationTimeoutSeconds=0)
        )
        self.assertEqual(
            res_zero,
            {"decision": "allow", "overwrite": {"NotificationTimeoutSeconds": 180}},
        )

        # Explicit positive timeout -> preserve user choice (explicit allow, no overwrite)
        res_explicit = cgh.handle_run_command_pre_tool_use(
            _make_run_cmd_payload("echo hello", NotificationTimeoutSeconds=60)
        )
        self.assertEqual(res_explicit, {"decision": "allow"})

        # Daemon process -> never inject timeout (explicit allow, no overwrite)
        res_daemon = cgh.handle_run_command_pre_tool_use(
            _make_run_cmd_payload("npm run dev", IsDaemon=True)
        )
        self.assertEqual(res_daemon, {"decision": "allow"})

        # Daemon with risky rg -> STILL denied!
        res_daemon_risky = cgh.handle_run_command_pre_tool_use(
            _make_run_cmd_payload('rg -n "foo"', IsDaemon=True)
        )
        self.assertEqual(res_daemon_risky.get("decision"), "deny")

    def test_8_subagent_cli_subprocess_fast_path(self) -> None:
        env = os.environ.copy()
        env["TTM_CONV_DB_DIR"] = os.path.join(REPO_ROOT, ".nonexistent_conv_db_dir")

        # 8a: Subagent risky rg -> denied in <500ms without DB
        rg_payload = {
            "conversationId": "subagent-missing-db-1",
            "is_subagent": True,
            "toolCall": {
                "name": "run_command",
                "args": {
                    "CommandLine": 'rg -n -g *.rb "def .*rebuild_axis_grid_for_scale"',
                    "WaitMsBeforeAsync": 5000,
                },
            },
        }
        t0 = time.monotonic()
        proc_rg = subprocess.run(
            [sys.executable, "-B", HOOK_SCRIPT, "--event", "PreToolUse"],
            input=json.dumps(rg_payload),
            env=env,
            timeout=10,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        elapsed_rg_ms = (time.monotonic() - t0) * 1000.0
        self.assertEqual(proc_rg.returncode, 0, proc_rg.stderr)
        out_rg = json.loads(proc_rg.stdout.strip())
        self.assertEqual(out_rg.get("decision"), "deny")
        self.assertLess(elapsed_rg_ms, 500.0, f"Zero-DB fast path too slow: {elapsed_rg_ms:.1f}ms")

        # 8b: Subagent normal command -> injects 180s in <500ms without DB
        ok_payload = {
            "conversationId": "subagent-missing-db-2",
            "is_subagent": True,
            "toolCall": {
                "name": "run_command",
                "args": {
                    "CommandLine": "python -V",
                    "WaitMsBeforeAsync": 5000,
                },
            },
        }
        t1 = time.monotonic()
        proc_ok = subprocess.run(
            [sys.executable, "-B", HOOK_SCRIPT, "--event", "PreToolUse"],
            input=json.dumps(ok_payload),
            env=env,
            timeout=10,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        elapsed_ok_ms = (time.monotonic() - t1) * 1000.0
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)
        out_ok = json.loads(proc_ok.stdout.strip())
        self.assertEqual(out_ok, {"decision": "allow", "overwrite": {"NotificationTimeoutSeconds": 180}})
        self.assertLess(elapsed_ok_ms, 500.0, f"Zero-DB fast path too slow: {elapsed_ok_ms:.1f}ms")

    def test_9_strict_fail_open_on_malformed_inputs(self) -> None:
        bad_inputs = [
            "{not valid json",
            "",
            "{}",
            "[]",
            json.dumps({"toolCall": "not-a-dict"}),
            json.dumps({"toolCall": {"name": "run_command", "args": "not-a-dict"}}),
            json.dumps({"toolCall": {"name": "run_command", "args": ["bad"]}}),
            json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": 12345}}}),
        ]
        for raw in bad_inputs:
            with self.subTest(raw=raw):
                proc = subprocess.run(
                    [sys.executable, "-B", HOOK_SCRIPT, "--event", "PreToolUse"],
                    input=raw,
                    timeout=10,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(json.loads(proc.stdout.strip()), {"decision": "allow"})

    def test_payload_hook_byte_sync(self) -> None:
        with open(HOOK_SCRIPT, "rb") as f1, open(PAYLOAD_HOOK_SCRIPT, "rb") as f2:
            self.assertEqual(
                f1.read(),
                f2.read(),
                "tools/context_guard_hook.py and installer payload copy must be byte-identical",
            )


if __name__ == "__main__":
    unittest.main()
