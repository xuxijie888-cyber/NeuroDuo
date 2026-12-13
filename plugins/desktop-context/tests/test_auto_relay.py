"""End-to-end tests for 256k Auto-Relay sidecar engine (relay_engine.mjs) + Stop hook integration.

Run with: python -m unittest discover -s plugins/desktop-context/tests -v
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


TESTS_DIR = Path(__file__).resolve().parent
SIDECAR_DIR = TESTS_DIR.parent / "sidecars" / "context"
RELAY_ENGINE_MJS = SIDECAR_DIR / "relay_engine.mjs"


def _resolve_context_guard_hook() -> Path:
    candidates = [
        TESTS_DIR.parents[2] / "tools" / "context_guard_hook.py",
        TESTS_DIR.parents[2] / "installer" / "payload" / "skills" / "three-tier-memory" / "scripts" / "context_guard_hook.py",
        TESTS_DIR.parents[2] / "payload" / "skills" / "three-tier-memory" / "scripts" / "context_guard_hook.py",
        TESTS_DIR.parents[1] / "skills" / "three-tier-memory" / "scripts" / "context_guard_hook.py",
        TESTS_DIR.parents[3] / "tools" / "context_guard_hook.py",
        TESTS_DIR.parents[3] / "payload" / "skills" / "three-tier-memory" / "scripts" / "context_guard_hook.py",
    ]
    for p in candidates:
        if p.is_file():
            return p
    raise FileNotFoundError("Could not locate context_guard_hook.py relative to test directory")


MOCK_AGENTAPI_JS = r"""
import { appendFileSync } from 'node:fs';

const logFile = process.env.TTM_MOCK_CALL_LOG || '';
const args = process.argv.slice(2); // ['agentapi', subcommand, ...]
const record = {
  args,
  projectIdEnv: process.env.ANTIGRAVITY_PROJECT_ID || '',
};
if (logFile) {
  appendFileSync(logFile, JSON.stringify(record) + '\n', 'utf8');
}

const sub = args[1] || '';
if (sub === 'get-conversation-metadata') {
  process.stdout.write(JSON.stringify({
    response: {
      conversationMetadata: {
        metadata: {
          projectId: 'proj-mock-42',
        },
      },
    },
  }) + '\n');
  process.exit(0);
}

if (sub === 'new-conversation') {
  if (process.env.TTM_MOCK_FAIL_SPAWN === '1') {
    process.stderr.write('simulated spawn failure\n');
    process.exit(2);
  }
  const cid = process.env.TTM_MOCK_TARGET_CID || '22222222-3333-4444-5555-666666666666';
  process.stdout.write(JSON.stringify({
    response: {
      conversationId: cid,
    },
  }) + '\n');
  process.exit(0);
}

process.stderr.write(`unknown mock subcommand: ${sub}\n`);
process.exit(1);
"""


@unittest.skipUnless(shutil.which("node"), "Node.js is required for relay_engine.mjs tests")
class TestAutoRelayEndToEnd(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.state_dir = self.root / "relay_state"
        self.conv_db_dir = self.root / "conversations"
        self.ws_dir = self.root / "workspace_alpha"
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.conv_db_dir.mkdir(parents=True, exist_ok=True)
        (self.ws_dir / ".memory_cache").mkdir(parents=True, exist_ok=True)

        self.mock_js = self.root / "mock_agentapi.mjs"
        self.mock_js.write_text(MOCK_AGENTAPI_JS, encoding="utf-8")
        self.call_log = self.root / "agentapi_calls.jsonl"

        self.base_env = os.environ.copy()
        self.base_env.update({
            "TTM_RELAY_STATE_DIR": str(self.state_dir),
            "TTM_CONV_DB_DIR": str(self.conv_db_dir),
            "TTM_AGENTAPI_MOCK_JS": str(self.mock_js),
            "TTM_MOCK_CALL_LOG": str(self.call_log),
            "TTM_RELAY_SPAWN_DELAY_MS": "20",
            "PYTHONIOENCODING": "utf-8",
        })

    def tearDown(self):
        self._tmp.cleanup()

    def _run_node_eval(self, esm_code: str, extra_env: dict | None = None) -> dict:
        env = dict(self.base_env)
        if extra_env:
            env.update(extra_env)
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", esm_code],
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            check=True,
        )
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_daemon_poke_relay_end_to_end_and_config_actions(self):
        hook_script = _resolve_context_guard_hook()
        engine_uri = RELAY_ENGINE_MJS.as_uri()
        source_cid = "11111111-2222-3333-4444-555555555555"
        target_cid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"

        daemon_script = self.root / "run_daemon.mjs"
        daemon_script.write_text(
            f"""
import {{ startRelayDaemon }} from {json.dumps(engine_uri)};
await startRelayDaemon();
setTimeout(() => process.exit(0), 15000);
""",
            encoding="utf-8",
        )

        env = dict(self.base_env)
        env["TTM_MOCK_TARGET_CID"] = target_cid

        daemon_proc = subprocess.Popen(
            ["node", str(daemon_script)],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        try:
            ep_file = self.state_dir / "sidecar_endpoint.json"
            deadline = time.time() + 8.0
            while time.time() < deadline and not ep_file.is_file():
                time.sleep(0.05)
            self.assertTrue(ep_file.is_file(), "sidecar_endpoint.json was not created by startRelayDaemon")

            ep_data = json.loads(ep_file.read_text(encoding="utf-8"))
            self.assertEqual(ep_data["host"], "127.0.0.1")
            self.assertGreater(int(ep_data["port"]), 0)
            self.assertEqual(len(ep_data["token"]), 32)

            relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
            relay_md.write_text(
                "<!-- AUTO_RELAY: READY -->\n"
                "# Stage 1B 自动接力引擎实装验收\n"
                "- 已完成：Stop 钩子入队\n"
                "- 待完成：Sidecar 自动点火新会话\n",
                encoding="utf-8",
            )

            stop_payload = json.dumps({
                "conversationId": source_cid,
                "workspacePaths": [str(self.ws_dir)],
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
            }).encode("utf-8")

            hook_res = subprocess.run(
                [sys.executable, str(hook_script), "--event", "Stop"],
                input=stop_payload,
                env=env,
                capture_output=True,
                timeout=20,
                check=True,
            )
            self.assertEqual(json.loads(hook_res.stdout.decode("utf-8").strip()), {})

            state_file = self.state_dir / "relay_state.json"
            spawned_job = None
            deadline = time.time() + 8.0
            while time.time() < deadline:
                if state_file.is_file():
                    try:
                        cur = json.loads(state_file.read_text(encoding="utf-8"))
                        jobs = cur.get("jobs") or []
                        if jobs and jobs[-1].get("status") in ("spawned", "failed"):
                            spawned_job = jobs[-1]
                            break
                    except Exception:
                        pass
                time.sleep(0.05)

            self.assertIsNotNone(spawned_job, "Relay job did not complete within timeout")
            self.assertEqual(spawned_job["status"], "spawned", f"Unexpected job state: {spawned_job}")
            self.assertEqual(spawned_job["targetConversationId"], target_cid)
            self.assertEqual(spawned_job["projectId"], "proj-mock-42")
            self.assertEqual(spawned_job["title"], "🔗 [Auto-Relay #1] Stage 1B 自动接力引擎实装验收")

            calls = [
                json.loads(line)
                for line in self.call_log.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0]["args"], ["agentapi", "get-conversation-metadata", source_cid])
            self.assertEqual(calls[1]["args"][0:2], ["agentapi", "new-conversation"])
            self.assertEqual(calls[1]["args"][2], "--title=🔗 [Auto-Relay #1] Stage 1B 自动接力引擎实装验收")
            self.assertTrue(
                calls[1]["args"][3].startswith(
                    f"[🔗 Three-Tier Memory 自动跨窗接力 #1/5 | 前序会话: {source_cid}]"
                )
            )
            self.assertEqual(calls[1]["projectIdEnv"], "proj-mock-42")
        finally:
            daemon_proc.terminate()
            try:
                daemon_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                daemon_proc.kill()
                daemon_proc.wait(timeout=5)
            if daemon_proc.stderr:
                daemon_proc.stderr.close()

        # Verify getRelayUiStatus for both source (outgoing_relay) and target (incoming_relay)
        ui_check = self._run_node_eval(
            f"""
import {{ getRelayUiStatus, applyRelayConfigAction, normWsKey }} from {json.dumps(engine_uri)};
const ws = {json.dumps(str(self.ws_dir))};
const srcStatus = getRelayUiStatus(ws, {json.dumps(source_cid)});
const dstStatus = getRelayUiStatus(ws, {json.dumps(target_cid)});
const toggledOff = applyRelayConfigAction({{ action: 'toggle', enabled: false, workspace: ws, conversationId: {json.dumps(source_cid)} }});
const setMax = applyRelayConfigAction({{ action: 'set_max_hops', max_auto_hops: 80, workspace: ws }});
const setMaxClamp = applyRelayConfigAction({{ action: 'set_max_hops', max_auto_hops: 150, workspace: ws }});
const resetRes = applyRelayConfigAction({{ action: 'reset_hops' }});
console.log(JSON.stringify({{ wsKey: normWsKey(ws), srcStatus, dstStatus, toggledOff, setMax, setMaxClamp, resetRes }}));
"""
        )

        src_status = ui_check["srcStatus"]
        self.assertTrue(src_status["enabled"])
        self.assertEqual(src_status["current_hops"], 1)
        self.assertEqual(src_status["max_auto_hops"], 5)
        self.assertFalse(src_status["paused_hop_limit"])
        self.assertIsNotNone(src_status["outgoing_relay"])
        self.assertEqual(src_status["outgoing_relay"]["targetConversationId"], target_cid)
        self.assertIsNone(src_status["incoming_relay"])

        dst_status = ui_check["dstStatus"]
        self.assertIsNotNone(dst_status["incoming_relay"])
        self.assertEqual(dst_status["incoming_relay"]["sourceConversationId"], source_cid)
        self.assertIsNone(dst_status["outgoing_relay"])

        self.assertFalse(ui_check["toggledOff"]["enabled"])
        self.assertEqual(ui_check["setMax"]["max_auto_hops"], 80)
        self.assertEqual(ui_check["setMaxClamp"]["max_auto_hops"], 100)
        self.assertEqual(ui_check["resetRes"]["current_hops"], 0)
        self.assertFalse(ui_check["resetRes"]["paused_hop_limit"])

    def test_failed_spawn_marks_failed_without_infinite_retry(self):
        engine_uri = RELAY_ENGINE_MJS.as_uri()
        source_cid = "99999999-8888-7777-6666-555555555555"
        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# 异常测试\n", encoding="utf-8")

        res = self._run_node_eval(
            f"""
import {{ saveRelayState, processRelayQueue, getRelayUiStatus, normWsKey }} from {json.dumps(engine_uri)};
const ws = {json.dumps(str(self.ws_dir))};
saveRelayState({{
  enabled: true,
  max_auto_hops: 5,
  workspaces: {{}},
  dispatched_fingerprints: [],
  jobs: [{{
    id: 'failjob001',
    workspace: ws,
    workspaceKey: normWsKey(ws),
    relayFile: {json.dumps(str(relay_md))},
    sourceConversationId: {json.dumps(source_cid)},
    hopIndex: 1,
    maxHops: 5,
    status: 'pending',
  }}],
}});
await processRelayQueue();
await processRelayQueue();
console.log(JSON.stringify(getRelayUiStatus(ws, {json.dumps(source_cid)})));
""",
            extra_env={"TTM_MOCK_FAIL_SPAWN": "1"},
        )

        self.assertIsNone(res["outgoing_relay"])
        self.assertIsNotNone(res["last_failed_job"])
        self.assertEqual(res["last_failed_job"]["id"], "failjob001")
        self.assertIn("simulated spawn failure", res["last_failed_job"]["error"])

        calls = [
            json.loads(line)
            for line in self.call_log.read_text(encoding="utf-8").splitlines()
            if line.strip() and json.loads(line)["args"][1] == "new-conversation"
        ]
        self.assertEqual(len(calls), 1, "Failed job must not retry in a loop")

    def test_watermark_config_and_slim_auto_relay_prompt(self):
        engine_uri = RELAY_ENGINE_MJS.as_uri()
        res = self._run_node_eval(
            f"""
import {{
  DEFAULT_WARN_RATIO,
  LARGE_WINDOW_ADAPTIVE_RATIO,
  getRelayUiStatus,
  applyRelayConfigAction,
  loadRelayState,
  buildAutoRelayPrompt,
}} from {json.dumps(engine_uri)};
const ws = {json.dumps(str(self.ws_dir))};
const initial = getRelayUiStatus(ws, '');
const clampLow = applyRelayConfigAction({{ action: 'set_watermark', warn_ratio: 0.25, workspace: ws }});
const clampHigh = applyRelayConfigAction({{ action: 'set_watermark', warn_ratio: 0.95, workspace: ws }});
const custom = applyRelayConfigAction({{
  action: 'set_watermark',
  warn_ratio: 0.654,
  adaptive_large_window: false,
  workspace: ws,
}});
const persisted = loadRelayState();
const prompt = buildAutoRelayPrompt({{ hopIndex: 2, maxHops: 5, sourceConversationId: 'cid-prev-99' }});
console.log(JSON.stringify({{
  DEFAULT_WARN_RATIO,
  LARGE_WINDOW_ADAPTIVE_RATIO,
  initial,
  clampLow,
  clampHigh,
  custom,
  persisted,
  prompt,
}}));
"""
        )
        self.assertEqual(res["DEFAULT_WARN_RATIO"], 0.72)
        self.assertEqual(res["LARGE_WINDOW_ADAPTIVE_RATIO"], 0.62)
        self.assertEqual(res["initial"]["warn_ratio"], 0.72)
        self.assertTrue(res["initial"]["adaptive_large_window"])
        self.assertEqual(res["clampLow"]["warn_ratio"], 0.45)
        self.assertEqual(res["clampHigh"]["warn_ratio"], 0.85)
        self.assertEqual(res["custom"]["warn_ratio"], 0.65)
        self.assertFalse(res["custom"]["adaptive_large_window"])
        self.assertEqual(res["persisted"]["warn_ratio"], 0.65)
        self.assertFalse(res["persisted"]["adaptive_large_window"])

        prompt_lines = res["prompt"].splitlines()
        self.assertEqual(
            prompt_lines[0],
            "[🔗 Three-Tier Memory 自动跨窗接力 #2/5 | 前序会话: cid-prev-99]",
        )
        self.assertIn(".memory_cache/SESSION_RELAY.md", res["prompt"])
        self.assertIn(".memory_cache/SESSION_RELAY.consumed.md", res["prompt"])
        self.assertIn("neural_wakeup", res["prompt"])
        self.assertIn("<= 4 KB", res["prompt"])
        self.assertIn("<!-- AUTO_RELAY: READY -->", res["prompt"])

    def test_dynamic_thresholds_and_manual_stop_dual_brain_guard(self):
        import contextlib
        import importlib.util
        import sqlite3

        hook_script = _resolve_context_guard_hook()
        spec = importlib.util.spec_from_file_location("cgh_stage1b_test", str(hook_script))
        self.assertIsNotNone(spec)
        cgh = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cgh)

        # 1. resolve_effective_thresholds matrix: default 256k, custom warn_ratio, and 512k adaptive 0.62 linkage
        self.assertEqual(
            cgh.resolve_effective_thresholds(256_000, {"warn_ratio": 0.72, "adaptive_large_window": True}),
            (0.72, 0.84, 0.90),
        )
        self.assertEqual(
            cgh.resolve_effective_thresholds(256_000, {"warn_ratio": 0.60, "adaptive_large_window": True}),
            (0.60, 0.68, 0.76),
        )
        self.assertEqual(
            cgh.resolve_effective_thresholds(256_000, {"warn_ratio": 0.85, "adaptive_large_window": True}),
            (0.85, 0.88, 0.93),
        )
        self.assertEqual(
            cgh.resolve_effective_thresholds(512_000, {"warn_ratio": 0.72, "adaptive_large_window": True}),
            (0.62, 0.70, 0.78),
        )
        self.assertEqual(
            cgh.resolve_effective_thresholds(512_000, {"warn_ratio": 0.50, "adaptive_large_window": True}),
            (0.50, 0.58, 0.66),
        )
        self.assertEqual(
            cgh.resolve_effective_thresholds(512_000, {"warn_ratio": 0.75, "adaptive_large_window": False}),
            (0.75, 0.84, 0.90),
        )

        # 2. Manual mode (enabled=False) still enforces custom/512k warn threshold + <= 4 KB slim relay contract
        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": False,
                    "warn_ratio": 0.72,
                    "adaptive_large_window": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "jobs": [],
                }
            ),
            encoding="utf-8",
        )
        old_env_dir = os.environ.get("TTM_RELAY_STATE_DIR")
        os.environ["TTM_RELAY_STATE_DIR"] = str(self.state_dir)
        try:
            # 320k / 512k = 62.5% >= 62% adaptive threshold (would NOT have triggered under rigid 72%)
            below_62 = cgh.handle_pre_invocation({"used_tokens": 310_000, "budget": 512_000, "is_subagent": False})
            self.assertEqual(below_62, {})
            above_62 = cgh.handle_pre_invocation({"used_tokens": 320_000, "budget": 512_000, "is_subagent": False})
            warn_msg = above_62["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("[上下文水位预警", warn_msg)
            self.assertIn("512k", warn_msg)
            self.assertIn("<= 4 KB", warn_msg)
            self.assertNotIn("<!-- AUTO_RELAY: READY -->", warn_msg)  # Manual mode advice
        finally:
            if old_env_dir is None:
                os.environ.pop("TTM_RELAY_STATE_DIR", None)
            else:
                os.environ["TTM_RELAY_STATE_DIR"] = old_env_dir

        # 3. Manual Stop (enabled=False): still crystallizes relay_checkpoint into right_brain.db AND refreshes hippocampus.db
        docs_dir = self.ws_dir / "docs"
        src_dir = self.ws_dir / "src"
        docs_dir.mkdir(parents=True, exist_ok=True)
        src_dir.mkdir(parents=True, exist_ok=True)
        (src_dir / "demo_mod.py").write_text(
            "def alpha_manual_stop_target(x: int) -> int:\n    return x + 1\n",
            encoding="utf-8",
        )
        (docs_dir / "PROJECT_NEURONS.json").write_text(
            json.dumps(
                {
                    "version": "3.0",
                    "neurons": {
                        "NEURON_DEMO": {
                            "name": "Demo Neuron",
                            "source_files": ["src/demo_mod.py"],
                            "anchor_symbols": ["alpha_manual_stop_target"],
                            "core_invariants": [],
                        }
                    },
                    "synaptic_edges": [],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.write_text(
            "# 手动换窗薄交接单\n"
            "- 当棒靶标：src/demo_mod.py `alpha_manual_stop_target`\n"
            "- 锁定决策：关闭自动接力时同样沉淀双脑\n",
            encoding="utf-8",
        )

        stop_payload = json.dumps(
            {
                "conversationId": "manual-stop-cid-01",
                "workspacePaths": [str(self.ws_dir)],
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
            }
        ).encode("utf-8")

        hook_res = subprocess.run(
            [sys.executable, str(hook_script), "--event", "Stop"],
            input=stop_payload,
            env=self.base_env,
            capture_output=True,
            timeout=20,
            check=True,
        )
        self.assertEqual(json.loads(hook_res.stdout.decode("utf-8").strip()), {})

        # Auto-relay queue must stay empty because enabled=False
        after_state = json.loads(state_file.read_text(encoding="utf-8"))
        self.assertEqual(after_state.get("jobs", []), [])

        # Left-brain hippocampus.db must be refreshed and contain alpha_manual_stop_target
        hippo_db = self.ws_dir / ".memory_cache" / "hippocampus.db"
        self.assertTrue(hippo_db.is_file(), "Stop hook should incrementally refresh hippocampus.db")
        with contextlib.closing(sqlite3.connect(str(hippo_db))) as conn:
            sym_rows = conn.execute(
                "SELECT symbol FROM code_symbols WHERE bare_name = ?",
                ("alpha_manual_stop_target",),
            ).fetchall()
        self.assertEqual(len(sym_rows), 1)

        # Right-brain right_brain.db must contain crystallized relay_checkpoint
        rb_db = self.ws_dir / ".memory_cache" / "right_brain.db"
        self.assertTrue(rb_db.is_file(), "Stop hook should crystallize SESSION_RELAY.md even when enabled=False")
        with contextlib.closing(sqlite3.connect(str(rb_db))) as conn:
            ckpt_rows = conn.execute(
                "SELECT title, summary, tags_json FROM memory_nodes WHERE tags_json LIKE '%relay_checkpoint%'"
            ).fetchall()
        self.assertEqual(len(ckpt_rows), 1)
        self.assertIn("alpha_manual_stop_target", ckpt_rows[0][1])

    def test_poke_backfill_route_auth_callback_and_hook_helper(self) -> None:
        """POST /poke-backfill enforces x-relay-token auth, triggers onPokeBackfill callback, and integrates with hook helper."""
        import importlib.util
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        repo_dir = Path(__file__).resolve().parents[3]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()
        hook_script = repo_dir / "tools" / "context_guard_hook.py"
        if not hook_script.is_file():
            hook_script = repo_dir / "installer" / "payload" / "skills" / "three-tier-memory" / "scripts" / "context_guard_hook.py"

        node_driver = f"""
import http from 'node:http';
import {{ startRelayDaemon }} from 'file:///{relay_mjs}';

let pokeCount = 0;
const daemon = await startRelayDaemon({{
  onPokeBackfill: () => {{ pokeCount += 1; }},
}});

function post(path, tokenHeader) {{
  return new Promise((resolve, reject) => {{
    const req = http.request({{
      hostname: '127.0.0.1',
      port: daemon.port,
      path,
      method: 'POST',
      agent: false,
      headers: {{
        'Content-Type': 'application/json',
        'Connection': 'close',
        ...(tokenHeader !== undefined ? {{ 'X-Relay-Token': tokenHeader }} : {{}}),
      }},
    }}, (res) => {{
      let body = '';
      res.on('data', (c) => {{ body += c; }});
      res.on('end', () => resolve({{ status: res.statusCode, body }}));
    }});
    req.on('error', reject);
    req.end('{{}}');
  }});
}}

const badRes = await post('/poke-backfill', 'wrong-token');
const countAfterBad = pokeCount;
const okRes = await post('/poke-backfill', daemon.token);
const countAfterOk = pokeCount;

// Signal ready for external Python hook helper probe, then wait briefly on stdin EOF
process.stdout.write(JSON.stringify({{
  phase: 'ready',
  port: daemon.port,
  badStatus: badRes.status,
  countAfterBad,
  okStatus: okRes.status,
  okBody: JSON.parse(okRes.body),
  countAfterOk,
}}) + '\\n');

await new Promise((resolve) => {{
  process.stdin.resume();
  process.stdin.once('end', resolve);
  process.stdin.once('close', resolve);
}});

await daemon.close();
process.stdout.write(JSON.stringify({{ phase: 'done', finalCount: pokeCount }}) + '\\n', () => {{
  process.exit(0);
}});
"""
        proc = subprocess.Popen(
            ["node", "--input-type=module", "-e", node_driver],
            cwd=str(plugin_dir),
            env=self.base_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        try:
            assert proc.stdout is not None and proc.stdin is not None
            ready_line = proc.stdout.readline().strip()
            if not ready_line:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                err_text = proc.stderr.read() if proc.stderr else ""
                self.fail(f"Daemon did not report ready; stderr={err_text}")
            ready = json.loads(ready_line)
            self.assertEqual(ready["badStatus"], 403)
            self.assertEqual(ready["countAfterBad"], 0)
            self.assertEqual(ready["okStatus"], 200)
            self.assertEqual(ready["okBody"], {"ok": True, "scheduled": True})
            self.assertEqual(ready["countAfterOk"], 1)

            # Verify Python hook helper _poke_sidecar_backfill triggers the callback via sidecar_endpoint.json
            spec = importlib.util.spec_from_file_location("cgh_poke_test", str(hook_script))
            assert spec and spec.loader
            cgh = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cgh)
            cgh._poke_sidecar_backfill(str(self.state_dir))

            proc.stdin.close()
            done_line = proc.stdout.readline().strip()
            proc.wait(timeout=10)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr.read() if proc.stderr else "")
            done = json.loads(done_line)
            self.assertEqual(done["finalCount"], 2)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass

    def test_stale_ls_port_auto_rediscovers_live_hub_and_retries(self) -> None:
        """Stale dead LS port triggers hub_*.json live rediscovery, CSRF refresh, and succeeds on single retry."""
        import socket
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        live_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        dead_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            live_sock.bind(("127.0.0.1", 0))
            live_sock.listen(5)
            live_port = live_sock.getsockname()[1]

            dead_sock.bind(("127.0.0.1", 0))
            dead_port = dead_sock.getsockname()[1]
            dead_sock.close()

            discovery_dir = self.state_dir / "daemon_hubs_reconnect"
            discovery_dir.mkdir(parents=True, exist_ok=True)
            (discovery_dir / "hub_live.json").write_text(
                json.dumps(
                    {
                        "pid": os.getpid(),
                        "httpPort": live_port,
                        "httpsPort": 0,
                        "csrfToken": "csrf-refreshed-live-token",
                    }
                ),
                encoding="utf-8",
            )

            log_file = self.state_dir / "mock_reconnect_calls.jsonl"
            mock_js = self.state_dir / "mock_agentapi_reconnect.mjs"
            mock_js.write_text(
                f"""import {{ appendFileSync }} from 'node:fs';
const args = process.argv.slice(2);
const lsAddr = String(process.env.ANTIGRAVITY_LS_ADDRESS || '');
const csrf = String(process.env.ANTIGRAVITY_CSRF_TOKEN || '');
const hasSourceMeta = Object.prototype.hasOwnProperty.call(process.env, 'ANTIGRAVITY_SOURCE_METADATA');
appendFileSync({json.dumps(str(log_file))}, JSON.stringify({{ args, lsAddr, csrf, hasSourceMeta }}) + '\\n', 'utf8');

if (lsAddr.includes(':{dead_port}')) {{
  process.stderr.write('Warning: failed to record sidecar event: Post "http://[::1]:{dead_port}/exa": dial tcp [::1]:{dead_port}: connectex: No connection could be made because the target machine actively refused it.\\n');
  process.exit(1);
}}
if (lsAddr.includes(':{live_port}') && csrf === 'csrf-refreshed-live-token' && !hasSourceMeta) {{
  if (args.includes('get-conversation-metadata')) {{
    process.stdout.write(JSON.stringify({{ response: {{ conversationMetadata: {{ metadata: {{ projectId: 'proj-reconnected' }} }} }} }}) + '\\n');
    process.exit(0);
  }}
  if (args.includes('new-conversation')) {{
    process.stdout.write(JSON.stringify({{ response: {{ conversationId: '11111111-2222-4333-8444-555555555555' }} }}) + '\\n');
    process.exit(0);
  }}
}}
process.stderr.write(`unexpected env addr=${{lsAddr}} csrf=${{csrf}} hasSourceMeta=${{hasSourceMeta}}\\n`);
process.exit(2);
""",
                encoding="utf-8",
            )

            relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
            relay_md.parent.mkdir(parents=True, exist_ok=True)
            relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# Stale LS Auto Reconnect\n", encoding="utf-8")

            state_file = self.state_dir / "relay_state.json"
            state_file.write_text(
                json.dumps(
                    {
                        "enabled": True,
                        "max_auto_hops": 5,
                        "workspaces": {},
                        "dispatched_fingerprints": [],
                        "jobs": [
                            {
                                "id": "job-stale-ls-1",
                                "status": "pending",
                                "workspace": str(self.ws_dir),
                                "workspaceKey": str(self.ws_dir).replace("\\", "/").lower(),
                                "sourceConversationId": "00000000-0000-4000-8000-000000000001",
                                "relayFile": str(relay_md),
                                "hopIndex": 1,
                                "maxHops": 5,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            env = {
                **self.base_env,
                "TTM_AGENTAPI_MOCK_JS": str(mock_js),
                "TTM_LS_DISCOVERY_DIR": str(discovery_dir),
                "TTM_RELAY_SPAWN_DELAY_MS": "0",
                "ANTIGRAVITY_LS_ADDRESS": f"http://[::1]:{dead_port}",
                "ANTIGRAVITY_CSRF_TOKEN": "stale-csrf-token",
                "ANTIGRAVITY_SOURCE_METADATA": "stale-source-meta",
            }
            driver = f"""
import {{ processRelayQueue, resetLsEndpointCache }} from 'file:///{relay_mjs}';
resetLsEndpointCache();
await processRelayQueue();
"""
            res = subprocess.run(
                ["node", "--input-type=module", "-e", driver],
                cwd=str(plugin_dir),
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")

            after = json.loads(state_file.read_text(encoding="utf-8"))
            job = after["jobs"][0]
            self.assertEqual(job["status"], "spawned", msg=f"job={job}")
            self.assertEqual(job["targetConversationId"], "11111111-2222-4333-8444-555555555555")
            self.assertEqual(job["projectId"], "proj-reconnected")

            calls = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertGreaterEqual(len(calls), 3)
            self.assertIn(f":{dead_port}", calls[0]["lsAddr"])
            self.assertEqual(calls[0]["csrf"], "stale-csrf-token")
            self.assertTrue(calls[0]["hasSourceMeta"])
            self.assertIn(f":{live_port}", calls[-1]["lsAddr"])
            self.assertEqual(calls[-1]["csrf"], "csrf-refreshed-live-token")
            self.assertFalse(calls[-1]["hasSourceMeta"])
        finally:
            try:
                live_sock.close()
            except Exception:
                pass
            try:
                dead_sock.close()
            except Exception:
                pass

    def test_superseded_daemon_ownership_fencing_refuses_hijack(self) -> None:
        """Superseded daemon stops itself via onSuperseded and leaves pending jobs untouched."""
        import time
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        invoked_marker = self.state_dir / "superseded_should_not_run.txt"
        mock_js = self.state_dir / "mock_agentapi_superseded.mjs"
        mock_js.write_text(
            f"""import {{ writeFileSync }} from 'node:fs';
writeFileSync({json.dumps(str(invoked_marker))}, 'hijacked', 'utf8');
process.exit(1);
""",
            encoding="utf-8",
        )

        driver = f"""
import {{ startRelayDaemon }} from 'file:///{relay_mjs}';
let resolvedSuperseded;
const supersededPromise = new Promise((r) => {{ resolvedSuperseded = r; }});
const daemon = await startRelayDaemon({{
  onSuperseded: (info) => resolvedSuperseded(info),
}});
process.stdout.write(JSON.stringify({{ phase: 'ready', pid: daemon.pid, instance_id: daemon.instance_id }}) + '\\n');
const info = await Promise.race([
  supersededPromise,
  new Promise((_, rej) => setTimeout(() => rej(new Error('timeout waiting for onSuperseded')), 8000)),
]);
process.stdout.write(JSON.stringify({{ phase: 'superseded', reason: info?.reason || '' }}) + '\\n', () => {{
  process.exit(0);
}});
"""
        env = {
            **self.base_env,
            "TTM_AGENTAPI_MOCK_JS": str(mock_js),
            "TTM_RELAY_POLL_INTERVAL_MS": "120",
            "TTM_RELAY_SPAWN_DELAY_MS": "0",
        }
        proc = subprocess.Popen(
            ["node", "--input-type=module", "-e", driver],
            cwd=str(plugin_dir),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        try:
            assert proc.stdout is not None
            ready_line = proc.stdout.readline().strip()
            if not ready_line:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                err_text = proc.stderr.read() if proc.stderr else ""
                self.fail(f"daemon failed to start; stderr={err_text}")
            ready = json.loads(ready_line)
            self.assertEqual(ready["phase"], "ready")
            self.assertTrue(ready["instance_id"])

            # Overwrite sidecar_endpoint.json with a newer live owner (current Python test runner PID)
            endpoint_file = self.state_dir / "sidecar_endpoint.json"
            endpoint_file.write_text(
                json.dumps(
                    {
                        "host": "127.0.0.1",
                        "port": 65432,
                        "token": "newer-live-token",
                        "pid": os.getpid(),
                        "instance_id": "newer-live-owner-id",
                        "updated_at": time.time(),
                        "updatedAt": time.time(),
                    }
                ),
                encoding="utf-8",
            )

            # Enqueue a pending job; old daemon MUST NOT touch it
            state_file = self.state_dir / "relay_state.json"
            state_file.write_text(
                json.dumps(
                    {
                        "enabled": True,
                        "max_auto_hops": 5,
                        "workspaces": {},
                        "dispatched_fingerprints": [],
                        "jobs": [
                            {
                                "id": "job-must-stay-pending",
                                "status": "pending",
                                "workspace": str(self.ws_dir),
                                "workspaceKey": str(self.ws_dir).replace("\\", "/").lower(),
                                "sourceConversationId": "00000000-0000-4000-8000-000000000002",
                                "relayFile": str(self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"),
                                "hopIndex": 1,
                                "maxHops": 5,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            sup_line = proc.stdout.readline().strip()
            proc.wait(timeout=10)
            self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr.read() if proc.stderr else ''}")
            sup = json.loads(sup_line)
            self.assertEqual(sup["phase"], "superseded")
            self.assertTrue(sup["reason"])

            after = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(after["jobs"][0]["status"], "pending")
            self.assertFalse(invoked_marker.exists(), "Superseded daemon must never invoke agentapi")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass

    def test_nonfatal_sidecar_event_warning_with_valid_cid_succeeds(self) -> None:
        """Non-fatal sidecar event warning on stderr with valid conversationId succeeds on both exit 0 and exit 1."""
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.parent.mkdir(parents=True, exist_ok=True)
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# Sidecar Warning Tolerance\n", encoding="utf-8")

        cases = [
            (0, "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeee0"),
            (1, "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeee1"),
        ]
        for exit_code, expected_cid in cases:
            with self.subTest(exit_code=exit_code):
                mock_js = self.state_dir / f"mock_sidecar_warn_{exit_code}.mjs"
                mock_js.write_text(
                    f"""const args = process.argv.slice(2);
process.stderr.write('Warning: failed to record sidecar event: Post "http://[::1]:59999/ev": dial tcp [::1]:59999: connectex: actively refused\\n');
if (args.includes('get-conversation-metadata')) {{
  process.stdout.write(JSON.stringify({{ response: {{ conversationMetadata: {{ metadata: {{ projectId: 'proj-warn' }} }} }} }}) + '\\n');
  process.exit(0);
}}
process.stdout.write(JSON.stringify({{ response: {{ conversationId: '{expected_cid}' }} }}) + '\\n');
process.exit({exit_code});
""",
                    encoding="utf-8",
                )
                state_file = self.state_dir / "relay_state.json"
                state_file.write_text(
                    json.dumps(
                        {
                            "enabled": True,
                            "max_auto_hops": 5,
                            "workspaces": {},
                            "dispatched_fingerprints": [],
                            "jobs": [
                                {
                                    "id": f"job-warn-{exit_code}",
                                    "status": "pending",
                                    "workspace": str(self.ws_dir),
                                    "workspaceKey": str(self.ws_dir).replace("\\", "/").lower(),
                                    "sourceConversationId": "00000000-0000-4000-8000-000000000003",
                                    "relayFile": str(relay_md),
                                    "hopIndex": 1,
                                    "maxHops": 5,
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                empty_hub_dir = self.state_dir / "daemon_hubs_cid_empty"
                empty_hub_dir.mkdir(parents=True, exist_ok=True)
                env = {
                    **self.base_env,
                    "TTM_AGENTAPI_MOCK_JS": str(mock_js),
                    "TTM_LS_DISCOVERY_DIR": str(empty_hub_dir),
                    "TTM_RELAY_SPAWN_DELAY_MS": "0",
                }
                res = subprocess.run(
                    ["node", "--input-type=module", "-e", f"import {{ processRelayQueue }} from 'file:///{relay_mjs}'; await processRelayQueue();"],
                    cwd=str(plugin_dir),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=15,
                )
                self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
                after = json.loads(state_file.read_text(encoding="utf-8"))
                job = after["jobs"][0]
                self.assertEqual(job["status"], "spawned", msg=f"job={job}")
                self.assertEqual(job["targetConversationId"], expected_cid)
                self.assertNotIn("error", job)

    def test_unreachable_ls_without_live_hub_surfaces_friendly_recovery_error(self) -> None:
        """When LS is unreachable and no live hub exists, job fails with friendly recovery guidance."""
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        empty_hub_dir = self.state_dir / "daemon_hubs_empty"
        empty_hub_dir.mkdir(parents=True, exist_ok=True)

        mock_js = self.state_dir / "mock_unreachable.mjs"
        mock_js.write_text(
            """process.stderr.write('Warning: failed to record sidecar event: dial tcp [::1]:59998: connectex: No connection could be made because the target machine actively refused it.\\n');
process.exit(1);
""",
            encoding="utf-8",
        )

        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.parent.mkdir(parents=True, exist_ok=True)
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# Unreachable Backend\n", encoding="utf-8")

        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "jobs": [
                        {
                            "id": "job-unreachable-1",
                            "status": "pending",
                            "workspace": str(self.ws_dir),
                            "workspaceKey": str(self.ws_dir).replace("\\", "/").lower(),
                            "sourceConversationId": "00000000-0000-4000-8000-000000000004",
                            "relayFile": str(relay_md),
                            "hopIndex": 1,
                            "maxHops": 5,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        env = {
            **self.base_env,
            "TTM_AGENTAPI_MOCK_JS": str(mock_js),
            "TTM_LS_DISCOVERY_DIR": str(empty_hub_dir),
            "TTM_RELAY_SPAWN_DELAY_MS": "0",
            "ANTIGRAVITY_LS_ADDRESS": "http://[::1]:59998",
        }
        res = subprocess.run(
            ["node", "--input-type=module", "-e", f"import {{ processRelayQueue, resetLsEndpointCache }} from 'file:///{relay_mjs}'; resetLsEndpointCache(); await processRelayQueue();"],
            cwd=str(plugin_dir),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
        after = json.loads(state_file.read_text(encoding="utf-8"))
        job = after["jobs"][0]
        self.assertEqual(job["status"], "failed")
        err_msg = job.get("error", "")
        self.assertIn("重载", err_msg)
        self.assertIn("新建会话", err_msg)
        self.assertIn("继续", err_msg)

    def test_discover_live_ls_endpoint_skips_dead_pid_prefers_live_hub(self) -> None:
        """Newer hub JSON owned by a dead PID is skipped in favor of older live PID reachable hub."""
        import socket
        import time
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        # Spawn and wait for a trivial child to guarantee a dead PID
        dead_proc = subprocess.Popen(
            [sys.executable, "-c", "pass"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        dead_pid = dead_proc.pid
        dead_proc.wait(timeout=10)

        live_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        decoy_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            live_sock.bind(("127.0.0.1", 0))
            live_sock.listen(5)
            live_port = live_sock.getsockname()[1]

            decoy_sock.bind(("127.0.0.1", 0))
            decoy_sock.listen(5)
            decoy_port = decoy_sock.getsockname()[1]

            discovery_dir = self.state_dir / "daemon_hubs_dead_pid"
            discovery_dir.mkdir(parents=True, exist_ok=True)

            live_hub = discovery_dir / f"hub_{os.getpid()}.json"
            dead_hub = discovery_dir / f"hub_{dead_pid}.json"

            live_hub.write_text(
                json.dumps(
                    {
                        "pid": os.getpid(),
                        "httpPort": live_port,
                        "httpsPort": 0,
                        "csrfToken": "csrf-live-hub",
                    }
                ),
                encoding="utf-8",
            )
            dead_hub.write_text(
                json.dumps(
                    {
                        "pid": dead_pid,
                        "httpPort": decoy_port,
                        "httpsPort": 0,
                        "csrfToken": "csrf-dead-hub",
                    }
                ),
                encoding="utf-8",
            )

            now = time.time()
            os.utime(live_hub, (now - 60, now - 60))
            os.utime(dead_hub, (now, now))

            driver = f"""
import {{ discoverLiveLsEndpoint }} from 'file:///{relay_mjs}';
const ep = await discoverLiveLsEndpoint({{ discoveryDir: {json.dumps(str(discovery_dir))} }});
process.stdout.write(JSON.stringify(ep) + '\\n');
"""
            res = subprocess.run(
                ["node", "--input-type=module", "-e", driver],
                cwd=str(plugin_dir),
                env=self.base_env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
            ep = json.loads(res.stdout.strip())
            self.assertIsNotNone(ep)
            self.assertEqual(ep["pid"], os.getpid())
            self.assertEqual(ep["httpPort"], live_port)
            self.assertEqual(ep["csrfToken"], "csrf-live-hub")
            self.assertEqual(ep["address"], f"http://127.0.0.1:{live_port}")
        finally:
            try:
                live_sock.close()
            except Exception:
                pass
            try:
                decoy_sock.close()
            except Exception:
                pass

    def test_last_failed_job_auto_clears_after_newer_spawned_job(self) -> None:
        """Order #137: historical failed job is auto-cleared once a newer spawned job succeeds for the workspace."""
        import time
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        ws_str = str(self.ws_dir)
        ws_key = ws_str.replace("\\", "/").lower()
        old_cid = "a733443f-0000-4000-8000-000000000001"
        src_cid = "2714e60b-0000-4000-8000-000000000002"
        new_cid = "99999999-1111-4222-8333-444444444444"
        now = time.time()

        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "max_auto_hops": 5,
                    "workspaces": {ws_key: {"workspace": ws_str, "current_hops": 1, "paused_hop_limit": False}},
                    "dispatched_fingerprints": [],
                    "jobs": [
                        {
                            "id": "a2ae8d371754",
                            "status": "failed",
                            "workspace": ws_str,
                            "workspaceKey": ws_key,
                            "sourceConversationId": old_cid,
                            "hopIndex": 1,
                            "maxHops": 5,
                            "createdAt": now - 3 * 86400,
                            "failedAt": now - 3 * 86400 + 2,
                            "error": "Warning: failed to record sidecar event: dial tcp [::1]:4193: connectex: No connection could be made because the target machine actively refused it.",
                        },
                        {
                            "id": "9649ad770d59",
                            "status": "spawned",
                            "workspace": ws_str,
                            "workspaceKey": ws_key,
                            "sourceConversationId": src_cid,
                            "targetConversationId": new_cid,
                            "hopIndex": 1,
                            "maxHops": 5,
                            "createdAt": now - 10,
                            "spawnedAt": now - 5,
                            "title": "🔗 [Auto-Relay #1] Recovered",
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )

        driver = f"""
import {{ getRelayUiStatus }} from 'file:///{relay_mjs}';
const ws = {json.dumps(ws_str)};
const out = {{
  onNew: getRelayUiStatus(ws, {json.dumps(new_cid)}),
  onSrc: getRelayUiStatus(ws, {json.dumps(src_cid)}),
  onWsOnly: getRelayUiStatus(ws, ''),
}};
process.stdout.write(JSON.stringify(out) + '\\n');
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", driver],
            cwd=str(plugin_dir),
            env=self.base_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
        payload = json.loads(res.stdout.strip())
        self.assertIsNone(payload["onNew"]["last_failed_job"])
        self.assertIsNotNone(payload["onNew"]["incoming_relay"])
        self.assertEqual(payload["onNew"]["incoming_relay"]["sourceConversationId"], src_cid)
        self.assertIsNone(payload["onSrc"]["last_failed_job"])
        self.assertIsNotNone(payload["onSrc"]["outgoing_relay"])
        self.assertEqual(payload["onSrc"]["outgoing_relay"]["targetConversationId"], new_cid)
        self.assertIsNone(payload["onWsOnly"]["last_failed_job"])

    def test_last_failed_job_retained_when_latest_job_failed(self) -> None:
        """When the most recent job for the workspace/session failed without a newer recovery, last_failed_job is shown."""
        import time
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        ws_str = str(self.ws_dir)
        ws_key = ws_str.replace("\\", "/").lower()
        prev_cid = "11111111-0000-4000-8000-000000000001"
        active_cid = "22222222-0000-4000-8000-000000000002"
        now = time.time()

        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "jobs": [
                        {
                            "id": "job-older-ok",
                            "status": "spawned",
                            "workspace": ws_str,
                            "workspaceKey": ws_key,
                            "sourceConversationId": prev_cid,
                            "targetConversationId": active_cid,
                            "hopIndex": 1,
                            "maxHops": 5,
                            "createdAt": now - 600,
                            "spawnedAt": now - 595,
                        },
                        {
                            "id": "job-active-fail",
                            "status": "failed",
                            "workspace": ws_str,
                            "workspaceKey": ws_key,
                            "sourceConversationId": active_cid,
                            "hopIndex": 2,
                            "maxHops": 5,
                            "createdAt": now - 15,
                            "failedAt": now - 10,
                            "error": "real active backend failure",
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )

        driver = f"""
import {{ getRelayUiStatus }} from 'file:///{relay_mjs}';
process.stdout.write(JSON.stringify(getRelayUiStatus({json.dumps(ws_str)}, {json.dumps(active_cid)})) + '\\n');
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", driver],
            cwd=str(plugin_dir),
            env=self.base_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
        ui = json.loads(res.stdout.strip())
        self.assertIsNotNone(ui["last_failed_job"])
        self.assertEqual(ui["last_failed_job"]["id"], "job-active-fail")
        self.assertIn("real active backend failure", ui["last_failed_job"]["error"])

    def test_stale_cross_session_failed_job_does_not_pollute_fresh_session(self) -> None:
        """A stale (>30m) or superseded failure from an older conversation must not bleed onto a fresh conversation."""
        import time
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        ws_str = str(self.ws_dir)
        ws_key = ws_str.replace("\\", "/").lower()
        old_cid = "33333333-0000-4000-8000-000000000001"
        fresh_cid = "44444444-0000-4000-8000-000000000002"
        now = time.time()

        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "jobs": [
                        {
                            "id": "job-stale-old-session",
                            "status": "failed",
                            "workspace": ws_str,
                            "workspaceKey": ws_key,
                            "sourceConversationId": old_cid,
                            "hopIndex": 1,
                            "maxHops": 5,
                            "createdAt": now - 7200,
                            "failedAt": now - 7195,
                            "error": "stale failure from 2 hours ago",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        driver = f"""
import {{ getRelayUiStatus }} from 'file:///{relay_mjs}';
const ws = {json.dumps(ws_str)};
process.stdout.write(JSON.stringify({{
  fresh: getRelayUiStatus(ws, {json.dumps(fresh_cid)}),
  old: getRelayUiStatus(ws, {json.dumps(old_cid)}),
}}) + '\\n');
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", driver],
            cwd=str(plugin_dir),
            env=self.base_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
        payload = json.loads(res.stdout.strip())
        self.assertIsNone(payload["fresh"]["last_failed_job"])
        self.assertIsNotNone(payload["old"]["last_failed_job"])
        self.assertEqual(payload["old"]["last_failed_job"]["id"], "job-stale-old-session")

    def test_spawn_extracts_new_cid_excluding_echoed_source_cid(self) -> None:
        """processSingleJob prefers explicit JSON id fields and excludes echoed sourceConversationId on regex fallback."""
        from pathlib import Path

        plugin_dir = Path(__file__).resolve().parents[1]
        relay_mjs = (plugin_dir / "sidecars" / "context" / "relay_engine.mjs").as_posix()

        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.parent.mkdir(parents=True, exist_ok=True)
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# Extract New CID\n", encoding="utf-8")

        src_cid = "2714e60b-1111-4222-8333-000000000001"
        real_new_cid = "88888888-aaaa-4bbb-8ccc-dddddddddddd"

        cases = [
            (
                "text_echo_source_before_new",
                f"process.stdout.write('Prompt [前序会话: {src_cid}] -> created conversation {real_new_cid}\\n'); process.exit(0);",
                "spawned",
                real_new_cid,
            ),
            (
                "json_id_field_with_sidecar_warning_exit_1",
                f"""process.stderr.write('Warning: failed to record sidecar event: dial tcp [::1]:4193: connectex: actively refused\\n');
process.stdout.write(JSON.stringify({{ id: '{real_new_cid}', prompt: '[前序会话: {src_cid}]' }}) + '\\n');
process.exit(1);""",
                "spawned",
                real_new_cid,
            ),
            (
                "json_only_echoed_source_cid_must_fail",
                f"""process.stderr.write('Warning: failed to record sidecar event: dial tcp [::1]:4193: connectex: actively refused\\n');
process.stdout.write(JSON.stringify({{ id: '{src_cid}' }}) + '\\n');
process.exit(1);""",
                "failed",
                "",
            ),
        ]

        for label, spawn_body, expected_status, expected_target in cases:
            with self.subTest(case=label):
                mock_js = self.state_dir / f"mock_cid_{label}.mjs"
                mock_js.write_text(
                    f"""const args = process.argv.slice(2);
if (args.includes('get-conversation-metadata')) {{
  process.stdout.write(JSON.stringify({{ response: {{ conversationMetadata: {{ metadata: {{ projectId: 'proj-cid' }} }} }} }}) + '\\n');
  process.exit(0);
}}
{spawn_body}
""",
                    encoding="utf-8",
                )
                state_file = self.state_dir / "relay_state.json"
                state_file.write_text(
                    json.dumps(
                        {
                            "enabled": True,
                            "max_auto_hops": 5,
                            "workspaces": {},
                            "dispatched_fingerprints": [],
                            "jobs": [
                                {
                                    "id": f"job-{label}",
                                    "status": "pending",
                                    "workspace": str(self.ws_dir),
                                    "workspaceKey": str(self.ws_dir).replace("\\", "/").lower(),
                                    "sourceConversationId": src_cid,
                                    "relayFile": str(relay_md),
                                    "hopIndex": 1,
                                    "maxHops": 5,
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                empty_hub_dir = self.state_dir / "daemon_hubs_cid_empty"
                empty_hub_dir.mkdir(parents=True, exist_ok=True)
                env = {
                    **self.base_env,
                    "TTM_AGENTAPI_MOCK_JS": str(mock_js),
                    "TTM_LS_DISCOVERY_DIR": str(empty_hub_dir),
                    "TTM_RELAY_SPAWN_DELAY_MS": "0",
                }
                res = subprocess.run(
                    ["node", "--input-type=module", "-e", f"import {{ processRelayQueue }} from 'file:///{relay_mjs}'; await processRelayQueue();"],
                    cwd=str(plugin_dir),
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=15,
                )
                self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
                after = json.loads(state_file.read_text(encoding="utf-8"))
                job = after["jobs"][0]
                self.assertEqual(job["status"], expected_status, msg=f"job={job}")
                if expected_status == "spawned":
                    self.assertEqual(job["targetConversationId"], expected_target)
                    self.assertNotEqual(job["targetConversationId"], src_cid)
                else:
                    self.assertEqual(job.get("targetConversationId", ""), "")

    def test_relay_inherits_source_conversation_model_from_transcript(self) -> None:
        """Default inherit mode reads the latest model from source transcript.jsonl and forwards --model=..."""
        gemini_dir = self.root / "gemini_inherit"
        src_cid = "aaaa1111-2222-4333-8444-000000000001"
        target_cid = "bbbb2222-3333-4444-8555-000000000002"
        transcript = (
            gemini_dir / "antigravity" / "brain" / src_cid / ".system_generated" / "logs" / "transcript.jsonl"
        )
        transcript.parent.mkdir(parents=True, exist_ok=True)
        transcript.write_text(
            "\n".join(
                [
                    json.dumps({"role": "assistant", "model": "gemini-4-hydrogen-high"}),
                    json.dumps({"role": "assistant", "model": "gemini-4-neon-xhigh"}),
                ]
            )
            + "\n",
            encoding="utf-8",
        )

        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.parent.mkdir(parents=True, exist_ok=True)
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# Inherit Model Test\n", encoding="utf-8")

        ws_str = str(self.ws_dir)
        ws_key = ws_str.replace("\\", "/").lower()
        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "jobs": [
                        {
                            "id": "job-inherit-model",
                            "status": "pending",
                            "workspace": ws_str,
                            "workspaceKey": ws_key,
                            "sourceConversationId": src_cid,
                            "relayFile": str(relay_md),
                            "hopIndex": 1,
                            "maxHops": 5,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        call_log = self.root / "calls_inherit.jsonl"
        empty_hub_dir = self.state_dir / "daemon_hubs_inherit_empty"
        empty_hub_dir.mkdir(parents=True, exist_ok=True)
        relay_mjs = RELAY_ENGINE_MJS.as_posix()
        env = {
            **self.base_env,
            "ANTIGRAVITY_GEMINI_DIR": str(gemini_dir),
            "TTM_AGENTAPI_MOCK_JS": str(self.mock_js),
            "TTM_MOCK_CALL_LOG": str(call_log),
            "TTM_MOCK_TARGET_CID": target_cid,
            "TTM_LS_DISCOVERY_DIR": str(empty_hub_dir),
            "TTM_RELAY_SPAWN_DELAY_MS": "0",
        }
        driver = f"""
import {{ processRelayQueue, getRelayUiStatus }} from 'file:///{relay_mjs}';
await processRelayQueue();
process.stdout.write(JSON.stringify(getRelayUiStatus({json.dumps(ws_str)}, {json.dumps(target_cid)})) + '\\n');
"""
        res = subprocess.run(
            ["node", "--input-type=module", "-e", driver],
            cwd=str(TESTS_DIR.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(res.returncode, 0, msg=f"stderr={res.stderr}")
        ui_status = json.loads(res.stdout.strip().splitlines()[-1])

        calls = [json.loads(line) for line in call_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        new_conv_calls = [c for c in calls if len(c.get("args", [])) > 1 and c["args"][1] == "new-conversation"]
        self.assertEqual(len(new_conv_calls), 1, msg=f"calls={calls}")
        self.assertIn("--model=gemini-4-neon-xhigh", new_conv_calls[0]["args"])

        after = json.loads(state_file.read_text(encoding="utf-8"))
        job = after["jobs"][0]
        self.assertEqual(job["status"], "spawned")
        self.assertEqual(job["requestedModel"], "gemini-4-neon-xhigh")
        self.assertEqual(job["modelSource"], "inherited")
        ws_entry = after["workspaces"][ws_key]
        self.assertEqual(ws_entry["last_resolved_model"], "gemini-4-neon-xhigh")
        self.assertEqual(ws_entry["last_model_source"], "inherited")

        self.assertEqual(ui_status["relay_model_mode"], "inherit")
        self.assertEqual(ui_status["last_resolved_model"], "gemini-4-neon-xhigh")
        self.assertEqual(ui_status["incoming_relay"]["model"], "gemini-4-neon-xhigh")
        self.assertEqual(ui_status["recent_jobs"][0]["model"], "gemini-4-neon-xhigh")

    def test_relay_pinned_model_isolates_two_workspaces_and_overrides_transcript(self) -> None:
        """Pinned models isolate per workspace (Carbon vs Neon), override transcript, and expose catalog + pins."""
        gemini_dir = self.root / "gemini_pinned"
        agy_dir = gemini_dir / "antigravity"
        catalog_path = agy_dir / "sidecar_data" / "desktop-context" / "context" / "data" / "model-catalog.json"
        catalog_path.parent.mkdir(parents=True, exist_ok=True)
        catalog_path.write_text(
            json.dumps(
                {
                    "gemini-4-carbon-high": {"displayName": "Gemini 4 Carbon (High)", "maxTokens": 524288},
                    "gemini-4-neon-xhigh": {"displayName": "Gemini 4 Neon (XHigh)", "maxTokens": 262144},
                    "tab_fast_autocomplete": {"displayName": "Tab Autocomplete", "maxTokens": 8192},
                    "nano-banana-image": {"displayName": "Nano Banana Image", "maxTokens": 0},
                }
            ),
            encoding="utf-8",
        )

        ws_a = self.root / "dept_carbon"
        ws_b = self.root / "dept_neon"
        relay_a = ws_a / ".memory_cache" / "SESSION_RELAY.md"
        relay_b = ws_b / ".memory_cache" / "SESSION_RELAY.md"
        for rf, title in ((relay_a, "Carbon Task"), (relay_b, "Neon Task")):
            rf.parent.mkdir(parents=True, exist_ok=True)
            rf.write_text(f"<!-- AUTO_RELAY: READY -->\n# {title}\n", encoding="utf-8")

        src_a = "1111aaaa-1111-4111-8111-00000000000a"
        src_b = "2222bbbb-2222-4222-8222-00000000000b"
        for cid in (src_a, src_b):
            tfile = agy_dir / "brain" / cid / ".system_generated" / "logs" / "transcript.jsonl"
            tfile.parent.mkdir(parents=True, exist_ok=True)
            tfile.write_text(json.dumps({"model": "gemini-4-hydrogen-low"}) + "\n", encoding="utf-8")

        call_log = self.root / "calls_pinned.jsonl"
        empty_hub_dir = self.state_dir / "daemon_hubs_pinned_empty"
        empty_hub_dir.mkdir(parents=True, exist_ok=True)
        relay_mjs = RELAY_ENGINE_MJS.as_posix()
        env = {
            **self.base_env,
            "ANTIGRAVITY_GEMINI_DIR": str(gemini_dir),
            "TTM_AGENTAPI_MOCK_JS": str(self.mock_js),
            "TTM_MOCK_CALL_LOG": str(call_log),
            "TTM_LS_DISCOVERY_DIR": str(empty_hub_dir),
            "TTM_RELAY_SPAWN_DELAY_MS": "0",
        }

        ws_a_str, ws_b_str = str(ws_a), str(ws_b)
        ws_a_key = ws_a_str.replace("\\", "/").lower()
        ws_b_key = ws_b_str.replace("\\", "/").lower()

        pin_driver = f"""
import {{ applyRelayConfigAction, getRelayUiStatus }} from 'file:///{relay_mjs}';
const resA = applyRelayConfigAction({{
  action: 'set_model_policy',
  workspace: {json.dumps(ws_a_str)},
  relay_model_mode: 'pinned',
  relay_model: 'gemini-4-carbon-high',
}});
const resB = applyRelayConfigAction({{
  action: 'set_model_policy',
  workspace: {json.dumps(ws_b_str)},
  relay_model_mode: 'pinned',
  relay_model: 'gemini-4-neon-xhigh',
}});
const checkA = getRelayUiStatus({json.dumps(ws_a_str)}, '');
process.stdout.write(JSON.stringify({{ resA, resB, checkA }}) + '\\n');
"""
        pin_res = subprocess.run(
            ["node", "--input-type=module", "-e", pin_driver],
            cwd=str(TESTS_DIR.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(pin_res.returncode, 0, msg=f"stderr={pin_res.stderr}")
        pin_out = json.loads(pin_res.stdout.strip().splitlines()[-1])
        self.assertTrue(pin_out["resA"]["ok"])
        self.assertTrue(pin_out["resB"]["ok"])
        self.assertEqual(pin_out["checkA"]["relay_model_mode"], "pinned")
        self.assertEqual(pin_out["checkA"]["relay_model"], "gemini-4-carbon-high")
        self.assertEqual(pin_out["resB"]["relay_model_mode"], "pinned")
        self.assertEqual(pin_out["resB"]["relay_model"], "gemini-4-neon-xhigh")

        pins = pin_out["resB"]["workspace_model_pins"]
        self.assertEqual(len(pins), 2)
        pin_map = {p["workspace"].replace("\\", "/").lower(): p["relay_model"] for p in pins}
        self.assertEqual(pin_map[ws_a_key], "gemini-4-carbon-high")
        self.assertEqual(pin_map[ws_b_key], "gemini-4-neon-xhigh")

        avail_ids = {m["id"] for m in pin_out["resB"]["available_models"]}
        self.assertIn("gemini-4-carbon-high", avail_ids)
        self.assertIn("gemini-4-neon-xhigh", avail_ids)
        self.assertNotIn("tab_fast_autocomplete", avail_ids)
        self.assertNotIn("nano-banana-image", avail_ids)

        state_file = self.state_dir / "relay_state.json"
        st = json.loads(state_file.read_text(encoding="utf-8"))
        st["jobs"] = [
            {
                "id": "job-ws-a",
                "status": "pending",
                "workspace": ws_a_str,
                "workspaceKey": ws_a_key,
                "sourceConversationId": src_a,
                "relayFile": str(relay_a),
                "hopIndex": 1,
                "maxHops": 5,
            },
            {
                "id": "job-ws-b",
                "status": "pending",
                "workspace": ws_b_str,
                "workspaceKey": ws_b_key,
                "sourceConversationId": src_b,
                "relayFile": str(relay_b),
                "hopIndex": 1,
                "maxHops": 5,
            },
        ]
        state_file.write_text(json.dumps(st), encoding="utf-8")

        run_res = subprocess.run(
            ["node", "--input-type=module", "-e", f"import {{ processRelayQueue }} from 'file:///{relay_mjs}'; await processRelayQueue();"],
            cwd=str(TESTS_DIR.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(run_res.returncode, 0, msg=f"stderr={run_res.stderr}")

        calls = [json.loads(line) for line in call_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        new_conv_calls = [c for c in calls if len(c.get("args", [])) > 1 and c["args"][1] == "new-conversation"]
        self.assertEqual(len(new_conv_calls), 2, msg=f"calls={calls}")
        self.assertIn("--model=gemini-4-carbon-high", new_conv_calls[0]["args"])
        self.assertIn("--model=gemini-4-neon-xhigh", new_conv_calls[1]["args"])

        after = json.loads(state_file.read_text(encoding="utf-8"))
        jobs_by_id = {j["id"]: j for j in after["jobs"]}
        self.assertEqual(jobs_by_id["job-ws-a"]["requestedModel"], "gemini-4-carbon-high")
        self.assertEqual(jobs_by_id["job-ws-a"]["modelSource"], "pinned")
        self.assertEqual(jobs_by_id["job-ws-b"]["requestedModel"], "gemini-4-neon-xhigh")
        self.assertEqual(jobs_by_id["job-ws-b"]["modelSource"], "pinned")

    def test_relay_system_mode_omits_model_flag_and_rejects_invalid_pin(self) -> None:
        """System mode omits --model even when transcript has a model; invalid/empty pinned models return ok: false."""
        gemini_dir = self.root / "gemini_system"
        src_cid = "3333cccc-3333-4333-8333-000000000003"
        tfile = gemini_dir / "antigravity" / "brain" / src_cid / ".system_generated" / "logs" / "transcript.jsonl"
        tfile.parent.mkdir(parents=True, exist_ok=True)
        tfile.write_text(json.dumps({"model": "gemini-4-neon-xhigh"}) + "\n", encoding="utf-8")

        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.parent.mkdir(parents=True, exist_ok=True)
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# System Mode Test\n", encoding="utf-8")

        ws_str = str(self.ws_dir)
        ws_key = ws_str.replace("\\", "/").lower()
        call_log = self.root / "calls_system.jsonl"
        empty_hub_dir = self.state_dir / "daemon_hubs_system_empty"
        empty_hub_dir.mkdir(parents=True, exist_ok=True)
        relay_mjs = RELAY_ENGINE_MJS.as_posix()
        env = {
            **self.base_env,
            "ANTIGRAVITY_GEMINI_DIR": str(gemini_dir),
            "TTM_AGENTAPI_MOCK_JS": str(self.mock_js),
            "TTM_MOCK_CALL_LOG": str(call_log),
            "TTM_LS_DISCOVERY_DIR": str(empty_hub_dir),
            "TTM_RELAY_SPAWN_DELAY_MS": "0",
        }

        driver = f"""
import {{ applyRelayConfigAction }} from 'file:///{relay_mjs}';
const badEmpty = applyRelayConfigAction({{
  action: 'set_model_policy',
  workspace: {json.dumps(ws_str)},
  relay_model_mode: 'pinned',
  relay_model: '',
}});
const badInject = applyRelayConfigAction({{
  action: 'set_model_policy',
  workspace: {json.dumps(ws_str)},
  relay_model_mode: 'pinned',
  relay_model: 'gemini;calc',
}});
const okSystem = applyRelayConfigAction({{
  action: 'set_model_policy',
  workspace: {json.dumps(ws_str)},
  relay_model_mode: 'system',
  relay_model: '',
}});
process.stdout.write(JSON.stringify({{ badEmpty, badInject, okSystem }}) + '\\n');
"""
        cfg_res = subprocess.run(
            ["node", "--input-type=module", "-e", driver],
            cwd=str(TESTS_DIR.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(cfg_res.returncode, 0, msg=f"stderr={cfg_res.stderr}")
        out = json.loads(cfg_res.stdout.strip().splitlines()[-1])
        self.assertFalse(out["badEmpty"]["ok"])
        self.assertFalse(out["badInject"]["ok"])
        self.assertTrue(out["okSystem"]["ok"])
        self.assertEqual(out["okSystem"]["relay_model_mode"], "system")
        self.assertEqual(out["okSystem"]["relay_model"], "")

        state_file = self.state_dir / "relay_state.json"
        st = json.loads(state_file.read_text(encoding="utf-8"))
        st["jobs"] = [
            {
                "id": "job-sys-mode",
                "status": "pending",
                "workspace": ws_str,
                "workspaceKey": ws_key,
                "sourceConversationId": src_cid,
                "relayFile": str(relay_md),
                "hopIndex": 1,
                "maxHops": 5,
            }
        ]
        state_file.write_text(json.dumps(st), encoding="utf-8")

        run_res = subprocess.run(
            ["node", "--input-type=module", "-e", f"import {{ processRelayQueue }} from 'file:///{relay_mjs}'; await processRelayQueue();"],
            cwd=str(TESTS_DIR.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(run_res.returncode, 0, msg=f"stderr={run_res.stderr}")

        calls = [json.loads(line) for line in call_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        new_conv_calls = [c for c in calls if len(c.get("args", [])) > 1 and c["args"][1] == "new-conversation"]
        self.assertEqual(len(new_conv_calls), 1, msg=f"calls={calls}")
        self.assertFalse(
            any(str(a).startswith("--model") for a in new_conv_calls[0]["args"]),
            msg=f"system mode must omit --model, got args={new_conv_calls[0]['args']}",
        )
        after = json.loads(state_file.read_text(encoding="utf-8"))
        self.assertEqual(after["jobs"][0]["status"], "spawned")
        self.assertEqual(after["jobs"][0]["requestedModel"], "")
        self.assertEqual(after["jobs"][0]["modelSource"], "system")

    def test_dashboard_html_contains_relay_model_controls_and_valid_js(self) -> None:
        """index.html exposes per-workspace relay model controls and all inline <script> blocks pass node --check."""
        import re

        html_path = SIDECAR_DIR / "index.html"
        html = html_path.read_text(encoding="utf-8")
        for token in (
            "relay-model-form",
            "relay-model-mode",
            "relay-model-select",
            "relay-model-custom",
            "set_model_policy",
            "formatRelayModelLabel",
            "formatRelayModelPolicyBadge",
        ):
            self.assertIn(token, html, msg=f"missing UI token: {token}")

        scripts = re.findall(r"<script[^>]*>([\s\S]*?)</script>", html)
        self.assertTrue(len(scripts) >= 1)
        for idx, script_src in enumerate(scripts):
            tmp_js = self.root / f"inline_script_{idx}.js"
            tmp_js.write_text(script_src, encoding="utf-8")
            chk = subprocess.run(
                ["node", "--check", str(tmp_js)],
                cwd=str(TESTS_DIR.parent),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(chk.returncode, 0, msg=f"script #{idx} syntax error: {chk.stderr}")

    def test_native_trajectory_metadata_blob_subagent_detection(self) -> None:
        """inspect_db uses native trajectory_metadata_blob (f5/f8/f17) and only falls back when table is absent."""
        import importlib.util
        import sqlite3

        hook_script = _resolve_context_guard_hook()
        spec = importlib.util.spec_from_file_location("cgh_traj_meta_test", str(hook_script))
        self.assertIsNotNone(spec)
        cgh = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cgh)

        def pb_varint(n: int) -> bytes:
            n &= 0xFFFFFFFFFFFFFFFF
            out = bytearray()
            while True:
                b = n & 0x7F
                n >>= 7
                if n:
                    out.append(b | 0x80)
                else:
                    out.append(b)
                    return bytes(out)

        def pb_field(fn: int, val) -> bytes:
            if isinstance(val, int):
                return pb_varint(fn << 3) + pb_varint(val)
            if isinstance(val, str):
                val = val.encode("utf-8")
            return pb_varint((fn << 3) | 2) + pb_varint(len(val)) + val

        def build_conv_db(
            db_path: Path,
            *,
            step_types: list[int],
            traj_meta_bytes: bytes | None = None,
            include_meta_table: bool = True,
            budget: int = 512_000,
            used_tokens: int = 120_000,
        ) -> None:
            conn = sqlite3.connect(str(db_path))
            try:
                conn.execute(
                    "CREATE TABLE steps (idx integer PRIMARY KEY, step_type integer NOT NULL DEFAULT 0, "
                    "status integer NOT NULL DEFAULT 0, metadata blob, step_payload blob)"
                )
                conn.execute("CREATE TABLE gen_metadata (idx integer PRIMARY KEY, data blob)")
                for idx, st_type in enumerate(step_types):
                    payload = pb_field(1, st_type) + pb_field(4, 3)
                    conn.execute(
                        "INSERT INTO steps (idx, step_type, status, metadata, step_payload) VALUES (?, ?, 3, ?, ?)",
                        (idx, st_type, b"", payload),
                    )
                grp = pb_field(1, "group") + pb_field(2, 7) + pb_field(4, used_tokens)
                cwm = pb_field(1, 0) + pb_field(3, pb_field(1, grp)) + pb_field(4, budget)
                chat = pb_field(9, pb_field(2, -1) + pb_field(10, cwm))
                gen_data = pb_field(1, chat)
                conn.execute("INSERT INTO gen_metadata (idx, data) VALUES (0, ?)", (gen_data,))
                if include_meta_table:
                    conn.execute("CREATE TABLE trajectory_metadata_blob (id text PRIMARY KEY, data blob)")
                    if traj_meta_bytes is not None:
                        conn.execute(
                            "INSERT INTO trajectory_metadata_blob (id, data) VALUES ('main', ?)",
                            (traj_meta_bytes,),
                        )
                conn.commit()
            finally:
                conn.close()

        # 1. Automated main window: 0 USER_INPUT steps, trajectory_metadata_blob exists with f5/f8/f17 empty
        db_auto_main = self.conv_db_dir / "auto-main-window.db"
        build_conv_db(
            db_auto_main,
            step_types=[15, 132],  # PLANNER_RESPONSE, GENERIC (no USER_INPUT=14)
            traj_meta_bytes=pb_field(1, "auto-main-window") + pb_field(2, "automated"),
            include_meta_table=True,
        )
        st_auto_main = cgh.inspect_db(str(db_auto_main))
        self.assertTrue(st_auto_main["db_found"])
        self.assertFalse(st_auto_main["is_subagent"])

        # Verify handle_session_start and handle_stop do NOT short-circuit for automated main window
        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# Automated main relay\n", encoding="utf-8")
        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "warn_ratio": 0.72,
                    "adaptive_large_window": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "auto_synthesized_cids": [],
                    "jobs": [],
                }
            ),
            encoding="utf-8",
        )
        old_env_dir = os.environ.get("TTM_RELAY_STATE_DIR")
        os.environ["TTM_RELAY_STATE_DIR"] = str(self.state_dir)
        try:
            ss_out = cgh.handle_session_start({"workspacePaths": [str(self.ws_dir)]}, st_auto_main)
            self.assertIn("injectSteps", ss_out)
            self.assertIn("跨会话无损断点接力就绪", ss_out["injectSteps"][0]["systemMessage"]["systemMessage"])

            cgh.handle_stop(
                {
                    "conversationId": "auto-main-window",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                st_auto_main,
            )
            after_main_stop = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(len(after_main_stop["jobs"]), 1)
            self.assertEqual(after_main_stop["jobs"][0]["sourceConversationId"], "auto-main-window")
        finally:
            if old_env_dir is None:
                os.environ.pop("TTM_RELAY_STATE_DIR", None)
            else:
                os.environ["TTM_RELAY_STATE_DIR"] = old_env_dir

        # 2. Subagent with f5 = parentCid (authoritative even if USER_INPUT exists)
        db_f5 = self.conv_db_dir / "subagent-f5.db"
        build_conv_db(
            db_f5,
            step_types=[14, 15],
            traj_meta_bytes=pb_field(1, "subagent-f5") + pb_field(5, "parent-cid-001"),
            include_meta_table=True,
        )
        st_f5 = cgh.inspect_db(str(db_f5))
        self.assertTrue(st_f5["is_subagent"])

        # 3a. Subagent with f8 = subagentSpec
        db_f8 = self.conv_db_dir / "subagent-f8.db"
        build_conv_db(
            db_f8,
            step_types=[15],
            traj_meta_bytes=pb_field(1, "subagent-f8") + pb_field(8, pb_field(1, "research")),
            include_meta_table=True,
        )
        self.assertTrue(cgh.inspect_db(str(db_f8))["is_subagent"])

        # 3b. Subagent with f17 = 1
        db_f17 = self.conv_db_dir / "subagent-f17.db"
        build_conv_db(
            db_f17,
            step_types=[15],
            traj_meta_bytes=pb_field(1, "subagent-f17") + pb_field(17, 1),
            include_meta_table=True,
        )
        st_f17 = cgh.inspect_db(str(db_f17))
        self.assertTrue(st_f17["is_subagent"])
        self.assertEqual(cgh.handle_session_start({"workspacePaths": [str(self.ws_dir)]}, st_f17), {})

        # 4. Legacy DB without trajectory_metadata_blob table (0 USER_INPUT -> safe fallback True)
        db_legacy = self.conv_db_dir / "legacy-no-meta.db"
        build_conv_db(
            db_legacy,
            step_types=[15],
            include_meta_table=False,
        )
        self.assertTrue(cgh.inspect_db(str(db_legacy))["is_subagent"])

    def test_clean_ws_path_uri_and_rolling_error_log(self) -> None:
        """_clean_ws_path cleans file:// URIs across hooks, and _log_hook_error rotates logs past 256 KB."""
        import importlib.util

        hook_script = _resolve_context_guard_hook()
        spec = importlib.util.spec_from_file_location("cgh_uri_log_test", str(hook_script))
        self.assertIsNotNone(spec)
        cgh = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cgh)

        # 1. URI normalization matrix
        self.assertEqual(cgh._clean_ws_path("file:///D:/work/demo%20app"), "D:/work/demo app")
        self.assertEqual(cgh._clean_ws_path("file://localhost/D:/foo"), "D:/foo")
        self.assertEqual(cgh._clean_ws_path("file://server/share/repo"), "//server/share/repo")
        self.assertEqual(cgh._clean_ws_path("file://D:/work/proj"), "D:/work/proj")
        self.assertEqual(cgh._clean_ws_path(""), "")
        self.assertEqual(cgh._clean_ws_path(None), "")

        # 2. handle_session_start and handle_stop accept file:/// URI workspacePaths (including encoded spaces)
        ws_uri_dir = self.root / "demo app uri"
        (ws_uri_dir / ".memory_cache").mkdir(parents=True, exist_ok=True)
        relay_md = ws_uri_dir / ".memory_cache" / "SESSION_RELAY.md"
        relay_md.write_text("<!-- AUTO_RELAY: READY -->\n# URI workspace relay\n", encoding="utf-8")
        ws_uri = ws_uri_dir.resolve().as_uri()
        self.assertTrue(ws_uri.lower().startswith("file:///"))

        state_file = self.state_dir / "relay_state.json"
        state_file.write_text(
            json.dumps(
                {
                    "enabled": True,
                    "warn_ratio": 0.72,
                    "adaptive_large_window": True,
                    "max_auto_hops": 5,
                    "workspaces": {},
                    "dispatched_fingerprints": [],
                    "auto_synthesized_cids": [],
                    "jobs": [],
                }
            ),
            encoding="utf-8",
        )

        old_env_dir = os.environ.get("TTM_RELAY_STATE_DIR")
        os.environ["TTM_RELAY_STATE_DIR"] = str(self.state_dir)
        try:
            ss_res = cgh.handle_session_start({"workspacePaths": [ws_uri]}, {"is_subagent": False})
            self.assertIn("injectSteps", ss_res)
            self.assertIn("跨会话无损断点接力就绪", ss_res["injectSteps"][0]["systemMessage"]["systemMessage"])

            cgh.handle_stop(
                {
                    "conversationId": "uri-ws-stop-cid",
                    "workspacePaths": [ws_uri],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 80_000, "budget": 256_000},
            )
            st_after = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(len(st_after["jobs"]), 1)
            job = st_after["jobs"][0]
            self.assertFalse(job["workspace"].lower().startswith("file://"))
            self.assertEqual(Path(job["workspace"]).resolve(), ws_uri_dir.resolve())
            self.assertEqual(Path(job["relayFile"]).resolve(), relay_md.resolve())

            # 3. _log_hook_error writes relay_hook.log and rotates when exceeding 256 KB
            log_path = self.state_dir / "relay_hook.log"
            cgh._log_hook_error("uri_test_stage", ValueError("sample error message"))
            self.assertTrue(log_path.is_file())
            self.assertIn("[uri_test_stage] ValueError: sample error message", log_path.read_text(encoding="utf-8"))

            # Pre-fill beyond 256 KB (300 KB) and trigger rotation
            filler_lines = [f"[2026-01-01T00:00:00Z] [old] line_{i:06d} " + ("x" * 70) + "\n" for i in range(3200)]
            log_path.write_text("".join(filler_lines), encoding="utf-8")
            self.assertGreater(log_path.stat().st_size, 262_144)

            cgh._log_hook_error("after_rotate_stage", RuntimeError("kept_tail_sentinel"))
            rotated_size = log_path.stat().st_size
            self.assertLessEqual(rotated_size, 262_144)
            self.assertLess(rotated_size, 100_000)
            rotated_text = log_path.read_text(encoding="utf-8")
            self.assertIn("[after_rotate_stage] RuntimeError: kept_tail_sentinel", rotated_text)
            self.assertNotIn("line_000000", rotated_text)
        finally:
            if old_env_dir is None:
                os.environ.pop("TTM_RELAY_STATE_DIR", None)
            else:
                os.environ["TTM_RELAY_STATE_DIR"] = old_env_dir

    def test_plan_a_pre_invocation_strong_prompt_and_stop_auto_fallback_gates(self) -> None:
        """Verify Plan A PreInvocation strong/soft prompts, 7 Stop fallback gates, and STANDBY_READY SessionStart hint."""
        import importlib.util

        hook_script = _resolve_context_guard_hook()
        spec = importlib.util.spec_from_file_location("cgh_plan_a_test", str(hook_script))
        self.assertIsNotNone(spec)
        cgh = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(cgh)

        state_file = self.state_dir / "relay_state.json"

        def write_state(max_hops: int = 2, workspaces: dict | None = None, jobs: list | None = None, auto_cids: list | None = None):
            state_file.write_text(
                json.dumps(
                    {
                        "enabled": True,
                        "warn_ratio": 0.72,
                        "adaptive_large_window": True,
                        "max_auto_hops": max_hops,
                        "workspaces": workspaces if workspaces is not None else {},
                        "dispatched_fingerprints": [],
                        "auto_synthesized_cids": auto_cids if auto_cids is not None else [],
                        "jobs": jobs if jobs is not None else [],
                    }
                ),
                encoding="utf-8",
            )

        write_state(max_hops=2)
        relay_md = self.ws_dir / ".memory_cache" / "SESSION_RELAY.md"
        if relay_md.exists():
            relay_md.unlink()

        old_env_dir = os.environ.get("TTM_RELAY_STATE_DIR")
        os.environ["TTM_RELAY_STATE_DIR"] = str(self.state_dir)
        try:
            # 1. PreInvocation in [eff_warn=0.62, eff_soft=0.70): strong prompt without old escape-hatch phrase
            warn_out = cgh.handle_pre_invocation({"used_tokens": 330_000, "budget": 512_000, "is_subagent": False})
            warn_msg = warn_out["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("⚠️ [上下文水位预警", warn_msg)
            self.assertNotIn("若跨阶段任务无法单轮收尾", warn_msg)
            self.assertIn("<!-- AUTO_RELAY: READY -->", warn_msg)
            self.assertIn("<!-- AUTO_RELAY: OFF -->", warn_msg)

            # 2. PreInvocation >= eff_soft (72.1% >= 70%): 🚨 soft fuse + Stop fallback notice
            soft_out = cgh.handle_pre_invocation({"used_tokens": 369_000, "budget": 512_000, "is_subagent": False})
            soft_msg = soft_out["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("🚨", soft_msg)
            self.assertIn("[上下文水位软熔断", soft_msg)
            self.assertIn("Stop", soft_msg)
            self.assertIn("自动兜底合成薄交接单", soft_msg)
            self.assertNotIn("若跨阶段任务无法单轮收尾", soft_msg)

            # 3. Stop gate 1: 512k at 72% (>= 70% eff_soft), enabled=True, no manual file -> auto-synthesize STANDBY_READY
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-standby",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "lastAssistantMessage": "所有改动均已完成，测试全部通过。",
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 369_000, "budget": 512_000},
            )
            self.assertTrue(relay_md.is_file())
            raw_bytes = relay_md.read_bytes()
            self.assertLessEqual(len(raw_bytes), 3800)
            lines = raw_bytes.decode("utf-8").splitlines()
            self.assertEqual(lines[0], "<!-- AUTO_RELAY: READY -->")
            self.assertEqual(lines[1], "<!-- AUTO_SYNTHESIZED: STANDBY_READY -->")

            st1 = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(len(st1["jobs"]), 1)
            self.assertTrue(st1["jobs"][0]["autoSynthesized"])
            self.assertEqual(st1["jobs"][0]["mode"], "standby_ready")
            self.assertEqual(st1["jobs"][0]["sourceConversationId"], "plan-a-cid-standby")
            self.assertIn("plan-a-cid-standby", st1["auto_synthesized_cids"])

            # 4. Stop gate 2: same cid Stop again -> blocked by jobs + auto_synthesized_cids anti-loop lock
            relay_md.unlink()
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-standby",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 380_000, "budget": 512_000},
            )
            self.assertFalse(relay_md.exists(), "Same cid must not re-synthesize relay file")
            st2 = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(len(st2["jobs"]), 1)

            # Even if jobs list is cleared, auto_synthesized_cids still blocks the same cid
            st2["jobs"] = []
            state_file.write_text(json.dumps(st2), encoding="utf-8")
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-standby",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 385_000, "budget": 512_000},
            )
            self.assertFalse(relay_md.exists())
            self.assertEqual(json.loads(state_file.read_text(encoding="utf-8"))["jobs"], [])

            # 5. Stop gate 3: explicit <!-- AUTO_RELAY: OFF --> blocks auto fallback
            relay_md.write_text("<!-- AUTO_RELAY: OFF -->\n任务彻底完结，无需换窗。\n", encoding="utf-8")
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-optout",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 400_000, "budget": 512_000},
            )
            self.assertEqual(json.loads(state_file.read_text(encoding="utf-8"))["jobs"], [])
            self.assertIn("<!-- AUTO_RELAY: OFF -->", relay_md.read_text(encoding="utf-8"))

            # 6a. Stop gate 4a: MAX_TOKEN_BUDGET_EXCEEDED -> IN_PROGRESS
            relay_md.unlink()
            write_state(max_hops=5)
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-budget",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "MAX_TOKEN_BUDGET_EXCEEDED",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 390_000, "budget": 512_000},
            )
            lines_budget = relay_md.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines_budget[0], "<!-- AUTO_RELAY: READY -->")
            self.assertEqual(lines_budget[1], "<!-- AUTO_SYNTHESIZED: IN_PROGRESS -->")
            st_budget = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(st_budget["jobs"][-1]["mode"], "in_progress")
            self.assertTrue(st_budget["jobs"][-1]["autoSynthesized"])

            # 6b. Stop gate 4b: transcript containing PARTIAL_HANDOVER -> IN_PROGRESS
            relay_md.unlink()
            t_path = self.root / "partial_transcript.jsonl"
            t_path.write_text(
                json.dumps({"type": "PLANNER_RESPONSE", "content": "阶段 1A 完成，因预算熔断提交 PARTIAL_HANDOVER。"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-partial",
                    "workspacePaths": [str(self.ws_dir)],
                    "transcriptPath": str(t_path),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 370_000, "budget": 512_000},
            )
            lines_partial = relay_md.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines_partial[1], "<!-- AUTO_SYNTHESIZED: IN_PROGRESS -->")
            st_partial = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(st_partial["jobs"][-1]["mode"], "in_progress")

            # 7. Stop gate 5: exceeding max_hops marks paused_hop_limit and does not enqueue
            relay_md.unlink()
            ws_key = cgh._norm_ws_key(str(self.ws_dir))
            write_state(
                max_hops=2,
                workspaces={ws_key: {"workspace": str(self.ws_dir), "current_hops": 2, "paused_hop_limit": False}},
            )
            cgh.handle_stop(
                {
                    "conversationId": "plan-a-cid-hoplimit",
                    "workspacePaths": [str(self.ws_dir)],
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                },
                {"is_subagent": False, "db_found": True, "used_tokens": 390_000, "budget": 512_000},
            )
            self.assertFalse(relay_md.exists())
            st_hop = json.loads(state_file.read_text(encoding="utf-8"))
            self.assertEqual(st_hop["jobs"], [])
            self.assertTrue(st_hop["workspaces"][ws_key]["paused_hop_limit"])

            # 8. SessionStart reading STANDBY_READY relay file injects no-redo standby reminder
            relay_md.write_text(
                "<!-- AUTO_RELAY: READY -->\n<!-- AUTO_SYNTHESIZED: STANDBY_READY -->\n# Standby relay\n",
                encoding="utf-8",
            )
            ss_standby = cgh.handle_session_start({"workspacePaths": [str(self.ws_dir)]}, {"is_subagent": False})
            ss_msg = ss_standby["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("STANDBY_READY", ss_msg)
            self.assertIn("严禁擅自重做已完成任务", ss_msg)
        finally:
            if old_env_dir is None:
                os.environ.pop("TTM_RELAY_STATE_DIR", None)
            else:
                os.environ["TTM_RELAY_STATE_DIR"] = old_env_dir

    def test_relay_engine_standby_prompt_and_zero_coupling_spawn_extensions(self) -> None:
        """Verify relay_engine.mjs standby detection/prompting, rolling events log, and fail-open deduplicated hooks."""
        relay_uri = RELAY_ENGINE_MJS.resolve().as_uri()

        standby_md = self.root / "relay_standby.md"
        standby_md.write_text(
            "<!-- AUTO_RELAY: READY -->\n<!-- AUTO_SYNTHESIZED: STANDBY_READY -->\n# Standby\n",
            encoding="utf-8",
        )
        inprog_md = self.root / "relay_inprog.md"
        inprog_md.write_text(
            "<!-- AUTO_RELAY: READY -->\n<!-- AUTO_SYNTHESIZED: IN_PROGRESS -->\n# In progress\n",
            encoding="utf-8",
        )
        manual_md = self.root / "relay_manual.md"
        manual_md.write_text("<!-- AUTO_RELAY: READY -->\n# Manual relay\n", encoding="utf-8")

        # Pre-seed 204 lines in relay_events.jsonl to test 200-line rolling truncation
        events_log = self.state_dir / "relay_events.jsonl"
        events_log.write_text(
            "".join(json.dumps({"event": "seed", "seq": i}) + "\n" for i in range(204)),
            encoding="utf-8",
        )

        # Prepare zero-coupling hook scripts across all 3 channels + a failing hook
        hooks_dir = self.state_dir / "hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)
        out_env = self.root / "hook_out_env.jsonl"
        out_state = self.root / "hook_out_state.jsonl"
        out_dir = self.root / "hook_out_dir.jsonl"
        out_fail = self.root / "hook_out_fail.txt"

        py_recorder_tpl = (
            "import json, os, sys\n"
            "raw = sys.stdin.read()\n"
            "rec = {\n"
            "  'stdin': json.loads(raw) if raw.strip() else None,\n"
            "  'env': {k: os.environ.get(k, '') for k in (\n"
            "    'AGY_RELAY_EVENT', 'AGY_RELAY_OLD_CID', 'AGY_RELAY_NEW_CID',\n"
            "    'AGY_RELAY_WORKSPACE', 'AGY_RELAY_WORKSPACE_KEY', 'AGY_RELAY_HOP',\n"
            "    'AGY_RELAY_MODE', 'AGY_RELAY_EVENT_FILE'\n"
            "  )},\n"
            "}\n"
            "with open(r'__OUT__', 'a', encoding='utf-8') as f:\n"
            "  f.write(json.dumps(rec, ensure_ascii=False) + '\\n')\n"
        )
        hook_env_py = self.root / "hook_env.py"
        hook_env_py.write_text(py_recorder_tpl.replace("__OUT__", str(out_env)), encoding="utf-8")

        hook_state_py = self.root / "hook_state.py"
        hook_state_py.write_text(py_recorder_tpl.replace("__OUT__", str(out_state)), encoding="utf-8")

        hook_dir_py = hooks_dir / "on_relay_spawned.py"
        hook_dir_py.write_text(py_recorder_tpl.replace("__OUT__", str(out_dir)), encoding="utf-8")

        hook_fail_py = self.root / "hook_fail.py"
        hook_fail_py.write_text(
            f"from pathlib import Path\nimport sys\nPath(r'{out_fail}').write_text('ran', encoding='utf-8')\nsys.exit(1)\n",
            encoding="utf-8",
        )

        # Intentionally duplicate hook_env_py in env+state and hook_dir_py in env+hooks_dir to verify deduplication
        env_hook_val = f"{hook_env_py};{hook_fail_py};{hook_dir_py}"
        state_hook_val = f"{hook_env_py};{hook_state_py}"

        esm_script = f"""
import {{
  detectRelayStandbyMode,
  buildAutoRelayPrompt,
  emitRelaySpawnedExtensions,
}} from {json.dumps(relay_uri)};

const result = {{
  standbyTrue: detectRelayStandbyMode({json.dumps(str(standby_md))}),
  standbyInprog: detectRelayStandbyMode({json.dumps(str(inprog_md))}),
  standbyManual: detectRelayStandbyMode({json.dumps(str(manual_md))}),
  promptNormal: buildAutoRelayPrompt({{ hopIndex: 2, maxHops: 5, sourceConversationId: 'old-cid-99', standbyReady: false }}),
  promptStandby: buildAutoRelayPrompt({{ hopIndex: 2, maxHops: 5, sourceConversationId: 'old-cid-99', standbyReady: true }}),
  extRes: emitRelaySpawnedExtensions(
    {{
      event: 'relay_spawned',
      timestamp: '2026-12-09T02:00:00.000Z',
      workspace: {json.dumps(str(self.ws_dir))},
      workspace_key: 'd:/demo/ws_alpha',
      old_cid: 'old-cid-99',
      new_cid: 'new-cid-100',
      hop: 2,
      mode: 'standby_ready',
      model: 'gemini-3-pro',
      auto_synthesized: true,
    }},
    {{
      stateDir: {json.dumps(str(self.state_dir))},
      hookPathFromState: {json.dumps(state_hook_val)},
      env: {{ ...process.env, AGY_RELAY_ON_SPAWN_HOOK: {json.dumps(env_hook_val)} }},
    }},
  ),
}};
process.stdout.write(JSON.stringify(result));
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", esm_script],
            env=self.base_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}")
        data = json.loads(proc.stdout)

        # 1. detectRelayStandbyMode & buildAutoRelayPrompt
        self.assertTrue(data["standbyTrue"])
        self.assertFalse(data["standbyInprog"])
        self.assertFalse(data["standbyManual"])

        normal_lines = data["promptNormal"].splitlines()
        self.assertEqual(len(normal_lines), 5)
        self.assertIn("请立即执行无损接力", data["promptNormal"])
        self.assertIn("1. 优先读取薄交接单", data["promptNormal"])
        self.assertIn("3. 严格遵守神经制导", data["promptNormal"])

        standby_lines = data["promptStandby"].splitlines()
        self.assertEqual(len(standby_lines), 2)
        self.assertIn("STANDBY_READY", data["promptStandby"])
        self.assertIn("严禁重复执行前序已完成的操作或代码改动", data["promptStandby"])
        self.assertIn("SESSION_RELAY.consumed.md", data["promptStandby"])
        self.assertNotIn("请立即执行无损接力", data["promptStandby"])

        # 2. Atomic last_relay_event.json and 200-line rolling relay_events.jsonl
        last_event_path = self.state_dir / "last_relay_event.json"
        self.assertTrue(last_event_path.is_file())
        last_evt = json.loads(last_event_path.read_text(encoding="utf-8"))
        self.assertEqual(last_evt["event"], "relay_spawned")
        self.assertEqual(last_evt["old_cid"], "old-cid-99")
        self.assertEqual(last_evt["new_cid"], "new-cid-100")
        self.assertEqual(last_evt["mode"], "standby_ready")
        self.assertTrue(last_evt["auto_synthesized"])

        event_lines = [json.loads(ln) for ln in events_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(event_lines), 200)
        self.assertEqual(event_lines[0], {"event": "seed", "seq": 5})
        self.assertEqual(event_lines[-1]["event"], "relay_spawned")
        self.assertEqual(event_lines[-1]["new_cid"], "new-cid-100")

        # 3. Deduplicated hook dispatch + async completion wait (including Fail-Open exit-1 hook)
        self.assertEqual(len(data["extRes"]["hooksDispatched"]), 4)
        expected_outputs = [out_env, out_state, out_dir, out_fail]
        deadline = time.time() + 10.0
        while time.time() < deadline:
            if all(p.is_file() and p.stat().st_size > 0 for p in expected_outputs):
                break
            time.sleep(0.05)

        for p in expected_outputs:
            self.assertTrue(p.is_file() and p.stat().st_size > 0, msg=f"Hook output missing: {p}")

        # Give a tiny grace window to confirm no duplicate invocation arrives
        time.sleep(0.15)
        for out_path in (out_env, out_state, out_dir):
            rows = [json.loads(ln) for ln in out_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(rows), 1, msg=f"Hook should execute exactly once (deduplicated): {out_path}")
            rec = rows[0]
            self.assertEqual(rec["stdin"]["event"], "relay_spawned")
            self.assertEqual(rec["stdin"]["old_cid"], "old-cid-99")
            self.assertEqual(rec["stdin"]["new_cid"], "new-cid-100")
            self.assertEqual(rec["stdin"]["mode"], "standby_ready")
            self.assertEqual(rec["env"]["AGY_RELAY_EVENT"], "relay_spawned")
            self.assertEqual(rec["env"]["AGY_RELAY_OLD_CID"], "old-cid-99")
            self.assertEqual(rec["env"]["AGY_RELAY_NEW_CID"], "new-cid-100")
            self.assertEqual(rec["env"]["AGY_RELAY_WORKSPACE"], str(self.ws_dir))
            self.assertEqual(rec["env"]["AGY_RELAY_WORKSPACE_KEY"], "d:/demo/ws_alpha")
            self.assertEqual(rec["env"]["AGY_RELAY_HOP"], "2")
            self.assertEqual(rec["env"]["AGY_RELAY_MODE"], "standby_ready")
            self.assertEqual(Path(rec["env"]["AGY_RELAY_EVENT_FILE"]).resolve(), last_event_path.resolve())
        self.assertEqual(out_fail.read_text(encoding="utf-8"), "ran")


def _extract_js_function(source: str, func_name: str) -> str:
    """Extract a named top-level/scoped JS function declaration by balanced braces."""
    marker = f"function {func_name}("
    start = source.find(marker)
    if start < 0:
        raise AssertionError(f"Function {func_name!r} not found in source")
    brace_start = source.find("{", start)
    if brace_start < 0:
        raise AssertionError(f"Opening brace not found for {func_name!r}")
    depth = 0
    for idx in range(brace_start, len(source)):
        ch = source[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[start : idx + 1]
    raise AssertionError(f"Unbalanced braces for {func_name!r}")


class TestEmbeddingPanelLivePingAndSanitization(unittest.TestCase):
    """Contract + real Node.js execution tests for Tab 4 embedding panel & main.mjs forwarding."""

    def setUp(self) -> None:
        self.index_html_path = SIDECAR_DIR / "index.html"
        self.main_mjs_path = SIDECAR_DIR / "main.mjs"
        self.html = self.index_html_path.read_text(encoding="utf-8")
        self.main_src = self.main_mjs_path.read_text(encoding="utf-8")

    def test_index_html_embedding_panel_structure_and_js_syntax(self) -> None:
        # 1. Verify all 5 providers in #emb-provider select
        for prov in ("auto", "gemini", "openai", "ollama", "local_idf"):
            self.assertIn(f'<option value="{prov}"', self.html)

        # 2. Verify Ollama one-click preset button + keep_alive field + existing presets
        self.assertIn('data-emb-preset="ollama"', self.html)
        self.assertIn("🚀 本地显卡 Ollama 2560d", self.html)
        self.assertIn('data-emb-preset="gemini"', self.html)
        self.assertIn('data-emb-preset="siliconflow"', self.html)
        self.assertIn('data-emb-preset="local_idf"', self.html)
        self.assertIn('id="emb-keep-alive"', self.html)

        # 3. Verify provider change anti-crosstalk delegation + function presence
        self.assertIn("function sanitizeEmbeddingFormForProvider(", self.html)
        self.assertIn("document.addEventListener('change'", self.html)
        self.assertIn("e.target.id === 'emb-provider'", self.html)

        # 4. Verify live-form embed_ping passes real form fields and never calls embed_save
        self.assertNotIn("doHub('embed_ping', {})", self.html)
        ping_marker = "if (btn.id === 'emb-ping-btn')"
        ping_start = self.html.find(ping_marker)
        self.assertGreater(ping_start, 0)
        ping_slice = self.html[ping_start : ping_start + 1800]
        self.assertIn("doHub('embed_ping'", ping_slice)
        for field in ("provider", "model", "base_url", "api_key", "keep_alive"):
            self.assertIn(field, ping_slice)
        self.assertNotIn("embed_save", ping_slice)

        # 5. Verify existing guarded structures remain intact
        for guard_token in ("CONSOLE_TABS", 'id="relay-model-form"', "set_model_policy"):
            self.assertIn(guard_token, self.html)

        # 6. Verify inline <script> passes Node JS syntax check
        script_start = self.html.find("<script>")
        script_end = self.html.rfind("</script>")
        self.assertGreater(script_start, 0)
        self.assertGreater(script_end, script_start)
        js_body = self.html[script_start + len("<script>") : script_end]

        with tempfile.TemporaryDirectory() as td:
            js_file = Path(td) / "panel_inline.js"
            js_file.write_text(js_body, encoding="utf-8")
            proc = subprocess.run(
                ["node", "--check", str(js_file)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
            )
            self.assertEqual(proc.returncode, 0, msg=f"Inline JS syntax error:\n{proc.stderr}")

    def test_sanitize_embedding_form_for_provider_node_runtime(self) -> None:
        fn_src = _extract_js_function(self.html, "sanitizeEmbeddingFormForProvider")
        node_script = (
            fn_src
            + "\n"
            + r"""
const runCase = (prov, init) => {
  const modelEl = { value: init.model ?? '' };
  const baseEl = { value: init.base_url ?? '' };
  const keepAliveEl = { value: init.keep_alive ?? '' };
  sanitizeEmbeddingFormForProvider(prov, modelEl, baseEl, keepAliveEl);
  return { model: modelEl.value, base_url: baseEl.value, keep_alive: keepAliveEl.value };
};

const out = {
  ollama_to_gemini: runCase('gemini', {
    model: 'qwen3-embedding:4b',
    base_url: 'http://127.0.0.1:11434',
    keep_alive: '3m',
  }),
  loopback_bge_to_gemini: runCase('gemini', {
    model: 'BAAI/bge-m3',
    base_url: 'http://localhost:11434',
    keep_alive: '',
  }),
  ipv6_nomic_to_gemini: runCase('gemini', {
    model: 'nomic-embed-text',
    base_url: 'http://[::1]:11434',
    keep_alive: '',
  }),
  openai_to_gemini: runCase('gemini', {
    model: 'text-embedding-3-small',
    base_url: 'https://api.openai.com/v1',
    keep_alive: '',
  }),
  custom_proxy_to_gemini: runCase('gemini', {
    model: 'text-embedding-004',
    base_url: 'https://proxy.example.com/v1beta',
    keep_alive: '',
  }),
  gemini_to_ollama: runCase('ollama', {
    model: 'gemini-embedding-001',
    base_url: 'https://generativelanguage.googleapis.com/v1beta',
    keep_alive: '',
  }),
  siliconflow_to_ollama_keep_custom_ka: runCase('ollama', {
    model: 'BAAI/bge-m3',
    base_url: 'https://api.siliconflow.cn/v1',
    keep_alive: '5m',
  }),
  lan_ollama_preserved: runCase('ollama', {
    model: 'nomic-embed-text:latest',
    base_url: 'http://192.168.1.50:11434',
    keep_alive: '2m',
  }),
  ollama_to_openai: runCase('openai', {
    model: 'qwen3-embedding:4b',
    base_url: 'http://127.0.0.1:11434',
    keep_alive: '3m',
  }),
  gemini_to_openai: runCase('openai', {
    model: 'gemini-embedding-001',
    base_url: 'https://generativelanguage.googleapis.com/v1beta',
    keep_alive: '',
  }),
  siliconflow_openai_preserved: runCase('openai', {
    model: 'BAAI/bge-m3',
    base_url: 'https://api.siliconflow.cn/v1',
    keep_alive: '',
  }),
  ollama_to_auto: runCase('auto', {
    model: 'qwen3-embedding:4b',
    base_url: 'http://127.0.0.1:11434',
    keep_alive: '3m',
  }),
  nomic_to_auto: runCase('auto', {
    model: 'nomic-embed-text',
    base_url: 'https://api.siliconflow.cn/v1',
    keep_alive: '',
  }),
  mxbai_to_auto: runCase('auto', {
    model: 'mxbai-embed-large',
    base_url: '',
    keep_alive: '',
  }),
};
process.stdout.write(JSON.stringify(out));
"""
        )
        proc = subprocess.run(
            ["node", "-e", node_script],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}")
        res = json.loads(proc.stdout)

        # 1. ollama -> gemini & other non-gemini sources -> gemini
        self.assertEqual(res["ollama_to_gemini"]["model"], "gemini-embedding-001")
        self.assertEqual(res["ollama_to_gemini"]["base_url"], "https://generativelanguage.googleapis.com/v1beta")
        self.assertEqual(res["loopback_bge_to_gemini"]["model"], "gemini-embedding-001")
        self.assertEqual(res["loopback_bge_to_gemini"]["base_url"], "https://generativelanguage.googleapis.com/v1beta")
        self.assertEqual(res["ipv6_nomic_to_gemini"]["model"], "gemini-embedding-001")
        self.assertEqual(res["ipv6_nomic_to_gemini"]["base_url"], "https://generativelanguage.googleapis.com/v1beta")
        self.assertEqual(res["openai_to_gemini"]["model"], "gemini-embedding-001")
        self.assertEqual(res["openai_to_gemini"]["base_url"], "https://generativelanguage.googleapis.com/v1beta")
        self.assertEqual(res["custom_proxy_to_gemini"]["model"], "text-embedding-004")
        self.assertEqual(res["custom_proxy_to_gemini"]["base_url"], "https://proxy.example.com/v1beta")

        # 2. gemini / siliconflow -> ollama
        self.assertEqual(res["gemini_to_ollama"]["model"], "qwen3-embedding:4b")
        self.assertEqual(res["gemini_to_ollama"]["base_url"], "http://127.0.0.1:11434")
        self.assertEqual(res["gemini_to_ollama"]["keep_alive"], "3m")
        self.assertEqual(res["siliconflow_to_ollama_keep_custom_ka"]["model"], "qwen3-embedding:4b")
        self.assertEqual(res["siliconflow_to_ollama_keep_custom_ka"]["base_url"], "http://127.0.0.1:11434")
        self.assertEqual(res["siliconflow_to_ollama_keep_custom_ka"]["keep_alive"], "5m")
        self.assertEqual(res["lan_ollama_preserved"]["model"], "nomic-embed-text:latest")
        self.assertEqual(res["lan_ollama_preserved"]["base_url"], "http://192.168.1.50:11434")

        # 3. ollama / gemini -> openai
        self.assertEqual(res["ollama_to_openai"]["model"], "")
        self.assertEqual(res["ollama_to_openai"]["base_url"], "")
        self.assertEqual(res["gemini_to_openai"]["model"], "")
        self.assertEqual(res["gemini_to_openai"]["base_url"], "")
        self.assertEqual(res["siliconflow_openai_preserved"]["model"], "BAAI/bge-m3")
        self.assertEqual(res["siliconflow_openai_preserved"]["base_url"], "https://api.siliconflow.cn/v1")

        # 4. ollama -> auto
        self.assertEqual(res["ollama_to_auto"]["model"], "")
        self.assertEqual(res["ollama_to_auto"]["base_url"], "")
        self.assertEqual(res["nomic_to_auto"]["model"], "")
        self.assertEqual(res["nomic_to_auto"]["base_url"], "https://api.siliconflow.cn/v1")
        self.assertEqual(res["mxbai_to_auto"]["model"], "")

    def test_embed_ping_banner_diagnostics_xss_and_secret_scrubbing(self) -> None:
        build_fn = _extract_js_function(self.html, "buildEmbedPingBannerState")
        render_fn = _extract_js_function(self.html, "renderPingBannerHtml")
        node_script = (
            "function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');}\n"
            + build_fn
            + "\n"
            + render_fn
            + "\n"
            + r"""
const okState = buildEmbedPingBannerState({
  ok: true,
  effective_provider: 'ollama',
  model: 'qwen3-embedding:4b',
  base_url: 'http://127.0.0.1:11434',
  dim: 2560,
  latency_ms: 42,
  live_form_used: true,
}, '');
const okHtml = renderPingBannerHtml(okState);

const secret = 'AIzaSyDemoSecretKey9999';
const failState = buildEmbedPingBannerState({
  ok: false,
  effective_provider: 'gemini',
  model: 'gemini-embedding-001',
  base_url: 'https://generativelanguage.googleapis.com/v1beta',
  http_status: 400,
  error_kind: 'auth_error',
  latency_ms: 118,
  message: `API_KEY_INVALID <img src=x onerror=alert(1)> ${secret}`,
}, secret);
const failHtml = renderPingBannerHtml(failState);

process.stdout.write(JSON.stringify({ okState, okHtml, failState, failHtml }));
"""
        )
        proc = subprocess.run(
            ["node", "-e", node_script],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}")
        data = json.loads(proc.stdout)

        # Success banner shows provider + model + base_url + dim + latency_ms
        for expected in ("ollama", "qwen3-embedding:4b", "http://127.0.0.1:11434", "2560d", "42 ms"):
            self.assertIn(expected, data["okHtml"])
        self.assertIn("dim=2560", data["okState"]["toastText"])

        # Failure banner escapes XSS, shows HTTP status + error_kind, and scrubs secret
        self.assertIn("HTTP 400", data["failHtml"])
        self.assertIn("auth_error", data["failHtml"])
        self.assertNotIn("<img", data["failHtml"])
        self.assertIn("&lt;img", data["failHtml"])
        self.assertNotIn("AIzaSyDemoSecretKey9999", data["failHtml"])
        self.assertNotIn("AIzaSyDemoSecretKey9999", data["failState"]["toastText"])

    def test_main_mjs_syntax_and_hub_payload_forwarding(self) -> None:
        check_proc = subprocess.run(
            ["node", "--check", str(self.main_mjs_path)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(check_proc.returncode, 0, msg=f"main.mjs syntax error:\n{check_proc.stderr}")

        fn_src = _extract_js_function(self.main_src, "buildHubCliRequest")
        node_script = (
            "function workspacePath(v){return v;}\n"
            + fn_src
            + "\n"
            + r"""
const pingEmpty = buildHubCliRequest({
  action: 'embed_ping',
  payload: {
    provider: 'gemini',
    model: '',
    base_url: '',
    api_key: '',
    keep_alive: '',
  },
});
const pingWithKey = buildHubCliRequest({
  action: 'embed_ping',
  payload: {
    provider: 'gemini',
    model: 'gemini-embedding-001',
    base_url: 'https://generativelanguage.googleapis.com/v1beta',
    api_key: 'sk-live-test-key',
    keep_alive: '',
  },
});
const saveOllama = buildHubCliRequest({
  action: 'embed_save',
  payload: {
    provider: 'ollama',
    model: 'qwen3-embedding:4b',
    base_url: 'http://127.0.0.1:11434',
    api_key: '',
    keep_alive: '3m',
    auto_backfill: true,
  },
});
process.stdout.write(JSON.stringify({
  pingEmpty: { parsed: JSON.parse(pingEmpty.reqJson), useRequestFile: pingEmpty.useRequestFile },
  pingWithKey: { parsed: JSON.parse(pingWithKey.reqJson), useRequestFile: pingWithKey.useRequestFile },
  saveOllama: { parsed: JSON.parse(saveOllama.reqJson), useRequestFile: saveOllama.useRequestFile },
}));
"""
        )
        proc = subprocess.run(
            ["node", "-e", node_script],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}")
        data = json.loads(proc.stdout)

        # Empty strings preserved verbatim for embed_ping
        pe = data["pingEmpty"]["parsed"]
        self.assertEqual(pe["action"], "embed_ping")
        self.assertEqual(pe["payload"]["provider"], "gemini")
        self.assertEqual(pe["payload"]["model"], "")
        self.assertEqual(pe["payload"]["base_url"], "")
        self.assertEqual(pe["payload"]["api_key"], "")
        self.assertEqual(pe["payload"]["keep_alive"], "")
        self.assertFalse(data["pingEmpty"]["useRequestFile"])

        # Non-empty api_key routes through temp request-file (never exposed on CLI argv)
        pk = data["pingWithKey"]["parsed"]
        self.assertEqual(pk["action"], "embed_ping")
        self.assertEqual(pk["payload"]["api_key"], "sk-live-test-key")
        self.assertTrue(data["pingWithKey"]["useRequestFile"])

        # embed_save preserves keep_alive and empty api_key
        so = data["saveOllama"]["parsed"]
        self.assertEqual(so["action"], "embed_save")
        self.assertEqual(so["payload"]["provider"], "ollama")
        self.assertEqual(so["payload"]["keep_alive"], "3m")
        self.assertEqual(so["payload"]["api_key"], "")
        self.assertTrue(so["payload"]["auto_backfill"])


class TestLiveUpgradeZeroCacheAndShutdown(unittest.TestCase):
    def test_shutdown_for_upgrade_endpoint_auth_and_graceful_exit(self) -> None:
        import urllib.error
        import urllib.request

        engine_uri = RELAY_ENGINE_MJS.as_uri()
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp) / "relay_state"
            state_dir.mkdir(parents=True, exist_ok=True)
            runner_mjs = Path(tmp) / "run_shutdown_daemon.mjs"
            runner_mjs.write_text(
                f"""import {{ startRelayDaemon }} from {json.dumps(engine_uri)};
const daemon = await startRelayDaemon({{
  pollIntervalMs: 5000,
  onSuperseded: (info) => {{
    process.stdout.write(JSON.stringify({{
      event: 'superseded',
      reason: info?.reason || '',
      pid: info?.pid || 0,
    }}) + '\\n');
    setTimeout(() => process.exit(0), 20);
  }},
}});
process.stdout.write(JSON.stringify({{
  event: 'ready',
  port: daemon.port,
  token: daemon.token,
  pid: daemon.pid,
}}) + '\\n');
setTimeout(() => process.exit(99), 15000).unref();
""",
                encoding="utf-8",
            )
            env = dict(os.environ)
            env["TTM_RELAY_STATE_DIR"] = str(state_dir)
            proc = subprocess.Popen(
                ["node", str(runner_mjs)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                env=env,
            )
            try:
                assert proc.stdout is not None
                ready_line = proc.stdout.readline()
                self.assertTrue(ready_line, f"Daemon exited early: rc={proc.poll()}")
                ready = json.loads(ready_line)
                self.assertEqual(ready["event"], "ready")
                port = int(ready["port"])
                token = str(ready["token"])
                daemon_pid = int(ready["pid"])
                url = f"http://127.0.0.1:{port}/shutdown-for-upgrade"

                # 1. Missing X-Relay-Token -> 403 invalid_token, daemon stays alive
                req_no_tok = urllib.request.Request(url, data=b"{}", method="POST")
                with self.assertRaises(urllib.error.HTTPError) as ctx_no_tok:
                    urllib.request.urlopen(req_no_tok, timeout=5)
                try:
                    self.assertEqual(ctx_no_tok.exception.code, 403)
                    err_body_1 = json.loads(ctx_no_tok.exception.read().decode("utf-8"))
                    self.assertEqual(err_body_1, {"ok": False, "error": "invalid_token"})
                    self.assertEqual(ctx_no_tok.exception.headers.get("Cache-Control"), "no-store")
                finally:
                    ctx_no_tok.exception.close()
                time.sleep(0.08)
                self.assertIsNone(proc.poll(), "Daemon must not exit on missing token")

                # 2. Wrong X-Relay-Token -> 403 invalid_token, daemon stays alive
                req_bad_tok = urllib.request.Request(
                    url,
                    data=b"{}",
                    method="POST",
                    headers={"X-Relay-Token": "wrong-token-0000"},
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx_bad_tok:
                    urllib.request.urlopen(req_bad_tok, timeout=5)
                try:
                    self.assertEqual(ctx_bad_tok.exception.code, 403)
                    err_body_2 = json.loads(ctx_bad_tok.exception.read().decode("utf-8"))
                    self.assertEqual(err_body_2, {"ok": False, "error": "invalid_token"})
                finally:
                    ctx_bad_tok.exception.close()
                time.sleep(0.08)
                self.assertIsNone(proc.poll(), "Daemon must not exit on wrong token")

                # 3. Valid X-Relay-Token -> 200 JSON + graceful onSuperseded('installer_upgrade_restart')
                req_ok = urllib.request.Request(
                    url,
                    data=b"{}",
                    method="POST",
                    headers={"X-Relay-Token": token},
                )
                with urllib.request.urlopen(req_ok, timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("application/json", resp.headers.get("Content-Type", ""))
                    self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
                    ok_body = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(
                    ok_body,
                    {"ok": True, "shutting_down": True, "pid": daemon_pid},
                )

                sup_line = proc.stdout.readline()
                rc = proc.wait(timeout=8)
                self.assertEqual(rc, 0, msg=f"stderr={proc.stderr.read() if proc.stderr else ''}")
                self.assertTrue(sup_line, "Expected superseded callback event before exit")
                sup = json.loads(sup_line)
                self.assertEqual(sup["event"], "superseded")
                self.assertEqual(sup["reason"], "installer_upgrade_restart")
                self.assertEqual(sup["pid"], daemon_pid)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=3)
                if proc.stdout is not None:
                    proc.stdout.close()
                if proc.stderr is not None:
                    proc.stderr.close()

    def test_sidecar_zero_cache_headers_versions_and_syntax(self) -> None:
        import re

        main_mjs = SIDECAR_DIR / "main.mjs"
        index_html = SIDECAR_DIR / "index.html"
        plugin_json = TESTS_DIR.parent / "plugin.json"
        package_json = SIDECAR_DIR / "package.json"

        # 1. Node syntax check for main.mjs & relay_engine.mjs
        for js_path in (main_mjs, RELAY_ENGINE_MJS):
            chk = subprocess.run(
                ["node", "--check", str(js_path)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(chk.returncode, 0, msg=f"{js_path.name} syntax error: {chk.stderr}")

        # 2. Inline <script> syntax check + v3.1.5 badge in index.html
        html_src = index_html.read_text(encoding="utf-8")
        self.assertRegex(
            html_src,
            r'<span\b[^>]*class="ttm-ui-version"[^>]*id="ttm-ui-version"[^>]*>v3\.1\.5</span>',
        )
        inline_scripts = re.findall(
            r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>",
            html_src,
            flags=re.IGNORECASE | re.DOTALL,
        )
        self.assertGreater(len(inline_scripts), 0, "Expected inline script in index.html")
        with tempfile.TemporaryDirectory() as tmp:
            for idx, script_body in enumerate(inline_scripts):
                script_file = Path(tmp) / f"inline_{idx}.js"
                script_file.write_text(script_body, encoding="utf-8")
                chk = subprocess.run(
                    ["node", "--check", str(script_file)],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=15,
                )
                self.assertEqual(
                    chk.returncode,
                    0,
                    msg=f"index.html inline script #{idx} syntax error: {chk.stderr}",
                )

        # 3. main.mjs app.page('/') zero-cache headers + X-TTM-UI-Version
        main_src = main_mjs.read_text(encoding="utf-8")
        self.assertIn("contentType: 'text/html; charset=utf-8'", main_src)
        self.assertIn("'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0'", main_src)
        self.assertIn("'Pragma': 'no-cache'", main_src)
        self.assertIn("'Expires': '0'", main_src)
        self.assertIn("'X-TTM-UI-Version': '3.1.5'", main_src)

        # 4. plugin.json & package.json version == "3.1.5"
        self.assertEqual(json.loads(plugin_json.read_text(encoding="utf-8")).get("version"), "3.1.5")
        self.assertEqual(json.loads(package_json.read_text(encoding="utf-8")).get("version"), "3.1.5")


class TestInstallerSidecarHotRestart(unittest.TestCase):
    """Verify installer.restart_resident_desktop_context_sidecar() across Source A, Source B, and safety fences."""

    @classmethod
    def _load_installer_mod(cls):
        import importlib.util

        install_py = TESTS_DIR.parents[2] / "installer" / "install.py"
        if not install_py.is_file():
            raise unittest.SkipTest(f"installer/install.py not found at {install_py}")
        spec = importlib.util.spec_from_file_location("ttm_test_installer_mod", str(install_py))
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    @staticmethod
    def _wait_for_file(path: Path, proc: subprocess.Popen, timeout: float = 8.0, needle: str = "") -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                err_txt = proc.stderr.read() if proc.stderr else ""
                raise AssertionError(f"Child process exited early (rc={proc.returncode}): {err_txt}")
            if path.is_file():
                try:
                    txt = path.read_text(encoding="utf-8", errors="replace")
                    if txt.strip() and (not needle or needle in txt):
                        return txt
                except OSError:
                    pass
            time.sleep(0.05)
        raise AssertionError(f"Timed out waiting for {path}")

    @staticmethod
    def _cleanup_proc(proc: subprocess.Popen) -> None:
        if proc.poll() is None:
            try:
                proc.kill()
                proc.wait(timeout=3)
            except Exception:
                pass
        if proc.stderr:
            try:
                proc.stderr.close()
            except Exception:
                pass

    def test_source_a_http_graceful_shutdown(self) -> None:
        mod = self._load_installer_mod()
        node_exe = shutil.which("node")
        if not node_exe:
            self.skipTest("node executable not available")

        with tempfile.TemporaryDirectory(prefix="ttm_hr_graceful_") as tmp:
            sandbox_home = Path(tmp) / "home"
            sandbox_home.mkdir(parents=True, exist_ok=True)
            ep_file = sandbox_home / ".gemini" / "antigravity" / "context_relay" / "sidecar_endpoint.json"
            runner_mjs = Path(tmp) / "main.mjs"
            runner_mjs.write_text(
                f"import {{ startRelayDaemon }} from {json.dumps(RELAY_ENGINE_MJS.as_uri())};\n"
                "await startRelayDaemon({\n"
                "  pollIntervalMs: 5000,\n"
                "  onSuperseded: () => setTimeout(() => process.exit(0), 20),\n"
                "});\n"
                "setTimeout(() => process.exit(0), 30000).unref();\n",
                encoding="utf-8",
            )
            env = os.environ.copy()
            env.pop("TTM_RELAY_STATE_DIR", None)
            env["ANTIGRAVITY_GEMINI_DIR"] = str(sandbox_home / ".gemini")
            proc = subprocess.Popen(
                [node_exe, str(runner_mjs)],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            try:
                ep_raw = self._wait_for_file(ep_file, proc, needle='"token"')
                ep_obj = json.loads(ep_raw)
                self.assertEqual(ep_obj.get("pid"), proc.pid)

                res = mod.restart_resident_desktop_context_sidecar(str(sandbox_home))
                self.assertTrue(res.get("restarted"), msg=f"Expected graceful restart, got {res}")
                self.assertEqual(res.get("method"), "http_graceful")
                self.assertEqual(res.get("pid"), proc.pid)
                self.assertEqual(proc.wait(timeout=2.0), 0)
            finally:
                self._cleanup_proc(proc)

    def test_source_a_legacy_404_fallback_pid_terminate(self) -> None:
        mod = self._load_installer_mod()
        node_exe = shutil.which("node")
        if not node_exe:
            self.skipTest("node executable not available")

        with tempfile.TemporaryDirectory(prefix="ttm_hr_legacy404_") as tmp:
            sandbox_home = Path(tmp) / "home"
            relay_dir = sandbox_home / ".gemini" / "antigravity" / "context_relay"
            relay_dir.mkdir(parents=True, exist_ok=True)
            ep_file = relay_dir / "sidecar_endpoint.json"
            legacy_mjs = Path(tmp) / "main.mjs"
            legacy_mjs.write_text(
                "import http from 'node:http';\n"
                "import fs from 'node:fs';\n"
                "const server = http.createServer((req, res) => {\n"
                "  req.resume();\n"
                "  res.writeHead(404, { 'Content-Type': 'application/json' });\n"
                "  res.end('{\"ok\":false,\"error\":\"not-found\"}');\n"
                "});\n"
                "server.listen(0, '127.0.0.1', () => {\n"
                "  const port = server.address().port;\n"
                f"  fs.writeFileSync({json.dumps(str(ep_file))}, JSON.stringify({{ pid: process.pid, host: '127.0.0.1', port, token: 'legacy-tok' }}), 'utf8');\n"
                "});\n"
                "setTimeout(() => process.exit(0), 30000).unref();\n",
                encoding="utf-8",
            )
            proc = subprocess.Popen(
                [node_exe, str(legacy_mjs)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            try:
                self._wait_for_file(ep_file, proc, needle='"port"')
                res = mod.restart_resident_desktop_context_sidecar(str(sandbox_home))
                self.assertTrue(res.get("restarted"), msg=f"Expected legacy 404 PID terminate, got {res}")
                self.assertEqual(res.get("method"), "pid_terminate")
                self.assertEqual(res.get("source"), "endpoint_json")
                self.assertEqual(res.get("pid"), proc.pid)
                proc.wait(timeout=2.0)
                self.assertIsNotNone(proc.poll())
            finally:
                self._cleanup_proc(proc)

    def test_source_b_sidecar_log_port_reverse_lookup_terminate(self) -> None:
        mod = self._load_installer_mod()
        node_exe = shutil.which("node")
        if not node_exe:
            self.skipTest("node executable not available")

        with tempfile.TemporaryDirectory(prefix="ttm_hr_logsrc_") as tmp:
            sandbox_home = Path(tmp) / "home"
            logs_dir = (
                sandbox_home / ".gemini" / "antigravity" / "sidecar_data" / "desktop-context" / "context" / "logs"
            )
            logs_dir.mkdir(parents=True, exist_ok=True)
            log_file = logs_dir / "sidecar.log"
            older_mjs = Path(tmp) / "main.mjs"
            older_mjs.write_text(
                "import http from 'node:http';\n"
                "import fs from 'node:fs';\n"
                "const server = http.createServer((req, res) => {\n"
                "  req.resume();\n"
                "  res.writeHead(200, { 'Content-Type': 'text/plain' });\n"
                "  res.end('ok');\n"
                "});\n"
                "server.listen(0, '127.0.0.1', () => {\n"
                "  const port = server.address().port;\n"
                f"  fs.writeFileSync({json.dumps(str(log_file))}, `[sidecar] listening on 127.0.0.1:${{port}}\\n`, 'utf8');\n"
                "});\n"
                "setTimeout(() => process.exit(0), 30000).unref();\n",
                encoding="utf-8",
            )
            proc = subprocess.Popen(
                [node_exe, str(older_mjs)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            try:
                self._wait_for_file(log_file, proc, needle="listening on 127.0.0.1:")
                res = mod.restart_resident_desktop_context_sidecar(str(sandbox_home))
                self.assertTrue(res.get("restarted"), msg=f"Expected Source B sidecar.log terminate, got {res}")
                self.assertEqual(res.get("method"), "pid_terminate")
                self.assertEqual(res.get("source"), "sidecar_log")
                self.assertEqual(res.get("pid"), proc.pid)
                proc.wait(timeout=2.0)
                self.assertIsNotNone(proc.poll())
            finally:
                self._cleanup_proc(proc)

    def test_safety_fence_never_kills_non_main_mjs_process(self) -> None:
        mod = self._load_installer_mod()
        with tempfile.TemporaryDirectory(prefix="ttm_hr_safety_") as tmp:
            sandbox_home = Path(tmp) / "home"
            relay_dir = sandbox_home / ".gemini" / "antigravity" / "context_relay"
            relay_dir.mkdir(parents=True, exist_ok=True)
            ep_file = relay_dir / "sidecar_endpoint.json"

            decoy = subprocess.Popen(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            try:
                ep_file.write_text(
                    json.dumps({"pid": decoy.pid, "host": "127.0.0.1", "port": 1, "token": "decoy-tok"}),
                    encoding="utf-8",
                )
                res = mod.restart_resident_desktop_context_sidecar(str(sandbox_home))
                self.assertFalse(res.get("restarted"), msg=f"Must NEVER kill non-main.mjs process, got {res}")
                self.assertEqual(res.get("method"), "none")
                self.assertIn(decoy.pid, res.get("skipped_pids") or [])
                self.assertIsNone(decoy.poll(), "Decoy non-main.mjs process was unexpectedly terminated!")
                self.assertTrue(mod._is_pid_alive(decoy.pid))
            finally:
                self._cleanup_proc(decoy)


class TestBilingualPanelI18n(unittest.TestCase):
    """Contract + real Node.js runtime verification for native EN/ZH bilingual UI (v3.1.5)."""

    def setUp(self) -> None:
        self.index_html_path = SIDECAR_DIR / "index.html"
        self.html = self.index_html_path.read_text(encoding="utf-8")

    def test_index_html_bilingual_contract_and_js_syntax(self) -> None:
        import re

        required_tokens = (
            'id="ttm-lang-toggle"',
            "TTM_LANG_STORAGE_KEY = 'ttm_ui_lang'",
            "function detectInitialUiLang(",
            "function getUiLang(",
            "function setUiLang(",
            "function bi(",
            "labelEn",
            'id="ttm-ui-version"',
            ">v3.1.5<",
            '<option value="ollama"',
            'data-emb-preset="ollama"',
            "🚀 Local GPU Ollama 2560d",
            "🚀 本地显卡 Ollama 2560d",
        )
        for token in required_tokens:
            self.assertIn(token, self.html, msg=f"Missing required i18n contract token: {token!r}")

        inline_scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", self.html, flags=re.S | re.I)
        self.assertGreater(len(inline_scripts), 0, "Expected at least one inline <script> in index.html")
        with tempfile.TemporaryDirectory(prefix="ttm_i18n_chk_") as td:
            for idx, body in enumerate(inline_scripts):
                js_path = Path(td) / f"inline_{idx}.js"
                js_path.write_text(body, encoding="utf-8")
                proc = subprocess.run(
                    ["node", "--check", str(js_path)],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=20,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    msg=f"index.html inline script #{idx} failed node --check:\n{proc.stderr}",
                )

    def test_detect_initial_ui_lang_node_runtime(self) -> None:
        detect_fn = _extract_js_function(self.html, "detectInitialUiLang")
        node_script = (
            "const TTM_LANG_STORAGE_KEY = 'ttm_ui_lang';\n"
            + detect_fn
            + "\n"
            + r"""
const store = {};
globalThis.localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
  setItem: (k, v) => { store[k] = String(v); },
  removeItem: (k) => { delete store[k]; },
};
function runDetect(navLang, savedVal) {
  delete store[TTM_LANG_STORAGE_KEY];
  if (savedVal !== undefined && savedVal !== null) {
    store[TTM_LANG_STORAGE_KEY] = savedVal;
  }
  Object.defineProperty(globalThis, 'navigator', {
    value: { language: navLang, languages: navLang ? [navLang] : [] },
    configurable: true,
    writable: true,
  });
  return detectInitialUiLang();
}
const out = {
  en_us_default: runDetect('en-US', null),
  en_gb_default: runDetect('en-GB', null),
  ja_jp_default: runDetect('ja-JP', null),
  zh_cn_default: runDetect('zh-CN', null),
  zh_tw_default: runDetect('zh-TW', null),
  saved_en_overrides_zh_cn: runDetect('zh-CN', 'en'),
  saved_zh_overrides_en_us: runDetect('en-US', 'zh'),
};
process.stdout.write(JSON.stringify(out));
"""
        )
        with tempfile.TemporaryDirectory(prefix="ttm_i18n_detect_") as td:
            runner_js = Path(td) / "detect_lang.js"
            runner_js.write_text(node_script, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(runner_js)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
            )
        self.assertEqual(proc.returncode, 0, msg=f"Node runtime error:\n{proc.stderr}")
        res = json.loads(proc.stdout)
        self.assertEqual(res["en_us_default"], "en")
        self.assertEqual(res["en_gb_default"], "en")
        self.assertEqual(res["ja_jp_default"], "en")
        self.assertEqual(res["zh_cn_default"], "zh")
        self.assertEqual(res["zh_tw_default"], "zh")
        self.assertEqual(res["saved_en_overrides_zh_cn"], "en")
        self.assertEqual(res["saved_zh_overrides_en_us"], "zh")

    def test_four_tabs_bilingual_rendering_zero_cjk_leak_in_en_node_runtime(self) -> None:
        import re

        tabs_match = re.search(r"const CONSOLE_TABS = \[[\s\S]*?\];", self.html)
        self.assertIsNotNone(tabs_match, "CONSOLE_TABS declaration not found in index.html")
        tabs_src = tabs_match.group(0)

        fn_names = (
            "getUiLang",
            "bi",
            "fmtTok",
            "hasBudgetCap",
            "isBudgetView",
            "budgetSummary",
            "normalizeUiWarnRatio",
            "formatWatermarkSummary",
            "getRelayModelTierLabel",
            "shortWsLabel",
            "formatRelayModelLabel",
            "formatRelayModelPolicyBadge",
            "buildRelayModelOptionsHtml",
            "renderRelayModelMetaHtml",
            "normWsKey",
            "fmtTimeShort",
            "normalizeFedRole",
            "inferDefaultFedRole",
            "formatFedRoleBadge",
            "formatFedRoleIcon",
            "renderFederationTab",
            "renderMemoryCardsHtml",
            "renderBrainsTab",
            "getEffectiveRelayObj",
            "renderRelayLiveStatusHtml",
            "renderRecentJobsHtml",
            "buildEmbedPingBannerState",
            "renderPingBannerHtml",
            "renderSettingsTab",
        )
        extracted = "\n".join(_extract_js_function(self.html, name) for name in fn_names)

        node_script = (
            "let currentUiLang = 'en';\n"
            "let scaleMode = 'budget';\n"
            "let clearKeyArmed = false;\n"
            "let pingBannerState = null;\n"
            "const targetWorkspace = '/workspace/alpha-core';\n"
            "const workspace = '/workspace/alpha-core';\n"
            "const leftTerminalMap = {};\n"
            "const rbSearchState = { wsKey: '', query: '', includeSuperseded: false, nodes: null };\n"
            "const esc = (s) => String(s == null ? '' : s).replace(/[&<>\"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '\"': '&quot;', \"'\": '&#39;' }[c]));\n"
            + tabs_src
            + "\n"
            + extracted
            + "\n"
            + r"""
const sampleReport = {
  effective_limit_tokens: 256000,
  limit_tokens: 1000000,
  reserved_tokens: 744000,
  usable_free_tokens: 48000,
  budget_used_pct: 81.2,
  auto_relay: {
    enabled: true,
    warn_ratio: 0.72,
    adaptive_large_window: true,
    current_hops: 1,
    max_auto_hops: 8,
    paused_hop_limit: false,
    relay_model_mode: 'pinned',
    relay_model: 'gemini-2.5-pro',
    last_resolved_model: 'gemini-2.5-pro',
    last_model_source: 'pinned',
    available_models: [{ id: 'gemini-2.5-pro', displayName: 'Gemini 2.5 Pro' }],
    workspace_model_pins: [
      { workspace: '/workspace/alpha-core', relay_model_mode: 'pinned', relay_model: 'gemini-2.5-pro' },
    ],
    recent_jobs: [
      {
        createdAt: 1735689600000,
        hopIndex: 1,
        maxHops: 8,
        status: 'spawned',
        targetConversationId: 'conv-next-01',
        model: 'gemini-2.5-pro',
      },
    ],
  },
};
let lastReport = sampleReport;

const sampleOverview = {
  active_workspace: '/workspace/alpha-core',
  federation: {
    current_scope: {
      mode: 'federated',
      federation_project_id: 'core-platform',
      dept_id: 'backend',
      role: 'spoke',
      project_root: '/workspace/alpha-core',
    },
    groups: [
      {
        project_id: 'core-platform',
        depts: ['hub-core', 'backend'],
        dept_roles: { 'hub-core': 'hub', backend: 'spoke' },
        semantic_count: 5,
        episodic_count: 3,
      },
    ],
    workspaces: [
      {
        name: 'alpha-core',
        path: '/workspace/alpha-core',
        mode: 'federated',
        federation_project_id: 'core-platform',
        dept_id: 'backend',
        role: 'spoke',
        has_left_brain: true,
      },
      {
        name: 'beta-ui',
        path: '/workspace/beta-ui',
        mode: 'isolated',
        has_left_brain: false,
      },
    ],
  },
  left_brain: {
    initialized: true,
    version: 'v3.1.5',
    rules_count: 31,
    neuron_count: 23,
    guard_count: 182,
    symbol_count: 420,
    hippocampus_size_kb: 128,
  },
  right_brain: {
    counts: {
      doc_sections: 12,
      doc_synapses: 24,
      semantic_nodes_active: 5,
      episodic_nodes_active: 3,
      superseded_nodes: 1,
      pending_embeddings: 0,
    },
    recent_nodes: [
      {
        id: 7,
        node_kind: 'semantic',
        dept_id: 'backend',
        title: 'Retry Backoff Contract',
        summary: 'Use capped exponential backoff across RPC clients.',
        tags: ['rpc', 'resilience'],
      },
    ],
  },
  embedding: {
    configured_provider: 'ollama',
    effective_provider: 'ollama',
    configured_model: 'qwen3-embedding:4b',
    configured_base_url: 'http://127.0.0.1:11434',
    configured_keep_alive: '3m',
    has_key: false,
    auto_backfill: true,
  },
};

function renderAll(lang) {
  currentUiLang = lang;
  const okBanner = buildEmbedPingBannerState({
    ok: true,
    effective_provider: 'ollama',
    model: 'qwen3-embedding:4b',
    base_url: 'http://127.0.0.1:11434',
    dim: 2560,
    latency_ms: 19,
    live_form_used: true,
  }, '');
  const failBanner = buildEmbedPingBannerState({
    ok: false,
    effective_provider: 'ollama',
    model: 'qwen3-embedding:4b',
    base_url: 'http://127.0.0.1:11434',
    error_kind: 'service_unreachable',
    latency_ms: 5,
    message: '本地服务连接失败',
  }, '');
  pingBannerState = okBanner;
  return {
    tabLabels: CONSOLE_TABS.map((t) => (lang === 'en' ? t.labelEn : t.label)),
    budgetBudgetView: budgetSummary(sampleReport),
    watermark: formatWatermarkSummary(sampleReport.auto_relay),
    federation: renderFederationTab(sampleOverview),
    brains: renderBrainsTab(sampleOverview),
    settings: renderSettingsTab(sampleOverview),
    pingOkHtml: renderPingBannerHtml(okBanner),
    pingFailHtml: renderPingBannerHtml(failBanner),
    pingFailTitle: failBanner.title,
  };
}

process.stdout.write(JSON.stringify({ en: renderAll('en'), zh: renderAll('zh') }));
"""
        )
        with tempfile.TemporaryDirectory(prefix="ttm_i18n_tabs_") as td:
            runner_js = Path(td) / "render_bilingual_tabs.js"
            runner_js.write_text(node_script, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(runner_js)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
            )
        self.assertEqual(proc.returncode, 0, msg=f"Node runtime error:\n{proc.stderr}")
        out = json.loads(proc.stdout)

        cjk_re = re.compile(r"[\u4e00-\u9fff]")
        en_out = out["en"]
        self.assertEqual(
            en_out["tabLabels"],
            ["📊 Waterline", "🌐 Federation", "🧠 Dual-Brain", "⚙️ Vector & Settings"],
        )
        for key, val in en_out.items():
            blob = " ".join(val) if isinstance(val, list) else str(val)
            leaked = cjk_re.findall(blob)
            self.assertEqual(
                leaked,
                [],
                msg=f"Unexpected CJK leak in EN output for {key!r}: {''.join(leaked[:20])}",
            )

        self.assertIn("left before compact", en_out["budgetBudgetView"])
        self.assertIn("Warn threshold 72%", en_out["watermark"])
        self.assertIn("Quick Bind Current Workspace", en_out["federation"])
        self.assertIn("Left Brain", en_out["brains"])
        self.assertIn("Right-Brain Embedding Model", en_out["settings"])
        self.assertIn("🚀 Local GPU Ollama 2560d", en_out["settings"])
        self.assertIn("Ping passed", en_out["pingOkHtml"])
        self.assertIn("Local service is not running", en_out["pingFailTitle"])

        zh_out = out["zh"]
        self.assertEqual(
            zh_out["tabLabels"],
            ["📊 水位监控", "🌐 跨部门联邦", "🧠 左右脑中枢", "⚙️ 向量与设置"],
        )
        self.assertIn("距离压缩剩余", zh_out["budgetBudgetView"])
        self.assertIn("预警线 72%", zh_out["watermark"])
        self.assertIn("当前工作区快速绑定", zh_out["federation"])
        self.assertIn("左脑健康卡片", zh_out["brains"])
        self.assertIn("右脑向量模型配置", zh_out["settings"])
        self.assertIn("🚀 本地显卡 Ollama 2560d", zh_out["settings"])
        self.assertIn("验活通过", zh_out["pingOkHtml"])


if __name__ == "__main__":
    unittest.main()
