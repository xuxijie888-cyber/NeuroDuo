#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for `tools/memory_dashboard.py` & Sidecar `/api/hub` + `recent_jobs` integration.
100% isolated sandbox (overrides `TTM_FEDERATION_ROOT`, `TTM_RIGHT_BRAIN_CONFIG`,
`TTM_DASHBOARD_REGISTRY_PATH`, `TTM_RELAY_STATE_DIR`).
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.dirname(TESTS_DIR)
REPO_ROOT = os.path.dirname(TOOLS_DIR)

if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import memory_dashboard  # noqa: E402
import right_brain  # noqa: E402


class TestMemoryDashboard(unittest.TestCase):
    def setUp(self) -> None:
        self.sandbox = tempfile.mkdtemp(prefix="ttm_dash_test_")
        self.fed_root = os.path.join(self.sandbox, "fed_root")
        self.cfg_path = os.path.join(self.sandbox, "config", "right_brain_config.json")
        self.reg_path = os.path.join(self.sandbox, "config", "ttm_known_workspaces.json")
        self.relay_dir = os.path.join(self.sandbox, "relay_state")
        self.projects_parent = os.path.join(self.sandbox, "projects")
        os.makedirs(self.projects_parent, exist_ok=True)

        self._saved_env = {}
        self._env_keys = (
            "TTM_FEDERATION_ROOT",
            "TTM_RIGHT_BRAIN_CONFIG",
            "TTM_DASHBOARD_REGISTRY_PATH",
            "TTM_RELAY_STATE_DIR",
            "GEMINI_API_KEY",
            "TTM_OPENAI_EMBED_KEY",
        )
        for k in self._env_keys:
            self._saved_env[k] = os.environ.get(k)

        os.environ["TTM_FEDERATION_ROOT"] = self.fed_root
        os.environ["TTM_RIGHT_BRAIN_CONFIG"] = self.cfg_path
        os.environ["TTM_DASHBOARD_REGISTRY_PATH"] = self.reg_path
        os.environ["TTM_RELAY_STATE_DIR"] = self.relay_dir
        os.environ.pop("GEMINI_API_KEY", None)
        os.environ.pop("TTM_OPENAI_EMBED_KEY", None)

    def tearDown(self) -> None:
        for k, val in self._saved_env.items():
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val
        shutil.rmtree(self.sandbox, ignore_errors=True)

    def test_sibling_workspace_sniffing_and_registry_crud(self) -> None:
        ws_ceo = os.path.join(self.projects_parent, "hub_core")
        ws_mkt = os.path.join(self.projects_parent, "marketing")
        ws_sec = os.path.join(self.projects_parent, "security")
        ws_plain = os.path.join(self.projects_parent, "random_downloads")

        os.makedirs(os.path.join(ws_ceo, ".git"), exist_ok=True)
        os.makedirs(os.path.join(ws_mkt, ".agents"), exist_ok=True)
        os.makedirs(ws_sec, exist_ok=True)
        with open(os.path.join(ws_sec, "PROJECT_HANDOVER.md"), "w", encoding="utf-8") as f:
            f.write("# Handover v1.0.0\n")
        os.makedirs(ws_plain, exist_ok=True)

        discovered = memory_dashboard.discover_managed_workspaces(ws_ceo)
        names = {w["name"]: w for w in discovered}

        self.assertIn("hub_core", names)
        self.assertIn("marketing", names)
        self.assertIn("security", names)
        self.assertNotIn("random_downloads", names)
        self.assertTrue(names["security"]["has_left_brain"])
        self.assertFalse(names["security"]["has_right_brain"])
        self.assertFalse(names["hub_core"]["has_left_brain"])
        self.assertFalse(names["hub_core"]["has_right_brain"])

        os.makedirs(os.path.join(ws_mkt, ".memory_cache"), exist_ok=True)
        with open(os.path.join(ws_mkt, ".memory_cache", "right_brain.db"), "wb") as f:
            f.write(b"")
        names_after = {w["name"]: w for w in memory_dashboard.discover_managed_workspaces(ws_ceo)}
        self.assertTrue(names_after["marketing"]["has_right_brain"])

        # Custom workspace registration outside parent directory
        external_ws = os.path.join(self.sandbox, "external_repo")
        os.makedirs(external_ws, exist_ok=True)

        add_res = memory_dashboard.dispatch_hub_action(
            "workspace_add", {"workspace": external_ws, "active_workspace": ws_ceo}
        )
        self.assertTrue(add_res["ok"])
        self.assertIn("external_repo", {w["name"] for w in add_res["workspaces"]})

        rem_res = memory_dashboard.dispatch_hub_action(
            "workspace_remove", {"workspace": external_ws, "active_workspace": ws_ceo}
        )
        self.assertTrue(rem_res["ok"])
        self.assertNotIn("external_repo", {w["name"] for w in rem_res["workspaces"]})

    def test_federation_bind_existing_groups_and_unbind(self) -> None:
        ws_ceo = os.path.join(self.projects_parent, "hub_core")
        ws_seo = os.path.join(self.projects_parent, "SEO_GEO")
        os.makedirs(os.path.join(ws_ceo, ".git"), exist_ok=True)
        os.makedirs(os.path.join(ws_seo, ".git"), exist_ok=True)

        bind_1 = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_ceo, "project_id": "neuro_group", "dept_id": "hub_core"},
        )
        self.assertTrue(bind_1["ok"])
        self.assertEqual(bind_1["scope"]["mode"], "federated")
        self.assertEqual(bind_1["scope"]["federation_project_id"], "neuro_group")
        self.assertEqual(len(bind_1["groups"]), 1)
        self.assertEqual(bind_1["groups"][0]["project_id"], "neuro_group")
        self.assertIn("hub_core", bind_1["groups"][0]["depts"])

        bind_2 = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_seo, "project_id": "neuro_group", "dept_id": "SEO_GEO"},
        )
        self.assertTrue(bind_2["ok"])
        grp = bind_2["groups"][0]
        self.assertEqual(set(grp["depts"]), {"hub_core", "SEO_GEO"})

        # Unbind SEO_GEO -> falls back to local mode
        unbind_res = memory_dashboard.dispatch_hub_action(
            "federation_unbind", {"workspace": ws_seo}
        )
        self.assertTrue(unbind_res["ok"])
        self.assertEqual(unbind_res["scope"]["mode"], "local")
        self.assertEqual(unbind_res["scope"]["role"], "local")

    def test_federation_bind_hub_spoke_roles_and_dept_roles_overview(self) -> None:
        ws_ceo = os.path.join(self.projects_parent, "hub_core")
        ws_t2 = os.path.join(self.projects_parent, "test2")
        ws_mkt = os.path.join(self.projects_parent, "marketing")
        ws_peer = os.path.join(self.projects_parent, "peer_legacy")
        ws_local = os.path.join(self.projects_parent, "standalone_repo")
        for d in (ws_ceo, ws_t2, ws_mkt, ws_peer, ws_local):
            os.makedirs(os.path.join(d, ".git"), exist_ok=True)

        # Bind hub_core as hub, test2/marketing as spoke, peer_legacy omitted (defaults to mesh)
        b_ceo = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_ceo, "project_id": "neuro_star", "dept_id": "hub_core", "role": "hub"},
        )
        self.assertTrue(b_ceo["ok"])
        self.assertEqual(b_ceo["scope"]["role"], "hub")

        b_t2 = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_t2, "project_id": "neuro_star", "dept_id": "test2", "role": "spoke"},
        )
        self.assertTrue(b_t2["ok"])
        self.assertEqual(b_t2["scope"]["role"], "spoke")

        b_mkt = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_mkt, "project_id": "neuro_star", "dept_id": "marketing", "role": "spoke"},
        )
        self.assertTrue(b_mkt["ok"])
        self.assertEqual(b_mkt["scope"]["role"], "spoke")

        b_peer = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_peer, "project_id": "neuro_star", "dept_id": "peer_legacy"},
        )
        self.assertTrue(b_peer["ok"])
        self.assertEqual(b_peer["scope"]["role"], "mesh")

        ov = memory_dashboard.dispatch_hub_action("overview", {"workspace": ws_ceo})
        self.assertTrue(ov["ok"])
        fed = ov["federation"]
        self.assertEqual(fed["current_scope"]["role"], "hub")

        groups = fed["groups"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(
            groups[0]["dept_roles"],
            {
                "hub_core": "hub",
                "marketing": "spoke",
                "peer_legacy": "mesh",
                "test2": "spoke",
            },
        )

        ws_roles = {w["name"]: w["role"] for w in fed["workspaces"]}
        self.assertEqual(ws_roles.get("hub_core"), "hub")
        self.assertEqual(ws_roles.get("test2"), "spoke")
        self.assertEqual(ws_roles.get("marketing"), "spoke")
        self.assertEqual(ws_roles.get("peer_legacy"), "mesh")
        self.assertEqual(ws_roles.get("standalone_repo"), "local")

        # Rebind test2 to hub -> dept_roles & workspaces reflect live update
        rebind = memory_dashboard.dispatch_hub_action(
            "federation_bind",
            {"workspace": ws_t2, "project_id": "neuro_star", "dept_id": "test2", "role": "hub"},
        )
        self.assertTrue(rebind["ok"])
        self.assertEqual(rebind["scope"]["role"], "hub")
        self.assertEqual(rebind["groups"][0]["dept_roles"]["test2"], "hub")
        rebind_ws = {w["name"]: w["role"] for w in rebind["workspaces"]}
        self.assertEqual(rebind_ws.get("test2"), "hub")

        # Unbind test2 -> workspace role returns to local
        ub = memory_dashboard.dispatch_hub_action("federation_unbind", {"workspace": ws_t2})
        self.assertTrue(ub["ok"])
        self.assertEqual(ub["scope"]["role"], "local")
        ub_ws = {w["name"]: w["role"] for w in ub["workspaces"]}
        self.assertEqual(ub_ws.get("test2"), "local")

    def test_embed_save_masking_and_preserve_existing_key(self) -> None:
        secret_key = "AIzaSySecretTestKey987654321"
        save_1 = memory_dashboard.dispatch_hub_action(
            "embed_save",
            {
                "provider": "gemini",
                "api_key": secret_key,
                "base_url": "https://generativelanguage.googleapis.com/v1beta",
                "model": "gemini-embedding-001",
            },
        )
        self.assertTrue(save_1["ok"])
        raw_dump_1 = json.dumps(save_1, ensure_ascii=False)
        self.assertNotIn(secret_key, raw_dump_1)
        self.assertTrue(save_1["embedding"]["has_key"])
        self.assertEqual(save_1["embedding"]["masked_key"], "AIz****4321")

        # Save again with empty api_key="" while changing model -> MUST preserve secret_key!
        save_2 = memory_dashboard.dispatch_hub_action(
            "embed_save",
            {
                "provider": "gemini",
                "api_key": "",
                "model": "text-embedding-004",
            },
        )
        self.assertTrue(save_2["ok"])
        self.assertTrue(save_2["embedding"]["has_key"])
        self.assertEqual(save_2["embedding"]["masked_key"], "AIz****4321")
        self.assertEqual(save_2["embedding"]["model"], "text-embedding-004")

        disk_cfg = right_brain.load_right_brain_config(self.cfg_path)
        self.assertEqual(disk_cfg["api_key"], secret_key)

        # Overview must also never leak plaintext api_key
        ov = memory_dashboard.dispatch_hub_action("overview", {"workspace": REPO_ROOT})
        self.assertNotIn(secret_key, json.dumps(ov, ensure_ascii=False))
        self.assertEqual(ov["embedding"]["masked_key"], "AIz****4321")
        self.assertGreaterEqual(ov["left_brain"]["guard_count"], 42)

        # Explicit clear_key=True clears saved key
        save_3 = memory_dashboard.dispatch_hub_action(
            "embed_save",
            {"provider": "local_idf", "api_key": "", "clear_key": True},
        )
        self.assertFalse(save_3["embedding"]["has_key"])
        self.assertEqual(save_3["embedding"]["masked_key"], "")

        ping_res = memory_dashboard.dispatch_hub_action("embed_ping", {})
        self.assertTrue(ping_res["ok"])
        self.assertEqual(ping_res["effective_provider"], "local_idf")

    def test_memory_create_supersede_and_search(self) -> None:
        ws = os.path.join(self.projects_parent, "marketing")
        os.makedirs(ws, exist_ok=True)
        with open(os.path.join(ws, "PRICING_SPEC.md"), "w", encoding="utf-8") as f:
            f.write("# Pricing Spec\n\n## Pro Tier\nSU-CAD Pro annual license is $199.\n")

        reidx = memory_dashboard.dispatch_hub_action("doc_reindex", {"workspace": ws})
        self.assertTrue(reidx["ok"])
        self.assertGreaterEqual(reidx["sections_written"], 1)

        c1 = memory_dashboard.dispatch_hub_action(
            "memory_create",
            {
                "workspace": ws,
                "title": "旧版定价草案 v1",
                "summary": "早期暂定 Pro 订阅年费 $149",
                "tags": "pricing, draft",
            },
        )
        self.assertTrue(c1["ok"])
        old_id = c1["node_id"]

        c2 = memory_dashboard.dispatch_hub_action(
            "memory_create",
            {
                "workspace": ws,
                "title": "正式版定价决议 v2",
                "summary": "经集团评审锁定 Pro 订阅年费 $199，废止 v1 草案",
                "tags": ["pricing", "final"],
                "supersedes_ids": [old_id],
            },
        )
        self.assertTrue(c2["ok"])
        self.assertEqual(c2["superseded_ids"], [old_id])

        # Active search excludes superseded node by default
        s_active = memory_dashboard.dispatch_hub_action(
            "memory_search",
            {"workspace": ws, "query": "定价", "include_superseded": False},
        )
        active_ids = {n["id"] for n in s_active["nodes"]}
        self.assertIn(c2["node_id"], active_ids)
        self.assertNotIn(old_id, active_ids)

        # include_superseded=True surfaces superseded history
        s_all = memory_dashboard.dispatch_hub_action(
            "memory_search",
            {"workspace": ws, "query": "定价", "include_superseded": True},
        )
        all_ids = {n["id"]: n for n in s_all["nodes"]}
        self.assertIn(old_id, all_ids)
        self.assertEqual(all_ids[old_id]["superseded_by"], c2["node_id"])

    def test_left_init_reindex_and_audit_pipeline(self) -> None:
        ws_new = os.path.join(self.projects_parent, "brand_new_dept")
        init_res = memory_dashboard.dispatch_hub_action(
            "left_init",
            {"workspace": ws_new, "project_name": "BrandNewDept"},
        )
        self.assertTrue(init_res["ok"], msg=init_res.get("summary_text"))
        self.assertTrue(init_res["left_brain"]["initialized"])
        self.assertTrue(init_res["left_brain"]["has_handover"])
        self.assertTrue(init_res["left_brain"]["has_neurons_json"])

        reidx_res = memory_dashboard.dispatch_hub_action(
            "left_reindex", {"workspace": ws_new}
        )
        self.assertTrue(reidx_res["ok"], msg=reidx_res.get("summary_text"))
        self.assertTrue(reidx_res["left_brain"]["has_hippocampus_db"])
        self.assertGreater(reidx_res["left_brain"]["rules_count"], 0)

        audit_res = memory_dashboard.dispatch_hub_action(
            "left_audit", {"workspace": ws_new}
        )
        self.assertTrue(audit_res["ok"], msg=audit_res.get("summary_text"))
        self.assertEqual(audit_res["neuron_rc"], 0)
        self.assertEqual(audit_res["memory_rc"], 0)

    def test_standalone_http_server_and_cli_api_roundtrip(self) -> None:
        ws_demo = os.path.join(self.projects_parent, "demo_ws")
        os.makedirs(os.path.join(ws_demo, ".git"), exist_ok=True)
        html_file = os.path.join(self.sandbox, "mock_index.html")
        with open(html_file, "w", encoding="utf-8") as f:
            f.write("<!doctype html><html><body>Mock Hub Panel</body></html>")

        srv = memory_dashboard.create_dashboard_server(
            host="127.0.0.1",
            port=0,
            default_workspace=ws_demo,
            html_path=html_file,
        )
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"

            # 1. GET /
            with urllib.request.urlopen(f"{base}/", timeout=5) as r_html:
                self.assertEqual(r_html.status, 200)
                body_html = r_html.read().decode("utf-8")
                self.assertIn("Mock Hub Panel", body_html)

            # 2. GET /api/report
            with urllib.request.urlopen(f"{base}/api/report", timeout=5) as r_rep:
                rep_json = json.loads(r_rep.read().decode("utf-8"))
                self.assertTrue(rep_json["standalone_browser"])
                self.assertIn("recent_jobs", rep_json["auto_relay"])

            # 3. POST /api/relay-config (verify 1~100 unlocked range, e.g. 80)
            req_relay = urllib.request.Request(
                f"{base}/api/relay-config",
                data=json.dumps({"action": "set_max_hops", "max_auto_hops": 80}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_relay, timeout=5) as r_rc:
                rc_json = json.loads(r_rc.read().decode("utf-8"))
                self.assertTrue(rc_json["ok"])
                self.assertEqual(rc_json["max_auto_hops"], 80)

            # 4. POST /api/hub (overview)
            req_hub = urllib.request.Request(
                f"{base}/api/hub",
                data=json.dumps({"action": "overview", "payload": {}}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_hub, timeout=5) as r_hub:
                hub_json = json.loads(r_hub.read().decode("utf-8"))
                self.assertTrue(hub_json["ok"])
                self.assertEqual(
                    os.path.normcase(hub_json["active_workspace"]),
                    os.path.normcase(os.path.realpath(ws_demo)),
                )
        finally:
            srv.shutdown()
            srv.server_close()

        # 5. CLI `--cli-api --request-json` roundtrip
        script_path = os.path.join(TOOLS_DIR, "memory_dashboard.py")
        cli_proc = subprocess.run(
            [
                sys.executable,
                script_path,
                "--cli-api",
                "--request-json",
                json.dumps({"action": "embed_ping", "payload": {}}),
            ],
            cwd=REPO_ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(cli_proc.returncode, 0, msg=cli_proc.stderr)
        cli_out = json.loads(cli_proc.stdout)
        self.assertTrue(cli_out["ok"])

    def test_relay_engine_mjs_recent_jobs_field(self) -> None:
        os.makedirs(self.relay_dir, exist_ok=True)
        jobs = [
            {
                "id": f"job-{i}",
                "workspace": "/tmp/ws",
                "hopIndex": i,
                "maxHops": 5,
                "status": "spawned",
                "title": f"Relay #{i}",
                "sourceConversationId": f"00000000-0000-0000-0000-{i:012d}",
                "targetConversationId": f"11111111-1111-1111-1111-{i:012d}",
                "createdAt": 1700000000 + i,
            }
            for i in range(1, 11)
        ]
        with open(os.path.join(self.relay_dir, "relay_state.json"), "w", encoding="utf-8") as f:
            json.dump({"enabled": True, "max_auto_hops": 5, "workspaces": {}, "jobs": jobs}, f)

        relay_mjs = os.path.join(
            REPO_ROOT, "plugins", "desktop-context", "sidecars", "context", "relay_engine.mjs"
        ).replace("\\", "/")
        node_code = (
            f"import {{ getRelayUiStatus }} from 'file:///{relay_mjs}';"
            "console.log(JSON.stringify(getRelayUiStatus('/tmp/ws', '')));"
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", node_code],
            cwd=REPO_ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        status = json.loads(proc.stdout)
        self.assertEqual(len(status["recent_jobs"]), 8)
        self.assertEqual(status["recent_jobs"][0]["id"], "job-10")
        self.assertEqual(status["recent_jobs"][-1]["id"], "job-3")

    def test_standalone_relay_set_watermark_clamp_and_persistence(self) -> None:
        default_st = memory_dashboard._get_standalone_relay_status()
        self.assertEqual(default_st["warn_ratio"], 0.72)
        self.assertTrue(default_st["adaptive_large_window"])

        res = memory_dashboard.apply_standalone_relay_config(
            {"action": "set_watermark", "warn_ratio": 0.58, "adaptive_large_window": False}
        )
        self.assertTrue(res["ok"])
        self.assertEqual(res["warn_ratio"], 0.58)
        self.assertFalse(res["adaptive_large_window"])

        state_file = memory_dashboard.get_relay_state_file_path()
        self.assertTrue(os.path.isfile(state_file))
        with open(state_file, "r", encoding="utf-8") as f:
            persisted = json.load(f)
        self.assertEqual(persisted["warn_ratio"], 0.58)
        self.assertFalse(persisted["adaptive_large_window"])

        res_low = memory_dashboard.apply_standalone_relay_config(
            {"action": "set_watermark", "warn_ratio": 0.12}
        )
        self.assertEqual(res_low["warn_ratio"], 0.45)
        self.assertFalse(res_low["adaptive_large_window"])

        res_high = memory_dashboard.apply_standalone_relay_config(
            {"action": "set_watermark", "warn_ratio": 0.99, "adaptive_large_window": True}
        )
        self.assertEqual(res_high["warn_ratio"], 0.85)
        self.assertTrue(res_high["adaptive_large_window"])

        res_ignore_bool = memory_dashboard.apply_standalone_relay_config(
            {"action": "set_watermark", "warn_ratio": False}
        )
        self.assertEqual(res_ignore_bool["warn_ratio"], 0.85)

    def test_embed_backfill_all_dedup_toggle_and_persistence(self) -> None:
        from unittest import mock
        import right_brain

        ws_fed_a = os.path.join(self.projects_parent, "fed_dept_a")
        ws_fed_b = os.path.join(self.projects_parent, "fed_dept_b")
        ws_local = os.path.join(self.projects_parent, "standalone_ws")
        for d in (ws_fed_a, ws_fed_b, ws_local):
            os.makedirs(d, exist_ok=True)
            memory_dashboard.add_workspace_to_registry(d)

        sc_a = right_brain.bind_federation(ws_fed_a, "fed_dedup_suite", dept_id="dept_a")
        sc_b = right_brain.bind_federation(ws_fed_b, "fed_dedup_suite", dept_id="dept_b")
        self.assertEqual(
            os.path.normcase(os.path.abspath(sc_a["db_path"])),
            os.path.normcase(os.path.abspath(sc_b["db_path"])),
        )

        # Seed pending records across the shared federation DB (via 2 workspaces) and 1 local DB
        right_brain.record_relay_checkpoint(ws_fed_a, "# Fed A\n- alpha task", conversation_id="ca", hop_index=1, allow_remote_embed=False)
        right_brain.record_relay_checkpoint(ws_fed_b, "# Fed B\n- beta task", conversation_id="cb", hop_index=1, allow_remote_embed=False)
        right_brain.record_relay_checkpoint(ws_local, "# Local\n- gamma task", conversation_id="cl", hop_index=1, allow_remote_embed=False)

        # Save initial key + toggle auto_backfill=False; verify toggle persists and key is preserved
        save_off = memory_dashboard.dispatch_hub_action(
            "embed_save",
            {"provider": "gemini", "api_key": "AIzaSyMockSecretKey9876", "auto_backfill": False},
        )
        self.assertTrue(save_off["ok"])
        self.assertFalse(save_off["embedding"]["auto_backfill"])
        self.assertTrue(save_off["embedding"]["has_saved_key"])

        skipped = memory_dashboard.dispatch_hub_action("embed_backfill_all", {"workspace": ws_fed_a})
        self.assertTrue(skipped["ok"])
        self.assertEqual(skipped.get("skipped_reason"), "auto_backfill_disabled")
        self.assertEqual(skipped["scanned_dbs"], 0)
        self.assertEqual(skipped["touched_dbs"], 0)

        # Re-enable auto_backfill without re-sending api_key (Rule 14 preserves saved key)
        save_on = memory_dashboard.dispatch_hub_action("embed_save", {"auto_backfill": True})
        self.assertTrue(save_on["ok"])
        self.assertTrue(save_on["embedding"]["auto_backfill"])
        self.assertEqual(right_brain.load_right_brain_config(self.cfg_path)["api_key"], "AIzaSyMockSecretKey9876")

        batch_calls = []

        class _FakeVectorAdapter:
            provider = "gemini"
            model_tag = "gemini:mock-embed-v1"
            is_vector_enabled = True

            def embed_texts_batch(self, texts, allow_remote=True, batch_size=50):
                batch_calls.append(list(texts))
                blob, dim, unit = right_brain.pack_embedding([1.0, 0.0, 0.0, 0.0])
                return [(blob, self.model_tag, dim, 0, unit) for _ in texts]

            def embed_text(self, text, allow_remote=True):
                return self.embed_texts_batch([text], allow_remote=allow_remote)[0]

        real_backfill = right_brain.backfill_embeddings
        backfill_db_hits = []

        def _spy_backfill(project_root=None, limit=500, adapter=None):
            sc = right_brain.resolve_right_brain_scope(project_root)
            backfill_db_hits.append(os.path.normcase(os.path.abspath(sc["db_path"])))
            return real_backfill(project_root=project_root, limit=limit, adapter=adapter)

        with mock.patch.object(right_brain, "EmbeddingAdapter", _FakeVectorAdapter), mock.patch.object(
            right_brain, "backfill_embeddings", side_effect=_spy_backfill
        ):
            res1 = memory_dashboard.dispatch_hub_action(
                "embed_backfill_all",
                {"workspace": ws_fed_a, "limit": 100},
            )
            self.assertTrue(res1["ok"])
            self.assertEqual(res1["scanned_dbs"], 2)
            self.assertEqual(res1["touched_dbs"], 2)
            self.assertEqual(res1["updated_nodes"], 3)
            self.assertEqual(res1["remaining_pending"], 0)
            self.assertEqual(res1["active_provider"], "gemini")

            fed_key = os.path.normcase(os.path.abspath(sc_a["db_path"]))
            self.assertEqual(backfill_db_hits.count(fed_key), 1, "Shared federation DB must be scanned strictly once")

            # Second sweep must skip all DBs via <2ms SQLite check with 0 backfill/API calls
            prev_batch_len = len(batch_calls)
            res2 = memory_dashboard.dispatch_hub_action(
                "embed_backfill_all",
                {"workspace": ws_fed_a, "limit": 100},
            )
            self.assertTrue(res2["ok"])
            self.assertEqual(res2["scanned_dbs"], 2)
            self.assertEqual(res2["touched_dbs"], 0)
            self.assertEqual(res2["updated_nodes"], 0)
            self.assertEqual(res2["remaining_pending"], 0)
            self.assertEqual(len(batch_calls), prev_batch_len)

        # Verify persisted vectors in both SQLite databases
        for dbp in (sc_a["db_path"], right_brain.resolve_right_brain_scope(ws_local)["db_path"]):
            with right_brain._open_db(dbp) as conn:
                rows = conn.execute(
                    "SELECT embed_model, embed_dim, embed_pending FROM memory_nodes WHERE superseded_by IS NULL"
                ).fetchall()
            self.assertTrue(len(rows) >= 1)
            for row in rows:
                self.assertEqual(row["embed_model"], "gemini:mock-embed-v1")
                self.assertEqual(row["embed_dim"], 4)
                self.assertEqual(row["embed_pending"], 0)

    def test_standalone_relay_model_policy_isolation_http_and_catalog(self) -> None:
        from unittest import mock

        gemini_dir = os.path.join(self.sandbox, "gemini_home")
        catalog_path = os.path.join(
            gemini_dir, "antigravity", "sidecar_data", "desktop-context", "context", "data", "model-catalog.json"
        )
        os.makedirs(os.path.dirname(catalog_path), exist_ok=True)
        with open(catalog_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "gemini-4-carbon-high": {"displayName": "Gemini 4 Carbon (High)", "maxTokens": 524288},
                    "gemini-4-neon-xhigh": {"displayName": "Gemini 4 Neon (XHigh)", "maxTokens": 262144},
                    "tab_fast_autocomplete": {"displayName": "Tab Autocomplete", "maxTokens": 8192},
                    "nano-banana-image": {"displayName": "Nano Banana Image", "maxTokens": 0},
                },
                f,
            )

        ws_a = os.path.join(self.projects_parent, "dept_carbon")
        ws_b = os.path.join(self.projects_parent, "dept_neon")
        os.makedirs(ws_a, exist_ok=True)
        os.makedirs(ws_b, exist_ok=True)

        with mock.patch.dict(os.environ, {"ANTIGRAVITY_GEMINI_DIR": gemini_dir}):
            # Seed watermark + max_auto_hops first to ensure model policy edits preserve them
            wm_res = memory_dashboard.apply_standalone_relay_config(
                {"action": "set_watermark", "warn_ratio": 0.62, "adaptive_large_window": False}
            )
            self.assertTrue(wm_res["ok"])
            hops_res = memory_dashboard.apply_standalone_relay_config(
                {"action": "set_max_hops", "max_auto_hops": 12}
            )
            self.assertTrue(hops_res["ok"])

            # Invalid pin rejection (empty, injection, missing workspace)
            bad_empty = memory_dashboard.apply_standalone_relay_config(
                {"action": "set_model_policy", "workspace": ws_a, "relay_model_mode": "pinned", "relay_model": ""}
            )
            self.assertFalse(bad_empty["ok"])
            bad_inject = memory_dashboard.apply_standalone_relay_config(
                {
                    "action": "set_model_policy",
                    "workspace": ws_a,
                    "relay_model_mode": "pinned",
                    "relay_model": "gemini;calc",
                }
            )
            self.assertFalse(bad_inject["ok"])
            bad_no_ws = memory_dashboard.apply_standalone_relay_config(
                {
                    "action": "set_model_policy",
                    "workspace": "",
                    "relay_model_mode": "pinned",
                    "relay_model": "gemini-4-carbon-high",
                }
            )
            self.assertFalse(bad_no_ws["ok"])

            # Pin workspace A to Carbon directly
            pin_a = memory_dashboard.apply_standalone_relay_config(
                {
                    "action": "set_model_policy",
                    "workspace": ws_a,
                    "relay_model_mode": "pinned",
                    "relay_model": "gemini-4-carbon-high",
                }
            )
            self.assertTrue(pin_a["ok"])
            self.assertEqual(pin_a["relay_model_mode"], "pinned")
            self.assertEqual(pin_a["relay_model"], "gemini-4-carbon-high")
            avail_ids = {m["id"] for m in pin_a["available_models"]}
            self.assertIn("gemini-4-carbon-high", avail_ids)
            self.assertIn("gemini-4-neon-xhigh", avail_ids)
            self.assertNotIn("tab_fast_autocomplete", avail_ids)
            self.assertNotIn("nano-banana-image", avail_ids)

            # HTTP POST /api/relay-config roundtrip across two workspaces
            html_file = os.path.join(self.sandbox, "mock_model_index.html")
            with open(html_file, "w", encoding="utf-8") as f:
                f.write("<!doctype html><html><body>Model Policy Test</body></html>")

            srv = memory_dashboard.create_dashboard_server(
                host="127.0.0.1",
                port=0,
                default_workspace=ws_a,
                html_path=html_file,
            )
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"

                def _post_relay(body_dict):
                    req = urllib.request.Request(
                        f"{base}/api/relay-config",
                        data=json.dumps(body_dict).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        return json.loads(resp.read().decode("utf-8"))

                # Pin workspace B to Neon via HTTP
                pin_b = _post_relay(
                    {
                        "action": "set_model_policy",
                        "workspace": ws_b,
                        "relay_model_mode": "pinned",
                        "relay_model": "gemini-4-neon-xhigh",
                    }
                )
                self.assertTrue(pin_b["ok"])
                self.assertEqual(pin_b["relay_model_mode"], "pinned")
                self.assertEqual(pin_b["relay_model"], "gemini-4-neon-xhigh")
                self.assertEqual(len(pin_b["workspace_model_pins"]), 2)

                # Confirm workspace A remains pinned to Carbon
                st_a = memory_dashboard._get_standalone_relay_status(ws_a)
                self.assertEqual(st_a["relay_model_mode"], "pinned")
                self.assertEqual(st_a["relay_model"], "gemini-4-carbon-high")

                # Invalid model over HTTP rejected cleanly
                http_bad = _post_relay(
                    {
                        "action": "set_model_policy",
                        "workspace": ws_b,
                        "relay_model_mode": "pinned",
                        "relay_model": "bad model!@#",
                    }
                )
                self.assertFalse(http_bad["ok"])

                # Switch workspace A to system & workspace B back to inherit; watermark & max_auto_hops preserved
                sys_a = _post_relay(
                    {
                        "action": "set_model_policy",
                        "workspace": ws_a,
                        "relay_model_mode": "system",
                        "relay_model": "",
                    }
                )
                self.assertTrue(sys_a["ok"])
                self.assertEqual(sys_a["relay_model_mode"], "system")
                self.assertEqual(sys_a["relay_model"], "")
                self.assertEqual(sys_a["warn_ratio"], 0.62)
                self.assertFalse(sys_a["adaptive_large_window"])
                self.assertEqual(sys_a["max_auto_hops"], 12)

                inh_b = _post_relay(
                    {
                        "action": "set_model_policy",
                        "workspace": ws_b,
                        "relay_model_mode": "inherit",
                        "relay_model": "",
                    }
                )
                self.assertTrue(inh_b["ok"])
                self.assertEqual(inh_b["relay_model_mode"], "inherit")
                self.assertEqual(inh_b["relay_model"], "")
                self.assertEqual(inh_b["warn_ratio"], 0.62)
                self.assertFalse(inh_b["adaptive_large_window"])
                self.assertEqual(inh_b["max_auto_hops"], 12)
            finally:
                srv.shutdown()
                srv.server_close()

    def test_embed_ping_live_form_override_without_touching_disk_config(self) -> None:
        saved_key = "AQ.saved_google_key_999"
        right_brain.save_right_brain_config(
            provider="ollama",
            api_key=saved_key,
            base_url="http://127.0.0.1:11434",
            model="qwen3-embedding:4b",
            keep_alive="3m",
            config_path=self.cfg_path,
        )
        with open(self.cfg_path, "rb") as f:
            raw_before = f.read()
        mtime_before = os.stat(self.cfg_path).st_mtime_ns

        captured = {}

        def _fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["headers"] = {k.lower(): v for k, v in req.header_items()}
            captured["body"] = json.loads(req.data.decode("utf-8"))
            cm = mock.MagicMock()
            cm.__enter__.return_value.read.return_value = json.dumps(
                {"embedding": {"values": [1.0] + [0.0] * 767}}
            ).encode("utf-8")
            return cm

        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            res = memory_dashboard.dispatch_hub_action(
                "embed_ping",
                {
                    "provider": "gemini",
                    "model": "",
                    "base_url": "",
                    "api_key": "",
                },
            )

        self.assertTrue(res["ok"], msg=f"Unexpected ping failure: {res}")
        self.assertEqual(res["action"], "embed_ping")
        self.assertEqual(res["effective_provider"], "gemini")
        self.assertEqual(res["model"], right_brain.DEFAULT_GEMINI_MODEL)
        self.assertEqual(res["base_url"], right_brain.DEFAULT_GEMINI_BASE_URL)
        self.assertEqual(res["dim"], 768)
        self.assertEqual(res["http_status"], 200)
        self.assertEqual(res["error_kind"], "")
        self.assertTrue(res["live_form_used"])
        self.assertIn("✅ 连通成功", res["message"])
        self.assertIn("generativelanguage.googleapis.com", captured["url"])
        self.assertEqual(captured["headers"].get("x-goog-api-key"), saved_key)
        self.assertNotIn(saved_key, json.dumps(res, ensure_ascii=False))

        # Disk config content & mtime must remain 100% untouched
        with open(self.cfg_path, "rb") as f:
            raw_after = f.read()
        mtime_after = os.stat(self.cfg_path).st_mtime_ns
        self.assertEqual(raw_before, raw_after)
        self.assertEqual(mtime_before, mtime_after)

    def test_embed_ping_http_400_never_leaks_plaintext_form_api_key(self) -> None:
        bad_key = "AQ.LiveFormSecretKey777666"
        err_payload = json.dumps(
            {
                "error": {
                    "code": 400,
                    "status": "INVALID_ARGUMENT",
                    "message": f"API_KEY_INVALID for {bad_key} Bearer {bad_key}",
                }
            }
        ).encode("utf-8")
        http_err = urllib.error.HTTPError(
            f"{right_brain.DEFAULT_GEMINI_BASE_URL}/models/gemini-embedding-001:embedContent?key={bad_key}",
            400,
            "Bad Request",
            {},
            io.BytesIO(err_payload),
        )

        with mock.patch("urllib.request.urlopen", side_effect=http_err):
            res = memory_dashboard.dispatch_hub_action(
                "embed_ping",
                {
                    "provider": "gemini",
                    "model": "",
                    "base_url": "",
                    "api_key": bad_key,
                },
            )

        self.assertFalse(res["ok"])
        self.assertEqual(res["effective_provider"], "gemini")
        self.assertEqual(res["error_kind"], "auth_error")
        self.assertEqual(res["http_status"], 400)
        self.assertTrue(res["live_form_used"])
        self.assertIn("⚠️ 远程向量连通失败", res["message"])
        serialized = json.dumps(res, ensure_ascii=False)
        self.assertNotIn(bad_key, serialized)

    def test_embed_save_persists_keep_alive_and_overview_reflects_it(self) -> None:
        save_res = memory_dashboard.dispatch_hub_action(
            "embed_save",
            {
                "provider": "ollama",
                "base_url": "http://127.0.0.1:11434",
                "model": "qwen3-embedding:4b",
                "keep_alive": "3m",
            },
        )
        self.assertTrue(save_res["ok"])
        self.assertEqual(save_res["embedding"]["keep_alive"], "3m")
        self.assertEqual(save_res["embedding"]["configured_keep_alive"], "3m")

        disk_cfg = right_brain.load_right_brain_config(self.cfg_path)
        self.assertEqual(disk_cfg["keep_alive"], "3m")

        ov = memory_dashboard._build_embedding_overview()
        self.assertEqual(ov["keep_alive"], "3m")
        self.assertEqual(ov["configured_keep_alive"], "3m")

        # Explicit "0" (unload immediately) is preserved without falsy fallback
        save_zero = memory_dashboard.dispatch_hub_action(
            "embed_save",
            {
                "provider": "ollama",
                "keep_alive": "0",
            },
        )
        self.assertTrue(save_zero["ok"])
        self.assertEqual(save_zero["embedding"]["keep_alive"], "0")
        self.assertEqual(memory_dashboard._build_embedding_overview()["keep_alive"], "0")

    def test_html_response_zero_cache_and_ui_version_headers(self) -> None:
        ws_demo = os.path.join(self.projects_parent, "demo_ws_headers")
        os.makedirs(os.path.join(ws_demo, ".git"), exist_ok=True)
        html_file = os.path.join(self.sandbox, "mock_headers_index.html")
        with open(html_file, "w", encoding="utf-8") as f:
            f.write("<!doctype html><html><body>Header Check v3.1.5</body></html>")

        srv = memory_dashboard.create_dashboard_server(
            host="127.0.0.1",
            port=0,
            default_workspace=ws_demo,
            html_path=html_file,
        )
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            for route in ("/", "/index.html"):
                with urllib.request.urlopen(f"{base}{route}", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertEqual(resp.headers.get("Content-Type"), "text/html; charset=utf-8")
                    self.assertEqual(
                        resp.headers.get("Cache-Control"),
                        "no-store, no-cache, must-revalidate, max-age=0",
                    )
                    self.assertEqual(resp.headers.get("Pragma"), "no-cache")
                    self.assertEqual(resp.headers.get("Expires"), "0")
                    self.assertEqual(resp.headers.get("X-TTM-UI-Version"), "3.1.5")

            # Fallback HTML branch also returns identical zero-cache & version headers
            with mock.patch.object(memory_dashboard, "locate_dashboard_html", return_value=""):
                with urllib.request.urlopen(f"{base}/", timeout=5) as resp_fb:
                    self.assertEqual(resp_fb.status, 200)
                    self.assertEqual(
                        resp_fb.headers.get("Cache-Control"),
                        "no-store, no-cache, must-revalidate, max-age=0",
                    )
                    self.assertEqual(resp_fb.headers.get("Pragma"), "no-cache")
                    self.assertEqual(resp_fb.headers.get("Expires"), "0")
                    self.assertEqual(resp_fb.headers.get("X-TTM-UI-Version"), "3.1.5")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_payload_script_is_byte_identical(self) -> None:
        src = os.path.join(TOOLS_DIR, "memory_dashboard.py")
        dst = os.path.join(
            REPO_ROOT, "installer", "payload", "skills", "three-tier-memory", "scripts", "memory_dashboard.py"
        )
        self.assertTrue(os.path.isfile(dst))
        with open(src, "rb") as f1, open(dst, "rb") as f2:
            self.assertEqual(f1.read(), f2.read())

    def test_fallback_dashboard_html_bilingual_contract_and_js_syntax(self) -> None:
        import re

        html = memory_dashboard.FALLBACK_DASHBOARD_HTML
        for token in (
            'id="ttm-lang-toggle"',
            "ttm_ui_lang",
            "navigator.language",
            "v3.1.5",
        ):
            self.assertIn(token, html, msg=f"Missing token {token!r} in FALLBACK_DASHBOARD_HTML")

        scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, flags=re.S | re.I)
        self.assertGreater(len(scripts), 0, "Expected inline <script> in FALLBACK_DASHBOARD_HTML")
        for idx, body in enumerate(scripts):
            js_path = os.path.join(self.sandbox, f"fallback_inline_{idx}.js")
            with open(js_path, "w", encoding="utf-8") as f:
                f.write(body)
            proc = subprocess.run(
                ["node", "--check", js_path],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
            )
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"FALLBACK_DASHBOARD_HTML inline script #{idx} failed node --check:\n{proc.stderr}",
            )

    def test_dispatch_hub_action_bilingual_lang_en_and_zh_compat(self) -> None:
        import re
        import socket

        cjk_re = re.compile(r"[\u4e00-\u9fff]")

        # Allocate an unused loopback port so Ollama ping deterministically hits service_unreachable
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            dead_port = s.getsockname()[1]
        dead_ollama_url = f"http://127.0.0.1:{dead_port}"
        canary_secret = "sk-test-secret-canary-do-not-leak-9876"

        # 1. lang="en" embed_ping -> Ollama service_unreachable (0 CJK, 0 secret leak)
        ping_en_fail = memory_dashboard.dispatch_hub_action(
            "embed_ping",
            {
                "lang": "en",
                "provider": "ollama",
                "model": "qwen3-embedding:4b",
                "base_url": dead_ollama_url,
                "api_key": canary_secret,
            },
        )
        self.assertFalse(ping_en_fail["ok"])
        self.assertEqual(ping_en_fail.get("error_kind"), "service_unreachable")
        self.assertEqual(cjk_re.findall(ping_en_fail.get("message", "")), [])
        self.assertNotIn(canary_secret, json.dumps(ping_en_fail, ensure_ascii=False))
        self.assertIn("Ollama", ping_en_fail.get("message", ""))

        # 2. lang="en" embed_ping -> local_idf (0 CJK, 0 secret leak)
        ping_en_idf = memory_dashboard.dispatch_hub_action(
            "embed_ping",
            {
                "lang": "en",
                "provider": "local_idf",
                "api_key": canary_secret,
            },
        )
        self.assertTrue(ping_en_idf["ok"])
        self.assertEqual(cjk_re.findall(ping_en_idf.get("message", "")), [])
        self.assertNotIn(canary_secret, json.dumps(ping_en_idf, ensure_ascii=False))
        self.assertIn("local_idf", ping_en_idf.get("message", "").lower())

        # 3. lang="en" workspace_add empty path -> pure English ValueError
        with self.assertRaises(ValueError) as ctx_ws_en:
            memory_dashboard.dispatch_hub_action("workspace_add", {"lang": "en", "workspace": ""})
        self.assertEqual(cjk_re.findall(str(ctx_ws_en.exception)), [])
        self.assertIn("cannot be empty", str(ctx_ws_en.exception).lower())

        # 4. lang="en" unknown action -> pure English ValueError
        with self.assertRaises(ValueError) as ctx_unk_en:
            memory_dashboard.dispatch_hub_action("unknown_i18n_action", {"lang": "en"})
        self.assertEqual(cjk_re.findall(str(ctx_unk_en.exception)), [])
        self.assertIn("Unknown Hub Action", str(ctx_unk_en.exception))

        # 5. Omitted lang -> backward-compatible Chinese responses & errors
        ping_zh_idf = memory_dashboard.dispatch_hub_action("embed_ping", {"provider": "local_idf"})
        self.assertTrue(ping_zh_idf["ok"])
        self.assertTrue(cjk_re.search(ping_zh_idf.get("message", "")), msg=f"Expected ZH message, got {ping_zh_idf}")

        ping_zh_fail = memory_dashboard.dispatch_hub_action(
            "embed_ping",
            {
                "provider": "ollama",
                "model": "qwen3-embedding:4b",
                "base_url": dead_ollama_url,
            },
        )
        self.assertFalse(ping_zh_fail["ok"])
        self.assertEqual(ping_zh_fail.get("error_kind"), "service_unreachable")
        self.assertTrue(cjk_re.search(ping_zh_fail.get("message", "")), msg=f"Expected ZH error, got {ping_zh_fail}")

        with self.assertRaises(ValueError) as ctx_ws_zh:
            memory_dashboard.dispatch_hub_action("workspace_add", {"workspace": ""})
        self.assertTrue(cjk_re.search(str(ctx_ws_zh.exception)))

        with self.assertRaises(ValueError) as ctx_unk_zh:
            memory_dashboard.dispatch_hub_action("unknown_i18n_action", {})
        self.assertIn("未知的 Hub Action", str(ctx_unk_zh.exception))


if __name__ == "__main__":
    unittest.main()
