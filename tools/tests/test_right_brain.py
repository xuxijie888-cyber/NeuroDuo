#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit Tests for Stage 2A Right Brain Engine (`tools/right_brain.py`).
Covers:
  1. Business `.md` / `.txt` AST section `[start_line..end_line]` parsing (code-fence `#` immunity,
     Left-Brain exclusion, IDF high-freq suppression) & 1-hop cross-document anchor coupling alerts.
  2. Polysemous anti-crosstalk (`官网营销领券弹窗` vs `CAD导出崩溃报错弹窗`) in both Local IDF and
     Vector modes, plus zero-lexical-overlap synonym vector recall & network fallback/backfill.
  3. Incremental `transcript.jsonl` byte-cursor ingestion (tool garbage stripping, noise filtering,
     idempotent re-runs) & `supersedes` evolution lineage (`199元` -> `299元`).
  4. Same-project cross-department federation (`marketing` <-> `SEO_GEO` on `sucad-pro` with `×1.20`
     affinity boost) vs cross-project physical DB isolation (`other-app` & default local unbound).
"""

import http.server
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
from unittest import mock

TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import right_brain as rb  # noqa: E402


class RightBrainEnvTestCase(unittest.TestCase):
    """Base test case isolating all config & federation directories in temporary sandboxes."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base_dir = self._tmp.name
        self.fed_root = os.path.join(self.base_dir, "fed_hub")
        self.cfg_path = os.path.join(self.base_dir, "cfg", "right_brain_config.json")
        self._env_patch = mock.patch.dict(
            os.environ,
            {
                "TTM_FEDERATION_ROOT": self.fed_root,
                "TTM_RIGHT_BRAIN_CONFIG": self.cfg_path,
                "GEMINI_API_KEY": "",
                "TTM_OPENAI_EMBED_KEY": "",
            },
            clear=False,
        )
        self._env_patch.start()

    def tearDown(self) -> None:
        self._env_patch.stop()
        self._tmp.cleanup()

    def _make_ws(self, name: str) -> str:
        ws = os.path.join(self.base_dir, "workspaces", name)
        os.makedirs(ws, exist_ok=True)
        return ws

    def _write_file(self, ws: str, rel_path: str, content: str) -> str:
        full = os.path.join(ws, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        return full


class TestDocumentAstAndCouplingSynapses(RightBrainEnvTestCase):
    """Test Suite 1: Cortex A `.md` / `.txt` AST section ranges, code-fence immunity & 1-hop synapses."""

    def test_md_txt_section_parsing_fence_immunity_and_1hop_coupling(self) -> None:
        ws = self._make_ws("doc_ast_ws")

        # Left-brain & excluded files that MUST NOT be indexed into Right Brain
        self._write_file(ws, "PROJECT_HANDOVER.md", "# Left Brain Handover\n定价 299元\n")
        self._write_file(ws, "docs/RULES_RADAR_INDEX.md", "# Radar\n299元\n")
        self._write_file(ws, "docs/CRITICAL_RULES_ARCHIVE.md", "# Rules\n299元\n")
        self._write_file(ws, "docs/CHANGELOG_ARCHIVE.md", "# Changelog\n299元\n")
        self._write_file(ws, "docs/rules/epoch_1.md", "# Archived Rule\n299元\n")
        self._write_file(ws, "installer/payload/README.md", "# Payload Doc\n299元\n")

        # Business Markdown with code fences containing `#` and `##` comments
        md_lines = [
            "# SU·CAD 商业化白皮书",                      # L1
            "总纲导读【全站通用】。",                     # L2
            "## 1. 专业版订阅定价",                       # L3
            "计费脚本示例：",                             # L4
            "```python",                                  # L5
            "# 代码内一级注释绝不能误判为章节标题",       # L6
            "## 代码内二级注释同样绝不能切分章节",        # L7
            "ANNUAL_FEE = 299",                           # L8
            "```",                                        # L9
            "专业版首发年费 ¥299，享 168小时无理由退订【全站通用】。",  # L10
            "## 2. 私有化买断方案",                       # L11
            "~~~bash",                                    # L12
            "# 波浪线围栏注释也不误判",                   # L13
            "~~~",                                        # L14
            "企业私有化部署按节点授权【全站通用】。",     # L15
        ]
        self._write_file(ws, "docs/pricing_plan.md", "\n".join(md_lines) + "\n")

        # Business TXT with Chinese chapter headers sharing rare anchors (`299元`, `168小时`)
        txt_lines = [
            "一、会员权益说明",                           # L1
            "包含云端图库与极速导出【全站通用】。",       # L2
            "二、退订与SLA赔付标准",                      # L3
            "凡购买 299元 专业版套餐的用户，均享受 168小时 全额退订保障【全站通用】。",  # L4
            "工单响应时效不低于行业标准。",               # L5
        ]
        self._write_file(ws, "docs/sla_terms.txt", "\n".join(txt_lines) + "\n")

        # Headingless short TXT -> should become single root section L1..L3
        short_lines = [
            "渠道返佣补充备忘录【全站通用】",
            "金牌代理商季度结算比例为 15%。",
            "次月10日前完成打款。",
        ]
        self._write_file(ws, "docs/channel_memo.txt", "\n".join(short_lines) + "\n")

        res = rb.index_documents(ws)
        self.assertEqual(res["scanned_files"], 3)
        # 3 sections in pricing_plan.md + 2 sections in sla_terms.txt + 1 root section in channel_memo.txt = 6
        self.assertEqual(res["total_sections"], 6)

        scope = rb.resolve_right_brain_scope(ws)
        with rb._open_db(scope["db_path"]) as conn:
            md_secs = conn.execute(
                "SELECT section_title, heading_path, start_line, end_line, byte_offset "
                "FROM doc_sections WHERE rel_path = 'docs/pricing_plan.md' ORDER BY start_line"
            ).fetchall()
            self.assertEqual(len(md_secs), 3)
            self.assertEqual((md_secs[0]["start_line"], md_secs[0]["end_line"]), (1, 2))
            self.assertEqual((md_secs[1]["start_line"], md_secs[1]["end_line"]), (3, 10))
            self.assertIn("1. 专业版订阅定价", md_secs[1]["heading_path"])
            self.assertEqual((md_secs[2]["start_line"], md_secs[2]["end_line"]), (11, 15))
            self.assertGreater(md_secs[1]["byte_offset"], 0)

            short_secs = conn.execute(
                "SELECT start_line, end_line FROM doc_sections WHERE rel_path = 'docs/channel_memo.txt'"
            ).fetchall()
            self.assertEqual(len(short_secs), 1)
            self.assertEqual((short_secs[0]["start_line"], short_secs[0]["end_line"]), (1, 3))

            # Verify high-frequency tag `【全站通用】` (present in 5/6 > 25% & >3 sections) was suppressed!
            syn_rows = conn.execute("SELECT shared_anchors_json FROM doc_synapses").fetchall()
            self.assertGreaterEqual(len(syn_rows), 2)
            for sr in syn_rows:
                anchors = json.loads(sr["shared_anchors_json"])
                self.assertNotIn("【全站通用】", anchors)
                self.assertTrue("299元" in anchors or "168小时" in anchors)

        # Wakeup on pricing section -> must trigger 1-hop coupling alert pointing to `docs/sla_terms.txt` L3..L5
        wakeup_out = rb.wakeup_right_brain(ws, "调整专业版订阅定价与年费计费脚本")
        self.assertIn("docs/pricing_plan.md", wakeup_out)
        self.assertIn("L3..L10", wakeup_out)
        self.assertIn("[跨文稿耦合预警]", wakeup_out)
        self.assertIn("docs/sla_terms.txt", wakeup_out)
        self.assertIn("L3..L5", wakeup_out)
        self.assertIn("299元", wakeup_out)
        self.assertIn("168小时", wakeup_out)


class TestPolysemyAntiCrosstalkAndVectorSynonyms(RightBrainEnvTestCase):
    """Test Suite 2: Anti-crosstalk on polysemous '弹窗' & zero-overlap synonym vector recall."""

    @staticmethod
    def _semantic_mock_embed(text: str):
        """4D orthogonal semantic mock vector: [marketing_growth, cad_crash_bug, finance, sla]."""
        t = text.lower()
        v = [0.01, 0.01, 0.01, 0.01]
        if any(k in t for k in ("营销", "领券", "优惠券", "官网", "着陆页", "浮层", "代金券", "获客", "留资", "转化")):
            v[0] += 1.0
        if any(k in t for k in ("cad", "dxf", "导出", "崩溃", "报错", "闪退", "空指针", "内存越界", "异常栈")):
            v[1] += 1.0
        if any(k in t for k in ("发票", "税率", "报销")):
            v[2] += 1.0
        return v

    def _seed_two_popup_episodic_cards(self, ws: str, adapter=None) -> str:
        t_path = os.path.join(ws, "transcript.jsonl")
        steps = [
            {
                "step_index": 0,
                "type": "USER_INPUT",
                "content": "官网营销领券弹窗怎么设计转化率更高？",
            },
            {
                "step_index": 1,
                "type": "PLANNER_RESPONSE",
                "content": "官网营销领券弹窗采用首屏停留5秒触发，发放满减优惠券提升留资转化率。",
                "tool_calls": [],
            },
            {
                "step_index": 2,
                "type": "USER_INPUT",
                "content": "CAD导出崩溃报错弹窗是什么原因引起的？",
            },
            {
                "step_index": 3,
                "type": "PLANNER_RESPONSE",
                "content": "CAD导出崩溃报错弹窗源于DXF图层块引用空指针越界，已增加空指针防御修复。",
                "tool_calls": [],
            },
        ]
        with open(t_path, "w", encoding="utf-8") as f:
            for s in steps:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")

        rb.ingest_transcript_incremental(
            ws,
            conversation_id="conv-polysemy",
            transcript_path=t_path,
            allow_remote_embed=True,
            adapter=adapter,
        )
        return t_path

    def test_local_idf_strictly_isolates_polysemous_popup_cards(self) -> None:
        ws = self._make_ws("idf_popup_ws")
        local_adapter = rb.EmbeddingAdapter(config={"provider": "local_idf"})
        self._seed_two_popup_episodic_cards(ws, adapter=local_adapter)

        # 1. Marketing popup query -> ONLY marketing card, NEVER CAD crash popup!
        out_mkt = rb.wakeup_right_brain(ws, "查看官网营销优惠领券弹窗方案", adapter=local_adapter)
        self.assertIn("官网营销领券弹窗", out_mkt)
        self.assertNotIn("CAD导出崩溃报错弹窗", out_mkt)
        self.assertNotIn("DXF", out_mkt)

        # 2. CAD crash popup query -> ONLY CAD crash card, NEVER marketing coupon popup!
        out_cad = rb.wakeup_right_brain(ws, "排查CAD导出DXF报错弹窗问题", adapter=local_adapter)
        self.assertIn("CAD导出崩溃报错弹窗", out_cad)
        self.assertNotIn("官网营销领券弹窗", out_cad)
        self.assertNotIn("优惠券", out_cad)

        # 3. Bare generic carrier query ("弹窗方案") or unrelated query -> zero noise ""!
        self.assertEqual(rb.wakeup_right_brain(ws, "弹窗方案修改", adapter=local_adapter), "")
        self.assertEqual(rb.wakeup_right_brain(ws, "增值税专用发票税率计算", adapter=local_adapter), "")

    def test_vector_mode_isolates_crosstalk_and_recalls_zero_overlap_synonyms(self) -> None:
        ws = self._make_ws("vec_popup_ws")
        vec_adapter = rb.EmbeddingAdapter(
            custom_embed_fn=self._semantic_mock_embed,
            custom_model_name="mock-4d",
        )
        self._seed_two_popup_episodic_cards(ws, adapter=vec_adapter)

        # Pure synonym query sharing ZERO content characters with "官网营销领券弹窗"!
        synonym_query = "着陆页浮层派发代金券提升获客留资"
        out_syn = rb.wakeup_right_brain(ws, synonym_query, adapter=vec_adapter)
        self.assertIn("官网营销领券弹窗", out_syn)
        self.assertNotIn("CAD导出崩溃报错弹窗", out_syn)

        # Pure synonym query for CAD bug ("DXF异常栈闪退") -> hits ONLY CAD crash card!
        out_cad_syn = rb.wakeup_right_brain(ws, "DXF异常栈闪退排查", adapter=vec_adapter)
        self.assertIn("CAD导出崩溃报错弹窗", out_cad_syn)
        self.assertNotIn("官网营销领券弹窗", out_cad_syn)

    def test_remote_timeout_graceful_fallback_and_backfill(self) -> None:
        ws = self._make_ws("fallback_ws")
        rb.save_right_brain_config(provider="openai", api_key="sk-test-12345678", model="bge-m3")

        # Simulate network timeout on urllib.request.urlopen -> must NOT raise, marks embed_pending=1
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError("simulated 2.5s timeout")):
            mem = rb.memorize_node(ws, title="海外版定价规则", summary="海外版月费定为 $19，支持PayPal结算。")
            self.assertEqual(mem["embed_pending"], 1)
            # Local IDF fallback still recalls seamlessly!
            out = rb.wakeup_right_brain(ws, "海外版PayPal定价规则")
            self.assertIn("$19", out)

        # Now simulate working OpenAI-compatible HTTP endpoint and run `backfill_embeddings`
        fake_resp_bytes = json.dumps({"data": [{"embedding": [0.6, 0.8, 0.0, 0.0]}]}).encode("utf-8")
        mock_cm = mock.MagicMock()
        mock_cm.__enter__.return_value.read.return_value = fake_resp_bytes
        with mock.patch("urllib.request.urlopen", return_value=mock_cm):
            bf = rb.backfill_embeddings(ws)
            self.assertEqual(bf["updated_nodes"], 1)
            st = rb.get_right_brain_status(ws)
            self.assertEqual(st["counts"]["pending_embeddings"], 0)


class TestTranscriptCursorAndSupersedesEvolution(RightBrainEnvTestCase):
    """Test Suite 3: Incremental transcript cursor, tool/noise filtering & supersedes evolution."""

    def test_incremental_transcript_cursor_and_supersedes_chain(self) -> None:
        ws = self._make_ws("evolution_ws")
        t_path = os.path.join(ws, "transcript.jsonl")

        batch_1 = [
            {"step_index": 0, "type": "USER_INPUT", "content": "<USER_REQUEST>我们需要确定早鸟活动退订时效标准</USER_REQUEST>"},
            {
                "step_index": 1,
                "type": "PLANNER_RESPONSE",
                "content": "正在调用工具查看旧文档...",
                "tool_calls": [{"name": "read_file", "args": {"Path": "foo.md"}}],
            },
            {
                "step_index": 2,
                "type": "TOOL_RESPONSE",
                "content": "RAW_TOOL_LOG_SECRET_MARKER_99999 " * 50,
            },
            {
                "step_index": 3,
                "type": "PLANNER_RESPONSE",
                "content": "最终拍板：早鸟活动退订时效统一延长至 168小时，超时转工单人工审核。",
                "tool_calls": [],
            },
            # Noise turn 1
            {"step_index": 4, "type": "USER_INPUT", "content": "好的"},
            {"step_index": 5, "type": "PLANNER_RESPONSE", "content": "收到，随时为您服务。", "tool_calls": []},
            # Noise turn 2
            {"step_index": 6, "type": "USER_INPUT", "content": "提交git"},
            {"step_index": 7, "type": "PLANNER_RESPONSE", "content": "已完成 git commit。", "tool_calls": []},
        ]
        with open(t_path, "w", encoding="utf-8") as f:
            for item in batch_1:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

        t0 = time.perf_counter()
        r1 = rb.ingest_transcript_incremental(ws, "conv-001", t_path, allow_remote_embed=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertEqual(r1["ingested"], 1)
        self.assertEqual(r1["skipped_noise"], 2)
        self.assertLess(elapsed_ms, 500.0)  # Pure local SQLite commit

        # Second call without file changes -> 0 duplicates!
        r2 = rb.ingest_transcript_incremental(ws, "conv-001", t_path, allow_remote_embed=False)
        self.assertEqual(r2["ingested"], 0)
        self.assertEqual(r2["new_offset"], r1["new_offset"])

        # Verify tool garbage was completely stripped
        recall_ep = rb.wakeup_right_brain(ws, "早鸟活动退订时效标准", allow_remote_embed=False)
        self.assertIn("168小时", recall_ep)
        self.assertNotIn("RAW_TOOL_LOG_SECRET_MARKER_99999", recall_ep)

        # Append a new turn to transcript.jsonl -> incremental byte offset picks up ONLY the new turn
        with open(t_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"step_index": 8, "type": "USER_INPUT", "content": "企业版并发席位上限是多少？"}, ensure_ascii=False) + "\n")
            f.write(json.dumps({"step_index": 9, "type": "PLANNER_RESPONSE", "content": "企业版单租户默认并发席位上限设为 50席。", "tool_calls": []}, ensure_ascii=False) + "\n")

        r3 = rb.ingest_transcript_incremental(ws, "conv-001", t_path, allow_remote_embed=False)
        self.assertEqual(r3["ingested"], 1)
        self.assertGreater(r3["new_offset"], r2["new_offset"])

        # Test `supersedes` deprecated plan lineage: 199元 superseded by 299元
        old_plan = rb.memorize_node(
            ws,
            title="专业版内测期定价废案",
            summary="内测期原计划专业版年费定为 199元。",
            tags=["定价", "专业版"],
            allow_remote_embed=False,
        )
        new_plan = rb.memorize_node(
            ws,
            title="专业版公测正式定价决议",
            summary="综合服务器渲染成本，专业版正式年费上调定为 299元，原内测低价作废。",
            tags=["定价", "专业版"],
            supersedes_ids=[old_plan["node_id"]],
            allow_remote_embed=False,
        )

        recall_price = rb.recall_right_brain(ws, "查询专业版年费正式定价方案", allow_remote_embed=False)
        primary_ids = [h["id"] for h in recall_price["hits"] if h["source_type"] == "memory_node"]
        self.assertIn(new_plan["node_id"], primary_ids)
        self.assertNotIn(old_plan["node_id"], primary_ids)  # Obsolete 199元 MUST NOT be primary hit!

        formatted = recall_price["formatted"]
        self.assertIn("299元", formatted)
        self.assertNotIn("199元", formatted)
        self.assertIn(f"[历史演进] 已替代旧方案 #{old_plan['node_id']}《专业版内测期定价废案》", formatted)


class TestFederationSharingVsProjectIsolation(RightBrainEnvTestCase):
    """Test Suite 4: Cross-dept sharing (`sucad-pro`) + affinity boost vs `other-app` physical isolation."""

    def test_cross_dept_federation_affinity_and_cross_project_isolation(self) -> None:
        ws_mkt = self._make_ws("marketing")
        ws_seo = self._make_ws("SEO_GEO")
        ws_other = self._make_ws("other_app_ws")
        ws_unbound = self._make_ws("unbound_local_ws")

        # Bind `marketing` and `SEO_GEO` to shared project `sucad-pro`
        sc_mkt = rb.bind_federation(ws_mkt, "sucad-pro", dept_id="marketing")
        sc_seo = rb.bind_federation(ws_seo, "sucad-pro", dept_id="SEO_GEO")
        # Bind `other_app_ws` to a completely separate project `other-app`
        sc_other = rb.bind_federation(ws_other, "other-app", dept_id="marketing")
        sc_local = rb.resolve_right_brain_scope(ws_unbound)

        self.assertEqual(sc_mkt["db_path"], sc_seo["db_path"])
        self.assertNotEqual(sc_mkt["db_path"], sc_other["db_path"])
        self.assertNotEqual(sc_mkt["db_path"], sc_local["db_path"])

        # Marketing stores a campaign pricing decision & indexes a campaign doc
        self._write_file(ws_mkt, "campaigns/double11.md", "# 双十一大促方案\n核心主打 299元 买一年送三个月。\n")
        rb.index_documents(ws_mkt, allow_remote_embed=False)
        rb.memorize_node(
            ws_mkt,
            title="双十一核心投放渠道预算策略",
            summary="主投建筑设计师垂直社群，单客获客成本控制在 45元 以内。",
            dept_id="marketing",
            allow_remote_embed=False,
        )

        # SEO_GEO stores an identically relevant node for its own dept to test `×1.20` affinity ranking
        rb.memorize_node(
            ws_seo,
            title="双十一核心投放着陆页SEO词包策略",
            summary="围绕 SketchUp转CAD 核心词布局着陆页，自然流量获客成本 0元。",
            dept_id="SEO_GEO",
            allow_remote_embed=False,
        )

        # `other-app` stores confidential unrelated project data with overlapping keywords
        rb.memorize_node(
            ws_other,
            title="异构项目机密投放预算策略",
            summary="other-app 内部预算定为 9999元，严禁跨项目泄露。",
            dept_id="marketing",
            allow_remote_embed=False,
        )
        rb.memorize_node(
            ws_unbound,
            title="本地独立仓库投放测试笔记",
            summary="本地仓库私有预算 8888元。",
            allow_remote_embed=False,
        )

        # 1. SEO_GEO wakes up on `sucad-pro` -> sees BOTH SEO_GEO and marketing memories, NEVER `other-app` or `unbound`!
        seo_recall = rb.recall_right_brain(ws_seo, "双十一核心投放策略", allow_remote_embed=False)
        seo_text = seo_recall["formatted"]
        self.assertIn("SEO_GEO", seo_text)
        self.assertIn("45元", seo_text)  # Shared from sibling `marketing`!
        self.assertNotIn("9999元", seo_text)  # Physically isolated from `other-app`!
        self.assertNotIn("8888元", seo_text)  # Physically isolated from `unbound`!

        # Verify own-dept `×1.20` affinity boost: when SEO_GEO queries "双十一核心投放策略", SEO_GEO's node ranks #1;
        # when marketing queries the exact same string, marketing's node ranks #1!
        mkt_recall = rb.recall_right_brain(ws_mkt, "双十一核心投放策略", allow_remote_embed=False)
        self.assertEqual(seo_recall["hits"][0]["dept_id"], "SEO_GEO")
        self.assertEqual(mkt_recall["hits"][0]["dept_id"], "marketing")

        # 2. `other-app` wakes up -> sees ONLY `9999元`, zero leakage from `sucad-pro`!
        other_text = rb.wakeup_right_brain(ws_other, "双十一核心投放预算策略", allow_remote_embed=False)
        self.assertIn("9999元", other_text)
        self.assertNotIn("45元", other_text)
        self.assertNotIn("299元", other_text)

        # 3. CLI subprocess end-to-end smoke check (`stdin=subprocess.DEVNULL` + `timeout`)
        cli_script = os.path.join(TOOLS_DIR, "right_brain.py")
        proc = subprocess.run(
            [sys.executable, cli_script, "status", "--root", ws_seo, "--json"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            check=True,
        )
        status_obj = json.loads(proc.stdout)
        self.assertEqual(status_obj["scope"]["federation_project_id"], "sucad-pro")
        self.assertEqual(status_obj["scope"]["dept_id"], "SEO_GEO")
        self.assertEqual(status_obj["counts"]["semantic_nodes_active"], 2)


class TestEmbeddingCascadeDecayAndBudget(RightBrainEnvTestCase):
    """Test Suite 5: Gemini/Auto cascade, Ebbinghaus time decay, max_tokens cap & payload sync."""

    def test_auto_detection_cascade_and_gemini_rest_contract(self) -> None:
        # 1. Default zero-config -> `local_idf`
        ad_default = rb.EmbeddingAdapter()
        self.assertEqual(ad_default.provider, "local_idf")

        # 2. GEMINI_API_KEY env -> `gemini` (`gemini-embedding-001`, 768d, Header `x-goog-api-key`)
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "AIza-test-gemini-key"}, clear=False):
            ad_gem = rb.EmbeddingAdapter()
            self.assertEqual(ad_gem.provider, "gemini")
            self.assertEqual(ad_gem.model, "gemini-embedding-001")

            captured = {}

            def _fake_urlopen(req, timeout=0):
                captured["url"] = req.full_url
                captured["headers"] = {k.lower(): v for k, v in req.header_items()}
                captured["body"] = json.loads(req.data.decode("utf-8"))
                captured["timeout"] = timeout
                cm = mock.MagicMock()
                cm.__enter__.return_value.read.return_value = json.dumps(
                    {"embedding": {"values": [1.0] + [0.0] * 767}}
                ).encode("utf-8")
                return cm

            with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
                blob, mtag, dim, pend, unit = ad_gem.embed_text("测试Gemini官方向量接口")
                self.assertEqual(pend, 0)
                self.assertEqual(dim, 768)
                self.assertEqual(mtag, "gemini:gemini-embedding-001")
                self.assertIn("gemini-embedding-001:embedContent", captured["url"])
                self.assertEqual(captured["headers"].get("x-goog-api-key"), "AIza-test-gemini-key")
                self.assertEqual(captured["body"].get("outputDimensionality"), 768)
                self.assertEqual(captured["timeout"], rb.HTTP_EMBED_TIMEOUT_SEC)

    def test_ebbinghaus_decay_and_strict_max_tokens_cap(self) -> None:
        ws = self._make_ws("decay_budget_ws")
        base_now = 1_800_000_000.0
        scope = rb.resolve_right_brain_scope(ws)

        # Insert two episodic nodes with identical content: fresh (0 days) vs old (90 days -> 0.25x)
        toks = json.dumps(rb.tokenize_right_brain("私有云渲染集群并发计费标准", is_query=False), ensure_ascii=False)
        with rb._open_db(scope["db_path"]) as conn:
            conn.execute(
                """
                INSERT INTO memory_nodes (
                    node_kind, dept_id, workspace_key, title, summary, tokens_json, created_at, updated_at
                ) VALUES ('episodic', 'local', ?, '集群并发旧讨论', '90天前讨论私有云渲染集群并发计费标准', ?, ?, ?)
                """,
                (scope["workspace_key"], toks, base_now - 90 * 86400.0, base_now - 90 * 86400.0),
            )
            conn.execute(
                """
                INSERT INTO memory_nodes (
                    node_kind, dept_id, workspace_key, title, summary, tokens_json, created_at, updated_at
                ) VALUES ('episodic', 'local', ?, '集群并发新讨论', '今日最新讨论私有云渲染集群并发计费标准', ?, ?, ?)
                """,
                (scope["workspace_key"], toks, base_now, base_now),
            )

        res = rb.recall_right_brain(ws, "私有云渲染集群并发计费标准", now_ts=base_now, allow_remote_embed=False)
        self.assertEqual(len(res["hits"]), 2)
        self.assertEqual(res["hits"][0]["title"], "集群并发新讨论")
        self.assertAlmostEqual(
            res["hits"][0]["final_score"] / res["hits"][1]["final_score"], 4.0, places=1
        )

        # Strict `max_tokens` budget cap
        tight = rb.recall_right_brain(
            ws, "私有云渲染集群并发计费标准", max_tokens=75, now_ts=base_now, allow_remote_embed=False
        )
        self.assertLessEqual(tight["estimated_tokens"], 75)
        self.assertTrue(len(tight["formatted"]) > 0)

    def test_cli_status_ping_live_and_fallback(self) -> None:
        import contextlib
        import io

        ws = self._make_ws("status_ping_ws")

        # 1. Zero-config `local_idf` -> `FALLBACK_LOCAL_IDF`
        buf_fallback = io.StringIO()
        with contextlib.redirect_stdout(buf_fallback):
            rc1 = rb.main(["status", "--root", ws, "--ping"])
        self.assertEqual(rc1, 0)
        self.assertIn(
            "  live_ping: FALLBACK_LOCAL_IDF (no active remote vector returned; check API key/model permission or network)",
            buf_fallback.getvalue(),
        )

        # 2. Live remote vector -> `OK (verified cloud/model vector, dim=768, model=gemini:gemini-embedding-001)`
        def _fake_urlopen(req, timeout=0):
            cm = mock.MagicMock()
            cm.__enter__.return_value.read.return_value = json.dumps(
                {"embedding": {"values": [1.0] + [0.0] * 767}}
            ).encode("utf-8")
            return cm

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "AIza-ping-test"}, clear=False):
            with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
                buf_ok = io.StringIO()
                with contextlib.redirect_stdout(buf_ok):
                    rc2 = rb.main(["status", "--root", ws, "--ping"])
        self.assertEqual(rc2, 0)
        self.assertIn(
            "  live_ping: OK (verified cloud/model vector, dim=768, model=gemini:gemini-embedding-001)",
            buf_ok.getvalue(),
        )

    def test_installer_payload_script_is_byte_identical(self) -> None:
        repo_root = os.path.dirname(TOOLS_DIR)
        for script_name in (
            "right_brain.py",
            "neural_router.py",
            "neural_mcp_server.py",
            "context_guard_hook.py",
        ):
            src_path = os.path.join(TOOLS_DIR, script_name)
            payload_path = os.path.join(
                repo_root, "installer", "payload", "skills", "three-tier-memory", "scripts", script_name
            )
            self.assertTrue(os.path.isfile(payload_path), f"Missing synced payload script: {payload_path}")
            with open(src_path, "rb") as f1, open(payload_path, "rb") as f2:
                self.assertEqual(f1.read(), f2.read(), f"tools/{script_name} and payload copy drifted!")


class TestStage2BCorpusCallosumMcpAndStopHook(RightBrainEnvTestCase):
    """Test Suite 6 (Stage 2B): Corpus Callosum router fusion, MCP 6-tool server & Stop hook transcript capture."""

    def test_corpus_callosum_joint_wakeup_and_markdown_locate_symbols(self) -> None:
        import neural_indexer as ni
        import neural_router as nr

        # Part A: Hybrid Left-Brain code repo + Right-Brain decision evolution context
        ws_code = self._make_ws("hybrid_code_ws")
        self._write_file(
            ws_code,
            "src/billing.py",
            "def calculate_annual_fee(plan_tier: str) -> int:\n"
            "    if plan_tier == 'pro':\n"
            "        return 299\n"
            "    return 0\n",
        )
        self._write_file(
            ws_code,
            "docs/PROJECT_NEURONS.json",
            json.dumps(
                {
                    "version": "3.0",
                    "neurons": {
                        "NEURON_BILLING_CORE": {
                            "name": "订阅计费核心引擎",
                            "source_files": ["src/billing.py"],
                            "anchor_symbols": ["calculate_annual_fee"],
                            "keywords": ["计费", "订阅", "年费"],
                            "synaptic_links": [
                                {
                                    "domain_archetype": "专业版年费整数结算契约",
                                    "associated_rules": [],
                                    "invariants": ["金额单位统一采用人民币整元结算"],
                                    "code_guards": [],
                                }
                            ],
                        }
                    },
                    "synaptic_edges": [],
                },
                ensure_ascii=False,
            ),
        )
        ni.build_hippocampus_index(ws_code, force=True, quiet=True)

        old_n = rb.memorize_node(
            ws_code,
            title="内测早鸟年费试行价",
            summary="内测阶段专业版订阅年费暂定 199元。",
            allow_remote_embed=False,
        )
        rb.memorize_node(
            ws_code,
            title="公测正式专业版订阅年费决议",
            summary="正式版专业版订阅年费统一调整为 299元，含云端同步权益。",
            supersedes_ids=[old_n["node_id"]],
            allow_remote_embed=False,
        )

        joint_capsule = nr.neural_wakeup(
            intent="修改专业版订阅年费结算逻辑",
            targets=["src/billing.py:2"],
            project_root=ws_code,
        )
        self.assertLess(len(joint_capsule.encode("utf-8")), 6144)
        self.assertIn("calculate_annual_fee", joint_capsule)
        self.assertIn("NEURON_BILLING_CORE", joint_capsule)
        self.assertIn("右脑语义联想与业务情景唤醒", joint_capsule)
        self.assertIn("299元", joint_capsule)
        self.assertNotIn("暂定 199元", joint_capsule)
        self.assertIn("已替代旧方案", joint_capsule)

        # Left-only toggle & Fail-Open exception safety
        left_only = nr.neural_wakeup(
            intent="修改专业版订阅年费结算逻辑",
            targets=["src/billing.py:2"],
            project_root=ws_code,
            include_right_brain=False,
        )
        self.assertNotIn("右脑语义联想与业务情景唤醒", left_only)

        with mock.patch("right_brain.wakeup_right_brain", side_effect=RuntimeError("simulated right-brain failure")):
            fail_open_out = nr.neural_wakeup(
                intent="修改专业版订阅年费结算逻辑",
                targets=["src/billing.py:2"],
                project_root=ws_code,
            )
        self.assertEqual(fail_open_out, left_only)

        # Part B: Pure `.md`/`.txt` planning workspace (zero code, auto-indexed on first wakeup/locate!)
        ws_doc = self._make_ws("pure_marketing_docs_ws")
        self._write_file(
            ws_doc,
            "campaigns/double11_plan.md",
            "# 双十一大促总案\n"
            "聚焦建筑院线设计师群体。\n"
            "## 1. 专业版订阅大促定价\n"
            "活动期间专业版年费特惠 299元，支持 168小时 无理由极速退订。\n"
            "## 2. 社群裂变返佣细则\n"
            "老带新立返 30天 会员时长。\n",
        )
        self._write_file(
            ws_doc,
            "agreements/sla_refund.txt",
            "一、会员服务等级协议\n"
            "云端导出可用性不低于 99.9%。\n"
            "二、退订保障条款\n"
            "凡支付 299元 购买专业版的用户，均享 168小时 原路全额退订保障。\n",
        )

        doc_capsule = nr.neural_wakeup(
            intent="核查双十一专业版订阅大促定价与退订条款",
            project_root=ws_doc,
        )
        self.assertLess(len(doc_capsule.encode("utf-8")), 6144)
        self.assertIn("campaigns/double11_plan.md", doc_capsule)
        self.assertIn("L3..L4", doc_capsule)
        self.assertIn("[跨文稿耦合预警]", doc_capsule)
        self.assertIn("agreements/sla_refund.txt", doc_capsule)

        # `locate_symbols` penetrates `.md` sections by title AND by `file:line`
        loc_by_title = nr.locate_symbols("1. 专业版订阅大促定价", project_root=ws_doc)
        self.assertIn("campaigns/double11_plan.md", loc_by_title)
        self.assertIn("L3..L4", loc_by_title)
        self.assertIn("section · RightBrain", loc_by_title)

        loc_by_coord = nr.locate_symbols("campaigns/double11_plan.md:4", project_root=ws_doc)
        self.assertIn("L3..L4", loc_by_coord)
        self.assertIn("section · RightBrain", loc_by_coord)

    def test_mcp_server_exposes_six_tools_and_right_brain_jsonrpc_roundtrip(self) -> None:
        import neural_mcp_server as mcp

        ws_mkt = self._make_ws("mcp_marketing_ws")
        ws_seo = self._make_ws("mcp_seo_ws")
        self._write_file(
            ws_mkt,
            "docs/landing_copy.md",
            "# 官网首屏转化文案\n## 核心价值主张\n一键将 SketchUp 模型无损导出为 1:1 施工级 DXF 图纸，首发年费 299元。\n",
        )

        # 1. `tools/list` must expose all 7 tools (3 Left Brain + 3 Right Brain + 1 Atomic Seal)
        list_resp = mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, ws_mkt)
        self.assertIsNotNone(list_resp)
        tool_names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertEqual(
            tool_names,
            [
                "neural_wakeup",
                "slice_rules",
                "locate_symbols",
                "right_brain_memorize",
                "right_brain_recall",
                "right_brain_federation",
                "memory_seal",
            ],
        )

        # 2. `right_brain_federation` bind + status across `marketing` & `SEO_GEO`
        for idx, (w_root, dept) in enumerate(((ws_mkt, "marketing"), (ws_seo, "SEO_GEO")), start=2):
            bind_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": idx,
                    "method": "tools/call",
                    "params": {
                        "name": "right_brain_federation",
                        "arguments": {
                            "action": "bind",
                            "federation_project_id": "sucad-mcp-proj",
                            "dept_id": dept,
                            "project_root": w_root,
                        },
                    },
                },
                w_root,
            )
            self.assertFalse(bind_resp["result"]["isError"])
            bind_data = json.loads(bind_resp["result"]["content"][0]["text"])
            self.assertEqual(bind_data["federation_project_id"], "sucad-mcp-proj")

        # 3. `right_brain_memorize` old -> superseded by new
        mem1 = mcp.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {
                    "name": "right_brain_memorize",
                    "arguments": {
                        "title": "旧版买断试用期方案",
                        "summary": "早期拟提供 3天 免费试用。",
                        "tags": ["试用期"],
                        "dept_id": "marketing",
                        "project_root": ws_mkt,
                    },
                },
            },
            ws_mkt,
        )
        old_id = json.loads(mem1["result"]["content"][0]["text"])["node_id"]

        mem2 = mcp.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 11,
                "method": "tools/call",
                "params": {
                    "name": "right_brain_memorize",
                    "arguments": {
                        "title": "新版专业版试用期正式决议",
                        "summary": "正式将新注册设计师全功能免费试用期延长为 14天。",
                        "tags": ["试用期"],
                        "dept_id": "marketing",
                        "supersedes_ids": [old_id],
                        "project_root": ws_mkt,
                    },
                },
            },
            ws_mkt,
        )
        self.assertFalse(mem2["result"]["isError"])

        # 4. `right_brain_recall` from sibling `SEO_GEO` workspace recalls both doc & superseded lineage
        rec_resp = mcp.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 12,
                "method": "tools/call",
                "params": {
                    "name": "right_brain_recall",
                    "arguments": {
                        "intent": "新注册设计师免费试用期天数与首屏DXF文案",
                        "project_root": ws_seo,
                    },
                },
            },
            ws_seo,
        )
        self.assertFalse(rec_resp["result"]["isError"])
        rec_text = rec_resp["result"]["content"][0]["text"]
        self.assertIn("14天", rec_text)
        self.assertNotIn("提供 3天 免费试用", rec_text)
        self.assertIn("已替代旧方案", rec_text)

        # 5. Status & unbind verification
        st_resp = mcp.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 13,
                "method": "tools/call",
                "params": {
                    "name": "right_brain_federation",
                    "arguments": {"action": "status", "project_root": ws_seo},
                },
            },
            ws_seo,
        )
        st_obj = json.loads(st_resp["result"]["content"][0]["text"])
        self.assertEqual(st_obj["counts"]["semantic_nodes_active"], 1)
        self.assertEqual(st_obj["counts"]["superseded_nodes"], 1)

        unbind_resp = mcp.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 14,
                "method": "tools/call",
                "params": {"action": "unbind", "project_root": ws_seo}
                if False
                else {
                    "name": "right_brain_federation",
                    "arguments": {"action": "unbind", "project_root": ws_seo},
                },
            },
            ws_seo,
        )
        self.assertEqual(json.loads(unbind_resp["result"]["content"][0]["text"])["mode"], "local")

    def test_stop_hook_incrementally_ingests_transcript_and_skips_user_canceled(self) -> None:
        ws = self._make_ws("stop_hook_ws")
        relay_dir = os.path.join(self.base_dir, "relay_state_sandbox")
        os.makedirs(relay_dir, exist_ok=True)
        transcript_path = os.path.join(self.base_dir, "logs", "transcript.jsonl")
        os.makedirs(os.path.dirname(transcript_path), exist_ok=True)

        initial_steps = [
            {"step_index": 0, "type": "USER_INPUT", "content": "收到"},
            {"step_index": 1, "type": "PLANNER_RESPONSE", "content": "好的，随时待命。", "tool_calls": []},
            {
                "step_index": 2,
                "type": "USER_INPUT",
                "content": "海外版订阅结算币种最终定为什么？",
            },
            {
                "step_index": 3,
                "type": "PLANNER_RESPONSE",
                "content": "我先读取计费配置。",
                "tool_calls": [{"name": "read_file", "args": {"Path": "billing.json"}}],
            },
            {
                "step_index": 4,
                "type": "PLANNER_RESPONSE",
                "content": "海外版订阅统一采用 USD 美元结算，年费定价 $49，通过 Stripe 自动扣款。",
                "tool_calls": [],
            },
        ]
        with open(transcript_path, "w", encoding="utf-8") as f:
            for s in initial_steps:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")

        hook_script = os.path.join(TOOLS_DIR, "context_guard_hook.py")
        hook_env = dict(os.environ)
        hook_env["TTM_RELAY_STATE_DIR"] = relay_dir
        hook_env["TTM_FEDERATION_ROOT"] = self.fed_root
        hook_env["TTM_RIGHT_BRAIN_CONFIG"] = self.cfg_path

        def _fire_stop(term_reason: str) -> Dict[str, Any]:
            payload = {
                "conversationId": "conv-stop-hook-test",
                "workspacePaths": [ws],
                "transcriptPath": transcript_path,
                "terminationReason": term_reason,
                "fullyIdle": True,
            }
            proc = subprocess.run(
                [sys.executable, hook_script, "--event", "Stop"],
                input=json.dumps(payload, ensure_ascii=False),
                capture_output=True,
                encoding="utf-8",
                env=hook_env,
                timeout=15,
                check=True,
            )
            return json.loads(proc.stdout.strip() or "{}")

        # 1. `USER_CANCELED` must NOT write anything to Right Brain
        self.assertEqual(_fire_stop("USER_CANCELED"), {})
        self.assertEqual(rb.get_right_brain_status(ws)["counts"]["episodic_nodes_active"], 0)

        # 2. Normal `NO_TOOL_CALL` Stop captures the substantive turn (skipping trivial greeting & tool step)
        self.assertEqual(_fire_stop("NO_TOOL_CALL"), {})
        st1 = rb.get_right_brain_status(ws)
        self.assertEqual(st1["counts"]["episodic_nodes_active"], 1)

        # 3. Re-firing Stop without new transcript bytes is 100% idempotent
        self.assertEqual(_fire_stop("NO_TOOL_CALL"), {})
        self.assertEqual(rb.get_right_brain_status(ws)["counts"]["episodic_nodes_active"], 1)

        # 4. Appending a new turn and firing Stop ingests ONLY the delta turn
        appended_steps = [
            {"step_index": 5, "type": "USER_INPUT", "content": "企业团队版最少几席起售？"},
            {
                "step_index": 6,
                "type": "PLANNER_RESPONSE",
                "content": "企业团队版最低 5席 起售，支持管理员后台动态增减席位。",
                "tool_calls": [],
            },
        ]
        with open(transcript_path, "a", encoding="utf-8") as f:
            for s in appended_steps:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")

        self.assertEqual(_fire_stop("NO_TOOL_CALL"), {})
        self.assertEqual(rb.get_right_brain_status(ws)["counts"]["episodic_nodes_active"], 2)

        recalled = rb.wakeup_right_brain(ws, "海外版Stripe美元结算与团队版起售席位", allow_remote_embed=False)
        self.assertIn("Stripe", recalled)
        self.assertIn("5席", recalled)

    def test_session_start_north_star_and_warmth_briefing(self) -> None:
        import context_guard_hook as cgh

        hook_script = os.path.join(TOOLS_DIR, "context_guard_hook.py")
        hook_env = dict(os.environ)
        hook_env["TTM_FEDERATION_ROOT"] = self.fed_root
        hook_env["TTM_RIGHT_BRAIN_CONFIG"] = self.cfg_path
        hook_env["TTM_RELAY_STATE_DIR"] = os.path.join(self.base_dir, "relay_state_ss")

        def _fire_session_start(target_ws: str) -> Dict[str, Any]:
            proc = subprocess.run(
                [sys.executable, hook_script, "--event", "SessionStart"],
                input=json.dumps(
                    {"conversationId": "conv-session-start-brief", "workspacePaths": [target_ws]},
                    ensure_ascii=False,
                ),
                capture_output=True,
                encoding="utf-8",
                env=hook_env,
                timeout=15,
                check=True,
            )
            return json.loads(proc.stdout.strip() or "{}")

        # 1. Zero-disturbance boundary: unrelated plain directory returns `{}`
        plain_ws = self._make_ws("unrelated_plain_ws")
        self.assertEqual(_fire_session_start(plain_ws), {})

        # 2. Adopted workspace (`PROJECT_HANDOVER.md` + federated `right_brain.db`, NO `SESSION_RELAY.md`)
        adopted_ws = self._make_ws("adopted_brief_ws")
        self._write_file(
            adopted_ws,
            ".agents/memory_federation.json",
            json.dumps({"federation_project_id": "sucad-brief-demo", "dept_id": "SEO_GEO"}, ensure_ascii=False),
        )
        self._write_file(
            adopted_ws,
            "PROJECT_HANDOVER.md",
            "# SU·CAD Pro 增长中枢 - 项目工程交接全景备忘录 (v2.4.0)\n\n"
            "### A. 核心神经域簇不变量导览 (Domain Invariant Clusters)\n"
            "1. **全站 TDK 与结构化 Schema 单源防线 (`NEURON_SEO_SCHEMA`)**：JSON-LD 与 Canonical 标签必须由同源渲染器输出。\n"
            "2. **多币种落地页合规隔离 (`NEURON_GEO_PRICING`)**：海外美元落地页与国内人民币活动页禁止混用缓存键。\n",
        )
        stale = rb.memorize_node(
            adopted_ws,
            title="旧版免费试用期",
            summary="早期内测版提供 3天 免费试用。",
            allow_remote_embed=False,
        )
        rb.memorize_node(
            adopted_ws,
            title="新版免费试用期拍板",
            summary="正式版新注册用户统一提供 14天 全功能免费试用。",
            supersedes_ids=[stale["node_id"]],
            allow_remote_embed=False,
        )
        rb.memorize_node(
            adopted_ws,
            title="着陆页首屏改版",
            summary="确认保留深色对比图模块，仅替换底部 CTA 按钮文案。",
            allow_remote_embed=False,
        )

        t0 = time.perf_counter()
        direct_brief = cgh._build_north_star_and_warmth_brief(adopted_ws)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertLess(elapsed_ms, 25.0)
        self.assertLessEqual(len(direct_brief), 1400)

        out_no_relay = _fire_session_start(adopted_ws)
        self.assertIn("injectSteps", out_no_relay)
        msg_no_relay = out_no_relay["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertLessEqual(len(msg_no_relay), 1400)
        self.assertIn("🏛️ [全局全貌北极星锚点]", msg_no_relay)
        self.assertIn("SU·CAD Pro 增长中枢", msg_no_relay)
        self.assertIn("NEURON_SEO_SCHEMA", msg_no_relay)
        self.assertIn("neural_wakeup", msg_no_relay)
        self.assertIn("💬 [近期跨窗对话余温 (最新 3 条)]", msg_no_relay)
        self.assertIn("14天", msg_no_relay)
        self.assertIn("CTA 按钮文案", msg_no_relay)
        self.assertNotIn("3天", msg_no_relay)  # Superseded node excluded
        self.assertLess(msg_no_relay.index("14天"), msg_no_relay.index("CTA 按钮文案"))

        # Subagent exemption preserved
        self.assertEqual(
            cgh.handle_session_start({"workspacePaths": [adopted_ws]}, {"is_subagent": True}),
            {},
        )

        # 3. With `.memory_cache/SESSION_RELAY.md`: preserves `SESSION_RELAY.consumed.md` instruction + North Star base
        self._write_file(
            adopted_ws,
            ".memory_cache/SESSION_RELAY.md",
            "<!-- AUTO_RELAY: READY -->\n# 跨窗接力单\n- Remaining: src/seo_schema.py L20..L60\n",
        )
        out_with_relay = _fire_session_start(adopted_ws)
        msg_with_relay = out_with_relay["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("🔗 [跨会话无损断点接力就绪]", msg_with_relay)
        self.assertIn("SESSION_RELAY.consumed.md", msg_with_relay)
        self.assertIn("🏛️ [全局全貌北极星锚点]", msg_with_relay)
        self.assertIn("💬 [近期跨窗对话余温 (最新 3 条)]", msg_with_relay)
        self.assertLess(
            msg_with_relay.index("SESSION_RELAY.consumed.md"),
            msg_with_relay.index("🏛️ [全局全貌北极星锚点]"),
        )

        # 4. Temporary Git repo safety belt: silent right after sealing `PROJECT_HANDOVER.md`, alerts on unsealed edits/commits
        git_ws = self._make_ws("adopted_git_delta_ws")

        def _git(*args: str) -> None:
            subprocess.run(
                ["git", "-C", git_ws, "-c", "commit.gpgsign=false", *args],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf-8",
                timeout=10,
                check=True,
            )

        _git("init")
        _git("config", "user.email", "tester@sucad.local")
        _git("config", "user.name", "SUCAD Test")
        self._write_file(
            git_ws,
            "PROJECT_HANDOVER.md",
            "# SU·CAD Pro 封版验证仓 - 交接备忘录 (v3.0.6)\n\n"
            "### A. 核心神经域簇不变量导览\n"
            "1. **结构化渲染防线 (`NEURON_SEO_SCHEMA`)**：同源输出 Schema。\n",
        )
        self._write_file(git_ws, "src/seo_schema.py", "SCHEMA_V = 1\n")
        self._write_file(git_ws, ".memory_cache/scratch.tmp", "cache-noise\n")
        rb.memorize_node(
            git_ws,
            title="Git安全带验证语境",
            summary="确认未封版改动在下次新开窗口自动提示。",
            allow_remote_embed=False,
        )
        _git("add", "PROJECT_HANDOVER.md", "src/seo_schema.py")
        _git("commit", "-m", "chore: seal memory v3.0.6")

        # (4a) Clean sealed workspace (ignoring `.memory_cache/`): zero unsealed git delta noise
        msg_sealed = _fire_session_start(git_ws)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("🏛️ [全局全貌北极星锚点]", msg_sealed)
        self.assertIn("💬 [近期跨窗对话余温 (最新 3 条)]", msg_sealed)
        self.assertNotIn("🛠️ [未封版实时改动兜底]", msg_sealed)

        # (4b) Dirty business file modified without sealing `PROJECT_HANDOVER.md`
        self._write_file(git_ws, "src/seo_schema.py", "SCHEMA_V = 2\n")
        msg_dirty = _fire_session_start(git_ws)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertLessEqual(len(msg_dirty), 1500)
        self.assertIn("🛠️ [未封版实时改动兜底]", msg_dirty)
        self.assertIn("src/seo_schema.py", msg_dirty)
        self.assertNotIn("scratch.tmp", msg_dirty)
        self.assertIn("git diff <file>", msg_dirty)
        self.assertLess(
            msg_dirty.index("🏛️ [全局全貌北极星锚点]"),
            msg_dirty.index("🛠️ [未封版实时改动兜底]"),
        )
        self.assertLess(
            msg_dirty.index("🛠️ [未封版实时改动兜底]"),
            msg_dirty.index("💬 [近期跨窗对话余温 (最新 3 条)]"),
        )

        # (4c) Committed business change ahead of `PROJECT_HANDOVER.md` seal_sha -> warns unsealed commit; re-sealing silences
        _git("add", "src/seo_schema.py")
        _git("commit", "-m", "feat: bump schema v2 without memory sync")
        msg_ahead = _fire_session_start(git_ws)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("🛠️ [未封版实时改动兜底]", msg_ahead)
        self.assertIn("bump schema v2 without memory sync", msg_ahead)

        self._write_file(
            git_ws,
            "PROJECT_HANDOVER.md",
            "# SU·CAD Pro 封版验证仓 - 交接备忘录 (v3.0.6)\n\n"
            "### A. 核心神经域簇不变量导览\n"
            "1. **结构化渲染防线 (`NEURON_SEO_SCHEMA`)**：同源输出 Schema v2。\n",
        )
        _git("add", "PROJECT_HANDOVER.md")
        _git("commit", "-m", "docs: sync memory seal")
        msg_resealed = _fire_session_start(git_ws)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertNotIn("🛠️ [未封版实时改动兜底]", msg_resealed)

        # (4d) With docs/PROJECT_NEURONS.json: SessionStart unsealed delta emits sensitized neurons & synaptic couplings
        self.assertIn("neural_wakeup", msg_with_relay)
        self.assertIn("严禁盲目全量通读 PROJECT_HANDOVER.md", msg_with_relay)

        self._write_file(
            git_ws,
            "docs/PROJECT_NEURONS.json",
            json.dumps(
                {
                    "version": "3.0",
                    "neurons": {
                        "NEURON_SEO_SCHEMA": {
                            "name": "SEO Schema Guard",
                            "source_files": ["src/seo_schema.py"],
                            "anchor_symbols": [],
                            "core_invariants": [],
                        },
                        "NEURON_GEO_PRICING": {
                            "name": "GEO Pricing Guard",
                            "source_files": ["src/geo_pricing.py"],
                            "anchor_symbols": [],
                            "core_invariants": [],
                        },
                    },
                    "synaptic_edges": [
                        {
                            "from": "NEURON_SEO_SCHEMA",
                            "to": "NEURON_GEO_PRICING",
                            "weight": 0.92,
                        }
                    ],
                },
                ensure_ascii=False,
            ),
        )
        self._write_file(
            git_ws,
            "PROJECT_HANDOVER.md",
            "# SU·CAD Pro 封版验证仓 - 交接备忘录 (v3.0.7)\n\n"
            "### A. 核心神经域簇不变量导览\n"
            "1. **结构化渲染防线 (`NEURON_SEO_SCHEMA`)**：同源输出 Schema v3。\n",
        )
        _git("add", "docs/PROJECT_NEURONS.json", "PROJECT_HANDOVER.md")
        _git("commit", "-m", "docs: seal neurons graph")
        msg_clean_neurons = _fire_session_start(git_ws)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertNotIn("🛠️ [未封版实时改动兜底]", msg_clean_neurons)

        self._write_file(git_ws, "src/seo_schema.py", "SCHEMA_V = 3\n")
        msg_sens = _fire_session_start(git_ws)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertLessEqual(len(msg_sens), 1500)
        self.assertIn("🧠 在途致敏神经元: NEURON_SEO_SCHEMA", msg_sens)
        self.assertIn("⚡ 突触联动关注: NEURON_SEO_SCHEMA➔NEURON_GEO_PRICING", msg_sens)


class TestSensitizedSynapticRelayResonance(RightBrainEnvTestCase):
    """Test Suite 9: Sensitized incoming synapses, relay checkpoints & lateral-inhibited resonance."""

    def test_relay_checkpoint_dedup_chain_and_rolling_3_cap(self) -> None:
        ws = self._make_ws("relay_ckpt_ws")
        self._write_file(
            ws,
            "docs/PROJECT_NEURONS.json",
            json.dumps(
                {
                    "version": "3.0.7",
                    "neurons": {
                        "NEURON_PAY_CORE": {
                            "name": "支付清算核",
                            "owned_files": ["src/pay/"],
                            "source_files": ["src/pay/checkout.py"],
                        },
                        "NEURON_INVOICE": {
                            "name": "发票开具核",
                            "owned_files": ["src/invoice/"],
                            "source_files": ["src/invoice/render.py"],
                        },
                        "NEURON_UNRELATED": {
                            "name": "无关归档核",
                            "owned_files": ["src/archive/"],
                            "source_files": ["src/archive/cold.py"],
                        },
                    },
                    "synaptic_edges": [],
                },
                ensure_ascii=False,
            ),
        )

        raw_relay_1 = (
            "<!-- AUTO_RELAY: READY -->\n"
            "# Stage 1 交接切面\n"
            "- 已改 `src/pay/checkout.py` 中的 `calc_fee_cents` 阶梯扣率逻辑（"
            + ("细节填充" * 450)
            + "）\n"
        )
        r1 = rb.record_relay_checkpoint(ws, raw_relay_1, conversation_id="conv-1", hop_index=1)
        self.assertTrue(r1["recorded"])
        self.assertFalse(r1["deduplicated"])
        anchor_keys = {a["key"] for a in r1["anchors"]}
        self.assertIn("relay:checkpoint", anchor_keys)
        self.assertIn("neuron:NEURON_PAY_CORE", anchor_keys)

        # Idempotent SHA1 dedup
        r1_dup = rb.record_relay_checkpoint(ws, raw_relay_1, conversation_id="conv-1", hop_index=1)
        self.assertFalse(r1_dup["recorded"])
        self.assertTrue(r1_dup["deduplicated"])
        self.assertEqual(r1_dup["node_id"], r1["node_id"])

        # Clamp <= 1600 chars & HTML comment stripped
        scope = rb.resolve_right_brain_scope(ws)
        with rb._open_db(scope["db_path"]) as conn:
            row1 = conn.execute("SELECT summary FROM memory_nodes WHERE id = ?", (r1["node_id"],)).fetchone()
            self.assertNotIn("AUTO_RELAY", row1["summary"])
            self.assertLessEqual(len(row1["summary"]), 1600)

        # Push 4 more hops (total 5) -> verify 0.90 chain & only latest 3 remain active (unarchived)
        hop_ids = [r1["node_id"]]
        for h in range(2, 6):
            rx = rb.record_relay_checkpoint(
                ws,
                f"<!-- RELAY -->\n# Hop {h} 推进\n修改 `src/pay/checkout.py` 第 {h} 棒状态位",
                conversation_id=f"conv-{h}",
                hop_index=h,
            )
            self.assertTrue(rx["recorded"])
            self.assertEqual(rx["linked_prev_id"], hop_ids[-1])
            hop_ids.append(rx["node_id"])

        with rb._open_db(scope["db_path"]) as conn:
            edge_row = conn.execute(
                "SELECT weight FROM memory_edges WHERE src_node_id = ? AND dst_node_id = ? AND edge_type = 'related'",
                (hop_ids[-1], hop_ids[-2]),
            ).fetchone()
            self.assertIsNotNone(edge_row)
            self.assertAlmostEqual(float(edge_row["weight"]), 0.90, places=2)

            active_rows = conn.execute(
                "SELECT id, tags_json FROM memory_nodes WHERE tags_json LIKE '%\"relay_checkpoint\"%'"
            ).fetchall()
            unarchived = [
                int(r["id"]) for r in active_rows if "relay_archived" not in json.loads(r["tags_json"])
            ]
            self.assertEqual(sorted(unarchived), sorted(hop_ids[-3:]))

        # Unrelated noise node must stay lateral-inhibited when querying downstream with coupled NEURON_PAY_CORE
        rb.memorize_node(
            ws,
            title="无关冷归档备忘",
            summary="冷数据磁带备份目录命名约定",
            tags=["neuron:NEURON_UNRELATED"],
            allow_remote_embed=False,
        )
        recall_res = rb.recall_right_brain(
            ws,
            intent="渲染电子发票抬头模板",
            targets=["src/invoice/render.py"],
            coupled_neurons=["NEURON_INVOICE", "NEURON_PAY_CORE"],
            min_score=0.34,
            allow_remote_embed=False,
        )
        hit_ids = [h["id"] for h in recall_res["hits"]]
        self.assertIn(hop_ids[-1], hit_ids)
        self.assertNotIn(hop_ids[0], hit_ids)  # Hop 1 archived -> not auto-flooding
        self.assertTrue(all("无关冷归档备忘" not in h["title"] for h in recall_res["hits"]))

    def test_incoming_sensitized_synapse_and_neural_wakeup_resonance(self) -> None:
        import neural_indexer
        import neural_router
        import neuron_audit

        git_ws = self._make_ws("synaptic_git_ws")

        def _git(*args: str) -> None:
            subprocess.run(
                ["git", *args],
                cwd=git_ws,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf-8",
                timeout=10,
                check=True,
            )

        _git("init")
        _git("config", "user.email", "test@sucad.local")
        _git("config", "user.name", "Test Bot")

        self._write_file(git_ws, "src/upstream_auth.py", "def issue_token():\n    return 'v1'\n")
        self._write_file(git_ws, "src/downstream_api.py", "def verify_gateway_req():\n    return True\n")
        self._write_file(git_ws, "src/noise_mod.py", "def idle_helper():\n    return 0\n")
        self._write_file(
            git_ws,
            "PROJECT_HANDOVER.md",
            "# Test Handover (v1.0.0)\n\n- Rule 1: 网关鉴权签名同步契约\n",
        )
        self._write_file(
            git_ws,
            "docs/RULES_RADAR_INDEX.md",
            "| Rule | 域 | 摘要 | 分卷 |\n|---|---|---|---|\n"
            "| Rule 1 | 鉴权 | `issue_token` 变更必须同步 `verify_gateway_req` 验签头 | `docs/CRITICAL_RULES_ARCHIVE.md` |\n",
        )
        self._write_file(
            git_ws,
            "docs/CRITICAL_RULES_ARCHIVE.md",
            "### Rule 1: 网关鉴权签名同步契约\n- 底层防线：`issue_token` 调整签名格式时，`verify_gateway_req` 必须同步兼容双版本。\n",
        )
        graph_data = {
            "version": "1.0.0",
            "neurons": {
                "NEURON_UPSTREAM_AUTH": {
                    "name": "上游令牌签发中枢",
                    "source_files": ["src/upstream_auth.py"],
                    "anchor_symbols": ["issue_token"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "令牌签发防线",
                            "associated_rules": ["Rule 1"],
                            "invariants": ["保持签发幂等"],
                            "code_guards": [],
                        }
                    ],
                },
                "NEURON_DOWNSTREAM_API": {
                    "name": "下游网关验签中枢",
                    "source_files": ["src/downstream_api.py"],
                    "anchor_symbols": ["verify_gateway_req"],
                    "synaptic_links": [
                        {
                            "domain_archetype": "网关入口防线",
                            "associated_rules": [],
                            "invariants": ["拦截非法请求"],
                            "code_guards": [],
                        }
                    ],
                },
                "NEURON_NOISE": {
                    "name": "无关噪音中枢",
                    "source_files": ["src/noise_mod.py"],
                    "anchor_symbols": ["idle_helper"],
                    "synaptic_links": [],
                },
                "NEURON_BILLING_IDLE": {
                    "name": "无关计费中枢",
                    "source_files": ["src/billing_idle.py"],
                    "anchor_symbols": [],
                    "synaptic_links": [],
                },
            },
            "synaptic_edges": [
                {
                    "from": "NEURON_UPSTREAM_AUTH",
                    "to": "NEURON_DOWNSTREAM_API",
                    "weight": 0.85,
                    "trigger_symbols": ["issue_token"],
                    "associated_rules": ["Rule 1"],
                    "shared_contract": "上游令牌载荷字段变更时下游网关必须同步校验",
                }
            ],
        }
        self._write_file(git_ws, "docs/PROJECT_NEURONS.json", json.dumps(graph_data, ensure_ascii=False, indent=2))
        _git("add", ".")
        _git("commit", "-m", "chore: initial sealed baseline")

        neural_indexer.build_hippocampus_index(git_ws, force=True, quiet=True)

        # Clean state -> zero sensitized neurons
        self.assertEqual(neuron_audit.detect_unsealed_sensitized_neurons(git_ws, graph_data), {})

        # Dirty upstream file + `.memory_cache` noise + relay checkpoint recorded on upstream
        self._write_file(git_ws, "src/upstream_auth.py", "def issue_token():\n    return {'v': 2, 'kid': 'k2'}\n")
        self._write_file(git_ws, ".memory_cache/tmp.json", "{}")
        sensitized = neuron_audit.detect_unsealed_sensitized_neurons(git_ws, graph_data)
        self.assertEqual(sensitized, {"NEURON_UPSTREAM_AUTH": ["src/upstream_auth.py"]})

        in_edges = neuron_audit.find_sensitized_incoming_synaptic_edges(
            graph_data, {"NEURON_DOWNSTREAM_API"}, sensitized
        )
        self.assertEqual(len(in_edges), 1)
        self.assertEqual(in_edges[0]["from"], "NEURON_UPSTREAM_AUTH")
        self.assertEqual(in_edges[0]["sensitized_files"], ["src/upstream_auth.py"])

        rb.record_relay_checkpoint(
            git_ws,
            "<!-- AUTO_RELAY: READY -->\n已完成 `src/upstream_auth.py` 的 `kid=k2` 签发改造，待下游同步。",
            conversation_id="conv-upstream",
            hop_index=1,
        )

        # Also test ingest_transcript_incremental neuron anchor & 12h edge linking
        t_path = os.path.join(git_ws, "turn.jsonl")
        with open(t_path, "w", encoding="utf-8") as tf:
            tf.write(json.dumps({"type": "USER_INPUT", "content": "请检查网关超时参数配置逻辑"}) + "\n")
            tf.write(json.dumps({"type": "PLANNER_RESPONSE", "content": "已核查网关超时默认值为15秒并保持不变"}) + "\n")
        ing = rb.ingest_transcript_incremental(git_ws, "conv-ep", t_path, allow_remote_embed=False)
        self.assertEqual(ing["ingested"], 1)

        # Wakeup ONLY downstream target -> must fire incoming sensitized synapse + recall upstream relay checkpoint + suppress NEURON_NOISE
        capsule = neural_router.neural_wakeup(
            intent="调整下游网关请求校验",
            targets=["src/downstream_api.py:1"],
            project_root=git_ws,
            include_right_brain=True,
        )
        self.assertIn("⚡ [在途上游突触传导] [NEURON_UPSTREAM_AUTH] (在途已改: src/upstream_auth.py) ➔ [NEURON_DOWNSTREAM_API]", capsule)
        self.assertIn("kid=k2", capsule)
        self.assertNotIn("NEURON_NOISE", capsule)


class TestHubAndSpokeUnidirectionalFederation(RightBrainEnvTestCase):
    """Verify 3-tier Hub-and-Spoke (`spoke` | `hub` | `mesh`) SQL hard isolation and warmth anti-bleed."""

    def test_role_normalization_and_backward_compat(self) -> None:
        ws_local = self._make_ws("ws_local_role")
        self.assertEqual(rb.resolve_right_brain_scope(ws_local)["role"], "local")

        # Legacy `.agents/memory_federation.json` without `role` field defaults to `mesh`
        ws_legacy = self._make_ws("ws_legacy_mesh")
        self._write_file(
            ws_legacy,
            ".agents/memory_federation.json",
            json.dumps({"federation_project_id": "legacy-proj", "dept_id": "old_dept"}),
        )
        sc_legacy = rb.resolve_right_brain_scope(ws_legacy)
        self.assertTrue(sc_legacy["federated"])
        self.assertEqual(sc_legacy["role"], "mesh")

        # bind_federation default role -> mesh; normalization trims/lowercases and guards invalid inputs
        ws_default = self._make_ws("ws_default_bind")
        sc_def = rb.bind_federation(ws_default, "legacy-proj", dept_id="peer_a")
        self.assertEqual(sc_def["role"], "mesh")
        self.assertEqual(rb._normalize_federation_role(" HUB "), "hub")
        self.assertEqual(rb._normalize_federation_role("SpOkE"), "spoke")
        self.assertEqual(rb._normalize_federation_role("unknown_role"), "mesh")

        # CLI bind --role spoke & recall --filter-dept argument parsing
        ws_cli = self._make_ws("ws_cli_bind")
        parser = rb._build_arg_parser()
        parsed_bind = parser.parse_args(
            ["bind", "--project", "cli-proj", "--dept", "im", "--role", "spoke", "--root", ws_cli]
        )
        self.assertEqual(parsed_bind.role, "spoke")
        parsed_recall = parser.parse_args(
            ["recall", "价格", "--filter-dept", "marketing", "--root", ws_cli]
        )
        self.assertEqual(parsed_recall.filter_dept, "marketing")

        with mock.patch("builtins.print"):
            rc = rb.main(
                ["bind", "--project", "cli-proj", "--dept", "im", "--role", "spoke", "--root", ws_cli, "--json"]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(rb.resolve_right_brain_scope(ws_cli)["role"], "spoke")

    def test_hub_and_spoke_sql_hard_wall_and_synapse_isolation(self) -> None:
        ws_ceo = self._make_ws("ws_company_ceo")
        ws_test2 = self._make_ws("ws_test2_rd")
        ws_mkt = self._make_ws("ws_marketing_dept")

        sc_ceo = rb.bind_federation(ws_ceo, "sucad-hub-spoke", dept_id="company_CEO", role="hub")
        sc_test2 = rb.bind_federation(ws_test2, "sucad-hub-spoke", dept_id="test2", role="spoke")
        sc_mkt = rb.bind_federation(ws_mkt, "sucad-hub-spoke", dept_id="marketing", role="spoke")
        self.assertEqual(sc_ceo["role"], "hub")
        self.assertEqual(sc_test2["role"], "spoke")
        self.assertEqual(sc_mkt["role"], "spoke")
        self.assertEqual(sc_ceo["db_path"], sc_test2["db_path"])
        self.assertEqual(sc_ceo["db_path"], sc_mkt["db_path"])

        # Shared business anchors (`299元`, `SU·CAD Pro`, `旗舰版`) deliberately trigger cross-dept doc_synapses
        self._write_file(
            ws_test2,
            "docs/cad_export_plan.md",
            "# SU·CAD Pro 旗舰版导出引擎规范\n"
            "针对 299元 旗舰版用户开放高清 DXF 矢量导出模块，核心代号 RDXENGINE_SPEC_BETA。\n",
        )
        self._write_file(
            ws_mkt,
            "docs/campaign_299.md",
            "# SU·CAD Pro 旗舰版营销拉新方案\n"
            "围绕 299元 旗舰版主推年度促销活动，投放密钥 MARKETING_CAMPAIGN_GAMMA。\n",
        )
        self._write_file(
            ws_ceo,
            "docs/board_strategy.md",
            "# SU·CAD Pro 旗舰版董事会战略定调\n"
            "锁定 299元 旗舰版年度战略红线，最高机密代号 CEO_BOARD_SECRET_ALPHA。\n",
        )

        rb.index_documents(ws_test2, allow_remote_embed=False)
        rb.index_documents(ws_mkt, allow_remote_embed=False)
        rb.index_documents(ws_ceo, allow_remote_embed=False)

        # Semantic nodes with deliberate bidirectional cross-dept `related` edge between CEO and test2
        t2_sem = rb.memorize_node(
            ws_test2,
            title="研发旗舰版核心约束 TEST2_RDXCORE_BETA",
            summary="SU·CAD Pro 299元 旗舰版导出内核必须零崩溃，研发秘钥 TEST2_RDXCORE_BETA。",
            tags=["cad", "旗舰版"],
            allow_remote_embed=False,
        )
        mkt_sem = rb.memorize_node(
            ws_mkt,
            title="市场旗舰版投放预算 MKT_AD_BUDGET_GAMMA",
            summary="SU·CAD Pro 299元 旗舰版投放预算冻结方案，市场秘钥 MKT_AD_BUDGET_GAMMA。",
            tags=["marketing", "旗舰版"],
            allow_remote_embed=False,
        )
        ceo_sem = rb.memorize_node(
            ws_ceo,
            title="董事会定调 CEO_DIRECTIVE_PRICING_299",
            summary="CEO 全局拍板 299元 旗舰版与研发协同，关联研发节点，秘钥 CEO_DIRECTIVE_PRICING_299。",
            tags=["ceo", "旗舰版"],
            related_ids=[t2_sem["node_id"], mkt_sem["node_id"]],
            allow_remote_embed=False,
        )

        # Episodic nodes for test2 & marketing
        t2_tr = os.path.join(ws_test2, "t2_turn.jsonl")
        with open(t2_tr, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "USER_INPUT", "content": "请检查 299元 旗舰版导出链路 TEST2EPISODICBETA11"}) + "\n")
            f.write(json.dumps({"type": "PLANNER_RESPONSE", "content": "已完成 TEST2EPISODICBETA11 导出管线校验"}) + "\n")
        rb.ingest_transcript_incremental(ws_test2, "conv-t2", t2_tr, allow_remote_embed=False)

        mkt_tr = os.path.join(ws_mkt, "mkt_turn.jsonl")
        with open(mkt_tr, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "USER_INPUT", "content": "请核对 299元 旗舰版广告文案 MKTEPISODICDELTA77"}) + "\n")
            f.write(json.dumps({"type": "PLANNER_RESPONSE", "content": "已完成 MKTEPISODICDELTA77 营销落地页复核"}) + "\n")
        rb.ingest_transcript_incremental(ws_mkt, "conv-mkt", mkt_tr, allow_remote_embed=False)

        # Relay checkpoints across all 3 depts (+ 3 extra on test2 to verify rolling archival isolation)
        r_t2_1 = rb.record_relay_checkpoint(
            ws_test2, "<!-- AUTO_RELAY: READY -->\n研发接力点 Hop1 299元 T2HOPOLDX101", conversation_id="r-t2-1", hop_index=1
        )
        rb.record_relay_checkpoint(
            ws_test2, "<!-- AUTO_RELAY: READY -->\n研发接力点 Hop2 299元 T2HOPMIDX202", conversation_id="r-t2-2", hop_index=2
        )
        rb.record_relay_checkpoint(
            ws_test2, "<!-- AUTO_RELAY: READY -->\n研发接力点 Hop3 299元 T2HOPMIDX303", conversation_id="r-t2-3", hop_index=3
        )
        rb.record_relay_checkpoint(
            ws_test2, "<!-- AUTO_RELAY: READY -->\n研发接力点 Hop4 299元 TEST2RELAYKAPPA111", conversation_id="r-t2-4", hop_index=4
        )
        r_mkt = rb.record_relay_checkpoint(
            ws_mkt, "<!-- AUTO_RELAY: READY -->\n市场接力点 299元 MKTRELAYSIGMA777", conversation_id="r-mkt-1", hop_index=1
        )
        rb.record_relay_checkpoint(
            ws_ceo, "<!-- AUTO_RELAY: READY -->\nCEO战略接力点 299元 CEORELAYZULU999", conversation_id="r-ceo-1", hop_index=1
        )

        # Sanity-check DB genuinely contains cross-dept doc_synapses & bidirectional memory_edges
        with rb._open_db(sc_ceo["db_path"]) as conn:
            cross_doc_syn = conn.execute(
                """
                SELECT COUNT(*) FROM doc_synapses s
                JOIN doc_sections a ON a.id = s.src_section_id
                JOIN doc_sections b ON b.id = s.dst_section_id
                WHERE a.dept_id != b.dept_id
                """
            ).fetchone()[0]
            self.assertGreater(cross_doc_syn, 0)

            cross_mem_edge = conn.execute(
                "SELECT COUNT(*) FROM memory_edges WHERE src_node_id = ? AND dst_node_id = ?",
                (t2_sem["node_id"], ceo_sem["node_id"]),
            ).fetchone()[0]
            self.assertEqual(cross_mem_edge, 1)

            # Verify test2's 4-hop rolling archive archived test2's oldest relay, NOT marketing's relay
            t2_old_tags = json.loads(
                conn.execute("SELECT tags_json FROM memory_nodes WHERE id = ?", (r_t2_1["node_id"],)).fetchone()[0]
            )
            mkt_tags = json.loads(
                conn.execute("SELECT tags_json FROM memory_nodes WHERE id = ?", (r_mkt["node_id"],)).fetchone()[0]
            )
            self.assertIn("relay_archived", t2_old_tags)
            self.assertNotIn("relay_archived", mkt_tags)
            # And marketing's relay edge never links to any other dept
            mkt_relay_cross_edges = conn.execute(
                """
                SELECT COUNT(*) FROM memory_edges e
                JOIN memory_nodes d ON d.id = e.dst_node_id
                WHERE e.src_node_id = ? AND d.dept_id != 'marketing'
                """,
                (r_mkt["node_id"],),
            ).fetchone()[0]
            self.assertEqual(mkt_relay_cross_edges, 0)

        # 1) company_CEO (hub): full visibility across CEO + test2 + marketing + unobstructed 1-hop synapses
        ceo_all = rb.recall_right_brain(
            ws_ceo, "SU·CAD Pro 299元 旗舰版", top_k=12, max_tokens=2500, allow_remote_embed=False
        )
        self.assertEqual(ceo_all["role"], "hub")
        ceo_depts = {h["dept_id"] for h in ceo_all["hits"]}
        self.assertEqual(ceo_depts, {"company_CEO", "test2", "marketing"})
        ceo_doc_couplings = [
            cp["dept_id"]
            for h in ceo_all["hits"]
            if h["source_type"] == "doc_section"
            for cp in h.get("couplings", [])
        ]
        self.assertTrue(any(d != "company_CEO" for d in ceo_doc_couplings))

        # CEO can recall spoke relay checkpoints & episodic nodes directly
        ceo_probe_t2_relay = rb.recall_right_brain(
            ws_ceo, "TEST2RELAYKAPPA111", top_k=5, max_tokens=1000, allow_remote_embed=False
        )
        self.assertTrue(any(h["dept_id"] == "test2" for h in ceo_probe_t2_relay["hits"]))
        ceo_probe_mkt_relay = rb.recall_right_brain(
            ws_ceo, "MKTRELAYSIGMA777", top_k=5, max_tokens=1000, allow_remote_embed=False
        )
        self.assertTrue(any(h["dept_id"] == "marketing" for h in ceo_probe_mkt_relay["hits"]))

        # CEO targeted `filter_dept="marketing"` strictly returns ONLY marketing
        ceo_mkt_only = rb.recall_right_brain(
            ws_ceo,
            "SU·CAD Pro 299元 旗舰版",
            top_k=10,
            max_tokens=2000,
            allow_remote_embed=False,
            filter_dept="marketing",
        )
        self.assertTrue(ceo_mkt_only["hits"])
        self.assertTrue(all(h["dept_id"] == "marketing" for h in ceo_mkt_only["hits"]))
        self.assertNotIn("RDXENGINE_SPEC_BETA", ceo_mkt_only["formatted"])
        self.assertNotIn("CEO_BOARD_SECRET_ALPHA", ceo_mkt_only["formatted"])

        ceo_t2_wakeup = rb.wakeup_right_brain(
            ws_ceo,
            "SU·CAD Pro 299元 旗舰版",
            top_k=10,
            max_tokens=2000,
            allow_remote_embed=False,
            filter_dept="test2",
        )
        self.assertIn("RDXENGINE_SPEC_BETA", ceo_t2_wakeup)
        self.assertNotIn("MARKETING_CAMPAIGN_GAMMA", ceo_t2_wakeup)
        self.assertNotIn("CEO_BOARD_SECRET_ALPHA", ceo_t2_wakeup)

        # 2) test2 (spoke): physical SQL hard wall blocks ALL CEO & marketing data + 1-hop synapses
        for extra_kwargs in (
            {},
            {"filter_dept": "company_CEO"},
            {"filter_dept": "marketing"},
            {"dept_id": "company_CEO"},
            {"dept_id": "marketing"},
        ):
            t2_shared = rb.recall_right_brain(
                ws_test2,
                "SU·CAD Pro 299元 旗舰版",
                top_k=12,
                max_tokens=2500,
                allow_remote_embed=False,
                **extra_kwargs,
            )
            self.assertEqual(t2_shared["role"], "spoke")
            self.assertTrue(t2_shared["hits"])
            self.assertTrue(all(h["dept_id"] == "test2" for h in t2_shared["hits"]))
            for h in t2_shared["hits"]:
                if h["source_type"] == "doc_section":
                    self.assertTrue(all(cp["dept_id"] == "test2" for cp in h.get("couplings", [])))
                else:
                    for rn in h.get("related_notes", []):
                        self.assertNotIn("CEO_DIRECTIVE_PRICING_299", rn["title"])
                        self.assertNotIn("MKT_AD_BUDGET_GAMMA", rn["title"])
            self.assertNotIn("CEO_BOARD_SECRET_ALPHA", t2_shared["formatted"])
            self.assertNotIn("CEO_DIRECTIVE_PRICING_299", t2_shared["formatted"])
            self.assertNotIn("MARKETING_CAMPAIGN_GAMMA", t2_shared["formatted"])
            self.assertNotIn("MKT_AD_BUDGET_GAMMA", t2_shared["formatted"])

        # Direct secret probes from test2 (even with hostile filter_dept / dept_id) -> 0 hits
        for secret_q in (
            "CEO_BOARD_SECRET_ALPHA",
            "CEO_DIRECTIVE_PRICING_299",
            "CEORELAYZULU999",
            "MARKETING_CAMPAIGN_GAMMA",
            "MKT_AD_BUDGET_GAMMA",
            "MKTEPISODICDELTA77",
            "MKTRELAYSIGMA777",
        ):
            r_probe = rb.recall_right_brain(
                ws_test2,
                secret_q,
                top_k=5,
                max_tokens=1000,
                allow_remote_embed=False,
                filter_dept="company_CEO",
                dept_id="marketing",
            )
            self.assertEqual(r_probe["hits"], [], msg=f"spoke test2 leaked secret query: {secret_q}")

        # 3) marketing (spoke): symmetric physical hard wall blocking test2 & company_CEO
        mkt_shared = rb.recall_right_brain(
            ws_mkt,
            "SU·CAD Pro 299元 旗舰版",
            top_k=12,
            max_tokens=2500,
            allow_remote_embed=False,
            filter_dept="test2",
            dept_id="company_CEO",
        )
        self.assertEqual(mkt_shared["role"], "spoke")
        self.assertTrue(mkt_shared["hits"])
        self.assertTrue(all(h["dept_id"] == "marketing" for h in mkt_shared["hits"]))
        for h in mkt_shared["hits"]:
            if h["source_type"] == "doc_section":
                self.assertTrue(all(cp["dept_id"] == "marketing" for cp in h.get("couplings", [])))
        self.assertNotIn("RDXENGINE_SPEC_BETA", mkt_shared["formatted"])
        self.assertNotIn("CEO_BOARD_SECRET_ALPHA", mkt_shared["formatted"])

        for secret_q in (
            "RDXENGINE_SPEC_BETA",
            "TEST2_RDXCORE_BETA",
            "TEST2EPISODICBETA11",
            "TEST2RELAYKAPPA111",
            "CEO_BOARD_SECRET_ALPHA",
            "CEORELAYZULU999",
        ):
            r_probe = rb.recall_right_brain(
                ws_mkt,
                secret_q,
                top_k=5,
                max_tokens=1000,
                allow_remote_embed=False,
                filter_dept="test2",
            )
            self.assertEqual(r_probe["hits"], [], msg=f"spoke marketing leaked secret query: {secret_q}")

    def test_dialogue_warmth_layer_role_isolation(self) -> None:
        import context_guard_hook as cgh

        ws_ceo = self._make_ws("warmth_ceo_hub")
        ws_im = self._make_ws("warmth_im_spoke_empty")
        ws_t2 = self._make_ws("warmth_t2_spoke_one")
        ws_mkt = self._make_ws("warmth_mkt_spoke_three")
        ws_mesh = self._make_ws("warmth_peer_mesh")

        rb.bind_federation(ws_ceo, "warmth-proj", dept_id="company_CEO", role="hub")
        rb.bind_federation(ws_im, "warmth-proj", dept_id="im", role="spoke")
        rb.bind_federation(ws_t2, "warmth-proj", dept_id="test2", role="spoke")
        rb.bind_federation(ws_mkt, "warmth-proj", dept_id="marketing", role="spoke")
        rb.bind_federation(ws_mesh, "warmth-proj", dept_id="peer_mesh", role="mesh")

        # Populate: CEO=1, test2=1, marketing=3, peer_mesh=1, im=0
        rb.memorize_node(ws_ceo, title="CEO战略主线", summary="聚焦年度产品发布节奏 CEO_WARMTH_1", allow_remote_embed=False)
        rb.memorize_node(ws_t2, title="研发几何内核", summary="修复导出精度偏差 TEST2_WARMTH_1", allow_remote_embed=False)
        rb.memorize_node(ws_mkt, title="市场活动一", summary="双十一拉新海报 MKT_WARMTH_1", allow_remote_embed=False)
        rb.memorize_node(ws_mkt, title="市场活动二", summary="公众号软文排期 MKT_WARMTH_2", allow_remote_embed=False)
        rb.memorize_node(ws_mkt, title="市场活动三", summary="裂变优惠券测试 MKT_WARMTH_3", allow_remote_embed=False)
        rb.memorize_node(ws_mesh, title="平级协同节点", summary="跨组共享记录 MESH_WARMTH_1", allow_remote_embed=False)

        # Brand-new spoke (`im` with 0 own memories) -> strictly empty, zero sibling bleed
        self.assertEqual(cgh._extract_dialogue_warmth_layer(ws_im), "")

        # Spoke with 1 own memory (`test2`) -> strictly returns ONLY its 1 item, no cross-dept backfill
        w_t2 = cgh._extract_dialogue_warmth_layer(ws_t2)
        self.assertIn("TEST2_WARMTH_1", w_t2)
        self.assertNotIn("MKT_WARMTH_", w_t2)
        self.assertNotIn("CEO_WARMTH_1", w_t2)
        self.assertNotIn("MESH_WARMTH_1", w_t2)

        # Hub with 1 own memory (`company_CEO`) -> strictly returns ONLY CEO's own item, never drowned by spokes
        w_ceo = cgh._extract_dialogue_warmth_layer(ws_ceo)
        self.assertIn("CEO_WARMTH_1", w_ceo)
        self.assertNotIn("MKT_WARMTH_", w_ceo)
        self.assertNotIn("TEST2_WARMTH_1", w_ceo)
        self.assertNotIn("MESH_WARMTH_1", w_ceo)

        # Mesh with 1 own memory (`peer_mesh`) -> preserves backward-compatible cross-dept backfill up to 3 items
        w_mesh = cgh._extract_dialogue_warmth_layer(ws_mesh)
        self.assertIn("MESH_WARMTH_1", w_mesh)
        self.assertIn("MKT_WARMTH_3", w_mesh)
        self.assertEqual(len([ln for ln in w_mesh.splitlines() if ln.strip().startswith(("1.", "2.", "3."))]), 3)


class TestBatchEmbeddingAndBackfill(RightBrainEnvTestCase):
    """Test Suite: Batch embedding (`batchEmbedContents` / OpenAI / Ollama), fallback & per-batch commits."""

    @staticmethod
    def _make_mock_response(payload: dict) -> mock.MagicMock:
        cm = mock.MagicMock()
        cm.__enter__.return_value.read.return_value = json.dumps(payload).encode("utf-8")
        return cm

    def test_gemini_batch_embed_contents_and_backfill_commits(self) -> None:
        ws = self._make_ws("gemini_batch_ws")
        rb.save_right_brain_config(
            provider="gemini",
            api_key="AIza-mock-batch-key",
            model="gemini-embedding-001",
        )
        # Seed 35 pending semantic nodes (exceeds 1 backfill chunk of 32 -> requires 2 batch calls)
        for idx in range(35):
            rb.memorize_node(
                ws,
                title=f"业务决策节点 #{idx}",
                summary=f"关于第 {idx} 项商业化策略的向量补算测试记录。",
                tags=["batch", f"k{idx}"],
                allow_remote_embed=False,
            )

        captured_calls = []

        def fake_urlopen(req, timeout=None):
            url = req.full_url
            body = json.loads(req.data.decode("utf-8"))
            captured_calls.append((url, timeout, body))
            self.assertTrue(url.endswith("/models/gemini-embedding-001:batchEmbedContents"))
            self.assertEqual(req.get_header("X-goog-api-key"), "AIza-mock-batch-key")
            reqs = body["requests"]
            self.assertLessEqual(len(reqs), 50)
            for item in reqs:
                self.assertEqual(item["model"], "models/gemini-embedding-001")
                self.assertEqual(item["outputDimensionality"], rb.DEFAULT_GEMINI_DIM)
            return self._make_mock_response(
                {"embeddings": [{"values": [0.6, 0.8, 0.0, 0.0]} for _ in reqs]}
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            bf = rb.backfill_embeddings(ws, limit=500)

        self.assertEqual(len(captured_calls), 2)
        self.assertEqual(len(captured_calls[0][2]["requests"]), 32)
        self.assertEqual(len(captured_calls[1][2]["requests"]), 3)
        self.assertEqual(captured_calls[0][1], rb.HTTP_EMBED_BATCH_TIMEOUT_SEC)
        self.assertEqual(bf["updated_nodes"], 35)
        self.assertEqual(bf["updated_sections"], 0)
        self.assertEqual(bf["remaining_pending"], 0)
        self.assertEqual(rb.get_right_brain_status(ws)["counts"]["pending_embeddings"], 0)

        # Direct batch cap verification: 60 items with batch_size=50 -> chunks of 50 + 10
        captured_calls.clear()
        adapter = rb.EmbeddingAdapter()
        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res_60 = adapter.embed_texts_batch([f"text-{i}" for i in range(60)], allow_remote=True, batch_size=50)
        self.assertEqual(len(res_60), 60)
        self.assertEqual([len(c[2]["requests"]) for c in captured_calls], [50, 10])
        self.assertTrue(all(blob is not None and dim == 4 and pend == 0 for blob, _m, dim, pend, _u in res_60))

    def test_openai_batch_embeddings_reorders_by_index(self) -> None:
        rb.save_right_brain_config(
            provider="openai",
            api_key="sk-openai-batch-key",
            model="text-embedding-3-small",
        )
        adapter = rb.EmbeddingAdapter()
        calls = []

        def fake_urlopen(req, timeout=None):
            body = json.loads(req.data.decode("utf-8"))
            calls.append((req.full_url, body))
            self.assertTrue(req.full_url.endswith("/embeddings"))
            self.assertEqual(body["input"], ["alpha", "beta", "gamma"])
            return self._make_mock_response(
                {
                    "data": [
                        {"index": 2, "embedding": [0.0, 0.0, 1.0]},
                        {"index": 0, "embedding": [1.0, 0.0, 0.0]},
                        {"index": 1, "embedding": [0.0, 1.0, 0.0]},
                    ]
                }
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            out = adapter.embed_texts_batch(["alpha", "beta", "gamma"], allow_remote=True, batch_size=32)

        self.assertEqual(len(calls), 1)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0][4], (1.0, 0.0, 0.0))
        self.assertEqual(out[1][4], (0.0, 1.0, 0.0))
        self.assertEqual(out[2][4], (0.0, 0.0, 1.0))

    def test_ollama_batch_embed(self) -> None:
        adapter = rb.EmbeddingAdapter(config={"provider": "ollama", "model": "nomic-embed-text"})
        calls = []

        def fake_urlopen(req, timeout=None):
            body = json.loads(req.data.decode("utf-8"))
            calls.append((req.full_url, body, timeout))
            self.assertTrue(req.full_url.endswith("/api/embed"))
            self.assertEqual(body["input"], ["doc-a", "doc-b"])
            self.assertEqual(body.get("keep_alive"), rb.DEFAULT_OLLAMA_KEEP_ALIVE)
            self.assertEqual(timeout, rb.OLLAMA_EMBED_BATCH_TIMEOUT_SEC)
            return self._make_mock_response({"embeddings": [[1.0, 0.0], [0.0, 1.0]]})

        with mock.patch.object(rb, "_probe_local_tcp_reachable", return_value=True), \
             mock.patch.object(rb._LOOPBACK_NO_PROXY_OPENER, "open", side_effect=fake_urlopen):
            out = adapter.embed_texts_batch(["doc-a", "doc-b"], allow_remote=True)

        self.assertEqual(len(calls), 1)
        self.assertEqual(out[0][4], (1.0, 0.0))
        self.assertEqual(out[1][4], (0.0, 1.0))

    def test_batch_failure_auto_degrades_to_single_and_persists_completed_chunks(self) -> None:
        ws = self._make_ws("batch_fallback_ws")
        rb.save_right_brain_config(
            provider="gemini",
            api_key="AIza-fallback-key",
            model="gemini-embedding-001",
        )
        adapter = rb.EmbeddingAdapter()
        seen_urls = []

        def fake_degrade_urlopen(req, timeout=None):
            seen_urls.append(req.full_url)
            if req.full_url.endswith(":batchEmbedContents"):
                raise RuntimeError("simulated batch endpoint 503")
            return self._make_mock_response({"embedding": {"values": [0.0, 1.0, 0.0]}})

        with mock.patch("urllib.request.urlopen", side_effect=fake_degrade_urlopen):
            res = adapter.embed_texts_batch(["one", "two", "three"], allow_remote=True)

        self.assertEqual(len(res), 3)
        self.assertTrue(all(blob is not None and dim == 3 and pend == 0 for blob, _m, dim, pend, _u in res))
        self.assertEqual(sum(1 for u in seen_urls if u.endswith(":batchEmbedContents")), 1)
        self.assertEqual(sum(1 for u in seen_urls if u.endswith(":embedContent")), 3)

        # Verify per-batch commit durability: chunk 1 (32 items) succeeds, chunk 2 (3 items) fails completely
        for idx in range(35):
            rb.memorize_node(
                ws,
                title=f"分段持久化验证 #{idx}",
                summary=f"第 {idx} 条记录用于验证分批提交不回滚。",
                allow_remote_embed=False,
            )

        batch_call_idx = {"n": 0}

        def fake_partial_urlopen(req, timeout=None):
            if req.full_url.endswith(":batchEmbedContents"):
                batch_call_idx["n"] += 1
                body = json.loads(req.data.decode("utf-8"))
                if batch_call_idx["n"] == 1:
                    return self._make_mock_response(
                        {"embeddings": [{"values": [1.0, 0.0, 0.0]} for _ in body["requests"]]}
                    )
                raise TimeoutError("simulated second chunk timeout")
            raise TimeoutError("simulated fallback single timeout")

        with mock.patch("urllib.request.urlopen", side_effect=fake_partial_urlopen):
            bf = rb.backfill_embeddings(ws, limit=500)

        self.assertEqual(bf["updated_nodes"], 32)
        self.assertEqual(bf["remaining_pending"], 3)
        self.assertEqual(rb.get_right_brain_status(ws)["counts"]["pending_embeddings"], 3)

    def test_chat_archive_excluded_from_doc_indexing(self):
        self.assertTrue(rb._is_excluded_doc_path("docs/chat_archive/001_history.md"))
        self.assertTrue(rb._is_excluded_doc_path("nested/chat_archive/log.md"))
        self.assertFalse(rb._is_excluded_doc_path("docs/specs/architecture.md"))

        with tempfile.TemporaryDirectory() as ws:
            os.makedirs(os.path.join(ws, "docs", "chat_archive"), exist_ok=True)
            os.makedirs(os.path.join(ws, "docs", "specs"), exist_ok=True)
            with open(
                os.path.join(ws, "docs", "chat_archive", "001_huge_chat.md"),
                "w",
                encoding="utf-8",
            ) as f:
                f.write("# Raw Chat Log\n\n## Turn 1\nchat transcript content\n")
            with open(
                os.path.join(ws, "docs", "specs", "real_spec.md"),
                "w",
                encoding="utf-8",
            ) as f:
                f.write("# Real Architecture Spec\n\nImportant business decision.\n")

            res = rb.index_documents(ws, allow_remote_embed=False)
            self.assertGreaterEqual(res["total_sections"], 1)

            scope = rb.resolve_right_brain_scope(ws)
            with rb._open_db(scope["db_path"]) as conn:
                paths = [r[0] for r in conn.execute("SELECT rel_path FROM doc_sections").fetchall()]
            self.assertTrue(any("real_spec.md" in p for p in paths))
            self.assertFalse(any("chat_archive" in p for p in paths))


class TestEpisodicCompactionAndVectorPrefilter(RightBrainEnvTestCase):
    """P2 tests: episodic cold-archiving, auto-compaction, lazy vector prefilter & spoke isolation."""

    def _insert_node(
        self,
        db_path,
        *,
        workspace_key,
        dept_id="local",
        node_kind="episodic",
        title,
        summary,
        tags=None,
        vec=None,
        embed_model="custom:mock-v1",
        embed_pending=0,
        ts=None,
        dedup_suffix="",
    ):
        now = float(ts) if ts is not None else time.time()
        tags_list = list(tags or [])
        tokens = rb.tokenize_right_brain(f"{title}\n{' '.join(tags_list)}\n{summary}")
        blob = None
        dim = 0
        mtag = ""
        if vec is not None:
            blob, dim, _ = rb.pack_embedding(vec)
            mtag = embed_model
        dedup = f"p2-{node_kind}-{dept_id}-{title}-{now:.6f}-{dedup_suffix}"
        with rb._open_db(db_path) as conn:
            cur = conn.execute(
                """
                INSERT INTO memory_nodes (
                    node_kind, dept_id, workspace_key, conversation_id,
                    title, summary, tags_json, anchors_json, tokens_json,
                    dedup_hash, embed_vec, embed_model, embed_dim, embed_pending,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, 'conv-p2', ?, ?, ?, '[]', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    node_kind,
                    dept_id,
                    workspace_key,
                    title,
                    summary,
                    json.dumps(tags_list, ensure_ascii=False),
                    json.dumps(tokens, ensure_ascii=False),
                    dedup,
                    blob,
                    mtag,
                    dim,
                    embed_pending,
                    now,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def test_compact_episodic_age_cap_protections_and_backfill_exclusion(self):
        ws = self._make_ws("compact_protections")
        scope = rb.resolve_right_brain_scope(ws)
        db = scope["db_path"]
        wk = scope["workspace_key"]
        base_ts = time.time()

        # 1) Protected #1: semantic node (aged 90d, must never be archived)
        sem_id = self._insert_node(
            db,
            workspace_key=wk,
            node_kind="semantic",
            title="量子核心决策锚点",
            summary="核心语义结晶，永久保留不归档。",
            vec=[1.0, 0.0, 0.0, 0.0],
            ts=base_ts - 90 * 86400,
            dedup_suffix="sem",
        )
        # 2) Protected #2: keep_recent=2 freshest episodic nodes (rank 0, 1)
        recent_1 = self._insert_node(
            db,
            workspace_key=wk,
            title="最新会话热卡一",
            summary="刚结束的排障记录，等待向量补齐。",
            vec=[0.8, 0.6, 0.0, 0.0],
            embed_pending=1,
            ts=base_ts - 1 * 86400,
            dedup_suffix="r1",
        )
        recent_2 = self._insert_node(
            db,
            workspace_key=wk,
            title="热态最新排查线索",
            summary="验证 1-hop 邻接扩散不召回已归档节点。",
            vec=[0.7, 0.7, 0.0, 0.0],
            ts=base_ts - 2 * 86400,
            dedup_suffix="r2",
        )
        # Within cap_limit=4 and recent (<30d): ranks 2, 3 -> stay active
        mid_1 = self._insert_node(
            db,
            workspace_key=wk,
            title="中期有效情景卡一",
            summary="五天前记录，容量内保持活跃。",
            vec=[0.6, 0.8, 0.0, 0.0],
            ts=base_ts - 5 * 86400,
            dedup_suffix="m1",
        )
        mid_2 = self._insert_node(
            db,
            workspace_key=wk,
            title="中期有效情景卡二",
            summary="六天前记录，容量内保持活跃。",
            vec=[0.5, 0.8, 0.0, 0.0],
            ts=base_ts - 6 * 86400,
            dedup_suffix="m2",
        )
        # Capacity overflow (rank 4 >= cap_limit 4, not aged 10d < 30d) -> archived_by_cap
        cap_overflow = self._insert_node(
            db,
            workspace_key=wk,
            title="超容待折叠情景卡",
            summary="未超龄但超出 max_active 上限，应按容量折叠。",
            vec=[0.0, 1.0, 0.0, 0.0],
            embed_pending=1,
            ts=base_ts - 10 * 86400,
            dedup_suffix="cap1",
        )
        # 3) Protected #3: pinned tag (aged 40d)
        pinned_old = self._insert_node(
            db,
            workspace_key=wk,
            title="人工置顶长期情景卡",
            summary="带有 pinned 标签的长期记忆必须豁免归档。",
            tags=["pinned"],
            vec=[0.2, 0.9, 0.0, 0.0],
            ts=base_ts - 40 * 86400,
            dedup_suffix="pin",
        )
        # 4) Protected #4: relay_checkpoint tag (aged 45d)
        relay_old = self._insert_node(
            db,
            workspace_key=wk,
            title="跨窗接力检查点情景卡",
            summary="带有 relay_checkpoint 标签必须豁免归档。",
            tags=["relay_checkpoint"],
            vec=[0.3, 0.9, 0.0, 0.0],
            ts=base_ts - 45 * 86400,
            dedup_suffix="relay",
        )
        # 5) Protected #5: strong synapse edge weight >= 0.85 (aged 50d)
        strong_old = self._insert_node(
            db,
            workspace_key=wk,
            title="强突触关联保护卡",
            summary="与语义结晶存在权重 0.90 强边连接，豁免归档。",
            vec=[0.4, 0.9, 0.0, 0.0],
            ts=base_ts - 50 * 86400,
            dedup_suffix="strong",
        )
        # Aged cards (>30d, not protected) -> archived_by_age
        aged_1 = self._insert_node(
            db,
            workspace_key=wk,
            title="陈旧过期冷归档孤岛",
            summary="六十天前的普通对话情景，仅存在弱边连接，应按龄折叠。",
            vec=[0.0, 0.0, 1.0, 0.0],
            embed_pending=1,
            ts=base_ts - 60 * 86400,
            dedup_suffix="aged1",
        )
        aged_2 = self._insert_node(
            db,
            workspace_key=wk,
            title="超龄历史日志卡片",
            summary="七十天前的普通对话情景，应按龄折叠。",
            vec=[0.0, 0.0, 0.0, 1.0],
            embed_pending=0,
            ts=base_ts - 70 * 86400,
            dedup_suffix="aged2",
        )

        with rb._open_db(db) as conn:
            # Strong edge (>=0.85) protects strong_old
            conn.execute(
                """
                INSERT INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                VALUES (?, ?, 'related', 0.90, ?)
                """,
                (sem_id, strong_old, base_ts - 50 * 86400),
            )
            # Weak edge (0.78 < 0.85) does NOT protect aged_1, and lets us test 1-hop recall exclusion
            conn.execute(
                """
                INSERT INTO memory_edges (src_node_id, dst_node_id, edge_type, weight, created_at)
                VALUES (?, ?, 'related', 0.78, ?)
                """,
                (recent_2, aged_1, base_ts - 2 * 86400),
            )

        expected_archived = {cap_overflow, aged_1, aged_2}

        # Step 1: dry_run=True must perform zero writes
        dry = rb.compact_episodic_nodes(
            ws,
            max_age_days=30,
            keep_recent=2,
            max_active=4,
            clear_vectors=True,
            dry_run=True,
            now_ts=base_ts,
        )
        self.assertTrue(dry["dry_run"])
        self.assertEqual(dry["scanned"], 10)
        self.assertEqual(dry["candidates"], 3)
        self.assertEqual(dry["archived"], 0)
        self.assertEqual(dry["archived_by_age"], 2)
        self.assertEqual(dry["archived_by_cap"], 1)
        self.assertEqual(dry["protected"], 5)
        self.assertEqual(dry["freed_embed_bytes"], 0)
        self.assertEqual(dry["estimated_freed_embed_bytes"], 3 * 16)
        self.assertEqual(set(dry["candidate_ids"]), expected_archived)

        st_before = rb.get_right_brain_status(ws)["counts"]
        self.assertEqual(st_before["episodic_nodes_active"], 10)
        self.assertEqual(st_before["episodic_nodes_archived"], 0)
        self.assertEqual(st_before["pending_embeddings"], 3)

        # Step 2: real compaction
        res = rb.compact_episodic_nodes(
            ws,
            max_age_days=30,
            keep_recent=2,
            max_active=4,
            clear_vectors=True,
            dry_run=False,
            now_ts=base_ts,
        )
        self.assertFalse(res["dry_run"])
        self.assertEqual(res["archived"], 3)
        self.assertEqual(res["archived_by_age"], 2)
        self.assertEqual(res["archived_by_cap"], 1)
        self.assertEqual(res["protected"], 5)
        self.assertEqual(res["remaining_active"], 7)
        self.assertEqual(res["freed_embed_bytes"], 3 * 16)
        self.assertGreater(res["freed_embed_bytes"], 0)

        with rb._open_db(db) as conn:
            rows = {
                int(r["id"]): dict(r)
                for r in conn.execute(
                    "SELECT id, node_kind, tags_json, embed_vec, embed_dim, embed_model, embed_pending FROM memory_nodes"
                ).fetchall()
            }

        for nid in expected_archived:
            self.assertEqual(rows[nid]["node_kind"], "episodic_archived")
            self.assertIsNone(rows[nid]["embed_vec"])
            self.assertEqual(rows[nid]["embed_dim"], 0)
            self.assertEqual(rows[nid]["embed_model"], "")
            self.assertEqual(rows[nid]["embed_pending"], 0)
            self.assertIn("episodic_archived", json.loads(rows[nid]["tags_json"]))

        # All 5 protected categories remain intact with vectors preserved
        self.assertEqual(rows[sem_id]["node_kind"], "semantic")
        self.assertIsNotNone(rows[sem_id]["embed_vec"])
        for kept_id in (recent_1, recent_2, mid_1, mid_2, pinned_old, relay_old, strong_old):
            self.assertEqual(rows[kept_id]["node_kind"], "episodic")
            self.assertIsNotNone(rows[kept_id]["embed_vec"])

        # Step 3: status counts & backfill_embeddings exclude archived nodes
        st_after = rb.get_right_brain_status(ws)["counts"]
        self.assertEqual(st_after["semantic_nodes_active"], 1)
        self.assertEqual(st_after["episodic_nodes_active"], 7)
        self.assertEqual(st_after["episodic_nodes_archived"], 3)
        self.assertEqual(st_after["pending_embeddings"], 1)

        # Even if an archived row manually had embed_pending=1, status & backfill must skip it
        with rb._open_db(db) as conn:
            conn.execute("UPDATE memory_nodes SET embed_pending = 1 WHERE id = ?", (aged_2,))
        self.assertEqual(rb.get_right_brain_status(ws)["counts"]["pending_embeddings"], 1)

        adapter = rb.EmbeddingAdapter(
            custom_embed_fn=lambda _t: [0.5, 0.5, 0.5, 0.5],
            custom_model_name="mock-v1",
        )
        bf = rb.backfill_embeddings(ws, limit=500, adapter=adapter)
        self.assertEqual(bf["updated_nodes"], 1)
        self.assertEqual(bf["remaining_pending"], 0)
        with rb._open_db(db) as conn:
            for nid in expected_archived:
                vec_val = conn.execute("SELECT embed_vec FROM memory_nodes WHERE id = ?", (nid,)).fetchone()[0]
                self.assertIsNone(vec_val)

        # Step 4: recall_right_brain (direct & 1-hop) never recalls archived nodes
        rec_direct = rb.recall_right_brain(ws, intent="陈旧过期冷归档孤岛", adapter=adapter)
        self.assertFalse(any(h["id"] in expected_archived for h in rec_direct["hits"]))

        rec_hop = rb.recall_right_brain(ws, intent="热态最新排查线索", allow_remote_embed=False)
        hit_map = {h["id"]: h for h in rec_hop["hits"]}
        self.assertIn(recent_2, hit_map)
        related_ids = [rn["id"] for rn in hit_map[recent_2].get("related_notes", [])]
        self.assertNotIn(aged_1, related_ids)
        self.assertFalse(any(h["id"] in expected_archived for h in rec_hop["hits"]))

    def test_ingest_transcript_auto_compact_trigger(self):
        ws = self._make_ws("auto_compact_ws")
        scope = rb.resolve_right_brain_scope(ws)
        db = scope["db_path"]
        wk = scope["workspace_key"]
        base_ts = time.time()

        # Pre-seed 4 older episodic cards
        for i in range(4):
            self._insert_node(
                db,
                workspace_key=wk,
                title=f"历史预置情景卡 #{i}",
                summary=f"历史迭代记录第 {i} 条，用于验证自动压缩触发阈值。",
                vec=[0.2, 0.3, 0.4, 0.5],
                ts=base_ts - (15 + i * 10) * 86400,
                dedup_suffix=f"seed{i}",
            )

        t_path = os.path.join(ws, "transcript.jsonl")
        turns = [
            {"type": "USER_INPUT", "content": "请明确旗舰版最终定价方案和工单响应 SLA 规则"},
            {
                "type": "PLANNER_RESPONSE",
                "content": "结论已定：旗舰版定价改为 299元 每月，工单 SLA 规则采用 24小时 必达策略。",
            },
            {"type": "USER_INPUT", "content": "补充一下 CAD 导出管线的内存回收策略方案"},
            {
                "type": "PLANNER_RESPONSE",
                "content": "决定采用分段释放策略，导出完成后 30秒 内释放临时缓存并记录根因日志。",
            },
        ]
        with open(t_path, "w", encoding="utf-8", newline="\n") as f:
            for rec in turns:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        with mock.patch.object(rb, "EPISODIC_AUTO_COMPACT_TRIGGER", 4), \
             mock.patch.object(rb, "EPISODIC_MAX_ACTIVE", 3), \
             mock.patch.object(rb, "EPISODIC_KEEP_RECENT", 2):
            ing = rb.ingest_transcript_incremental(
                ws,
                conversation_id="conv-auto-compact",
                transcript_path=t_path,
                allow_remote_embed=False,
            )

        self.assertEqual(ing["ingested"], 2)
        self.assertGreater(ing["compacted_episodic"], 0)
        st = rb.get_right_brain_status(ws)["counts"]
        self.assertLessEqual(st["episodic_nodes_active"], 3)
        self.assertEqual(st["episodic_nodes_archived"], ing["compacted_episodic"])

    def test_vector_prefilter_small_bypass_large_topk_and_spoke_isolation(self):
        base_ts = time.time()

        # --- Sub-check A: Small DB bypasses prefilter & directly recalls zero-overlap synonym ---
        ws_small = self._make_ws("vec_small")
        sc_small = rb.resolve_right_brain_scope(ws_small)
        syn_id = self._insert_node(
            sc_small["db_path"],
            workspace_key=sc_small["workspace_key"],
            node_kind="semantic",
            title="VIP会员续费留存守护",
            summary="高价值用户退订挽回闭环机制。",
            vec=[0.98, 0.20, 0.0, 0.0],
            ts=base_ts - 10,
            dedup_suffix="syn",
        )
        for i in range(3):
            self._insert_node(
                sc_small["db_path"],
                workspace_key=sc_small["workspace_key"],
                title=f"无关构建流水线日志 #{i}",
                summary=f"编译参数与缓存清理记录 {i}。",
                vec=[0.0, 0.0, 1.0, 0.0],
                ts=base_ts - 100 - i,
                dedup_suffix=f"dist{i}",
            )

        adapter_q = rb.EmbeddingAdapter(
            custom_embed_fn=lambda _t: [1.0, 0.0, 0.0, 0.0],
            custom_model_name="mock-v1",
        )
        res_small = rb.recall_right_brain(ws_small, intent="客户流失风控预警", adapter=adapter_q)
        self.assertFalse(res_small["vector_prefilter_applied"])
        self.assertEqual(res_small["vector_candidates_total"], 4)
        self.assertEqual(res_small["vector_candidates_scored"], 4)
        self.assertIn(syn_id, [h["id"] for h in res_small["hits"]])

        # --- Sub-check B: Large DB prefilter caps scored candidates & keeps lexical + newest semantic anchors ---
        ws_large = self._make_ws("vec_large")
        sc_large = rb.resolve_right_brain_scope(ws_large)
        db_large = sc_large["db_path"]
        wk_large = sc_large["workspace_key"]

        # 6 lexical matches (only top 4 enter lex_pool)
        lex_star_id = self._insert_node(
            db_large,
            workspace_key=wk_large,
            node_kind="episodic",
            title="极光渲染引擎 核心调优",
            summary="极光渲染引擎 帧率与阴影管线深度优化方案。",
            vec=[0.96, 0.28, 0.0, 0.0],
            ts=base_ts - 100,
            dedup_suffix="lex-star",
        )
        for i in range(5):
            self._insert_node(
                db_large,
                workspace_key=wk_large,
                node_kind="episodic",
                title=f"极光渲染引擎 调试记录 {i}",
                summary=f"普通性能采样片段 {i}。",
                vec=[0.70, 0.71, 0.0, 0.0],
                ts=base_ts - 200 - i * 10,
                dedup_suffix=f"lex-{i}",
            )

        # 2 newest zero-lexical-overlap semantic cards (guaranteed 2 anchor slots)
        sem_anchor_1 = self._insert_node(
            db_large,
            workspace_key=wk_large,
            node_kind="semantic",
            title="星云光影着色器架构",
            summary="材质实时光照管线基线规范。",
            vec=[0.99, 0.10, 0.0, 0.0],
            ts=base_ts - 1,
            dedup_suffix="sem-anc-1",
        )
        sem_anchor_2 = self._insert_node(
            db_large,
            workspace_key=wk_large,
            node_kind="semantic",
            title="着色管线帧缓冲约束",
            summary="显存带宽与抗锯齿采样预算边界。",
            vec=[0.97, 0.24, 0.0, 0.0],
            ts=base_ts - 2,
            dedup_suffix="sem-anc-2",
        )

        # 17 older zero-overlap episodic fillers (total = 6 + 2 + 17 = 25)
        for i in range(17):
            self._insert_node(
                db_large,
                workspace_key=wk_large,
                node_kind="episodic",
                title=f"常规会议纪要归档 #{i}",
                summary=f"行政采购与排班通知事项 {i}。",
                vec=[0.0, 0.0, 0.0, 1.0],
                ts=base_ts - 5000 - i * 60,
                dedup_suffix=f"fill-{i}",
            )

        with mock.patch.object(rb, "VECTOR_PREFILTER_THRESHOLD", 10), \
             mock.patch.object(rb, "VECTOR_RERANK_TOP_K", 6), \
             mock.patch.object(rb, "VECTOR_RERANK_LEX_SLOTS", 4), \
             mock.patch.object(rb, "VECTOR_RERANK_ANCHOR_SLOTS", 2):
            res_large = rb.recall_right_brain(
                ws_large,
                intent="极光渲染引擎",
                adapter=adapter_q,
                max_tokens=2000,
                top_k=8,
            )

        self.assertTrue(res_large["vector_prefilter_applied"])
        self.assertGreaterEqual(res_large["vector_candidates_total"], 25)
        self.assertEqual(res_large["vector_candidates_scored"], 6)
        large_hit_ids = {h["id"] for h in res_large["hits"]}
        self.assertIn(lex_star_id, large_hit_ids)
        self.assertIn(sem_anchor_1, large_hit_ids)
        self.assertIn(sem_anchor_2, large_hit_ids)

        # --- Sub-check C: `_np = None` pure-Python fallback matches dot_cosine_similarity (< 1e-5) ---
        _qb, _qd, q_unit = rb.pack_embedding([0.13, -0.47, 0.88, 0.25, -0.61, 0.34, 0.72, -0.19])
        c_blob, _cd, c_unit = rb.pack_embedding([0.52, -0.11, 0.64, -0.33, -0.45, 0.78, 0.15, 0.29])
        ref_cos = rb.dot_cosine_similarity(q_unit, c_unit)
        fast_cos = rb._dot_blob_with_query(c_blob, q_unit)
        with mock.patch.object(rb, "_np", None):
            py_cos = rb._dot_blob_with_query(c_blob, q_unit, q_np=None)
            with mock.patch.object(rb, "VECTOR_PREFILTER_THRESHOLD", 10), \
                 mock.patch.object(rb, "VECTOR_RERANK_TOP_K", 6), \
                 mock.patch.object(rb, "VECTOR_RERANK_LEX_SLOTS", 4), \
                 mock.patch.object(rb, "VECTOR_RERANK_ANCHOR_SLOTS", 2):
                res_py = rb.recall_right_brain(
                    ws_large,
                    intent="极光渲染引擎",
                    adapter=adapter_q,
                    max_tokens=2000,
                    top_k=8,
                )
        self.assertLess(abs(py_cos - ref_cos), 1e-5)
        self.assertLess(abs(fast_cos - py_cos), 1e-5)
        self.assertEqual(res_py["vector_candidates_scored"], 6)
        self.assertEqual({h["id"] for h in res_py["hits"]}, large_hit_ids)

        # --- Sub-check D: Star federation spoke isolation in lazy BLOB fetch & compact(all_depts=True) ---
        ws_alpha = self._make_ws("spoke_alpha")
        ws_beta = self._make_ws("spoke_beta")
        rb.bind_federation(ws_alpha, "star-p2-fed", dept_id="dept_alpha", role="spoke")
        rb.bind_federation(ws_beta, "star-p2-fed", dept_id="dept_beta", role="spoke")
        sc_a = rb.resolve_right_brain_scope(ws_alpha)
        sc_b = rb.resolve_right_brain_scope(ws_beta)
        self.assertEqual(sc_a["db_path"], sc_b["db_path"])
        fed_db = sc_a["db_path"]

        # 12 vectorized nodes for dept_alpha (including 3 aged > 60d + 1 query target)
        alpha_target = self._insert_node(
            fed_db,
            workspace_key=sc_a["workspace_key"],
            dept_id="dept_alpha",
            node_kind="episodic",
            title="星链加密通道 本部参数",
            summary="dept_alpha 内部通道握手参数。",
            vec=[0.95, 0.31, 0.0, 0.0],
            ts=base_ts - 60,
            dedup_suffix="alpha-target",
        )
        for i in range(11):
            age_days = 65 + i if i >= 8 else 1 + i
            self._insert_node(
                fed_db,
                workspace_key=sc_a["workspace_key"],
                dept_id="dept_alpha",
                node_kind="episodic",
                title=f"dept_alpha 普通日志 #{i}",
                summary=f"本部运行记录 {i}。",
                vec=[0.0, 1.0, 0.0, 0.0],
                ts=base_ts - age_days * 86400,
                dedup_suffix=f"alpha-{i}",
            )

        # 12 vectorized nodes for dept_beta (including 4 aged > 60d + ultra-high match semantic secret)
        beta_secret = self._insert_node(
            fed_db,
            workspace_key=sc_b["workspace_key"],
            dept_id="dept_beta",
            node_kind="semantic",
            title="星链加密通道 绝密密钥",
            summary="dept_beta 绝密配置，spoke 角色绝对不可见。",
            vec=[1.0, 0.0, 0.0, 0.0],
            ts=base_ts,
            dedup_suffix="beta-secret",
        )
        beta_ep_ids = []
        for i in range(11):
            age_days = 70 + i if i >= 7 else 1 + i
            bid = self._insert_node(
                fed_db,
                workspace_key=sc_b["workspace_key"],
                dept_id="dept_beta",
                node_kind="episodic",
                title=f"dept_beta 部门情景 #{i}",
                summary=f"外部部门内部记录 {i}。",
                vec=[0.0, 0.0, 1.0, 0.0],
                ts=base_ts - age_days * 86400,
                dedup_suffix=f"beta-{i}",
            )
            beta_ep_ids.append(bid)

        with mock.patch.object(rb, "VECTOR_PREFILTER_THRESHOLD", 5), \
             mock.patch.object(rb, "VECTOR_RERANK_TOP_K", 6), \
             mock.patch.object(rb, "VECTOR_RERANK_LEX_SLOTS", 4), \
             mock.patch.object(rb, "VECTOR_RERANK_ANCHOR_SLOTS", 2):
            res_spoke = rb.recall_right_brain(
                ws_alpha,
                intent="星链加密通道",
                adapter=adapter_q,
                filter_dept="dept_beta",  # must be ignored for spoke
            )

        self.assertTrue(res_spoke["vector_prefilter_applied"])
        self.assertEqual(res_spoke["vector_candidates_total"], 12)
        self.assertEqual(res_spoke["vector_candidates_scored"], 6)
        spoke_hit_ids = {h["id"] for h in res_spoke["hits"]}
        self.assertIn(alpha_target, spoke_hit_ids)
        self.assertNotIn(beta_secret, spoke_hit_ids)
        self.assertTrue(all(h["dept_id"] == "dept_alpha" for h in res_spoke["hits"]))

        # Spoke compact_episodic_nodes(all_depts=True, dept_id="dept_beta") must ONLY compact dept_alpha
        cmp_spoke = rb.compact_episodic_nodes(
            ws_alpha,
            dept_id="dept_beta",
            all_depts=True,
            max_age_days=30,
            keep_recent=2,
            max_active=4,
            clear_vectors=True,
            dry_run=False,
            now_ts=base_ts,
        )
        self.assertEqual(cmp_spoke["scanned"], 12)
        self.assertGreater(cmp_spoke["archived"], 0)
        with rb._open_db(fed_db) as conn:
            beta_archived = conn.execute(
                "SELECT COUNT(*) FROM memory_nodes WHERE dept_id = 'dept_beta' AND node_kind = 'episodic_archived'"
            ).fetchone()[0]
            beta_vecs_ok = conn.execute(
                "SELECT COUNT(*) FROM memory_nodes WHERE dept_id = 'dept_beta' AND embed_vec IS NOT NULL"
            ).fetchone()[0]
        self.assertEqual(beta_archived, 0)
        self.assertEqual(beta_vecs_ok, 12)

    def test_cli_compact_episodic_subcommand(self):
        ws_cli = self._make_ws("cli_compact_ws")
        sc = rb.resolve_right_brain_scope(ws_cli)
        base_ts = time.time()

        # 3 aged (>45d) + 3 recent episodic nodes
        for i in range(3):
            self._insert_node(
                sc["db_path"],
                workspace_key=sc["workspace_key"],
                title=f"CLI 陈旧情景 #{i}",
                summary=f"超过 45 天的旧记录 {i}。",
                vec=[1.0, 0.0, 0.0, 0.0],
                ts=base_ts - (50 + i) * 86400,
                dedup_suffix=f"cli-old-{i}",
            )
        for i in range(3):
            self._insert_node(
                sc["db_path"],
                workspace_key=sc["workspace_key"],
                title=f"CLI 近期情景 #{i}",
                summary=f"最近三天的活跃记录 {i}。",
                vec=[0.0, 1.0, 0.0, 0.0],
                ts=base_ts - (i + 1) * 86400,
                dedup_suffix=f"cli-new-{i}",
            )

        script_path = os.path.join(TOOLS_DIR, "right_brain.py")
        env = os.environ.copy()

        # 1) --dry-run --json via --project-root
        proc_dry = subprocess.run(
            [
                sys.executable,
                script_path,
                "compact-episodic",
                "--project-root",
                ws_cli,
                "--max-age-days",
                "30",
                "--keep-recent",
                "2",
                "--max-active",
                "4",
                "--dry-run",
                "--json",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            env=env,
        )
        self.assertEqual(proc_dry.returncode, 0, msg=proc_dry.stderr)
        dry_payload = json.loads(proc_dry.stdout)
        self.assertTrue(dry_payload["dry_run"])
        self.assertEqual(dry_payload["candidates"], 3)
        self.assertEqual(dry_payload["archived"], 0)
        self.assertGreater(dry_payload["estimated_freed_embed_bytes"], 0)

        # 2) Real execution --json via --root
        proc_run = subprocess.run(
            [
                sys.executable,
                script_path,
                "compact-episodic",
                "--root",
                ws_cli,
                "--max-age-days",
                "30",
                "--keep-recent",
                "2",
                "--max-active",
                "4",
                "--json",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            env=env,
        )
        self.assertEqual(proc_run.returncode, 0, msg=proc_run.stderr)
        run_payload = json.loads(proc_run.stdout)
        self.assertFalse(run_payload["dry_run"])
        self.assertEqual(run_payload["archived"], 3)
        self.assertGreater(run_payload["freed_embed_bytes"], 0)
        self.assertEqual(run_payload["remaining_active"], 3)

        # 3) --keep-vectors & human-readable output via --root
        ws_keep = self._make_ws("cli_keep_vec_ws")
        sc_k = rb.resolve_right_brain_scope(ws_keep)
        old_keep_id = self._insert_node(
            sc_k["db_path"],
            workspace_key=sc_k["workspace_key"],
            title="保留向量测试旧卡",
            summary="验证 --keep-vectors 不清空向量。",
            vec=[0.5, 0.5, 0.5, 0.5],
            ts=base_ts - 60 * 86400,
            dedup_suffix="keep-old",
        )
        self._insert_node(
            sc_k["db_path"],
            workspace_key=sc_k["workspace_key"],
            title="保留向量测试新卡",
            summary="最新记录保底保留。",
            vec=[0.5, 0.5, 0.5, 0.5],
            ts=base_ts - 86400,
            dedup_suffix="keep-new",
        )
        proc_keep = subprocess.run(
            [
                sys.executable,
                script_path,
                "compact-episodic",
                "--root",
                ws_keep,
                "--max-age-days",
                "30",
                "--keep-recent",
                "1",
                "--max-active",
                "2",
                "--keep-vectors",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            env=env,
        )
        self.assertEqual(proc_keep.returncode, 0, msg=proc_keep.stderr)
        self.assertIn("Compact episodic (APPLIED)", proc_keep.stdout)
        with rb._open_db(sc_k["db_path"]) as conn:
            row_k = conn.execute(
                "SELECT node_kind, embed_vec FROM memory_nodes WHERE id = ?",
                (old_keep_id,),
            ).fetchone()
        self.assertEqual(row_k["node_kind"], "episodic_archived")
        self.assertIsNotNone(row_k["embed_vec"])

    def test_full_vector_direct_scan_800_cross_dept_zero_lexical_and_numpy_batch(self):
        """v3.1.1: Default 20k direct scan recalls 800-node cross-dept zero-lexical colloquial query,
        NumPy batch dot matches pure-Python fallback (<1e-5), and >threshold fallback prioritizes is_semantic.
        """
        # 0) Verify upgraded module-level constants
        self.assertEqual(rb.VECTOR_PREFILTER_THRESHOLD, 20000)
        self.assertEqual(rb.VECTOR_RERANK_TOP_K, 20000)
        self.assertEqual(rb.VECTOR_RERANK_LEX_SLOTS, 12000)
        self.assertEqual(rb.VECTOR_RERANK_ANCHOR_SLOTS, 8000)
        self.assertAlmostEqual(rb.HTTP_EMBED_TIMEOUT_SEC, 4.5, places=3)

        # 1) 800-node cross-dept zero-lexical colloquial query full direct scan (NO threshold monkeypatch)
        ws_hub = self._make_ws("direct800_hub")
        ws_remote = self._make_ws("direct800_remote")
        rb.bind_federation(ws_hub, "fed-direct-scan-800", dept_id="dept_hub", role="hub")
        rb.bind_federation(ws_remote, "fed-direct-scan-800", dept_id="dept_remote", role="spoke")
        sc_hub = rb.resolve_right_brain_scope(ws_hub)
        sc_rem = rb.resolve_right_brain_scope(ws_remote)
        self.assertEqual(sc_hub["db_path"], sc_rem["db_path"])
        fed_db = sc_hub["db_path"]

        base_ts = time.time()
        query_intent = "最近手头那几个待办事项怎么收尾推进"
        target_title = "冷链温控阈值校准规范"
        target_summary = "储运仓低温巡检须维持零下十八摄氏度并双轨留痕复核。"
        # Confirm strictly zero lexical token overlap between colloquial query and remote target
        q_toks = set(rb.tokenize_right_brain(query_intent))
        t_toks = set(rb.tokenize_right_brain(f"{target_title}\n{target_summary}"))
        self.assertEqual(q_toks & t_toks, set())

        # Bulk-insert 799 newer noise nodes across dept_hub & dept_other in one transaction
        noise_blob_a, noise_dim, _ = rb.pack_embedding([0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        noise_blob_b, _, _ = rb.pack_embedding([0.05, 0.0, 0.998, 0.0, 0.0, 0.0, 0.0, 0.0])
        noise_rows = []
        for i in range(799):
            is_hub_row = i < 500
            d_id = "dept_hub" if is_hub_row else "dept_other"
            w_key = sc_hub["workspace_key"] if is_hub_row else "ws-other"
            title = f"季度常规巡检记录 #{i}"
            summary = f"园区例行值班与物资领用登记编号 {i}。"
            toks_json = json.dumps(rb.tokenize_right_brain(f"{title}\n{summary}"), ensure_ascii=False)
            ts_i = base_ts - 60 - i * 10
            noise_rows.append(
                (
                    "episodic",
                    d_id,
                    w_key,
                    "conv-800",
                    title,
                    summary,
                    "[]",
                    "[]",
                    toks_json,
                    f"d800-noise-{i}",
                    noise_blob_a if (i % 2 == 0) else noise_blob_b,
                    "custom:mock-v1",
                    noise_dim,
                    0,
                    ts_i,
                    ts_i,
                )
            )
        with rb._open_db(fed_db) as conn:
            conn.executemany(
                """
                INSERT INTO memory_nodes (
                    node_kind, dept_id, workspace_key, conversation_id,
                    title, summary, tags_json, anchors_json, tokens_json,
                    dedup_hash, embed_vec, embed_model, embed_dim, embed_pending,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                noise_rows,
            )

        # Insert 1 older cross-dept semantic card with cosine similarity = 1.0 (total = 800)
        remote_sem_id = self._insert_node(
            fed_db,
            workspace_key=sc_rem["workspace_key"],
            dept_id="dept_remote",
            node_kind="semantic",
            title=target_title,
            summary=target_summary,
            vec=[1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            ts=base_ts - 86400 * 30,
            dedup_suffix="remote-sem-target",
        )

        adapter_q = rb.EmbeddingAdapter(
            custom_embed_fn=lambda _t: [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            custom_model_name="mock-v1",
        )
        res_800 = rb.recall_right_brain(
            ws_hub,
            intent=query_intent,
            adapter=adapter_q,
            max_tokens=2000,
            top_k=5,
        )
        self.assertFalse(res_800["vector_prefilter_applied"])
        self.assertEqual(res_800["vector_candidates_total"], 800)
        self.assertEqual(res_800["vector_candidates_scored"], 800)
        self.assertGreaterEqual(len(res_800["hits"]), 1)
        self.assertEqual(res_800["hits"][0]["id"], remote_sem_id)
        self.assertEqual(res_800["hits"][0]["dept_id"], "dept_remote")
        self.assertEqual(res_800["hits"][0]["node_kind"], "semantic")

        # 2) Verify `_batch_dot_blobs_with_query`: NumPy vs `_np = None` pure-Python fallback (<1e-5)
        #    plus malformed-length BLOB safety & empty-BLOB skip.
        _, q_dim8, q_u8 = rb.pack_embedding([0.31, -0.52, 0.77, 0.14, -0.29, 0.63, -0.41, 0.22])
        raw_vecs = [
            [0.31, -0.52, 0.77, 0.14, -0.29, 0.63, -0.41, 0.22],
            [-0.45, 0.81, 0.12, -0.33, 0.56, -0.19, 0.44, 0.28],
            [0.92, 0.11, -0.24, 0.35, 0.08, -0.61, 0.17, -0.05],
            [0.05, -0.15, 0.25, -0.35, 0.45, -0.55, 0.65, -0.75],
            [0.64, 0.23, -0.48, 0.19, 0.71, 0.09, -0.33, 0.42],
        ]
        batch_pairs = []
        ref_scores = {}
        for idx, rv in enumerate(raw_vecs, start=101):
            c_blob, _, c_unit = rb.pack_embedding(rv)
            batch_pairs.append((idx, c_blob))
            ref_scores[idx] = rb.dot_cosine_similarity(q_u8, c_unit)
        # Malformed BLOB length -> must not crash and must return 0.0
        batch_pairs.append((998, b"\x01\x02\x03"))
        ref_scores[998] = 0.0
        # Empty BLOB -> skipped
        batch_pairs.append((999, b""))

        q_np8 = rb._np.asarray(q_u8, dtype="<f4") if rb._np is not None else None
        scores_np = rb._batch_dot_blobs_with_query(batch_pairs, q_u8, q_dim8, q_np=q_np8)
        scores_np_auto = rb._batch_dot_blobs_with_query(batch_pairs, q_u8, q_dim8, q_np=None)
        with mock.patch.object(rb, "_np", None):
            scores_py = rb._batch_dot_blobs_with_query(batch_pairs, q_u8, q_dim8, q_np=None)

        self.assertEqual(set(scores_np.keys()), set(ref_scores.keys()))
        self.assertEqual(set(scores_np_auto.keys()), set(ref_scores.keys()))
        self.assertEqual(set(scores_py.keys()), set(ref_scores.keys()))
        self.assertNotIn(999, scores_np)
        self.assertEqual(scores_np[998], 0.0)
        self.assertEqual(scores_py[998], 0.0)
        for rid, ref_val in ref_scores.items():
            self.assertLess(abs(scores_np[rid] - scores_py[rid]), 1e-5)
            self.assertLess(abs(scores_np_auto[rid] - scores_py[rid]), 1e-5)
            self.assertLess(abs(scores_np[rid] - ref_val), 1e-5)

        # 3) Ultra-scale fallback (> VECTOR_PREFILTER_THRESHOLD): remote `is_semantic` must beat
        #    same-department newer `episodic` fillers for anchor slots
        ws_u_hub = self._make_ws("ultra_hub")
        ws_u_rem = self._make_ws("ultra_remote")
        rb.bind_federation(ws_u_hub, "fed-ultra-anchor", dept_id="dept_hub", role="hub")
        rb.bind_federation(ws_u_rem, "fed-ultra-anchor", dept_id="dept_remote", role="spoke")
        sc_uh = rb.resolve_right_brain_scope(ws_u_hub)
        sc_ur = rb.resolve_right_brain_scope(ws_u_rem)
        u_db = sc_uh["db_path"]

        # 15 brand-new same-dept (`dept_aff=1`, `is_semantic=0`) episodic fillers
        for i in range(15):
            self._insert_node(
                u_db,
                workspace_key=sc_uh["workspace_key"],
                dept_id="dept_hub",
                node_kind="episodic",
                title=f"本部常规流水 #{i}",
                summary=f"常规排班登记明细 {i}。",
                vec=[0.0, 1.0, 0.0, 0.0],
                ts=base_ts - i,
                dedup_suffix=f"uh-ep-{i}",
            )

        # 1 older remote-dept (`dept_aff=0`, `is_semantic=1`) zero-lexical semantic card
        ultra_remote_sem = self._insert_node(
            u_db,
            workspace_key=sc_ur["workspace_key"],
            dept_id="dept_remote",
            node_kind="semantic",
            title=target_title,
            summary=target_summary,
            vec=[1.0, 0.0, 0.0, 0.0],
            ts=base_ts - 86400 * 15,
            dedup_suffix="ur-sem",
        )
        adapter_u4 = rb.EmbeddingAdapter(
            custom_embed_fn=lambda _t: [1.0, 0.0, 0.0, 0.0],
            custom_model_name="mock-v1",
        )
        with mock.patch.object(rb, "VECTOR_PREFILTER_THRESHOLD", 10), \
             mock.patch.object(rb, "VECTOR_RERANK_TOP_K", 4), \
             mock.patch.object(rb, "VECTOR_RERANK_LEX_SLOTS", 2), \
             mock.patch.object(rb, "VECTOR_RERANK_ANCHOR_SLOTS", 2):
            res_ultra = rb.recall_right_brain(
                ws_u_hub,
                intent=query_intent,
                adapter=adapter_u4,
                max_tokens=2000,
                top_k=5,
            )

        self.assertTrue(res_ultra["vector_prefilter_applied"])
        self.assertEqual(res_ultra["vector_candidates_total"], 16)
        self.assertEqual(res_ultra["vector_candidates_scored"], 4)
        self.assertGreaterEqual(len(res_ultra["hits"]), 1)
        self.assertEqual(res_ultra["hits"][0]["id"], ultra_remote_sem)


class TestOllamaKeepAliveProbeAnd2560DimReembed(RightBrainEnvTestCase):
    """Rule 28: Ollama keep_alive residency, cold-load timeouts, loopback TCP probe & 768->2560 re-embed."""

    @staticmethod
    def _make_mock_response(payload: dict) -> mock.MagicMock:
        cm = mock.MagicMock()
        cm.__enter__.return_value.read.return_value = json.dumps(payload).encode("utf-8")
        return cm

    @staticmethod
    def _make_basis_vec(dim: int, active_index: int) -> list:
        vec = [0.0] * dim
        vec[active_index % dim] = 1.0
        return vec

    def test_ollama_keep_alive_defaults_overrides_timeouts_and_cli_status(self) -> None:
        ws = self._make_ws("ollama_cfg_ws")
        # Rule 27 / Rule 28 timeout constants invariants
        self.assertEqual(rb.HTTP_EMBED_TIMEOUT_SEC, 4.5)
        self.assertEqual(rb.DEFAULT_OLLAMA_KEEP_ALIVE, "3m")
        self.assertEqual(rb.OLLAMA_EMBED_TIMEOUT_SEC, 15.0)
        self.assertEqual(rb.OLLAMA_EMBED_BATCH_TIMEOUT_SEC, 120.0)
        self.assertEqual(rb.OLLAMA_CONNECT_PROBE_TIMEOUT_SEC, 0.35)

        # 1) Default keep_alive="3m" when provider=="ollama" without explicit keep_alive
        rb.save_right_brain_config(provider="ollama", model="qwen3-embedding:4b")
        adapter_default = rb.EmbeddingAdapter()
        self.assertEqual(adapter_default.provider, "ollama")
        self.assertEqual(adapter_default.keep_alive, "3m")

        recorded = []

        def fake_urlopen(req, timeout=None):
            body = json.loads(req.data.decode("utf-8"))
            recorded.append((req.full_url, body, timeout))
            inp = body["input"]
            if isinstance(inp, list):
                return self._make_mock_response(
                    {"embeddings": [[1.0, 0.0, 0.0, 0.0] for _ in inp]}
                )
            return self._make_mock_response({"embeddings": [[1.0, 0.0, 0.0, 0.0]]})

        with mock.patch.object(rb, "_probe_local_tcp_reachable", return_value=True), \
             mock.patch.object(rb._LOOPBACK_NO_PROXY_OPENER, "open", side_effect=fake_urlopen):
            single_out = adapter_default.embed_text("single query probe", allow_remote=True)
            batch_out = adapter_default.embed_texts_batch(["item-1", "item-2"], allow_remote=True)

        self.assertEqual(single_out[2], 4)
        self.assertEqual(len(batch_out), 2)
        self.assertEqual(len(recorded), 2)
        # Single embed_text -> keep_alive="3m", timeout=15.0
        self.assertTrue(recorded[0][0].endswith("/api/embed"))
        self.assertEqual(recorded[0][1]["keep_alive"], "3m")
        self.assertEqual(recorded[0][2], rb.OLLAMA_EMBED_TIMEOUT_SEC)
        # Batch embed_texts_batch -> keep_alive="3m", timeout=120.0
        self.assertTrue(recorded[1][0].endswith("/api/embed"))
        self.assertEqual(recorded[1][1]["keep_alive"], "3m")
        self.assertEqual(recorded[1][2], rb.OLLAMA_EMBED_BATCH_TIMEOUT_SEC)

        # Verify status dict includes keep_alive="3m"
        st_default = rb.get_right_brain_status(ws, adapter=adapter_default)
        self.assertEqual(st_default["embedding"]["active_provider"], "ollama")
        self.assertEqual(st_default["embedding"]["keep_alive"], "3m")

        # 2) CLI `config --keep-alive 5m` and `status` text output
        script_path = os.path.join(TOOLS_DIR, "right_brain.py")
        env = dict(os.environ)
        proc_5m = subprocess.run(
            [
                sys.executable,
                script_path,
                "config",
                "--provider",
                "ollama",
                "--model",
                "qwen3-embedding:4b",
                "--keep-alive",
                "5m",
                "--json",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            env=env,
        )
        self.assertEqual(proc_5m.returncode, 0, msg=proc_5m.stderr)
        cfg_5m = json.loads(proc_5m.stdout)
        self.assertEqual(cfg_5m["keep_alive"], "5m")

        # Updating another field with keep_alive=None must preserve "5m"
        rb.save_right_brain_config(model="qwen3-embedding:4b")
        self.assertEqual(rb.load_right_brain_config()["keep_alive"], "5m")

        proc_status_5m = subprocess.run(
            [sys.executable, script_path, "status", "--root", ws],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            env=env,
        )
        self.assertEqual(proc_status_5m.returncode, 0, msg=proc_status_5m.stderr)
        self.assertIn("keep_alive=5m", proc_status_5m.stdout)

        # 3) CLI `config --keep-alive 0` (must NOT be misread as falsy!)
        proc_0 = subprocess.run(
            [
                sys.executable,
                script_path,
                "config",
                "--keep-alive",
                "0",
                "--json",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            env=env,
        )
        self.assertEqual(proc_0.returncode, 0, msg=proc_0.stderr)
        cfg_0 = json.loads(proc_0.stdout)
        self.assertEqual(cfg_0["keep_alive"], "0")

        recorded.clear()
        adapter_zero = rb.EmbeddingAdapter()
        self.assertEqual(adapter_zero.keep_alive, "0")
        with mock.patch.object(rb, "_probe_local_tcp_reachable", return_value=True), \
             mock.patch.object(rb._LOOPBACK_NO_PROXY_OPENER, "open", side_effect=fake_urlopen):
            adapter_zero.embed_text("unload immediately check", allow_remote=True)
            adapter_zero.embed_texts_batch(["unload-a", "unload-b"], allow_remote=True)
        self.assertEqual(len(recorded), 2)
        self.assertEqual(recorded[0][1]["keep_alive"], "0")
        self.assertEqual(recorded[1][1]["keep_alive"], "0")

        proc_status_0 = subprocess.run(
            [sys.executable, script_path, "status", "--root", ws],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            env=env,
        )
        self.assertEqual(proc_status_0.returncode, 0, msg=proc_status_0.stderr)
        self.assertIn("keep_alive=0", proc_status_0.stdout)

    def test_ollama_offline_local_probe_short_circuits_under_500ms_without_urlopen(self) -> None:
        # Allocate a guaranteed-unused ephemeral port and close it immediately
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 0))
        unused_port = sock.getsockname()[1]
        sock.close()

        # Non-loopback host must bypass local probe and return True immediately
        self.assertTrue(rb._probe_local_tcp_reachable("http://192.0.2.10:11434"))

        # Listening local socket must return True quickly
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            srv.bind(("127.0.0.1", 0))
            srv.listen(5)
            live_port = srv.getsockname()[1]
            self.assertTrue(rb._probe_local_tcp_reachable(f"http://127.0.0.1:{live_port}"))
            self.assertTrue(rb._probe_local_tcp_reachable(f"http://localhost:{live_port}"))
        finally:
            srv.close()

        # Offline unlistening port: test BOTH 127.0.0.1 and localhost (Windows dual-stack guard)
        for host in ("127.0.0.1", "localhost"):
            adapter = rb.EmbeddingAdapter(
                config={
                    "provider": "ollama",
                    "model": "qwen3-embedding:4b",
                    "base_url": f"http://{host}:{unused_port}",
                }
            )
            with mock.patch("urllib.request.urlopen") as mock_urlopen, \
                 mock.patch.object(rb._LOOPBACK_NO_PROXY_OPENER, "open") as mock_loopback_open:
                t0 = time.monotonic()
                res_single = adapter.embed_text("offline single probe", allow_remote=True)
                dt_single = time.monotonic() - t0

                self.assertEqual(res_single, (None, "", 0, 1, None))
                self.assertLess(
                    dt_single,
                    0.5,
                    msg=f"embed_text probe on {host}:{unused_port} took {dt_single:.3f}s (>= 0.5s)",
                )
                self.assertEqual(mock_urlopen.call_count, 0)
                self.assertEqual(mock_loopback_open.call_count, 0)

                t1 = time.monotonic()
                res_batch = adapter.embed_texts_batch(
                    ["offline batch 1", "", "offline batch 2", "offline batch 3"],
                    allow_remote=True,
                )
                dt_batch = time.monotonic() - t1

                self.assertEqual(
                    res_batch,
                    [
                        (None, "", 0, 1, None),
                        (None, "", 0, 0, None),
                        (None, "", 0, 1, None),
                        (None, "", 0, 1, None),
                    ],
                )
                self.assertLess(
                    dt_batch,
                    0.5,
                    msg=f"embed_texts_batch probe on {host}:{unused_port} took {dt_batch:.3f}s (>= 0.5s)",
                )
                self.assertEqual(mock_urlopen.call_count, 0)
                self.assertEqual(mock_loopback_open.call_count, 0)

    def test_cross_model_reembed_gemini_768_to_ollama_2560_and_recall_precision(self) -> None:
        ws = self._make_ws("reembed_768_to_2560_ws")
        self._write_file(
            ws,
            "docs/ops_handbook.md",
            "# Operations Handbook\n\n## Cache Retention Policy\nNightly artifact cleanup rotates temporary cache files every 24 hours.\n",
        )

        # Phase 1: Seed DB with Gemini 768-dim vectors (`gemini:gemini-embedding-001`)
        rb.save_right_brain_config(
            provider="gemini",
            api_key="AIza-mock-reembed-key",
            model="gemini-embedding-001",
        )

        def fake_gemini_urlopen(req, timeout=None):
            body = json.loads(req.data.decode("utf-8"))
            if "requests" in body:
                vecs = [
                    {"values": self._make_basis_vec(768, 10 + i)}
                    for i in range(len(body["requests"]))
                ]
                return self._make_mock_response({"embeddings": vecs})
            return self._make_mock_response({"embedding": {"values": self._make_basis_vec(768, 5)}})

        with mock.patch("urllib.request.urlopen", side_effect=fake_gemini_urlopen):
            rb.index_documents(ws, force=True, allow_remote_embed=True)
            target_res = rb.memorize_node(
                ws,
                title="季度冷备归档密钥轮换协议",
                summary="离线签名凭据每九十天由双人审批完成轮换并登记审计编号。",
                tags=["security", "rotation"],
                allow_remote_embed=True,
            )
            distractor_1 = rb.memorize_node(
                ws,
                title="常规巡检工单排班明细",
                summary="每周二上午例行检查机房温湿度仪表并汇总台账。",
                tags=["ops", "routine"],
                allow_remote_embed=True,
            )
            distractor_2 = rb.memorize_node(
                ws,
                title="静态资源压缩构建流水线",
                summary="前端打包产物启用增量哈希缓存以缩短编译耗时。",
                tags=["build", "cache"],
                allow_remote_embed=True,
            )

        target_id = int(target_res["node_id"])
        self.assertGreater(target_id, 0)
        self.assertNotEqual(target_id, int(distractor_1["node_id"]))
        self.assertNotEqual(target_id, int(distractor_2["node_id"]))

        db_path = rb.resolve_right_brain_scope(ws)["db_path"]
        with rb._open_db(db_path) as conn:
            old_nodes = conn.execute(
                "SELECT embed_model, embed_dim, embed_pending FROM memory_nodes WHERE superseded_by IS NULL"
            ).fetchall()
            old_secs = conn.execute(
                "SELECT embed_model, embed_dim, embed_pending FROM doc_sections"
            ).fetchall()
        self.assertEqual(len(old_nodes), 3)
        self.assertGreaterEqual(len(old_secs), 1)
        for row in list(old_nodes) + list(old_secs):
            self.assertEqual(row["embed_model"], "gemini:gemini-embedding-001")
            self.assertEqual(int(row["embed_dim"]), 768)
            self.assertEqual(int(row["embed_pending"]), 0)

        # Phase 2: Switch config to Ollama `qwen3-embedding:4b` (2560-dim) and run backfill
        rb.save_right_brain_config(
            provider="ollama",
            model="qwen3-embedding:4b",
            keep_alive="3m",
        )
        query_intent = "cold vault credential renewal schedule"
        ollama_calls = []

        def _vec_2560_for_text(text: str) -> list:
            if ("密钥轮换" in text) or ("cold vault credential" in text):
                return self._make_basis_vec(2560, 1777)
            if "巡检工单" in text:
                return self._make_basis_vec(2560, 401)
            if "压缩构建" in text:
                return self._make_basis_vec(2560, 809)
            return self._make_basis_vec(2560, 1203)

        def fake_ollama_urlopen(req, timeout=None):
            body = json.loads(req.data.decode("utf-8"))
            ollama_calls.append((req.full_url, body, timeout))
            self.assertEqual(body.get("model"), "qwen3-embedding:4b")
            self.assertEqual(body.get("keep_alive"), "3m")
            inp = body["input"]
            if isinstance(inp, list):
                self.assertEqual(timeout, rb.OLLAMA_EMBED_BATCH_TIMEOUT_SEC)
                return self._make_mock_response({"embeddings": [_vec_2560_for_text(t) for t in inp]})
            self.assertEqual(timeout, rb.OLLAMA_EMBED_TIMEOUT_SEC)
            return self._make_mock_response({"embeddings": [_vec_2560_for_text(inp)]})

        with mock.patch.object(rb, "_probe_local_tcp_reachable", return_value=True), \
             mock.patch.object(rb._LOOPBACK_NO_PROXY_OPENER, "open", side_effect=fake_ollama_urlopen):
            bf = rb.backfill_embeddings(ws, limit=500)

        self.assertEqual(bf["active_provider"], "ollama")
        self.assertEqual(bf["model_tag"], "ollama:qwen3-embedding:4b")
        self.assertEqual(bf["updated_nodes"], 3)
        self.assertEqual(bf["updated_sections"], len(old_secs))
        self.assertEqual(bf["remaining_pending"], 0)
        self.assertGreaterEqual(len(ollama_calls), 2)

        # Verify SQLite rows are 100% migrated to 2560-dim (`ollama:qwen3-embedding:4b`)
        with rb._open_db(db_path) as conn:
            new_nodes = conn.execute(
                "SELECT id, embed_vec, embed_model, embed_dim, embed_pending FROM memory_nodes WHERE superseded_by IS NULL"
            ).fetchall()
            new_secs = conn.execute(
                "SELECT id, embed_vec, embed_model, embed_dim, embed_pending FROM doc_sections"
            ).fetchall()
        for row in list(new_nodes) + list(new_secs):
            self.assertEqual(row["embed_model"], "ollama:qwen3-embedding:4b")
            self.assertEqual(int(row["embed_dim"]), 2560)
            self.assertEqual(int(row["embed_pending"]), 0)
            self.assertEqual(len(bytes(row["embed_vec"])), 2560 * 4)

        # Phase 3: Verify `_batch_dot_blobs_with_query` at 2560-dim (NumPy vs pure-Python fallback)
        _, q_dim, q_unit = rb.pack_embedding(_vec_2560_for_text(query_intent))
        self.assertEqual(q_dim, 2560)
        blob_pairs = [(int(r["id"]), bytes(r["embed_vec"])) for r in new_nodes]
        q_np = rb._np.asarray(q_unit, dtype="<f4") if rb._np is not None else None
        dot_np = rb._batch_dot_blobs_with_query(blob_pairs, q_unit, 2560, q_np=q_np)
        with mock.patch.object(rb, "_np", None):
            dot_py = rb._batch_dot_blobs_with_query(blob_pairs, q_unit, 2560, q_np=None)
        self.assertAlmostEqual(dot_np[target_id], 1.0, places=5)
        self.assertAlmostEqual(dot_py[target_id], 1.0, places=5)
        for rid, score in dot_np.items():
            self.assertLess(abs(score - dot_py[rid]), 1e-5)
            if rid != target_id:
                self.assertAlmostEqual(score, 0.0, places=5)

        # Phase 4: Verify `recall_right_brain` hits exact zero-lexical semantic node via 2560-dim full scan
        ollama_calls.clear()
        with mock.patch.object(rb, "_probe_local_tcp_reachable", return_value=True), \
             mock.patch.object(rb._LOOPBACK_NO_PROXY_OPENER, "open", side_effect=fake_ollama_urlopen):
            rec = rb.recall_right_brain(
                ws,
                intent=query_intent,
                max_tokens=2000,
                top_k=5,
                allow_remote_embed=True,
            )

        self.assertEqual(len(ollama_calls), 1)
        self.assertEqual(ollama_calls[0][1]["keep_alive"], "3m")
        self.assertEqual(ollama_calls[0][2], rb.OLLAMA_EMBED_TIMEOUT_SEC)
        self.assertFalse(rec["vector_prefilter_applied"])
        self.assertGreaterEqual(len(rec["hits"]), 1)
        self.assertEqual(rec["hits"][0]["id"], target_id)


class TestLoopbackNoProxyBypass(RightBrainEnvTestCase):
    """Rule 29: Loopback HTTP(S) endpoints must bypass system/env proxies directly."""

    @staticmethod
    def _make_mock_response(payload: dict) -> mock.MagicMock:
        cm = mock.MagicMock()
        cm.__enter__.return_value.read.return_value = json.dumps(payload).encode("utf-8")
        return cm

    def test_is_loopback_http_url_detection(self) -> None:
        self.assertEqual(rb._LOOPBACK_HOSTS, frozenset({"127.0.0.1", "localhost", "::1"}))

        loopback_urls = [
            "http://127.0.0.1:11434/api/embed",
            "https://127.0.0.1/v1/embeddings",
            "http://localhost:11434/api/embed",
            "http://LOCALHOST:11434/api/embed",
            "HTTP://LocalHost/api/embed",
            "http://[::1]:11434/api/embed",
            "https://[::1]/api/embed",
        ]
        for url in loopback_urls:
            self.assertTrue(rb._is_loopback_http_url(url), msg=f"Expected loopback True for {url!r}")

        non_loopback_urls = [
            "https://api.example.com/v1/embeddings",
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent",
            "http://192.168.10.25:11434/api/embed",
            "http://10.0.0.8:11434/api/embed",
            "",
            "   ",
            "not-a-url",
            "127.0.0.1:11434",
            "ftp://127.0.0.1/api/embed",
            "http://[invalid-ipv6",
            None,
        ]
        for url in non_loopback_urls:
            self.assertFalse(rb._is_loopback_http_url(url), msg=f"Expected loopback False for {url!r}")

    def test_loopback_bypasses_dead_proxy_env_for_real_local_http_server(self) -> None:
        received = []

        class _EmbedHandler(http.server.BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(length).decode("utf-8")
                body = json.loads(raw_body)
                received.append((self.path, body))
                inp = body.get("input")
                if isinstance(inp, list):
                    vecs = [
                        [1.0, 0.0, 0.0, 0.0] if (idx % 2 == 0) else [0.0, 1.0, 0.0, 0.0]
                        for idx, _ in enumerate(inp)
                    ]
                    resp_payload = {"embeddings": vecs}
                else:
                    resp_payload = {"embeddings": [[0.6, 0.8, 0.0, 0.0]]}
                resp_bytes = json.dumps(resp_payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(resp_bytes)))
                self.end_headers()
                self.wfile.write(resp_bytes)

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                return

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _EmbedHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        dead_proxy_env = {
            "HTTP_PROXY": "http://127.0.0.1:1",
            "HTTPS_PROXY": "http://127.0.0.1:1",
            "ALL_PROXY": "http://127.0.0.1:1",
            "http_proxy": "http://127.0.0.1:1",
            "https_proxy": "http://127.0.0.1:1",
            "all_proxy": "http://127.0.0.1:1",
        }
        try:
            with mock.patch.dict(os.environ, dead_proxy_env, clear=False), \
                 mock.patch(
                     "urllib.request.urlopen",
                     side_effect=AssertionError("Loopback request must not call urllib.request.urlopen"),
                 ):
                os.environ.pop("NO_PROXY", None)
                os.environ.pop("no_proxy", None)

                for host in ("127.0.0.1", "localhost"):
                    adapter = rb.EmbeddingAdapter(
                        config={
                            "provider": "ollama",
                            "model": "qwen3-embedding:4b",
                            "base_url": f"http://{host}:{port}",
                        }
                    )
                    res_single = adapter.embed_text(f"dead proxy single check {host}", allow_remote=True)
                    self.assertIsNotNone(res_single[0], msg=f"Single embed failed on {host}:{port}")
                    self.assertEqual(res_single[1], "ollama:qwen3-embedding:4b")
                    self.assertEqual(res_single[2], 4)
                    self.assertEqual(res_single[3], 0)
                    self.assertIsNotNone(res_single[4])
                    self.assertAlmostEqual(res_single[4][0], 0.6, places=5)
                    self.assertAlmostEqual(res_single[4][1], 0.8, places=5)

                    res_batch = adapter.embed_texts_batch(
                        [f"batch-alpha-{host}", f"batch-beta-{host}"],
                        allow_remote=True,
                    )
                    self.assertEqual(len(res_batch), 2)
                    self.assertEqual(res_batch[0][2], 4)
                    self.assertEqual(res_batch[0][3], 0)
                    self.assertEqual(res_batch[0][4], (1.0, 0.0, 0.0, 0.0))
                    self.assertEqual(res_batch[1][2], 4)
                    self.assertEqual(res_batch[1][3], 0)
                    self.assertEqual(res_batch[1][4], (0.0, 1.0, 0.0, 0.0))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        self.assertEqual(len(received), 4)
        for path, body in received:
            self.assertEqual(path, "/api/embed")
            self.assertEqual(body.get("model"), "qwen3-embedding:4b")
            self.assertEqual(body.get("keep_alive"), "3m")

    def test_non_loopback_remote_url_uses_standard_urlopen(self) -> None:
        adapter = rb.EmbeddingAdapter(config={"provider": "local_idf"})
        seen_urls = []

        def fake_remote_urlopen(req, timeout=None):
            seen_urls.append((req.full_url, timeout))
            return self._make_mock_response({"data": [{"embedding": [1.0, 0.0]}]})

        with mock.patch.object(
            rb._LOOPBACK_NO_PROXY_OPENER,
            "open",
            side_effect=AssertionError("Remote URL must not use loopback no-proxy opener"),
        ) as mock_loopback_open, mock.patch(
            "urllib.request.urlopen",
            side_effect=fake_remote_urlopen,
        ) as mock_urlopen:
            res_https = adapter._http_post_json(
                "https://api.example.com/v1/embeddings",
                {"Content-Type": "application/json"},
                {"model": "remote-embed-v1", "input": "remote check"},
                timeout=rb.HTTP_EMBED_TIMEOUT_SEC,
            )
            res_lan = adapter._http_post_json(
                "http://192.168.10.25:11434/api/embed",
                {"Content-Type": "application/json"},
                {"model": "remote-embed-v1", "input": "lan check"},
                timeout=rb.OLLAMA_EMBED_TIMEOUT_SEC,
            )

        self.assertEqual(res_https, {"data": [{"embedding": [1.0, 0.0]}]})
        self.assertEqual(res_lan, {"data": [{"embedding": [1.0, 0.0]}]})
        self.assertEqual(mock_loopback_open.call_count, 0)
        self.assertEqual(mock_urlopen.call_count, 2)
        self.assertEqual(
            seen_urls,
            [
                ("https://api.example.com/v1/embeddings", rb.HTTP_EMBED_TIMEOUT_SEC),
                ("http://192.168.10.25:11434/api/embed", rb.OLLAMA_EMBED_TIMEOUT_SEC),
            ],
        )


class TestProviderSanitizationAndLivePing(RightBrainEnvTestCase):
    """Rule 30: Cross-provider residual sanitization & secret-safe live ping diagnostics."""

    def test_auto_mode_google_key_with_ollama_residuals_resolves_to_gemini(self) -> None:
        for google_key in ("AQ.test_google_key_abc123", "AIzaSyTestGoogleKey987654"):
            adapter = rb.EmbeddingAdapter(
                config={
                    "provider": "auto",
                    "api_key": google_key,
                    "base_url": "http://127.0.0.1:11434",
                    "model": "qwen3-embedding:4b",
                }
            )
            self.assertEqual(adapter.provider, "gemini")
            self.assertEqual(adapter.model, rb.DEFAULT_GEMINI_MODEL)
            self.assertEqual(adapter.base_url, rb.DEFAULT_GEMINI_BASE_URL)
            self.assertEqual(adapter.api_key, google_key)

        # `auto` + `sk-*` key + residual :11434 -> sanitized to OpenAI defaults
        openai_adapter = rb.EmbeddingAdapter(
            config={
                "provider": "auto",
                "api_key": "sk-test-openai-key-1234",
                "base_url": "http://127.0.0.1:11434",
                "model": "qwen3-embedding:4b",
            }
        )
        self.assertEqual(openai_adapter.provider, "openai")
        self.assertEqual(openai_adapter.model, rb.DEFAULT_OPENAI_MODEL)
        self.assertEqual(openai_adapter.base_url, rb.DEFAULT_OPENAI_BASE_URL)

        # `auto` + custom OpenAI-compatible gateway remains intact
        gw_adapter = rb.EmbeddingAdapter(
            config={
                "provider": "auto",
                "api_key": "sk-gateway-key-5678",
                "base_url": "https://api.siliconflow.cn/v1",
                "model": "BAAI/bge-m3",
            }
        )
        self.assertEqual(gw_adapter.provider, "openai")
        self.assertEqual(gw_adapter.model, "BAAI/bge-m3")
        self.assertEqual(gw_adapter.base_url, "https://api.siliconflow.cn/v1")

    def test_gemini_mode_sanitizes_foreign_residuals_but_preserves_ephemeral_loopback_port(self) -> None:
        ad_ollama_res = rb.EmbeddingAdapter(
            config={
                "provider": "gemini",
                "api_key": "AIzaSyTestKey111222",
                "base_url": "http://127.0.0.1:11434",
                "model": "qwen3-embedding:4b",
            }
        )
        self.assertEqual(ad_ollama_res.provider, "gemini")
        self.assertEqual(ad_ollama_res.base_url, rb.DEFAULT_GEMINI_BASE_URL)
        self.assertEqual(ad_ollama_res.model, rb.DEFAULT_GEMINI_MODEL)

        ad_cloud_res = rb.EmbeddingAdapter(
            config={
                "provider": "gemini",
                "api_key": "AIzaSyTestKey111222",
                "base_url": "https://api.siliconflow.cn/v1",
                "model": "BAAI/bge-m3",
            }
        )
        self.assertEqual(ad_cloud_res.base_url, rb.DEFAULT_GEMINI_BASE_URL)
        self.assertEqual(ad_cloud_res.model, rb.DEFAULT_GEMINI_MODEL)

        # Ephemeral local mock server port must NOT be intercepted
        ad_mock = rb.EmbeddingAdapter(
            config={
                "provider": "gemini",
                "api_key": "AIzaSyTestKey111222",
                "base_url": "http://127.0.0.1:54321",
                "model": "gemini-embedding-001",
            }
        )
        self.assertEqual(ad_mock.provider, "gemini")
        self.assertEqual(ad_mock.base_url, "http://127.0.0.1:54321")
        self.assertEqual(ad_mock.model, "gemini-embedding-001")

    def test_ollama_and_openai_modes_sanitize_foreign_cloud_residuals(self) -> None:
        ad_ollama = rb.EmbeddingAdapter(
            config={
                "provider": "ollama",
                "base_url": "https://generativelanguage.googleapis.com/v1beta",
                "model": "gemini-embedding-001",
            }
        )
        self.assertEqual(ad_ollama.provider, "ollama")
        self.assertEqual(ad_ollama.base_url, rb.DEFAULT_OLLAMA_BASE_URL)
        self.assertEqual(ad_ollama.model, rb.DEFAULT_OLLAMA_MODEL)

        ad_openai = rb.EmbeddingAdapter(
            config={
                "provider": "openai",
                "api_key": "sk-test-openai-5555",
                "base_url": "https://generativelanguage.googleapis.com/v1beta",
                "model": "gemini-embedding-001",
            }
        )
        self.assertEqual(ad_openai.provider, "openai")
        self.assertEqual(ad_openai.base_url, rb.DEFAULT_OPENAI_BASE_URL)
        self.assertEqual(ad_openai.model, rb.DEFAULT_OPENAI_MODEL)

    def test_auto_mode_rejects_sk_prefixed_env_gemini_key(self) -> None:
        with mock.patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "sk-third-party-not-google"},
            clear=False,
        ):
            os.environ.pop("TTM_OPENAI_EMBED_KEY", None)
            ad_fallback = rb.EmbeddingAdapter(config={"provider": "auto", "api_key": ""})
            self.assertEqual(ad_fallback.provider, "local_idf")

            os.environ["TTM_OPENAI_EMBED_KEY"] = "sk-real-openai-env-key"
            ad_openai = rb.EmbeddingAdapter(config={"provider": "auto", "api_key": ""})
            self.assertEqual(ad_openai.provider, "openai")
            self.assertEqual(ad_openai.api_key, "sk-real-openai-env-key")

    def test_ping_ollama_offline_port_fails_fast_as_service_unreachable(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            closed_port = s.getsockname()[1]

        adapter = rb.EmbeddingAdapter(
            config={
                "provider": "ollama",
                "base_url": f"http://127.0.0.1:{closed_port}",
                "model": "qwen3-embedding:4b",
            }
        )
        t0 = time.perf_counter()
        res = adapter.ping()
        elapsed = time.perf_counter() - t0

        self.assertFalse(res["ok"])
        self.assertEqual(res["effective_provider"], "ollama")
        self.assertEqual(res["error_kind"], "service_unreachable")
        self.assertEqual(res["http_status"], 0)
        self.assertLess(elapsed, 0.5, msg=f"Offline Ollama ping took too long: {elapsed:.3f}s")

    def test_ping_cloud_auth_error_redaction_and_timeout_classification(self) -> None:
        secret = "AQ.SuperSecretLeakCheck999888"
        adapter = rb.EmbeddingAdapter(
            config={
                "provider": "gemini",
                "api_key": secret,
                "base_url": rb.DEFAULT_GEMINI_BASE_URL,
                "model": "gemini-embedding-001",
            }
        )

        # 1. HTTP 400 API_KEY_INVALID echoing plaintext key -> auth_error & 100% redacted
        err_body = json.dumps(
            {
                "error": {
                    "code": 400,
                    "status": "INVALID_ARGUMENT",
                    "message": f"API_KEY_INVALID: bad key {secret} Bearer {secret}",
                }
            }
        ).encode("utf-8")
        http_400 = urllib.error.HTTPError(
            f"{rb.DEFAULT_GEMINI_BASE_URL}/models/gemini-embedding-001:embedContent?key={secret}",
            400,
            "Bad Request",
            {},
            io.BytesIO(err_body),
        )
        with mock.patch("urllib.request.urlopen", side_effect=http_400):
            res_400 = adapter.ping()
        self.assertFalse(res_400["ok"])
        self.assertEqual(res_400["error_kind"], "auth_error")
        self.assertEqual(res_400["http_status"], 400)
        self.assertNotIn(secret, json.dumps(res_400, ensure_ascii=False))

        # 2. HTTP 404 -> model_not_found; HTTP 429 -> rate_limited
        http_404 = urllib.error.HTTPError(
            f"{rb.DEFAULT_GEMINI_BASE_URL}/models/missing:embedContent",
            404,
            "Not Found",
            {},
            io.BytesIO(b'{"error": {"message": "models/missing is not found"}}'),
        )
        with mock.patch("urllib.request.urlopen", side_effect=http_404):
            res_404 = adapter.ping()
        self.assertEqual(res_404["error_kind"], "model_not_found")
        self.assertEqual(res_404["http_status"], 404)

        http_429 = urllib.error.HTTPError(
            f"{rb.DEFAULT_GEMINI_BASE_URL}/models/gemini-embedding-001:embedContent",
            429,
            "Too Many Requests",
            {},
            io.BytesIO(b'{"error": {"message": "Quota exceeded"}}'),
        )
        with mock.patch("urllib.request.urlopen", side_effect=http_429):
            res_429 = adapter.ping()
        self.assertEqual(res_429["error_kind"], "rate_limited")
        self.assertEqual(res_429["http_status"], 429)

        # 3. Socket timeout -> timeout
        with mock.patch("urllib.request.urlopen", side_effect=socket.timeout("timed out")):
            res_to = adapter.ping()
        self.assertFalse(res_to["ok"])
        self.assertEqual(res_to["error_kind"], "timeout")
        self.assertEqual(res_to["http_status"], 0)

        # 4. Pure local_idf -> local_only
        res_local = rb.EmbeddingAdapter(config={"provider": "local_idf"}).ping()
        self.assertFalse(res_local["ok"])
        self.assertEqual(res_local["effective_provider"], "local_idf")
        self.assertEqual(res_local["error_kind"], "local_only")
        self.assertEqual(res_local["base_url"], "")


if __name__ == "__main__":
    unittest.main()
