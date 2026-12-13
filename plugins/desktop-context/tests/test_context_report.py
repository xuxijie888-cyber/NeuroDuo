"""End-to-end tests for the panel's parser (sidecars/context/context_report.py) on synthetic conversation databases.

Run with: python -m unittest discover tests
"""

import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent.parent / "sidecars" / "context" / "context_report.py"

spec = importlib.util.spec_from_file_location("context_report", SCRIPT)
context_report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(context_report)

# --- protobuf encoding -------------------------------------------------------


def varint(n: int) -> bytes:
    n &= 0xFFFFFFFFFFFFFFFF
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out += bytes([b | 0x80])
        else:
            return out + bytes([b])


def f(fn: int, val) -> bytes:
    if isinstance(val, int):
        return varint(fn << 3) + varint(val)
    if isinstance(val, str):
        val = val.encode()
    return varint(fn << 3 | 2) + varint(len(val)) + val


def m(*parts: bytes) -> bytes:
    return b"".join(parts)


# --- database builder --------------------------------------------------------


class ConversationDB:
    def __init__(self, path: Path):
        self.conn = sqlite3.connect(path)
        self.conn.execute(
            "CREATE TABLE steps (idx integer, step_type integer NOT NULL DEFAULT 0, status integer NOT NULL DEFAULT 0, "
            "has_subtrajectory numeric NOT NULL DEFAULT false, metadata blob, error_details blob, permissions blob, "
            "task_details blob, render_info blob, step_payload blob, step_format integer NOT NULL DEFAULT 0, PRIMARY KEY (idx))"
        )
        self.conn.execute("CREATE TABLE gen_metadata (idx integer, data blob, size integer NOT NULL DEFAULT 0, PRIMARY KEY (idx))")
        self.n = 0

    def step(self, step_type: int, metadata: bytes = b"", payload_field: int | None = None, payload: bytes = b"", status: int = 3):
        pb = m(f(1, step_type), f(4, status), f(5, metadata), f(payload_field, payload) if payload_field else b"")
        self.conn.execute(
            "INSERT INTO steps (idx, step_type, status, metadata, step_payload) VALUES (?, ?, ?, ?, ?)",
            (self.n, step_type, status, metadata, pb),
        )
        self.n += 1

    def generation(self, groups: list[bytes], max_context: int = 1_000_000, usage: bytes = b"", checkpoint_index: int = -1,
                   model: str = "test-model", display_name: str = "Test Model"):
        cwm = m(f(1, 0), f(3, m(*[f(1, g) for g in groups])), f(4, max_context))
        chat = m(f(4, usage), f(9, m(f(2, checkpoint_index), f(10, cwm))), f(21, display_name) if display_name else b"")
        data = m(f(1, chat), f(3, f(28, model)))
        self.conn.execute("INSERT INTO gen_metadata (idx, data) VALUES ((SELECT COUNT(*) FROM gen_metadata), ?)", (data,))

    def close(self):
        if self.conn is not None:
            self.conn.commit()
            self.conn.close()
            self.conn = None


def group(token_type: int, tokens: int, *children: tuple[str, int], name: str = "group") -> bytes:
    return m(f(1, name), f(2, token_type), f(4, tokens), *[f(5, m(f(1, n), f(3, t))) for n, t in children])


def user_input(text: str) -> bytes:
    return f(2, text)


def planner(text: str) -> bytes:
    return f(1, text)


def usage(input_tokens: int = 0, output: int = 0, cache_read: int = 0) -> bytes:
    return m(f(2, input_tokens), f(3, output), f(5, cache_read))


def tool_call(args: str) -> bytes:
    return f(4, m(f(2, "tool"), f(3, args)))


# Step types and payload fields used below.
USER_INPUT, PLANNER_RESPONSE, CHECKPOINT, FINISH, VIEW_FILE, CODE_ACTION, GENERIC = 14, 15, 23, 2, 8, 5, 132
P_USER, P_PLANNER, P_CHECKPOINT, P_VIEW_FILE, P_CODE_ACTION = 19, 20, 30, 14, 10


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.db_path = self.home / "conv.db"
        self.db = ConversationDB(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def run_report(self, *args: str) -> str:
        self.db.close()
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), PYTHONIOENCODING="utf-8")
        res = subprocess.run(
            [sys.executable, str(SCRIPT), "--db", str(self.db_path), *args],
            stdin=subprocess.DEVNULL, capture_output=True, env=env, text=True, encoding="utf-8", timeout=30, check=True,
        )
        return res.stdout

    def report(self, *args: str) -> dict:
        data = json.loads(self.run_report("--json", *args))
        data["by_name"] = {c["name"]: c["tokens"] for c in data["categories"]}
        return data

    def basic_steps(self):
        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("hello world!!"))  # 13 bytes -> 3
        self.db.step(PLANNER_RESPONSE, metadata=f(9, usage(900, 50)), payload_field=P_PLANNER, payload=planner("r" * 400))
        self.db.step(GENERIC, metadata=tool_call("a" * 40))  # 40 bytes -> 10

    # --- breakdown from the latest generation ---

    def test_exact_breakdown_from_chat_items(self):
        self.basic_steps()
        self.db.generation([
            group(1, 1000, ("skills", 200), ("user_rules", 50), ("subagents", 30), ("flows", 20)),
            group(2, 500),
            group(3, 30),
            group(4, 40),
            group(7, 370, ("0: USER_INPUT", 20), ("1: PLANNER_RESPONSE", 200), ("2: GENERIC", 80),
                  ("3: FINISH", 30), ("4: CHECKPOINT", 40)),
            group(8, 11),
            group(9, 12),
            group(10, 13),
        ])
        r = self.report()
        c = r["by_name"]
        self.assertEqual(c["User messages"], 20)
        self.assertEqual(c["Agent responses"], 200)
        self.assertEqual(c["Compacted summary"], 40)
        self.assertEqual(c["Tool calls"], 80)
        self.assertEqual(c["System messages"], 30)  # FINISH
        self.assertEqual(c["System prompt"], 750)  # user_rules stays in the system prompt
        self.assertEqual(c["Skills"], 200)
        self.assertEqual(c["Subagents"], 30)
        self.assertEqual(c["Workflows"], 33)  # flows item + FLOWS group
        self.assertEqual(c["Legacy workflows"], 11)
        self.assertEqual(c["Plugins"], 12)
        self.assertEqual(c["Rules"], 30)
        self.assertEqual(c["MCP tools"], 40)
        self.assertNotIn("System overhead", c)
        self.assertEqual(r["used_tokens"], sum(v for v in c.values()))
        self.assertEqual(r["limit_tokens"], 1_000_000)
        self.assertTrue(r["has_breakdown"])

    def test_latest_generation_wins_over_larger_one(self):
        self.basic_steps()
        self.db.generation([group(1, 90000), group(7, 10, ("0: USER_INPUT", 10))])
        self.db.generation([group(1, 100), group(7, 10, ("0: USER_INPUT", 10))])
        self.assertEqual(self.report()["by_name"]["System prompt"], 100)

    def test_unknown_item_scales_step_estimates(self):
        self.basic_steps()
        self.db.generation([group(7, 315, ("0: USER_INPUT", 20), ("1: NOT_A_STEP_TYPE", 1))])
        c = self.report()["by_name"]
        # Step estimates 3 / 50 / 10 scaled by 315 / 63 = 5.
        self.assertEqual((c["User messages"], c["Agent responses"], c["Tool calls"]), (15, 250, 50))

    def test_overhead_only_without_prompt_or_tools(self):
        self.basic_steps()
        self.db.generation([group(7, 300, ("0: USER_INPUT", 300))], usage=usage(1000, 0, 500))
        self.assertEqual(self.report()["by_name"]["System overhead"], 1200)

    def test_no_overhead_with_system_prompt(self):
        self.basic_steps()
        self.db.generation([group(1, 100), group(7, 300, ("0: USER_INPUT", 300))], usage=usage(1000, 0, 500))
        self.assertNotIn("System overhead", self.report()["by_name"])

    # --- estimates without a breakdown ---

    def test_awaiting_generation_uses_step_estimates(self):
        self.basic_steps()
        self.db.step(FINISH, metadata=tool_call("b" * 8))
        r = self.report()
        c = r["by_name"]
        self.assertFalse(r["has_breakdown"])
        self.assertEqual((c["User messages"], c["Agent responses"], c["Tool calls"], c["System messages"]), (3, 50, 10, 2))
        self.assertEqual(r["limit_tokens"], 0)
        self.assertIn("Estimated usage (awaiting generation)", self.run_report())

    def test_tool_call_output_tokens_take_precedence(self):
        self.db.step(GENERIC, metadata=m(tool_call("a" * 400), f(23, 7)))
        self.assertEqual(self.report()["by_name"]["Tool calls"], 7)

    # --- compaction ---

    def test_compaction_zeroes_summarized_steps(self):
        self.basic_steps()
        self.db.step(CHECKPOINT, payload_field=P_CHECKPOINT,
                     payload=m(f(1, 0), f(11, 0), f(12, 2), f(4, "Fix the login bug"), f(5, "s" * 383)))
        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("next question please"))  # 20 -> 5
        self.db.generation([group(1, 800), group(7, 370, ("0: USER_INPUT", 370))])
        r = self.report()
        c = r["by_name"]
        self.assertTrue(r["compacted"])
        self.assertEqual(c["User messages"], 5)
        self.assertEqual(c["Agent responses"], 0)
        self.assertEqual(c["Compacted summary"], 100)  # (17 + 383) / 4 summary estimate
        self.assertEqual(c["Tool calls"], 0)
        self.assertEqual(c["System prompt"], 800)
        self.assertEqual(r["active_checkpoint"], 0)
        out = self.run_report()
        self.assertIn("Estimated after compaction · updates next turn", out)
        self.assertIn("Checkpoints (1) · /rewind", out)
        self.assertIn("└ Checkpoint 1 (active, in context): Fix the login bug", out)

    def test_checkpoint_already_in_generation_is_not_newer(self):
        self.basic_steps()
        self.db.step(CHECKPOINT, payload_field=P_CHECKPOINT, payload=m(f(1, 0), f(11, 0), f(12, 2)))
        self.db.generation([group(7, 10, ("0: USER_INPUT", 10))], checkpoint_index=0)
        r = self.report()
        self.assertFalse(r["compacted"])
        self.assertIn("steps 0–2", self.run_report())

    def test_checkpoint_buffer_counts_checkpoint_steps(self):
        self.db.step(CHECKPOINT, metadata=tool_call("c" * 80), payload_field=P_CHECKPOINT, payload=f(1, 0))
        self.db.step(PLANNER_RESPONSE, metadata=f(9, usage(0, 5)), payload_field=P_PLANNER, payload=planner("x"))
        r = self.report()
        self.assertEqual(r["checkpoint_buffer"], 20)
        self.assertNotIn(20, [v for k, v in r["by_name"].items()])

    # --- files ---

    def test_file_sections(self):
        home_uri = "file:///" + str(self.home).replace("\\", "/").lstrip("/")
        self.db.step(VIEW_FILE, metadata=tool_call("v" * 40), payload_field=P_VIEW_FILE,
                     payload=m(f(1, home_uri + "/.gemini/skills/foo/SKILL.md"), f(17, 1)))
        edit = lambda path: f(2, f(1, f(8, home_uri + path)))  # noqa: E731
        self.db.step(CODE_ACTION, metadata=tool_call("w" * 80), payload_field=P_CODE_ACTION, payload=m(edit("/brain/task.md"), f(21, 1)))
        self.db.step(CODE_ACTION, metadata=tool_call("w" * 80), payload_field=P_CODE_ACTION, payload=m(edit("/brain/task.md"), f(21, 1)))
        self.db.step(CODE_ACTION, metadata=tool_call("k" * 40), payload_field=P_CODE_ACTION, payload=m(edit("/knowledge/a.md"), f(24, 1)))
        (self.home / ".gemini" / "skills").mkdir(parents=True)
        (self.home / ".gemini" / "GEMINI.md").write_text("x")
        (self.home / ".gemini" / "antigravity" / "skills").mkdir(parents=True)
        (self.home / ".gemini" / "config" / "skills").mkdir(parents=True)  # not an auto-loaded folder
        (self.home / "ws" / ".agents" / "rules").mkdir(parents=True)
        (self.home / "ws" / ".agents" / "hooks.json").write_text("{}")
        r = self.report("--workspace", str(self.home / "ws"))
        self.assertEqual(r["skill_files"], [{"path": "~/.gemini/skills/foo/SKILL.md", "tokens": 10}])
        self.assertEqual(r["artifact_files"], [{"path": "~/brain/task.md", "tokens": 20}])
        self.assertEqual(r["knowledge_files"], [{"path": "~/knowledge/a.md", "tokens": 10}])
        self.assertEqual([s["path"] for s in r["system_files"]],
                         ["~/.gemini/GEMINI.md", "~/.gemini/skills/", "~/.gemini/antigravity/skills/",
                          ".agents/rules/", ".agents/hooks.json"])
        out = self.run_report("--workspace", str(self.home / "ws"))
        self.assertIn("Knowledge files · /rules\n └ ~/knowledge/a.md: 10 tokens", out)
        self.assertIn("System files · auto-loaded\n └ ~/.gemini/GEMINI.md\n", out)

    def test_generic_steps_are_rehydrated(self):
        home_uri = "file:///" + str(self.home).replace("\\", "/").lstrip("/")
        # Desktop app: a write wrapped in a GENERIC step that packs the original code_action step.
        original = m(f(1, CODE_ACTION), f(4, 3), f(5, tool_call("w" * 80)),
                     f(P_CODE_ACTION, m(f(2, f(1, f(8, home_uri + "/brain/plan.md"))), f(21, 1))))
        packed = m(f(1, "type.googleapis.com/gemini_coder.Step"), f(2, original))
        self.db.step(GENERIC, metadata=tool_call("ignored"), payload_field=140, payload=f(2, f(6, packed)))
        # A GENERIC view_file with no packed original: rebuilt from the tool call arguments.
        args = json.dumps({"AbsolutePath": str(self.home / "skills" / "x" / "SKILL.md")})
        self.db.step(GENERIC, metadata=f(4, m(f(2, "view_file"), f(3, args))), payload_field=140, payload=f(2, b""))
        r = self.report()
        self.assertEqual(r["artifact_files"], [{"path": "~/brain/plan.md", "tokens": 20}])
        self.assertEqual(r["skill_files"], [{"path": "~/skills/x/SKILL.md", "tokens": len(args) // 4}])

    # --- model label and context limit ---

    def test_native_window_and_label_from_model_id(self):
        self.basic_steps()
        self.db.generation([group(7, 300, ("0: USER_INPUT", 300))], max_context=256_000,
                           model="gemini-3.8-flash-medium", display_name="")
        r = self.report()
        self.assertEqual(r["model"], "Gemini 3.8 Flash (Medium)")
        self.assertEqual(r["limit_tokens"], 1_048_576)
        self.assertEqual(r["request_budget_tokens"], 256_000)
        self.assertEqual(r["effective_limit_tokens"], 256_000)
        self.assertEqual(r["usable_free_tokens"], 256_000 - 300)
        self.assertEqual(r["reserved_tokens"], 1_048_576 - 256_000)
        self.assertEqual(sum(r["grid_cells"]), 100)
        self.assertGreater(r["grid_cells"][7], 70)  # tail reserve cells
        out = self.run_report()
        self.assertIn("Gemini 3.8 Flash (Medium) · 300/1.0M tokens", out)
        self.assertIn("□ Free space (until 256.0k):", out)
        self.assertIn("⛝ Client cap locked (>256.0k):", out)
        self.assertIn("⛝", out)

    def test_model_catalog_overrides_table(self):
        self.basic_steps()
        self.db.generation([group(1, 100), group(7, 300, ("0: USER_INPUT", 300))],
                           model="gemini-9-test-high", display_name="")
        catalog = self.home / "catalog.json"
        catalog.write_text(json.dumps({"gemini-9-test-high": {"maxTokens": 2_000_000, "displayName": "Gemini 9 Test (High)"}}))
        r = self.report("--model-catalog", str(catalog))
        self.assertEqual((r["model"], r["limit_tokens"]), ("Gemini 9 Test (High)", 2_000_000))
        self.assertEqual(r["heading"], "Token usage by category")
        self.assertEqual(r["grid_segments"], [100, 300, 0, 0, 0, 0])
        self.assertTrue(r["text"].startswith("└ Context Usage"))
        self.assertIn("Gemini 9 Test (High) · 400/2M tokens", r["text"])

    def test_unknown_model_falls_back_to_request_budget(self):
        self.basic_steps()
        self.db.generation([group(7, 300, ("0: USER_INPUT", 300))], max_context=256_000, model="new-model-x", display_name="")
        r = self.report()
        self.assertEqual((r["model"], r["limit_tokens"]), ("New Model X", 256_000))

    # --- rendering ---

    def test_text_layout(self):
        self.basic_steps()
        self.db.generation([group(1, 1000), group(7, 300, ("0: USER_INPUT", 300))], max_context=256_000)
        out = self.run_report()
        lines = out.splitlines()
        self.assertEqual(lines[0], "└ Context Usage")
        self.assertTrue(lines[2].endswith("Test Model · 1.3k/256.0k tokens"))
        self.assertIn("◉ Agent responses: 0 tokens (0.0%)", out)  # always shown
        self.assertNotIn("Plugins", out)  # zero, hidden
        self.assertTrue(out.rstrip().endswith("Related: /artifact · /skill · /rewind"))
        grid_rows = [l for l in lines if l.startswith(("◉", "□"))]
        self.assertEqual(len(grid_rows[0].split("   ")[0].split(" ")), 20)  # 20 columns at width 100

    def test_limit_override_and_narrow_layout(self):
        self.basic_steps()
        self.db.generation([group(7, 300, ("0: USER_INPUT", 300))])
        out = self.run_report("--limit", "200000", "--width", "60")
        lines = out.splitlines()
        self.assertEqual(lines[2], "Test Model · 300/200.0k tokens")  # stats above the grid
        self.assertTrue(lines[-3].startswith("□"))

    # --- subagent discovery, peak retention & drill-down ---

    def test_subagent_discovery_running_and_compacted_history(self):
        def generic_payload(kv: dict[str, str], out_txt: str = "") -> bytes:
            entries = [f(1, m(f(1, k), f(2, v))) for k, v in kv.items()]
            if out_txt:
                entries.append(f(2, f(1, out_txt)))
            return m(*entries)

        sub1_cid = "11111111-1111-4111-8111-111111111111"
        sub2_cid = "22222222-2222-4222-8222-222222222222"

        # Parent conversation spawns sub1 first, then sub2, then receives sub2's PARTIAL_HANDOVER reply.
        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("orchestrate task"))
        self.db.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload(
                {"TypeName": "self", "Role": "Stage 1A Worker", "Prompt": "implement slice A"},
                f'Created the following subagent: {{\n  "conversationId": "{sub1_cid}"\n}}',
            ),
        )
        self.db.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload(
                {"TypeName": "research", "Role": "Deep Researcher", "Prompt": "audit codebase"},
                f'Created the following subagent: {{\n  "conversationId": "{sub2_cid}"\n}}',
            ),
        )
        self.db.step(
            101,
            payload_field=114,
            payload=f(
                1,
                f"[Message] timestamp=2026-11-14T03:00:00Z sender={sub2_cid} content=PARTIAL_HANDOVER: finished batch 1",
            ),
        )
        self.db.generation(
            [group(1, 20_000), group(7, 30_000, ("0: USER_INPUT", 5_000), ("1: GENERIC", 25_000))],
            max_context=256_000,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )

        # Subagent 1: running at 192k / 256k (75.0%, guard_zone="warn"), 3 reads, 2 edits.
        sub1 = ConversationDB(self.home / f"{sub1_cid}.db")
        sub1.step(101, payload_field=114, payload=f(1, "[Message] sender=parent content=slice A"))
        for idx_r in range(3):
            sub1.step(GENERIC, payload_field=140, payload=generic_payload({"Path": f"/workspace/mod_{idx_r}.py"}))
        sub1.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload({"Path": "/workspace/mod_0.py", "Target": "a", "Replacement": "b"}),
        )
        sub1.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload({"Path": "/workspace/mod_1.py", "Content": "x = 1"}),
            status=1,
        )
        sub1.generation(
            [group(1, 32_000), group(7, 160_000, ("0: SYSTEM_MESSAGE", 20_000), ("1: GENERIC", 140_000))],
            max_context=256_000,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        sub1.close()

        # Subagent 2: spiked to 242k, compacted once via STEP_CHECKPOINT, settled at 88k and completed.
        sub2 = ConversationDB(self.home / f"{sub2_cid}.db")
        sub2.step(101, payload_field=114, payload=f(1, "[Message] sender=parent content=audit"))
        sub2.step(GENERIC, payload_field=140, payload=generic_payload({"Path": "/workspace/core.py"}))
        sub2.step(GENERIC, payload_field=140, payload=generic_payload({"Path": "/workspace/router.py"}))
        sub2.step(
            CHECKPOINT,
            payload_field=P_CHECKPOINT,
            payload=m(f(1, 0), f(4, "Compacted deep research"), f(11, 0), f(12, 2)),
        )
        sub2.step(PLANNER_RESPONSE, payload_field=P_PLANNER, payload=planner("summary ready"))
        sub2.generation(
            [group(1, 22_000), group(7, 220_000, ("0: SYSTEM_MESSAGE", 22_000), ("1: GENERIC", 198_000))],
            max_context=256_000,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        sub2.generation(
            [group(1, 22_000), group(7, 66_000, ("0: CHECKPOINT", 18_000), ("1: PLANNER_RESPONSE", 48_000))],
            max_context=256_000,
            checkpoint_index=0,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        sub2.close()

        r = self.report()
        self.assertFalse(r["is_subagent"])
        self.assertEqual(r["subagent_summary"], {"total": 2, "running": 1, "completed": 1, "compacted": 1})
        # Running subagent sorts ahead of completed subagent despite lower dispatch step.
        self.assertEqual([s["id"] for s in r["subagents"]], [sub1_cid, sub2_cid])

        s_run, s_done = r["subagents"]
        self.assertEqual(s_run["status"], "running")
        self.assertEqual(s_run["role"], "Stage 1A Worker")
        self.assertEqual(s_run["type"], "self")
        self.assertEqual(s_run["used_tokens"], 192_000)
        self.assertEqual(s_run["effective_limit_tokens"], 256_000)
        self.assertEqual(s_run["budget_used_pct"], 75.0)
        self.assertEqual(s_run["guard_zone"], "warn")
        self.assertTrue(s_run["has_budget_cap"])
        self.assertEqual((s_run["step_count"], s_run["read_calls"], s_run["edit_calls"]), (6, 3, 2))
        self.assertFalse(s_run["partial_handover"])
        self.assertEqual(s_run["detail"]["used_tokens"], 192_000)
        self.assertEqual(len(s_run["detail"]["grid_cells"]), 8)

        self.assertEqual(s_done["status"], "completed")
        self.assertEqual(s_done["role"], "Deep Researcher")
        self.assertEqual(s_done["type"], "research")
        self.assertEqual(s_done["used_tokens"], 88_000)
        self.assertEqual(s_done["peak_used_tokens"], 242_000)
        self.assertEqual(s_done["peak_budget_pct"], 94.5)
        self.assertEqual(s_done["checkpoint_count"], 1)
        self.assertEqual(s_done["compacted_summary_tokens"], 18_000)
        self.assertTrue(s_done["partial_handover"])
        self.assertEqual((s_done["step_count"], s_done["read_calls"], s_done["edit_calls"]), (5, 2, 0))
        self.assertIsNotNone(s_done["detail"]["checkpoint_view"])
        self.assertEqual(s_done["detail"]["checkpoint_view"]["count"], 1)

        self.assertIn("Subagents (1 running / 2 total)", r["text"])
        self.assertIn("[running] Stage 1A Worker (self): 192.0k/256.0k (75.0%)", r["text"])
        self.assertIn("Peak 242.0k (94.5%) · ◈ Compacted ×1 · ⚡ Handover · R:2 E:0 Steps:5", r["text"])

        # Direct report on subagent DB marks is_subagent=True and skips recursive subagent scan.
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), PYTHONIOENCODING="utf-8")
        sub_out = subprocess.run(
            [sys.executable, str(SCRIPT), "--db", str(self.home / f"{sub2_cid}.db"), "--json"],
            stdin=subprocess.DEVNULL, capture_output=True, env=env, text=True, encoding="utf-8", timeout=30, check=True,
        ).stdout
        sub_json = json.loads(sub_out)
        self.assertTrue(sub_json["is_subagent"])
        self.assertEqual(sub_json["subagents"], [])

    def test_subagent_unflushed_placeholder_and_kill_lifecycle(self):
        def generic_payload(kv: dict[str, str], out_txt: str = "") -> bytes:
            entries = [f(1, m(f(1, k), f(2, v))) for k, v in kv.items()]
            if out_txt:
                entries.append(f(2, f(1, out_txt)))
            return m(*entries)

        sub_pending = "33333333-3333-4333-8333-333333333333"
        sub_killed = "44444444-4444-4444-8444-444444444444"
        sub_cleaned = "55555555-5555-4555-8555-555555555555"
        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("manage workers"))
        self.db.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload(
                {"TypeName": "browser", "Role": "UI Verifier", "Prompt": "open page", "Model": "flash"},
                f'Created the following subagent: {{"conversationId": "{sub_pending}"}}',
            ),
        )
        self.db.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload(
                {"TypeName": "self", "Role": "Stuck Worker", "Prompt": "loop"},
                f'Created the following subagent: {{"conversationId": "{sub_killed}"}}',
            ),
        )
        self.db.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload(
                {"TypeName": "self", "Role": "Finished Then Cleaned Worker", "Prompt": "ship"},
                f'Created the following subagent: {{"conversationId": "{sub_cleaned}"}}',
            ),
        )
        self.db.step(
            101,
            payload_field=114,
            payload=f(1, f"[Message] timestamp=2026-11-14T12:20:00Z sender={sub_cleaned} content=All done."),
        )
        self.db.step(
            GENERIC,
            payload_field=140,
            payload=generic_payload({"Action": "kill", "ConversationIds": json.dumps([sub_killed, sub_cleaned])}),
        )
        self.db.generation([group(7, 500, ("0: USER_INPUT", 500))], max_context=256_000)

        r = self.report()
        by_id = {s["id"]: s for s in r["subagents"]}
        self.assertEqual(by_id[sub_pending]["status"], "running")
        self.assertEqual(by_id[sub_pending]["effective_limit_tokens"], 256_000)
        self.assertEqual(by_id[sub_killed]["status"], "killed")
        self.assertEqual(by_id[sub_cleaned]["status"], "completed")

    def test_run_workflow_child_observation_filters_nonexistent_uuids(self):
        def generic_payload(kv: dict[str, str], out_txt: str = "") -> bytes:
            entries = [f(1, m(f(1, k), f(2, v))) for k, v in kv.items()]
            if out_txt:
                entries.append(f(2, f(1, out_txt)))
            return m(*entries)

        def named_tool_call(name: str, kv: dict | None = None) -> bytes:
            parts = [f(2, name)]
            if kv is not None:
                parts.append(f(3, json.dumps(kv)))
            return f(4, m(*parts))

        wf_cid = "66666666-6666-4666-8666-666666666666"
        fake_uuid = "77777777-7777-4777-8777-777777777777"
        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("run security fan-out workflow"))
        self.db.step(
            GENERIC,
            metadata=named_tool_call("run_workflow", {"Description": "Security Fan-out Audit"}),
            payload_field=140,
            payload=generic_payload(
                {"Description": "Security Fan-out Audit"},
                f'Workflow spawned conversation://{wf_cid} (trace_id={fake_uuid})',
            ),
        )
        self.db.generation([group(7, 1_000, ("0: USER_INPUT", 1_000))], max_context=256_000)

        wf_db = ConversationDB(self.home / f"{wf_cid}.db")
        wf_db.step(101, payload_field=114, payload=f(1, "workflow task"))
        wf_db.step(GENERIC, payload_field=140, payload=generic_payload({"Path": "a.py"}))
        wf_db.step(GENERIC, payload_field=140, payload=generic_payload({"Path": "a.py", "Target": "x", "Replacement": "y"}))
        wf_db.step(CHECKPOINT, payload_field=P_CHECKPOINT, payload=b"")
        wf_db.step(PLANNER_RESPONSE, payload_field=P_PLANNER, payload=planner("audit complete"), status=3)
        wf_db.generation(
            [group(1, 20_000), group(7, 190_000, ("0: SYSTEM_MESSAGE", 20_000), ("1: GENERIC", 170_000))],
            max_context=256_000,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        wf_db.generation(
            [group(1, 20_000), group(7, 52_000, ("0: CHECKPOINT", 12_000), ("1: PLANNER_RESPONSE", 40_000))],
            max_context=256_000,
            checkpoint_index=0,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        wf_db.close()

        r = self.report()
        self.assertEqual([s["id"] for s in r["subagents"]], [wf_cid])
        wf = r["subagents"][0]
        self.assertEqual(wf["type"], "workflow")
        self.assertEqual(wf["role"], "Security Fan-out Audit")
        self.assertEqual(wf["used_tokens"], 72_000)
        self.assertEqual(wf["peak_used_tokens"], 210_000)
        self.assertEqual((wf["read_calls"], wf["edit_calls"]), (1, 1))
        self.assertEqual(wf["checkpoint_count"], 1)

    def test_swarm_child_observation_and_kill_lifecycle(self):
        def generic_payload(kv: dict[str, str], out_txt: str = "") -> bytes:
            entries = [f(1, m(f(1, k), f(2, v))) for k, v in kv.items()]
            if out_txt:
                entries.append(f(2, f(1, out_txt)))
            return m(*entries)

        def named_tool_call(name: str, kv: dict | None = None) -> bytes:
            parts = [f(2, name)]
            if kv is not None:
                parts.append(f(3, json.dumps(kv)))
            return f(4, m(*parts))

        swarm1_cid = "88888888-8888-4888-8888-888888888888"
        swarm2_cid = "99999999-9999-4999-8999-999999999999"
        ghost_uuid = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"

        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("/swarm implement feature"))
        self.db.step(
            GENERIC,
            metadata=named_tool_call("swarm", {"action": "add", "name": "coder-1", "brief": "build module"}),
            payload_field=140,
            payload=generic_payload(
                {},
                f'Added worker coder-1: {{"conversationId": "{swarm1_cid}", "requestId": "{ghost_uuid}"}}',
            ),
        )
        self.db.step(
            GENERIC,
            metadata=named_tool_call("swarm", {"action": "add", "name": "coder-2", "brief": "old draft"}),
            payload_field=140,
            payload=generic_payload(
                {"action": "add", "name": "coder-2"},
                f"Added worker coder-2 ({swarm2_cid})",
            ),
        )
        self.db.step(
            GENERIC,
            metadata=named_tool_call("swarm", {"action": "kill", "name": "coder-2"}),
            payload_field=140,
            payload=generic_payload({"action": "kill", "name": "coder-2"}, "Killed worker coder-2."),
        )
        self.db.generation([group(7, 1_200, ("0: USER_INPUT", 1_200))], max_context=256_000)

        sw1 = ConversationDB(self.home / f"{swarm1_cid}.db")
        sw1.step(101, payload_field=114, payload=f(1, "swarm brief"))
        sw1.step(GENERIC, payload_field=140, payload=generic_payload({"Path": "mod.py"}))
        sw1.step(GENERIC, payload_field=140, payload=generic_payload({"Path": "mod.py", "Content": "ok"}), status=2)
        sw1.generation(
            [group(1, 24_000), group(7, 140_000, ("0: SYSTEM_MESSAGE", 20_000), ("1: GENERIC", 120_000))],
            max_context=256_000,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        sw1.close()

        sw2 = ConversationDB(self.home / f"{swarm2_cid}.db")
        sw2.step(101, payload_field=114, payload=f(1, "swarm brief 2"))
        sw2.generation(
            [group(1, 20_000), group(7, 30_000, ("0: SYSTEM_MESSAGE", 30_000))],
            max_context=256_000,
            model="gemini-4-argon-high",
            display_name="Gemini 4 Argon (High)",
        )
        sw2.close()

        r = self.report()
        by_id = {s["id"]: s for s in r["subagents"]}
        self.assertEqual(set(by_id.keys()), {swarm1_cid, swarm2_cid})
        self.assertNotIn(ghost_uuid, by_id)

        s1 = by_id[swarm1_cid]
        self.assertEqual(s1["type"], "swarm")
        self.assertIn("coder-1", s1["role"])
        self.assertEqual(s1["status"], "running")
        self.assertEqual(s1["used_tokens"], 164_000)
        self.assertEqual(s1["peak_used_tokens"], 164_000)
        self.assertEqual((s1["read_calls"], s1["edit_calls"]), (1, 1))

        s2 = by_id[swarm2_cid]
        self.assertEqual(s2["type"], "swarm")
        self.assertIn("coder-2", s2["role"])
        self.assertEqual(s2["status"], "killed")
        self.assertEqual(s2["used_tokens"], 50_000)

    def test_non_orchestrator_tools_ignore_sibling_db_uuids_no_ghost_pollution(self):
        def generic_payload(kv: dict[str, str], out_txt: str = "") -> bytes:
            entries = [f(1, m(f(1, k), f(2, v))) for k, v in kv.items()]
            if out_txt:
                entries.append(f(2, f(1, out_txt)))
            return m(*entries)

        def named_tool_call(name: str, kv: dict | None = None) -> bytes:
            parts = [f(2, name)]
            if kv is not None:
                parts.append(f(3, json.dumps(kv)))
            return f(4, m(*parts))

        sibling_cid = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        sib = ConversationDB(self.home / f"{sibling_cid}.db")
        sib.step(USER_INPUT, payload_field=P_USER, payload=user_input("unrelated sibling conversation"))
        sib.generation([group(7, 10_000, ("0: USER_INPUT", 10_000))], max_context=256_000)
        sib.close()

        self.db.step(USER_INPUT, payload_field=P_USER, payload=user_input("inspect logs"))
        self.db.step(
            GENERIC,
            metadata=named_tool_call("run_command", {"CommandLine": "ls conversations"}),
            payload_field=140,
            payload=generic_payload(
                {"CommandLine": "ls conversations"},
                f'Found sibling db: {{"conversationId": "{sibling_cid}"}} conversation://{sibling_cid}',
            ),
        )
        self.db.step(
            GENERIC,
            metadata=named_tool_call("read_file", {"Path": "transcript.jsonl"}),
            payload_field=140,
            payload=generic_payload(
                {"Path": "transcript.jsonl"},
                f"history reference {sibling_cid} and conversation://{sibling_cid}",
            ),
        )
        self.db.generation([group(7, 800, ("0: USER_INPUT", 800))], max_context=256_000)

        r = self.report()
        self.assertEqual(r["subagents"], [])
        self.assertEqual(r["subagent_summary"], {"total": 0, "running": 0, "completed": 0, "compacted": 0})

    def test_native_trajectory_metadata_blob_distinguishes_automated_main_from_subagent(self):
        def generic_payload(kv: dict[str, str], out_txt: str = "") -> bytes:
            entries = [f(1, m(f(1, k), f(2, v))) for k, v in kv.items()]
            if out_txt:
                entries.append(f(2, f(1, out_txt)))
            return m(*entries)

        def named_tool_call(name: str, kv: dict | None = None) -> bytes:
            parts = [f(2, name)]
            if kv is not None:
                parts.append(f(3, json.dumps(kv)))
            return f(4, m(*parts))

        def attach_traj_meta(db: ConversationDB, blob: bytes, row_id: str = "main") -> None:
            db.conn.execute("CREATE TABLE trajectory_metadata_blob (id TEXT PRIMARY KEY, data BLOB)")
            db.conn.execute("INSERT INTO trajectory_metadata_blob (id, data) VALUES (?, ?)", (row_id, blob))

        # 1. Automated main window: 0 USER_INPUT steps, trajectory_metadata_blob exists with f5/f8/f17 empty
        child_cid = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
        child_db = ConversationDB(self.home / f"{child_cid}.db")
        child_db.step(PLANNER_RESPONSE, payload_field=P_PLANNER, payload=planner("subagent working"))
        child_db.generation([group(7, 12_000, ("0: PLANNER_RESPONSE", 12_000))], max_context=256_000)
        attach_traj_meta(child_db, m(f(1, child_cid), f(5, "auto-main-cid")))
        child_db.close()

        self.db.step(PLANNER_RESPONSE, payload_field=P_PLANNER, payload=planner("automated main run"))
        self.db.step(
            GENERIC,
            metadata=named_tool_call("invoke_subagent", {"TypeName": "research", "Role": "Code Scout", "Prompt": "inspect"}),
            payload_field=140,
            payload=generic_payload(
                {"TypeName": "research", "Role": "Code Scout", "Prompt": "inspect"},
                f'Created the following subagent: {{"conversationId": "{child_cid}"}}',
            ),
        )
        self.db.generation([group(7, 2_400, ("0: PLANNER_RESPONSE", 2_400))], max_context=512_000)
        attach_traj_meta(self.db, m(f(1, "auto-main-cid"), f(2, "automated-main")))
        self.db.close()

        # load_trajectory returns 3-tuple; backward-compatible load() still returns 2-tuple
        steps, gen, traj_meta = context_report.load_trajectory(self.db_path)
        self.assertIsNotNone(gen)
        self.assertIsNotNone(traj_meta)
        steps_compat, gen_compat = context_report.load(self.db_path)
        self.assertEqual(len(steps_compat), len(steps))
        self.assertIsNotNone(gen_compat)

        # Main window without USER_INPUT must NOT be misclassified as subagent
        self.assertFalse(context_report.is_subagent_trajectory(steps, traj_meta))
        subs, sub_summary = context_report.collect_subagent_telemetry(
            self.db_path, steps, {}, parent_traj_meta=traj_meta
        )
        self.assertEqual(len(subs), 1)
        self.assertEqual(subs[0]["id"], child_cid)
        self.assertEqual(sub_summary["total"], 1)

        # CLI JSON report preserves non-subagent classification and discovers child telemetry
        rep = self.report()
        self.assertFalse(rep["is_subagent"])
        self.assertEqual([s["id"] for s in rep["subagents"]], [child_cid])

        # 2. Subagent detection via f5 (parentCid), f8 (subagentSpec), and f17 (flag > 0)
        for name, meta_blob in (
            ("sub_f5.db", m(f(1, "sub-f5"), f(5, "parent-cid-99"))),
            ("sub_f8.db", m(f(1, "sub-f8"), f(8, m(f(1, "research"))))),
            ("sub_f17.db", m(f(1, "sub-f17"), f(17, 1))),
        ):
            p = self.home / name
            sub_db = ConversationDB(p)
            sub_db.step(USER_INPUT, payload_field=P_USER, payload=user_input("even with user step"))
            sub_db.generation([group(7, 1_000, ("0: USER_INPUT", 1_000))], max_context=256_000)
            attach_traj_meta(sub_db, meta_blob)
            sub_db.close()

            s_steps, _, s_meta = context_report.load_trajectory(p)
            self.assertTrue(context_report.is_subagent_trajectory(s_steps, s_meta), msg=f"failed for {name}")
            c_subs, c_sum = context_report.collect_subagent_telemetry(p, s_steps, {}, parent_traj_meta=s_meta)
            self.assertEqual(c_subs, [])
            self.assertEqual(c_sum["total"], 0)

        # 3. Legacy DB without trajectory_metadata_blob table safely falls back to user_steps == 0
        legacy_sub_path = self.home / "legacy_sub.db"
        legacy_sub = ConversationDB(legacy_sub_path)
        legacy_sub.step(PLANNER_RESPONSE, payload_field=P_PLANNER, payload=planner("legacy subagent"))
        legacy_sub.generation([group(7, 500, ("0: PLANNER_RESPONSE", 500))], max_context=256_000)
        legacy_sub.close()

        l_steps, _, l_meta = context_report.load_trajectory(legacy_sub_path)
        self.assertIsNone(l_meta)
        self.assertTrue(context_report.is_subagent_trajectory(l_steps, l_meta))

        legacy_main_path = self.home / "legacy_main.db"
        legacy_main = ConversationDB(legacy_main_path)
        legacy_main.step(USER_INPUT, payload_field=P_USER, payload=user_input("hello legacy main"))
        legacy_main.generation([group(7, 500, ("0: USER_INPUT", 500))], max_context=256_000)
        legacy_main.close()

        lm_steps, _, lm_meta = context_report.load_trajectory(legacy_main_path)
        self.assertIsNone(lm_meta)
        self.assertFalse(context_report.is_subagent_trajectory(lm_steps, lm_meta))


class FormatTest(unittest.TestCase):
    def test_model_label(self):
        cases = {
            "gemini-4-argon-medium": "Gemini 4 Argon (Medium)",
            "gemini-3.8-flash-low": "Gemini 3.8 Flash (Low)",
            "claude-opus-5-5-high": "Claude Opus 5.5 (High)",
            "gpt-oss-120b-medium": "GPT-OSS 120B (Medium)",
        }
        for slug, label in cases.items():
            self.assertEqual(context_report.model_label(slug), label)

    def test_native_windows(self):
        for slug, tokens in {"claude-sonnet-5-5-low": 1_000_000, "claude-opus-4-6-thinking": 250_000,
                             "gpt-oss-120b-medium": 131_072, "gemini-4-argon-high": 1_048_576}.items():
            gen = context_report.Msg(f(3, f(28, slug)))
            self.assertEqual(context_report.context_limit(gen), tokens)

    def test_fmt_tok(self):
        self.assertEqual(context_report.fmt_tok(999), "999")
        self.assertEqual(context_report.fmt_tok(1500), "1.5k")
        self.assertEqual(context_report.fmt_tok(1_000_000), "1M")
        self.assertEqual(context_report.fmt_tok(1_250_000), "1.2M")


if __name__ == "__main__":
    unittest.main()
