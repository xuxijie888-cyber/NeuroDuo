#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cross-Industry 3-Archetype Integration Unit Tests for v3.1.0 Universal Five Pillars.

Covers:
  1. Archetype A (`TestArchetypeANonCodeDocsProject`) — Pure Non-Code Docs / Config Repo (0 code files):
     - Pillar 1: Structured symbol indexing (`section` / `config_key` / `function` / `sql_object`) for
       `.md`, `.json`, `.yaml`, `.toml`, `.sh`, `.ps1`, `.sql`; code-fence `#` immunity (```` ``` ````
       and `~~~`); exclusion of `docs/rules/`, `docs/chat_archive/`, and memory archive ledgers.
     - Markdown section-scoped bidirectional `code_guards` (`--validate`) + HTML comment immunity.
     - Fine-grained `--preflight` lighting up modified Markdown section + 1-hop coupled synapse.

  2. Archetype B (`TestArchetypeBVisualMetricsCollapseSynonymsSeal`) — Visual + Metrics Hybrid Repo:
     - Pillar 3 (`artifact_guards`): `json_metric` nested dot-paths across all 7 operators
       (`eq/ne/lte/lt/gte/gt/in`), `file_check`, zero-dependency PNG/JPEG/WebP header dimensions,
       optional Pillow ROI forbidden zone & `require_non_blank` + graceful no-Pillow fallback,
       `optional_if_missing` vs `--strict-artifacts`, `--preflight` silent check & blocking.
     - Pillar 2A: `record_relay_checkpoint` 5-hop sliding 3-hop window auto-supersede & `embed_pending=0`,
       plus `memorize_node(..., collapse_relays=True)` folding all in-flight dept relays.
     - Pillar 2B: `expand_offline_synonyms` (0 API keys) bilingual bidirectional clusters,
       `PROJECT_NEURONS.json` `keywords <-> anchor_symbols`, `docs/MEMORY_SYNONYMS.json` concept bridge,
       Right Brain `recall_right_brain` + Left Brain `neural_router.neural_wakeup` cross-language recall
       with exact original term strictly outranking `0.55x` damped synonyms.
     - Pillar 4 (`memory_seal` & MCP 7 tools): normal single-card seal (4 memory docs + `ssot_version_files`
       + dual gates + hippocampus refresh + relay collapse), gate-failure 100% byte-for-byte rollback
       (including deleting newly created shard files), 42KB byte wall (`BYTE_WALL_EXCEEDED` vs `--auto-split`),
       and `--dry-run` zero disk mutations.

  3. Archetype C (`TestArchetypeCFederatedBroadcastVsStandalone`) — Star Federation vs Standalone Repo:
     - Pillar 5: Isolated star federation (`hub` + `spoke_alpha` + `spoke_beta`) under temp `TTM_FEDERATION_ROOT`:
       - `hub` `slot="release_policy"` v1 -> v2 auto-supersede (`superseded_by=v2_id`, `embed_pending=0`).
       - `spoke_alpha` unauthorized broadcast hard-rejected across Python API, CLI, and MCP (`BROADCAST_FORBIDDEN`)
         with zero DB mutations.
       - `spoke_alpha` sees top-pinned `hub` broadcast (`<=3` slots, `<=600` UTF-8 bytes) across `recall_right_brain`,
         `neural_wakeup`, and `context_guard_hook.handle_session_start`, NEVER sees `spoke_beta` private nodes/docs
         or `hub` non-broadcast private nodes, and `SessionStart` warmth layer stays strictly own-dept.
     - Standalone non-federated repo: zero broadcast banner, zero federation side effects.
"""

import io
import json
import os
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
from typing import Any, Dict, List, Optional, Tuple
from unittest import mock

TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import context_guard_hook  # noqa: E402
import memory_seal  # noqa: E402
import neural_indexer  # noqa: E402
import neural_mcp_server  # noqa: E402
import neural_router  # noqa: E402
import neuron_audit  # noqa: E402
import right_brain as rb  # noqa: E402


# ---------------------------------------------------------------------------
# Pure-Python Binary Image Fixture Helpers (zero external file fixtures)
# ---------------------------------------------------------------------------


def _make_minimal_png_bytes(width: int, height: int) -> bytes:
    """Create a minimal PNG header payload (magic + IHDR) valid for header probing."""
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    ihdr_chunk = struct.pack(">I", len(ihdr_data)) + b"IHDR" + ihdr_data + b"\x00\x00\x00\x00"
    iend_chunk = struct.pack(">I", 0) + b"IEND" + b"\x00\x00\x00\x00"
    return b"\x89PNG\r\n\x1a\n" + ihdr_chunk + iend_chunk


def _make_minimal_jpeg_bytes(width: int, height: int) -> bytes:
    """Create a minimal JPEG binary with SOI + SOF0 frame header + EOI."""
    # SOF0 marker (0xFFC0), length = 11 (2 len + 1 precision + 2 height + 2 width + 1 comps + 3 comp info)
    sof_body = struct.pack(">BHHBBBB", 8, height, width, 1, 1, 0x11, 0)
    sof_seg = b"\xff\xc0" + struct.pack(">H", len(sof_body) + 2) + sof_body
    return b"\xff\xd8" + sof_seg + b"\xff\xd9"


def _make_minimal_webp_vp8l_bytes(width: int, height: int) -> bytes:
    """Create a minimal WebP VP8L lossless header encoding (width, height)."""
    bits = ((width - 1) & 0x3FFF) | (((height - 1) & 0x3FFF) << 14)
    payload = b"\x2f" + struct.pack("<I", bits) + b"\x00\x00\x00"
    chunk = b"VP8L" + struct.pack("<I", len(payload)) + payload
    riff_size = 4 + len(chunk)
    return b"RIFF" + struct.pack("<I", riff_size) + b"WEBP" + chunk


def _make_minimal_webp_vp8x_bytes(width: int, height: int) -> bytes:
    """Create a minimal WebP VP8X extended header encoding (width, height)."""
    w_bytes = (width - 1).to_bytes(3, "little")
    h_bytes = (height - 1).to_bytes(3, "little")
    payload = b"\x00\x00\x00\x00" + w_bytes + h_bytes
    chunk = b"VP8X" + struct.pack("<I", len(payload)) + payload
    riff_size = 4 + len(chunk)
    return b"RIFF" + struct.pack("<I", riff_size) + b"WEBP" + chunk


def _make_minimal_webp_vp8_bytes(width: int, height: int) -> bytes:
    """Create a minimal WebP VP8 lossy keyframe header encoding (width, height)."""
    # 3-byte frame tag + 3-byte start code 0x9d 0x01 0x2a + 2x little-endian 16-bit dims
    payload = b"\x00\x00\x00\x9d\x01\x2a" + struct.pack("<HH", width & 0x3FFF, height & 0x3FFF)
    chunk = b"VP8 " + struct.pack("<I", len(payload)) + payload
    riff_size = 4 + len(chunk)
    return b"RIFF" + struct.pack("<I", riff_size) + b"WEBP" + chunk


def _make_rgba_png_file(
    path: str,
    width: int,
    height: int,
    *,
    blank: bool = False,
    paint_roi_box: Optional[Tuple[int, int, int, int]] = None,
) -> bool:
    """Write a real RGBA PNG via Pillow if available; returns True if Pillow wrote it."""
    pil_image = neuron_audit._try_import_pil_image()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if pil_image is None:
        with open(path, "wb") as f:
            f.write(_make_minimal_png_bytes(width, height))
        return False

    img = pil_image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    if not blank:
        # Paint non-blank content strictly in lower-right area outside [0, 0, 24, 24]
        for y in range(height // 2, min(height, height // 2 + 12)):
            for x in range(width // 2, min(width, width // 2 + 12)):
                px[x, y] = (40, 120, 220, 255)
    if paint_roi_box is not None:
        x1, y1, x2, y2 = paint_roi_box
        for y in range(max(0, y1), min(height, y2)):
            for x in range(max(0, x1), min(width, x2)):
                px[x, y] = (230, 50, 50, 255)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    with open(path, "wb") as f:
        f.write(buf.getvalue())
    return True


# ---------------------------------------------------------------------------
# Shared Isolated Sandbox Test Base
# ---------------------------------------------------------------------------


class UniversalFivePillarsBase(unittest.TestCase):
    """Physically isolated temporary sandbox with zero host federation or network side effects."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base_dir = self._tmp.name
        self.fed_root = os.path.join(self.base_dir, "isolated_fed_hub")
        self.cfg_path = os.path.join(self.base_dir, "cfg", "right_brain_config.json")
        self._env_patch = mock.patch.dict(
            os.environ,
            {
                "TTM_FEDERATION_ROOT": self.fed_root,
                "TTM_RIGHT_BRAIN_CONFIG": self.cfg_path,
                "GEMINI_API_KEY": "",
                "TTM_OPENAI_EMBED_KEY": "",
                "OPENAI_API_KEY": "",
                "PYTHONIOENCODING": "utf-8",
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

    def _write_text(self, ws: str, rel_path: str, content: str) -> str:
        full = os.path.join(ws, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        return full

    def _write_bytes(self, ws: str, rel_path: str, data: bytes) -> str:
        full = os.path.join(ws, rel_path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
        return full

    def _run_cmd(
        self,
        args: List[str],
        cwd: str,
        timeout: int = 45,
        extra_env: Optional[Dict[str, str]] = None,
    ) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            args,
            cwd=cwd,
            env=env,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=timeout,
        )

    def _init_git_repo(self, ws: str, commit_msg: str = "initial commit") -> None:
        for cmd in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "ci-sandbox@example.test"],
            ["git", "config", "user.name", "CI Sandbox"],
            ["git", "config", "core.autocrlf", "false"],
            ["git", "add", "-A"],
            ["git", "commit", "-q", "-m", commit_msg],
        ):
            proc = self._run_cmd(cmd, cwd=ws, timeout=30)
            self.assertEqual(
                proc.returncode,
                0,
                f"git command failed: {cmd}\nstdout={proc.stdout}\nstderr={proc.stderr}",
            )

    def _build_valid_3tier_docs(
        self,
        ws: str,
        *,
        version: str = "1.0.0",
        rule_count: int = 3,
        extra_rules_pad_bytes: int = 0,
        project_title: str = "Sample Universal Workspace",
    ) -> None:
        """Create a minimal healthy 3-tier memory ledger set that passes `memory_audit --strict-drift`."""
        # 1. PROJECT_HANDOVER.md (v3.0 requires >= 75 lines and <= 340 lines + all 5 core sections)
        handover_lines = [
            f"# {project_title} — 工程交接与神经中枢 (v{version})",
            "",
            f"- **已交付基线**：`v{version}`（Rule 1 ~ Rule {rule_count}，测试沙箱基线）",
            "- **架构定位**：跨行业通用单测沙箱仓库，验证三级记忆与双门禁契约。",
            "",
            "## 一、项目定位与核心技术架构",
            "",
            "本仓库用于隔离验证三级记忆滑动窗口、神经图谱物理守卫与单卡封存引擎：",
            "",
            "| 层级 | 文件 | 职责 |",
            "|---|---|---|",
            "| Tier-1 热中枢 | `PROJECT_HANDOVER.md` | 架构总纲与近期活跃铁律滑动窗口 |",
            "| Tier-1.5 雷达索引 | `docs/RULES_RADAR_INDEX.md` | 全量铁律单行避坑索引与分卷映射 |",
            "| Tier-2/3 冷档案 | `docs/CRITICAL_RULES_ARCHIVE.md` | 铁律详案与 45KB 字节墙分卷库 |",
            "| 演进日志 | `docs/CHANGELOG_ARCHIVE.md` | 版本演进完整档案 |",
            "| 神经图谱 | `docs/PROJECT_NEURONS.json` | 神经元锚点、代码守卫与产出物契约 |",
            "",
            "### 核心目录与边界约定",
            "- `src/`：核心应用模块与关键不变量入口。",
            "- `config/`：版本锚点与运行配置清单。",
            "- `docs/`：神经图谱、冷档案主索引与半纪元分卷目录。",
            "- `.memory_cache/`：本地海马体 SQLite 缓存（已入忽略清单）。",
            "",
            "### 神经域簇不变量导览",
            "- `core_engine`：核心服务主路径与配置校验守卫。",
            "- `release_ops`：单源版本锚点与发版门禁核验。",
            "- `telemetry_hub`：指标采集与产出物健康报告。",
            "",
            f"## 二、{rule_count}大底层工程铁律精炼速查清单",
            "",
            f"当前滑动窗口保留活跃铁律（Rule 1 ~ Rule {rule_count}）：",
            "",
        ]
        for rid in range(1, rule_count + 1):
            handover_lines.append(
                f"- **Rule {rid} (v{version})**：通用工程契约 {rid} — 保持单源锚点与自动化门禁零漂移。"
            )
        handover_lines.extend(
            [
                "",
                "## 三、近期核心版本演进精要",
                "",
                f"- **[v{version}] (2026-01-10)**：建立跨行业沙箱基准与三级记忆防漂移闭环。",
                "",
                "## 四、当前全局状态与下一步推进路线",
                "",
                f"- 当前基线版本：`v{version}`。",
                "- 物理门禁状态：`memory_audit` 与 `neuron_audit` 均处于零错误绿灯。",
                "- 演进检查项：",
                "  1. 维持热中枢 75~340 行精简滑动窗口。",
                "  2. 维持冷档案单文件体积严控在 45KB 字节墙以内。",
                "  3. 变更核心锚点前必须执行前置预检审计。",
                "  4. 封版结单统一使用单卡原子引擎写账并刷新海马体。",
                "  5. 跨会话接力完成后及时消费临时交接单。",
                "  6. 所有配置文件保持纯 UTF-8 与 LF 行尾规范。",
                "  7. 所有自动化子进程显式禁用交互输入并设置超时上限。",
                "  8. 定期复核单源版本号与铁律总数一致性。",
                "  9. 保持测试沙箱与宿主机配置物理隔离。",
                "  10. 持续扩充跨行业原型端到端回归用例。",
                "",
                "## 五、新会话无缝交接引导词",
                "",
                "```text",
                f"请读取 PROJECT_HANDOVER.md 恢复工程上下文（当前基线 v{version}，共 {rule_count} 条核心铁律），",
                "并调用 neural_wakeup 定位本次任务关联的神经元与源码坐标后再开始执行。",
                "```",
                "",
                "### 附注：快速核验清单",
                "- 热档检查：确认行数与字节数处于安全绿区。",
                "- 冷档检查：确认雷达表覆盖 1..N 无断号。",
                "- 图谱检查：确认锚点符号与正负双向守卫均有效。",
                "- 索引检查：确认海马体缓存已随最新文档增量刷新。",
                "- 版本检查：确认单源版本声明文件同步更新。",
                "- 交付检查：确认全部回归单测 100% 通过。",
                "- 回滚检查：确认门禁异常时所有修改可原子回滚。",
                "- 隔离检查：确认测试运行零污染宿主全局目录。",
                "- 符号检查：确认结构化文档与配置章节已纳入海马体索引。",
                "- 同义检查：确认中英离线桥接词表阻尼权重稳定生效。",
                "- 产出检查：确认指标报告与视觉基线守卫自动拦截异常。",
                "- 广播检查：确认联邦置顶广播严格单向且平级零泄露。",
                "- 审计检查：确认双核门禁运行 0 错误 0 警告后方可封版。",
                "- 追踪检查：确认变更记录与雷达索引保持单源同步一致。",
            ]
        )
        self._write_text(ws, "PROJECT_HANDOVER.md", "\n".join(handover_lines) + "\n")

        # 2. docs/RULES_RADAR_INDEX.md
        radar_lines = [
            f"# {project_title} 全量底层铁律单行雷达索引 (v{version} | Rule 1 ~ Rule {rule_count})",
            "",
            "| 编号 | 领域 | 单行高密度避坑雷达 | 详案归档位置 |",
            "|---|---|---|---|",
        ]
        for rid in range(1, rule_count + 1):
            radar_lines.append(
                f"| **Rule {rid}** | `core_engine` | 通用工程契约 {rid} 守卫摘要 (v{version}) | `docs/CRITICAL_RULES_ARCHIVE.md` |"
            )
        self._write_text(ws, "docs/RULES_RADAR_INDEX.md", "\n".join(radar_lines) + "\n")

        # 3. docs/CRITICAL_RULES_ARCHIVE.md
        rules_arc_lines = [
            f"# {project_title} - 底层工程铁律全量详案归档 (Rule 1 ~ Rule {rule_count})",
            "",
            f"> **归档与字节水位红线 (v{version})**：本主档严格受控于 45KB 单次阅读字节墙；逼近 42KB 时切分历史纪元至 `docs/rules/`。",
            "",
            f"- **全量单行雷达总表 (Rule 1 ~ Rule {rule_count})**：详见 [RULES_RADAR_INDEX.md](RULES_RADAR_INDEX.md)",
            f"- **当前活跃纪元 (Rule 1 ~ Rule {rule_count})**：详见下文实时记录",
            "",
        ]
        per_rule_pad = max(0, extra_rules_pad_bytes // max(rule_count, 1))
        for rid in range(1, rule_count + 1):
            rules_arc_lines.append(f"### Rule {rid}：通用工程契约 {rid} (v{version})")
            rules_arc_lines.append(f"- **背景与根因**：保障沙箱项目第 {rid} 项架构边界在演进中零退化。")
            rules_arc_lines.append(f"- **强制落地措施**：通过声明式守卫与门禁自动拦截违规改动。")
            if per_rule_pad > 0:
                chunk_line = f"- 详案验证记录 {rid}: " + ("A" * 160)
                repeat = max(1, per_rule_pad // (len(chunk_line) + 1))
                for _ in range(repeat):
                    rules_arc_lines.append(chunk_line)
            rules_arc_lines.append("")
        self._write_text(ws, "docs/CRITICAL_RULES_ARCHIVE.md", "\n".join(rules_arc_lines))

        # 4. docs/CHANGELOG_ARCHIVE.md
        changelog_lines = [
            f"# {project_title} 版本演进完整档案 (v{version})",
            "",
            f"### [v{version}] (2026-01-10) — 初始化通用基线",
            "- 建立标准三级记忆中枢与神经图谱守卫体系。",
            "- 完成全量初始铁律入库与门禁对齐。",
            "",
        ]
        self._write_text(ws, "docs/CHANGELOG_ARCHIVE.md", "\n".join(changelog_lines))


# ===========================================================================
# Archetype A: Pure Non-Code Docs / Management / Config Repo (0 code files)
# ===========================================================================


class TestArchetypeANonCodeDocsProject(UniversalFivePillarsBase):
    """Archetype A (Pillar 1): Pure non-code docs/management/config repository with 0 code files."""

    def _create_archetype_a_repo(self, name: str = "archetype_a_docs") -> str:
        ws = self._make_ws(name)

        # Business Markdown with #~#### headings + both ``` and ~~~ fences containing fake # headings
        manual_md = "\n".join(
            [
                "# Operations Manual",
                "",
                "Master operating handbook for non-code service operations.",
                "",
                "## Escalation Protocol",
                "",
                "Route tier-1 alerts to the on-call rotation within 5 minutes.",
                "Reference token outside pricing: UNAPPROVED_DISCOUNT is only discussed as an example here.",
                "",
                "### Severity Matrix",
                "",
                "```bash",
                "# Fake Hash Heading Inside Backtick Fence",
                "## Fake Subheading Inside Backtick Fence",
                "echo 'severity check'",
                "```",
                "",
                "~~~yaml",
                "# Fake Heading Inside Tilde Fence",
                "### Fake Level3 Inside Tilde Fence",
                "severity: high",
                "~~~",
                "",
                "Mandatory response threshold after fences: SLA_ACK_MINUTES = 15.",
                "",
                "#### On-Call Handoff",
                "",
                "Log shift summary at 09:00 UTC before rotating responder duties.",
                "",
                "## Pricing & SLA Policy",
                "",
                "<!-- UNAPPROVED_DISCOUNT inside HTML comment must be stripped and ignored -->",
                "Standard enterprise tier requires signed commercial approval.",
                "PUBLIC_RATE_CARD_LOCKED = true",
                "",
            ]
        )
        self._write_text(ws, "playbooks/operations_manual.md", manual_md)

        # JSON config
        self._write_text(
            ws,
            "config/service_limits.json",
            json.dumps(
                {
                    "rate_limits": {"requests_per_minute": 1200, "burst": 200},
                    "retry_policy": {"max_attempts": 3, "backoff_ms": 250},
                    "quotas": {"max_projects": 50},
                },
                indent=2,
            )
            + "\n",
        )

        # YAML config
        self._write_text(
            ws,
            "config/deployment.yaml",
            "\n".join(
                [
                    "environments:",
                    "  staging: us-west",
                    "  production: eu-central",
                    "rollout_window:",
                    "  approval_required: true",
                    "  freeze_hours: 4",
                    "alerts:",
                    "  channel: ops-primary",
                    "",
                ]
            ),
        )

        # TOML config
        self._write_text(
            ws,
            "config/pipeline.toml",
            "\n".join(
                [
                    "[build]",
                    'target = "docs-bundle"',
                    "",
                    "[release]",
                    'channel = "stable"',
                    "",
                    "[observability]",
                    "metrics_enabled = true",
                    "",
                ]
            ),
        )

        # Shell script (.sh)
        self._write_text(
            ws,
            "scripts/backup.sh",
            "\n".join(
                [
                    "#!/usr/bin/env bash",
                    "rotate_snapshots() {",
                    '  echo "rotating snapshots"',
                    "}",
                    "",
                    "function verify_checksum {",
                    '  echo "checksum ok"',
                    "}",
                    "",
                ]
            ),
        )

        # PowerShell script (.ps1)
        self._write_text(
            ws,
            "scripts/audit_env.ps1",
            "\n".join(
                [
                    "function Invoke-EnvAudit {",
                    "  param([string]$Target = 'prod')",
                    "  Write-Output \"Audit $Target\"",
                    "}",
                    "",
                ]
            ),
        )

        # SQL schema (.sql)
        self._write_text(
            ws,
            "schema/warehouse.sql",
            "\n".join(
                [
                    "CREATE TABLE audit_events (",
                    "  event_id INTEGER PRIMARY KEY,",
                    "  actor TEXT NOT NULL",
                    ");",
                    "",
                    "CREATE VIEW active_tenants AS",
                    "SELECT event_id, actor FROM audit_events;",
                    "",
                    "CREATE FUNCTION calc_usage() RETURNS INTEGER AS $$",
                    "SELECT 42;",
                    "$$ LANGUAGE SQL;",
                    "",
                ]
            ),
        )

        # Excluded archives & chat logs (must NEVER enter `code_symbols` table)
        self._write_text(
            ws,
            "docs/rules/rules_001_002.md",
            "# Archived Rules Volume\n\n## Excluded Rule Heading\nBody text.\n",
        )
        self._write_text(
            ws,
            "docs/chat_archive/2026-01-transcript.md",
            "# Chat Archive Session\n\n## Excluded Chat Heading\nTranscript text.\n",
        )
        self._write_text(
            ws,
            "docs/changelogs/v0_9_0.md",
            "# Old Changelog Shard\n\n## Excluded Changelog Heading\nDetails.\n",
        )

        # Standard 3-tier memory docs (memory cold archives & radar must also be excluded from symbols)
        self._build_valid_3tier_docs(ws, version="1.0.0", rule_count=2, project_title="Ops Governance Hub")

        # PROJECT_NEURONS.json with Markdown section & YAML config_key bidirectional guards + 1-hop synapse
        neurons = {
            "version": "v1.0.0",
            "title": "Ops Governance Hub",
            "updated_at": "2026-01-10",
            "neurons": {
                "ops_governance": {
                    "name": "Operations Governance",
                    "description": "Markdown handbook and SLA policy guards",
                    "keywords": ["escalation", "severity", "pricing", "sla"],
                    "source_files": ["playbooks/operations_manual.md"],
                    "anchor_symbols": ["Severity Matrix", "Pricing & SLA Policy"],
                    "synaptic_links": [
                        {
                            "associated_rules": ["Rule 1"],
                            "domain_archetype": "markdown_governance",
                            "invariants": [
                                "Enforce SLA ack threshold after fenced examples and forbid unapproved discounts"
                            ],
                            "code_guards": [
                                {
                                    "file": "playbooks/operations_manual.md",
                                    "scope": "Severity Matrix",
                                    "pattern": "SLA_ACK_MINUTES",
                                    "description": "Positive guard inside Severity Matrix after both code fences",
                                },
                                {
                                    "file": "playbooks/operations_manual.md",
                                    "scope": "Pricing & SLA Policy",
                                    "pattern": "PUBLIC_RATE_CARD_LOCKED",
                                    "forbidden_patterns": ["UNAPPROVED_DISCOUNT"],
                                    "description": "Bidirectional guard on Pricing & SLA Policy section",
                                },
                            ],
                        }
                    ],
                },
                "deploy_config": {
                    "name": "Deployment Configuration",
                    "description": "Rollout window and YAML/JSON/TOML configuration controls",
                    "keywords": ["rollout", "deployment", "limits"],
                    "source_files": [
                        "config/deployment.yaml",
                        "config/service_limits.json",
                        "config/pipeline.toml",
                    ],
                    "anchor_symbols": ["rollout_window", "rate_limits", "release"],
                    "synaptic_links": [
                        {
                            "associated_rules": ["Rule 2"],
                            "domain_archetype": "config_governance",
                            "invariants": ["Rollout window requires explicit approval flag"],
                            "code_guards": [
                                {
                                    "file": "config/deployment.yaml",
                                    "scope": "rollout_window",
                                    "pattern": "approval_required:\\s*true",
                                    "forbidden_patterns": ["skip_approval:\\s*true"],
                                    "description": "YAML config_key scoped rollout guard",
                                }
                            ],
                        }
                    ],
                },
                "data_warehouse": {
                    "name": "Warehouse Schema",
                    "description": "SQL schema and ops backup scripts",
                    "keywords": ["warehouse", "backup", "sql"],
                    "source_files": ["schema/warehouse.sql", "scripts/backup.sh", "scripts/audit_env.ps1"],
                    "anchor_symbols": ["audit_events", "rotate_snapshots", "Invoke-EnvAudit"],
                    "synaptic_links": [
                        {
                            "associated_rules": ["Rule 2"],
                            "domain_archetype": "sql_and_scripts",
                            "invariants": ["Keep audit_events schema primary key intact"],
                            "code_guards": [
                                {
                                    "file": "schema/warehouse.sql",
                                    "scope": "audit_events",
                                    "pattern": "PRIMARY\\s+KEY",
                                    "description": "SQL table primary key guard",
                                }
                            ],
                        }
                    ],
                },
            },
            "synaptic_edges": [
                {
                    "from": "ops_governance",
                    "to": "deploy_config",
                    "weight": 0.9,
                    "shared_contract": "Severity matrix SLA policy coupled with production rollout approval window",
                    "description": "Severity matrix changes impact production rollout window policy",
                }
            ],
        }
        self._write_text(ws, "docs/PROJECT_NEURONS.json", json.dumps(neurons, ensure_ascii=False, indent=2) + "\n")
        self._init_git_repo(ws)
        return ws

    def test_a1_indexer_extracts_structured_symbols_and_excludes_archives(self) -> None:
        ws = self._create_archetype_a_repo("archetype_a_indexer")

        # Sanity check: 0 programming code files in this repo
        for root, dirs, files in os.walk(ws):
            dirs[:] = [d for d in dirs if d not in (".git", ".memory_cache")]
            for fname in files:
                ext = os.path.splitext(fname)[1].lower()
                self.assertNotIn(ext, neural_indexer.INDEXABLE_CODE_EXTS, f"Unexpected code file: {fname}")

        stats = neural_indexer.build_hippocampus_index(ws, force=True, quiet=True)
        self.assertGreater(stats["code_symbols"], 0)
        self.assertGreater(stats["source_files"], 0)

        db_path = os.path.join(ws, ".memory_cache", "hippocampus.db")
        self.assertTrue(os.path.isfile(db_path))

        conn = sqlite3.connect(db_path)
        try:
            rows = conn.execute(
                "SELECT file, symbol, kind, start_line, end_line FROM code_symbols"
            ).fetchall()
        finally:
            conn.close()

        by_kind: Dict[str, set] = {}
        indexed_files = set()
        for fpath, sname, skind, _sline, _eline in rows:
            indexed_files.add(fpath)
            by_kind.setdefault(skind, set()).add(sname)

        # Verify all 4 structured non-code symbol kinds are extracted
        self.assertIn("section", by_kind)
        self.assertIn("config_key", by_kind)
        self.assertIn("function", by_kind)
        self.assertIn("sql_object", by_kind)

        # Markdown headings #~#### present; fake headings inside ``` and ~~~ fences absent
        for expected_heading in (
            "Operations Manual",
            "Escalation Protocol",
            "Severity Matrix",
            "On-Call Handoff",
            "Pricing & SLA Policy",
        ):
            self.assertIn(expected_heading, by_kind["section"])
        for fake_heading in (
            "Fake Hash Heading Inside Backtick Fence",
            "Fake Subheading Inside Backtick Fence",
            "Fake Heading Inside Tilde Fence",
            "Fake Level3 Inside Tilde Fence",
        ):
            self.assertNotIn(fake_heading, by_kind["section"])

        # JSON / YAML / TOML config_key symbols
        for key in ("rate_limits", "retry_policy", "quotas", "environments", "rollout_window", "alerts", "build", "release", "observability"):
            self.assertIn(key, by_kind["config_key"])

        # .sh & .ps1 function symbols
        for fn_name in ("rotate_snapshots", "verify_checksum", "Invoke-EnvAudit"):
            self.assertIn(fn_name, by_kind["function"])

        # .sql object symbols
        for sql_obj in ("audit_events", "active_tenants", "calc_usage"):
            self.assertIn(sql_obj, by_kind["sql_object"])

        # Excluded directories & memory ledgers must have ZERO rows in `code_symbols`
        for fpath in indexed_files:
            self.assertFalse(fpath.startswith("docs/rules/"), f"Excluded dir indexed: {fpath}")
            self.assertFalse(fpath.startswith("docs/chat_archive/"), f"Excluded dir indexed: {fpath}")
            self.assertFalse(fpath.startswith("docs/changelogs/"), f"Excluded dir indexed: {fpath}")
            self.assertNotIn(
                fpath,
                {
                    "docs/RULES_RADAR_INDEX.md",
                    "docs/CRITICAL_RULES_ARCHIVE.md",
                    "docs/CHANGELOG_ARCHIVE.md",
                },
            )

        # O(1) locate_symbols returns exact Markdown section path & line span
        loc_out = neural_router.locate_symbols("Severity Matrix", project_root=ws)
        self.assertIn("playbooks/operations_manual.md", loc_out)
        self.assertIn("Severity Matrix", loc_out)

    def test_a2_markdown_section_scope_bidirectional_guards_and_fence_immunity(self) -> None:
        ws = self._create_archetype_a_repo("archetype_a_guards")
        audit_script = os.path.join(TOOLS_DIR, "neuron_audit.py")

        # Baseline passes:
        # - `SLA_ACK_MINUTES` appears AFTER ``` and ~~~ fake `#` headings inside `Severity Matrix`
        # - `UNAPPROVED_DISCOUNT` in HTML comment & in a sibling section does NOT trigger false positives
        proc_ok = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--validate"],
            cwd=ws,
        )
        self.assertEqual(proc_ok.returncode, 0, f"Baseline validate failed:\n{proc_ok.stdout}\n{proc_ok.stderr}")

        # Negative guard violation: inject forbidden token into `Pricing & SLA Policy` body
        manual_path = os.path.join(ws, "playbooks", "operations_manual.md")
        with open(manual_path, "r", encoding="utf-8") as f:
            orig_manual = f.read()

        violated_neg = orig_manual.replace(
            "PUBLIC_RATE_CARD_LOCKED = true",
            "PUBLIC_RATE_CARD_LOCKED = true\nUNAPPROVED_DISCOUNT = 50%",
        )
        self._write_text(ws, "playbooks/operations_manual.md", violated_neg)
        proc_neg = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--validate"],
            cwd=ws,
        )
        self.assertNotEqual(proc_neg.returncode, 0, "Expected negative section guard to reject UNAPPROVED_DISCOUNT")
        self.assertIn("UNAPPROVED_DISCOUNT", proc_neg.stdout + proc_neg.stderr)

        # Positive guard violation: remove `SLA_ACK_MINUTES` from `Severity Matrix` (after fences)
        violated_pos = orig_manual.replace("SLA_ACK_MINUTES = 15.", "RESPONSE_NOTE = tbd.")
        self._write_text(ws, "playbooks/operations_manual.md", violated_pos)
        proc_pos = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--validate"],
            cwd=ws,
        )
        self.assertNotEqual(proc_pos.returncode, 0, "Expected positive section guard to reject missing SLA_ACK_MINUTES")
        self.assertIn("SLA_ACK_MINUTES", proc_pos.stdout + proc_pos.stderr)

    def test_a3_preflight_lights_up_modified_doc_section_and_1hop_synapse(self) -> None:
        ws = self._create_archetype_a_repo("archetype_a_preflight")
        audit_script = os.path.join(TOOLS_DIR, "neuron_audit.py")

        # Edit ONLY lines inside `### Severity Matrix`
        manual_path = os.path.join(ws, "playbooks", "operations_manual.md")
        with open(manual_path, "r", encoding="utf-8") as f:
            orig_manual = f.read()
        edited = orig_manual.replace(
            "Mandatory response threshold after fences: SLA_ACK_MINUTES = 15.",
            "Mandatory response threshold after fences: SLA_ACK_MINUTES = 10.\nPager retries: 3.",
        )
        self._write_text(ws, "playbooks/operations_manual.md", edited)

        proc = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--preflight"],
            cwd=ws,
        )
        combined = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, f"Preflight failed:\n{combined}")
        self.assertIn("OPS_GOVERNANCE", combined.upper())
        self.assertIn("Severity Matrix", combined)
        # 1-hop coupled synapse `deploy_config` must be illuminated
        self.assertIn("deploy_config", combined)
        # Unrelated neuron `data_warehouse` should not be reported as directly triggered
        self.assertNotIn("【DATA_WAREHOUSE】", combined)


# ===========================================================================
# Archetype B: Visual & Metrics Hybrid Repo + Pillars 2, 3, 4
# ===========================================================================


class TestArchetypeBVisualMetricsCollapseSynonymsSeal(UniversalFivePillarsBase):
    """Archetype B: Pillar 3 (`artifact_guards`), Pillar 2A (relay collapse), Pillar 2B (synonyms), Pillar 4 (`memory_seal`)."""

    def _create_archetype_b_repo(
        self,
        name: str = "archetype_b_visual",
        *,
        version: str = "1.0.0",
        rule_count: int = 3,
        extra_rules_pad_bytes: int = 0,
        artifact_guards: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        ws = self._make_ws(name)
        self._build_valid_3tier_docs(
            ws,
            version=version,
            rule_count=rule_count,
            extra_rules_pad_bytes=extra_rules_pad_bytes,
            project_title="Visual Metrics Studio",
        )
        self._write_text(ws, "config/version.txt", f'VERSION = "{version}"\n')
        self._write_text(
            ws,
            "src/app.py",
            "\n".join(
                [
                    "def flush_telemetry_batch(items):",
                    '    """Flush metrics batch safely with timeout guard."""',
                    "    CANARY_GATE_GUARD = True",
                    "    return len(items) if CANARY_GATE_GUARD else 0",
                    "",
                    "def compute_render_score(frame):",
                    "    return float(frame.get('score', 1.0))",
                    "",
                ]
            ),
        )
        neurons: Dict[str, Any] = {
            "version": f"v{version}",
            "title": "Visual Metrics Studio",
            "updated_at": "2026-01-10",
            "ssot_version_files": [
                {
                    "file": "config/version.txt",
                    "pattern": r'VERSION\s*=\s*"([0-9]+\.[0-9]+\.[0-9]+)"',
                }
            ],
            "neurons": {
                "core_engine": {
                    "name": "Telemetry & Canary Engine",
                    "description": "Batch telemetry flushing and canary gate rollout control",
                    "keywords": ["telemetry", "metrics_pipeline", "canary_gate", "timeout"],
                    "source_files": ["src/app.py"],
                    "anchor_symbols": ["flush_telemetry_batch", "compute_render_score"],
                    "synaptic_links": [
                        {
                            "associated_rules": ["Rule 1"],
                            "domain_archetype": "telemetry_engine",
                            "invariants": ["Keep CANARY_GATE_GUARD enabled inside flush_telemetry_batch"],
                            "code_guards": [
                                {
                                    "file": "src/app.py",
                                    "scope": "flush_telemetry_batch",
                                    "pattern": "CANARY_GATE_GUARD",
                                    "forbidden_patterns": ["BYPASS_CANARY_GATE"],
                                    "description": "Ensure canary gate guard remains active",
                                }
                            ],
                        }
                    ],
                },
                "release_ops": {
                    "name": "Release & Pricing Control",
                    "description": "Version anchors and pricing tier documentation",
                    "keywords": ["pricing", "release", "quota"],
                    "source_files": ["config/version.txt"],
                    "anchor_symbols": [],
                    "synaptic_links": [
                        {
                            "associated_rules": ["Rule 2"],
                            "domain_archetype": "release_anchor",
                            "invariants": ["Keep single-source VERSION declaration in config/version.txt"],
                            "code_guards": [
                                {
                                    "file": "config/version.txt",
                                    "pattern": r'VERSION\s*=\s*"[0-9]+\.[0-9]+\.[0-9]+"',
                                    "description": "SSoT version declaration present",
                                }
                            ],
                        }
                    ],
                },
            },
            "synaptic_edges": [],
        }
        if artifact_guards is not None:
            neurons["artifact_guards"] = artifact_guards

        self._write_text(ws, "docs/PROJECT_NEURONS.json", json.dumps(neurons, ensure_ascii=False, indent=2) + "\n")
        self._init_git_repo(ws)
        return ws

    def test_b1_pillar3_json_metric_all_operators_file_check_strict_and_preflight(self) -> None:
        guards = [
            {
                "rule": "Rule 1",
                "description": "Nested JSON metric checks covering all 7 operators",
                "kind": "json_metric",
                "path": "{project_root}/reports/eval_summary.json",
                "optional_if_missing": False,
                "checks": {
                    "metrics.error_pixels": {"eq": 0},
                    "metrics.status": {"ne": "broken"},
                    "bundle.gzip_kb": {"lte": 250},
                    "metrics.latency_ms": {"lt": 200.0},
                    "metrics.f1_score": {"gte": 0.90},
                    "metrics.throughput": {"gt": 100},
                    "metrics.channel": {"in": ["stable", "rc"]},
                },
            },
            {
                "rule": "Rule 2",
                "description": "Artifact file size bounds",
                "kind": "file_check",
                "path": "reports/bundle.bin",
                "optional_if_missing": False,
                "min_bytes": 16,
                "max_bytes": 128,
            },
            {
                "rule": "Rule 3",
                "description": "Optional benchmark report (skipped unless --strict-artifacts)",
                "kind": "json_metric",
                "path": "reports/optional_bench.json",
                "optional_if_missing": True,
                "checks": {"bench.score": {"gte": 95}},
            },
        ]
        ws = self._create_archetype_b_repo("archetype_b_metrics", artifact_guards=guards)

        good_report = {
            "metrics": {
                "error_pixels": 0,
                "status": "green",
                "latency_ms": 145.5,
                "f1_score": 0.93,
                "throughput": 125,
                "channel": "stable",
            },
            "bundle": {"gzip_kb": 210},
        }
        self._write_text(ws, "reports/eval_summary.json", json.dumps(good_report, indent=2) + "\n")
        self._write_bytes(ws, "reports/bundle.bin", b"X" * 64)

        with open(os.path.join(ws, "docs", "PROJECT_NEURONS.json"), "r", encoding="utf-8") as f:
            ndata = json.load(f)

        # Schema validation passes
        errs, _warns, _ = neuron_audit.validate_graph(ws, ndata, quiet=True, exit_on_error=False)
        self.assertEqual(errs, [], f"Schema errors: {errs}")

        # Standard mode: optional missing artifact is skipped, existing guards pass
        rep_std = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=False, quiet=True)
        self.assertEqual(rep_std["failed"], 0)
        self.assertEqual(rep_std["passed"], 2)
        self.assertEqual(rep_std["skipped_optional"], 1)

        # Strict mode: missing optional artifact MUST fail
        rep_strict = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
        self.assertEqual(rep_strict["failed"], 1)
        self.assertEqual(rep_strict["skipped_optional"], 0)

        # CLI --verify-artifacts vs --strict-artifacts
        audit_script = os.path.join(TOOLS_DIR, "neuron_audit.py")
        cli_std = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--verify-artifacts"],
            cwd=ws,
        )
        self.assertEqual(cli_std.returncode, 0, cli_std.stdout + cli_std.stderr)

        cli_strict = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--verify-artifacts", "--strict-artifacts"],
            cwd=ws,
        )
        self.assertNotEqual(cli_strict.returncode, 0)

        # Trigger failures across ALL 7 json_metric operators + file_check min/max bounds
        bad_report = {
            "metrics": {
                "error_pixels": 3,        # fails eq 0
                "status": "broken",       # fails ne "broken"
                "latency_ms": 200.0,      # fails lt 200.0
                "f1_score": 0.89,         # fails gte 0.90
                "throughput": 100,        # fails gt 100
                "channel": "nightly",     # fails in ["stable", "rc"]
            },
            "bundle": {"gzip_kb": 251},   # fails lte 250
        }
        self._write_text(ws, "reports/eval_summary.json", json.dumps(bad_report) + "\n")
        self._write_bytes(ws, "reports/bundle.bin", b"S" * 4)  # fails min_bytes 16

        rep_bad = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=False, quiet=True)
        self.assertEqual(rep_bad["failed"], 2)
        metric_errors = rep_bad["results"][0]["errors"]
        self.assertEqual(len(metric_errors), 7, f"Expected all 7 operators to fail, got: {metric_errors}")
        file_errors = rep_bad["results"][1]["errors"]
        self.assertTrue(any("min_bytes" in e or "字节" in e or "16" in e for e in file_errors), file_errors)

        # Also test max_bytes violation
        self._write_bytes(ws, "reports/bundle.bin", b"L" * 256)
        rep_max = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=False, quiet=True)
        self.assertGreaterEqual(rep_max["failed"], 2)

        # Preflight integration: silently checks existing artifacts & blocks when violated
        with open(os.path.join(ws, "src", "app.py"), "r", encoding="utf-8") as f:
            app_src = f.read()
        self._write_text(ws, "src/app.py", app_src + "# touch\n")
        pre_fail = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--preflight"],
            cwd=ws,
        )
        self.assertNotEqual(pre_fail.returncode, 0, "Preflight must block when existing artifact violates guard")

        # Restore valid artifacts -> preflight passes cleanly
        self._write_text(ws, "reports/eval_summary.json", json.dumps(good_report) + "\n")
        self._write_bytes(ws, "reports/bundle.bin", b"X" * 64)
        pre_ok = self._run_cmd(
            [sys.executable, "-B", audit_script, "--project-root", ws, "--preflight"],
            cwd=ws,
        )
        self.assertEqual(pre_ok.returncode, 0, pre_ok.stdout + pre_ok.stderr)

    def test_b2_pillar3_image_check_png_jpeg_webp_pillow_roi_and_no_pillow_fallback(self) -> None:
        guards = [
            {
                "rule": "Rule 1",
                "description": "PNG hero render dimensions + ROI forbidden zone + non-blank",
                "kind": "image_check",
                "path": "renders/hero.png",
                "optional_if_missing": False,
                "min_width": 100,
                "max_width": 400,
                "min_height": 100,
                "max_height": 400,
                "require_non_blank": True,
                "roi_max_opaque_pixels": {
                    "box": [0, 0, 24, 24],
                    "max_pixels": 0,
                    "alpha_threshold": 10,
                    "label": "top_left_safe_zone",
                },
            },
            {
                "rule": "Rule 2",
                "description": "JPEG thumbnail header dimensions",
                "kind": "image_check",
                "path": "renders/thumb.jpg",
                "optional_if_missing": False,
                "min_width": 640,
                "min_height": 480,
            },
            {
                "rule": "Rule 3",
                "description": "WebP VP8L header dimensions",
                "kind": "image_check",
                "path": "renders/sprite_vp8l.webp",
                "optional_if_missing": False,
                "min_width": 128,
                "min_height": 96,
            },
            {
                "rule": "Rule 3",
                "description": "WebP VP8X header dimensions",
                "kind": "image_check",
                "path": "renders/banner_vp8x.webp",
                "optional_if_missing": False,
                "min_width": 200,
                "min_height": 150,
            },
            {
                "rule": "Rule 3",
                "description": "WebP VP8 lossy header dimensions",
                "kind": "image_check",
                "path": "renders/card_vp8.webp",
                "optional_if_missing": False,
                "min_width": 160,
                "min_height": 120,
            },
        ]
        ws = self._create_archetype_b_repo("archetype_b_images", artifact_guards=guards)

        hero_path = os.path.join(ws, "renders", "hero.png")
        has_pil = _make_rgba_png_file(hero_path, 120, 120, blank=False, paint_roi_box=None)
        jpg_path = self._write_bytes(ws, "renders/thumb.jpg", _make_minimal_jpeg_bytes(640, 480))
        vp8l_path = self._write_bytes(ws, "renders/sprite_vp8l.webp", _make_minimal_webp_vp8l_bytes(128, 96))
        vp8x_path = self._write_bytes(ws, "renders/banner_vp8x.webp", _make_minimal_webp_vp8x_bytes(200, 150))
        vp8_path = self._write_bytes(ws, "renders/card_vp8.webp", _make_minimal_webp_vp8_bytes(160, 120))

        # Direct zero-dependency header dimension probe checks across PNG / JPEG / WebP (VP8L, VP8X, VP8)
        self.assertEqual(neuron_audit._probe_image_dimensions(hero_path), (120, 120))
        self.assertEqual(neuron_audit._probe_image_dimensions(jpg_path), (640, 480))
        self.assertEqual(neuron_audit._probe_image_dimensions(vp8l_path), (128, 96))
        self.assertEqual(neuron_audit._probe_image_dimensions(vp8x_path), (200, 150))
        self.assertEqual(neuron_audit._probe_image_dimensions(vp8_path), (160, 120))

        with open(os.path.join(ws, "docs", "PROJECT_NEURONS.json"), "r", encoding="utf-8") as f:
            ndata = json.load(f)

        # Clean visual baseline passes all 5 image guards
        rep_ok = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
        self.assertEqual(rep_ok["failed"], 0, rep_ok)
        self.assertEqual(rep_ok["passed"], 5)

        # Dimension failure on JPEG (too small)
        self._write_bytes(ws, "renders/thumb.jpg", _make_minimal_jpeg_bytes(320, 240))
        rep_dim_fail = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
        self.assertEqual(rep_dim_fail["failed"], 1)
        self._write_bytes(ws, "renders/thumb.jpg", _make_minimal_jpeg_bytes(640, 480))

        # Pillow pixel-level ROI forbidden zone + blank-frame detection
        if has_pil:
            # Paint opaque pixels into forbidden ROI [0, 0, 24, 24] -> MUST FAIL
            _make_rgba_png_file(hero_path, 120, 120, blank=False, paint_roi_box=(2, 2, 10, 10))
            rep_roi_fail = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
            self.assertEqual(rep_roi_fail["failed"], 1, rep_roi_fail)
            self.assertTrue(
                any("top_left_safe_zone" in e or "ROI" in e for e in rep_roi_fail["results"][0]["errors"]),
                rep_roi_fail["results"][0]["errors"],
            )

            # Blank image -> fails `require_non_blank`
            _make_rgba_png_file(hero_path, 120, 120, blank=True, paint_roi_box=None)
            rep_blank_fail = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
            self.assertEqual(rep_blank_fail["failed"], 1, rep_blank_fail)

        # Graceful degradation when Pillow is unavailable (`_try_import_pil_image` returns None)
        _make_rgba_png_file(hero_path, 120, 120, blank=False, paint_roi_box=(2, 2, 10, 10))
        with mock.patch.object(neuron_audit, "_try_import_pil_image", return_value=None):
            rep_no_pil = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
            self.assertEqual(rep_no_pil["failed"], 0, rep_no_pil)
            self.assertGreaterEqual(rep_no_pil["pillow_unavailable_skipped"], 1)
            self.assertTrue(rep_no_pil["results"][0]["warnings"])

            # Even without Pillow, header dimension violation MUST still fail
            self._write_bytes(ws, "renders/hero.png", _make_minimal_png_bytes(64, 64))
            rep_no_pil_dim = neuron_audit.evaluate_artifact_guards(ws, ndata, strict_artifacts=True, quiet=True)
            self.assertEqual(rep_no_pil_dim["failed"], 1)

    def test_b3_pillar2a_relay_checkpoint_sliding_window_and_memorize_collapse(self) -> None:
        ws = self._make_ws("archetype_b_relays")
        node_ids: List[int] = []
        for hop in range(1, 6):
            res = rb.record_relay_checkpoint(
                workspace=ws,
                relay_markdown=f"# Auto Relay Hop {hop}\nCompleted step {hop} verification cleanly.",
                conversation_id="conv-test-001",
                hop_index=hop,
                allow_remote_embed=False,
            )
            self.assertTrue(res.get("recorded"), res)
            node_ids.append(int(res["node_id"]))

        self.assertEqual(len(node_ids), 5)
        db_path = rb.resolve_right_brain_scope(ws)["db_path"]

        # After 5 consecutive hops, oldest 2 (outside 3-hop window) MUST be superseded with embed_pending == 0
        with rb._open_db(db_path) as conn:
            rows = {
                int(r["id"]): (r["superseded_by"], int(r["embed_pending"]))
                for r in conn.execute(
                    "SELECT id, superseded_by, embed_pending FROM memory_nodes WHERE id IN (?,?,?,?,?)",
                    tuple(node_ids),
                ).fetchall()
            }

        for old_id in node_ids[:2]:
            sup_by, emb_pending = rows[old_id]
            self.assertIsNotNone(sup_by, f"Old relay hop {old_id} should have superseded_by set")
            self.assertEqual(emb_pending, 0, f"Old relay hop {old_id} should have embed_pending == 0")

        for active_id in node_ids[2:]:
            sup_by, _emb_pending = rows[active_id]
            self.assertIsNone(sup_by, f"Active 3-hop window node {active_id} should remain active")

        # Now crystallize final milestone with collapse_relays=True -> folds ALL remaining in-flight relays
        final_res = rb.memorize_node(
            ws,
            title="Milestone Completed",
            summary="Final verified engineering outcome replacing all in-flight relay checkpoints.",
            tags=["milestone"],
            allow_remote_embed=False,
            collapse_relays=True,
        )
        final_id = int(final_res["node_id"])
        self.assertEqual(final_res["collapsed_relays"], 3)

        with rb._open_db(db_path) as conn:
            remaining_rows = conn.execute(
                "SELECT id, superseded_by, embed_pending FROM memory_nodes WHERE id IN (?,?,?)",
                tuple(node_ids[2:]),
            ).fetchall()

        for row in remaining_rows:
            self.assertEqual(int(row["superseded_by"]), final_id)
            self.assertEqual(int(row["embed_pending"]), 0)

    def test_b4_pillar2b_offline_synonyms_bilingual_graph_custom_and_damping(self) -> None:
        ws = self._create_archetype_b_repo("archetype_b_synonyms")
        # Add custom project concept bridge in `docs/MEMORY_SYNONYMS.json`
        self._write_text(
            ws,
            "docs/MEMORY_SYNONYMS.json",
            json.dumps(
                {
                    "clusters": [
                        ["canary_gate", "灰度闸门", "staged_rollout"],
                    ]
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
        )

        # 1) Direct unit check on `expand_offline_synonyms` (0 API keys / fully offline)
        # Contract: returns `{expanded_synonym: damping}` containing ONLY tokens absent from original input
        en_to_zh = rb.expand_offline_synonyms(["pricing"], project_root=ws, damping=0.55)
        self.assertNotIn("pricing", en_to_zh)
        self.assertAlmostEqual(en_to_zh.get("定价", 0.0), 0.55, places=3)

        zh_to_en = rb.expand_offline_synonyms(["定价"], project_root=ws, damping=0.55)
        self.assertNotIn("定价", zh_to_en)
        self.assertAlmostEqual(zh_to_en.get("pricing", 0.0), 0.55, places=3)

        # Project graph adaptive bridge (`PROJECT_NEURONS.json` keywords <-> anchor_symbols)
        graph_exp = rb.expand_offline_synonyms(["telemetry"], project_root=ws, damping=0.55)
        self.assertNotIn("telemetry", graph_exp)
        self.assertIn("flush_telemetry_batch", graph_exp)
        self.assertAlmostEqual(graph_exp["flush_telemetry_batch"], 0.55, places=3)

        # Custom `docs/MEMORY_SYNONYMS.json` concept bridge
        custom_exp = rb.expand_offline_synonyms(["灰度闸门"], project_root=ws, damping=0.55)
        self.assertNotIn("灰度闸门", custom_exp)
        self.assertAlmostEqual(custom_exp.get("canary_gate", 0.0), 0.55, places=3)
        self.assertAlmostEqual(custom_exp.get("staged_rollout", 0.0), 0.55, places=3)

        # 2) Right Brain offline recall: cross-language recall + exact match strictly > 0.55x damped synonym
        n_zh = rb.memorize_node(
            ws,
            title="年度定价梯度决议",
            summary="企业版定价策略与套餐权益分档已锁定。",
            tags=["商业策略"],
            allow_remote_embed=False,
        )
        n_en = rb.memorize_node(
            ws,
            title="Pricing Tier Architecture",
            summary="Canonical pricing tier matrix and enterprise quota policy.",
            tags=["pricing"],
            allow_remote_embed=False,
        )
        n_custom = rb.memorize_node(
            ws,
            title="Canary Gate Rollout Standard",
            summary="All production updates must pass canary_gate staged_rollout checks.",
            tags=["ops"],
            allow_remote_embed=False,
        )

        rec_en = rb.recall_right_brain(
            ws,
            intent="pricing tier",
            allow_remote_embed=False,
            min_score=0.1,
            top_k=5,
        )
        scores_by_id = {int(h["id"]): float(h["final_score"]) for h in rec_en["hits"] if h["source_type"] == "memory_node"}
        self.assertIn(n_en["node_id"], scores_by_id)
        self.assertIn(n_zh["node_id"], scores_by_id, "English query must cross-language recall Chinese node")
        self.assertGreater(
            scores_by_id[n_en["node_id"]],
            scores_by_id[n_zh["node_id"]],
            "Exact original term score must strictly exceed 0.55x damped synonym score",
        )

        rec_custom = rb.recall_right_brain(
            ws,
            intent="灰度闸门",
            allow_remote_embed=False,
            min_score=0.1,
            top_k=5,
        )
        custom_hit_ids = {int(h["id"]) for h in rec_custom["hits"] if h["source_type"] == "memory_node"}
        self.assertIn(n_custom["node_id"], custom_hit_ids, "Custom MEMORY_SYNONYMS.json must bridge 灰度闸门 -> canary_gate")

        # 3) Left Brain `neural_router.neural_wakeup` cross-language recall & exact > damped ordering
        neural_indexer.build_hippocampus_index(ws, force=True, quiet=True)
        # Chinese query `灰度闸门` should activate English `core_engine` (canary_gate) via custom synonym bridge
        wake_custom = neural_router.neural_wakeup(
            intent="灰度闸门",
            project_root=ws,
            include_right_brain=False,
        )
        self.assertIn("core_engine", wake_custom)

        # Chinese query `定价` should activate English `release_ops` (pricing) via built-in bilingual cluster
        wake_zh_price = neural_router.neural_wakeup(
            intent="定价",
            project_root=ws,
            include_right_brain=False,
        )
        self.assertIn("release_ops", wake_zh_price)

        # Exact-vs-damped ranking in Left Brain: add a neuron with literal Chinese `定价` vs English `pricing`
        with open(os.path.join(ws, "docs", "PROJECT_NEURONS.json"), "r", encoding="utf-8") as f:
            ndata = json.load(f)
        ndata["neurons"]["zh_exact_pricing"] = {
            "name": "中文定价专域",
            "description": "直接命中中文定价字面的核心模块",
            "keywords": ["定价"],
            "source_files": ["config/version.txt"],
            "anchor_symbols": [],
            "synaptic_links": [
                {
                    "associated_rules": ["Rule 2"],
                    "domain_archetype": "pricing_exact",
                    "invariants": ["Keep exact pricing anchor intact"],
                    "code_guards": [],
                }
            ],
        }
        self._write_text(ws, "docs/PROJECT_NEURONS.json", json.dumps(ndata, ensure_ascii=False, indent=2) + "\n")
        neural_indexer.build_hippocampus_index(ws, force=True, quiet=True)

        wake_rank = neural_router.neural_wakeup(
            intent="定价",
            project_root=ws,
            include_right_brain=False,
        )
        idx_exact = wake_rank.find("zh_exact_pricing")
        idx_syn = wake_rank.find("release_ops")
        self.assertNotEqual(idx_exact, -1, wake_rank)
        self.assertNotEqual(idx_syn, -1, wake_rank)
        self.assertLess(
            idx_exact,
            idx_syn,
            "Exact original term neuron must rank ahead of 0.55x damped synonym neuron",
        )

    def test_b5_pillar4_memory_seal_mcp_7_tools_dry_run_byte_wall_and_rollback(self) -> None:
        # 1) Verify MCP server advertises all 7 standard tools including `memory_seal`
        ws = self._create_archetype_b_repo("archetype_b_seal", version="1.0.0", rule_count=3)
        tools_resp = neural_mcp_server.handle_request(
            {"jsonrpc": "2.0", "id": 101, "method": "tools/list", "params": {}},
            ws,
        )
        self.assertIsNotNone(tools_resp)
        tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
        self.assertEqual(len(tool_names), 7, f"Expected 7 MCP tools, got {tool_names}")
        self.assertEqual(
            set(tool_names),
            {
                "neural_wakeup",
                "slice_rules",
                "locate_symbols",
                "right_brain_memorize",
                "right_brain_recall",
                "right_brain_federation",
                "memory_seal",
            },
        )

        # Record 2 active in-flight relay checkpoints before sealing
        r_ids = []
        for hop in (1, 2):
            cp = rb.record_relay_checkpoint(
                workspace=ws,
                relay_markdown=f"# Pre-Seal Hop {hop}\nWork in progress step {hop}.",
                conversation_id="conv-seal-001",
                hop_index=hop,
                allow_remote_embed=False,
            )
            r_ids.append(int(cp["node_id"]))

        card_v11 = {
            "rule_title": "单卡原子封存与版本号对齐",
            "neuron": "core_engine",
            "radar_line": "结单必须通过 memory_seal 单卡原子写入并同步全部单源版本文件",
            "rule_body": "- **背景**：避免手工连续修改多份账本导致版本号或铁律总数漂移。\n- **措施**：采用单卡原子事务，门禁失败自动全量回滚。",
            "changelog_title": "接入单卡原子结单与双脑刷新",
            "changelog_body": "- 新增单卡封存测试验证，四档账本与 `config/version.txt` 同步升级。",
            "handover_bullet": "单卡封存必须原子更新四档记忆与单源版本锚点，并自动折叠过程检查点。",
            "version": "1.1.0",
            "date": "2026-02-01",
            "memorize_title": "单卡原子封存规范 v1.1.0",
            "memorize_summary": "正式启用 memory_seal 原子结单并自动折叠在途接力检查点。",
            "tags": ["seal", "v1.1.0"],
        }

        def _snapshot_tree(root_dir: str) -> Dict[str, bytes]:
            snap: Dict[str, bytes] = {}
            for r, ds, fs in os.walk(root_dir):
                ds[:] = [d for d in ds if d not in (".git", ".memory_cache", "__pycache__")]
                for fn in fs:
                    p = os.path.join(r, fn)
                    rel = os.path.relpath(p, root_dir).replace("\\", "/")
                    with open(p, "rb") as fh:
                        snap[rel] = fh.read()
            return snap

        # 2) `--dry-run`: zero files created or modified on disk
        before_dry = _snapshot_tree(ws)
        dry_res = memory_seal.seal_memory_card(ws, card_v11, dry_run=True)
        self.assertTrue(dry_res["ok"], dry_res)
        self.assertTrue(dry_res["dry_run"])
        after_dry = _snapshot_tree(ws)
        self.assertEqual(before_dry, after_dry, "--dry-run must perform zero disk mutations")

        # 3) Normal single-card seal via MCP `memory_seal` tool
        mcp_seal_resp = neural_mcp_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 102,
                "method": "tools/call",
                "params": {
                    "name": "memory_seal",
                    "arguments": {
                        "project_root": ws,
                        "card": card_v11,
                        "dry_run": False,
                        "auto_split": False,
                    },
                },
            },
            ws,
        )
        self.assertIsNotNone(mcp_seal_resp)
        self.assertFalse(mcp_seal_resp["result"].get("isError", False), mcp_seal_resp)
        seal_res = json.loads(mcp_seal_resp["result"]["content"][0]["text"])
        self.assertTrue(seal_res["ok"], seal_res)
        self.assertEqual(seal_res["rule_id"], 4)
        self.assertEqual(seal_res["version"], "1.1.0")
        self.assertTrue(seal_res["gates"]["memory_audit"]["ok"])
        self.assertTrue(seal_res["gates"]["neuron_audit"]["ok"])
        self.assertTrue(seal_res["left_brain"]["ok"])
        self.assertTrue(seal_res["right_brain"]["ok"])

        # Verify all 4 memory docs + `ssot_version_files` (`config/version.txt`) updated
        for rel, needle in (
            ("PROJECT_HANDOVER.md", "v1.1.0"),
            ("PROJECT_HANDOVER.md", "Rule 4"),
            ("docs/RULES_RADAR_INDEX.md", "**Rule 4**"),
            ("docs/CRITICAL_RULES_ARCHIVE.md", "### Rule 4"),
            ("docs/CHANGELOG_ARCHIVE.md", "### [v1.1.0]"),
            ("config/version.txt", 'VERSION = "1.1.0"'),
        ):
            with open(os.path.join(ws, rel), "r", encoding="utf-8") as f:
                self.assertIn(needle, f.read(), f"Missing {needle!r} in {rel}")

        # Verify hippocampus refreshed with Rule 4
        h_db = os.path.join(ws, ".memory_cache", "hippocampus.db")
        self.assertTrue(os.path.isfile(h_db))
        h_conn = sqlite3.connect(h_db)
        try:
            r4_row = h_conn.execute("SELECT rule_id FROM rules_catalog WHERE rule_id = 4").fetchone()
            self.assertIsNotNone(r4_row, "Hippocampus DB must contain newly sealed Rule 4")
        finally:
            h_conn.close()

        # Verify the 2 pre-seal in-flight relay checkpoints were collapsed by sealing
        rb_db = rb.resolve_right_brain_scope(ws)["db_path"]
        with rb._open_db(rb_db) as rconn:
            cp_rows = rconn.execute(
                "SELECT id, superseded_by, embed_pending FROM memory_nodes WHERE id IN (?,?)",
                tuple(r_ids),
            ).fetchall()
        for row in cp_rows:
            self.assertIsNotNone(row["superseded_by"], "In-flight relay must be collapsed on seal")
            self.assertEqual(int(row["embed_pending"]), 0)

        # 4) 42KB byte wall: fail with BYTE_WALL_EXCEEDED without --auto-split; auto-shard & pass with --auto-split
        ws_split = self._create_archetype_b_repo(
            "archetype_b_bytewall",
            version="1.0.0",
            rule_count=4,
            extra_rules_pad_bytes=41800,
        )
        card_r5 = {
            "rule_title": "冷档案超限自动半纪元分卷",
            "neuron": "core_engine",
            "radar_line": "冷档案超 42KB 时自动切出历史分卷并维持门禁全绿",
            "rule_body": "- 详案：" + ("冷归档扩展说明内容 " * 140),
            "changelog_title": "冷档案自动分卷验收",
            "changelog_body": "- 验证 42KB 字节墙拦截与 `--auto-split` 自动分卷闭环。",
            "handover_bullet": "冷档案接近 42KB 时必须开启 auto_split 切分历史纪元分卷。",
            "date": "2026-02-02",
        }
        before_wall = _snapshot_tree(ws_split)
        res_wall = memory_seal.seal_memory_card(ws_split, card_r5, auto_split=False, skip_right_brain=True)
        self.assertFalse(res_wall["ok"])
        self.assertEqual(res_wall["error_code"], "BYTE_WALL_EXCEEDED")
        self.assertEqual(before_wall, _snapshot_tree(ws_split), "BYTE_WALL_EXCEEDED must leave disk untouched")

        res_split = memory_seal.seal_memory_card(ws_split, card_r5, auto_split=True, skip_right_brain=True)
        self.assertTrue(res_split["ok"], res_split)
        self.assertTrue(res_split["gates"]["memory_audit"]["ok"])
        self.assertTrue(res_split["gates"]["neuron_audit"]["ok"])
        self.assertTrue(res_split["left_brain"]["forced"], "Auto-split must trigger --force hippocampus rebuild")
        rules_shard_dir = os.path.join(ws_split, "docs", "rules")
        self.assertTrue(os.path.isdir(rules_shard_dir))
        shards = [fn for fn in os.listdir(rules_shard_dir) if fn.endswith(".md")]
        self.assertGreaterEqual(len(shards), 1, "Expected at least 1 half-epoch rule shard created")
        self.assertLessEqual(
            os.path.getsize(os.path.join(ws_split, "docs", "CRITICAL_RULES_ARCHIVE.md")),
            memory_seal.COLD_WARN_BYTES,
        )

        # 5) Gate failure -> 100% byte-for-byte rollback (INCLUDING deleting newly created shard files!)
        ws_rb = self._create_archetype_b_repo(
            "archetype_b_rollback",
            version="1.0.0",
            rule_count=4,
            extra_rules_pad_bytes=41800,
        )
        # Deliberately break `src/app.py` so `neuron_audit --validate` fails AFTER files & shard are written
        self._write_text(
            ws_rb,
            "src/app.py",
            "def flush_telemetry_batch(items):\n    BYPASS_CANARY_GATE = True\n    return 0\n",
        )
        before_rb = _snapshot_tree(ws_rb)
        self.assertFalse(os.path.exists(os.path.join(ws_rb, "docs", "rules")))

        res_rb = memory_seal.seal_memory_card(ws_rb, card_r5, auto_split=True, skip_right_brain=True)
        self.assertFalse(res_rb["ok"])
        self.assertTrue(res_rb["rolled_back"])
        self.assertEqual(res_rb["error_code"], "GATE_FAILED")
        self.assertEqual(res_rb.get("rollback_errors"), [])

        after_rb = _snapshot_tree(ws_rb)
        self.assertEqual(
            before_rb,
            after_rb,
            "Gate failure must roll back ALL existing files byte-for-byte and delete newly created shard files",
        )


# ===========================================================================
# Archetype C: Star-Topology Federated Broadcast vs Standalone Repo (Pillar 5)
# ===========================================================================


class TestArchetypeCFederatedBroadcastVsStandalone(UniversalFivePillarsBase):
    """Archetype C (Pillar 5): Star-topology federated hub_broadcast vs sibling isolation & standalone repo."""

    def _setup_star_federation(self, fed_proj_id: str = "star_alliance") -> Tuple[str, str, str]:
        # Double-check federation root is isolated inside temp directory
        self.assertEqual(os.path.abspath(rb.get_federation_root()), os.path.abspath(self.fed_root))

        hub_ws = self._make_ws(f"{fed_proj_id}_hub")
        alpha_ws = self._make_ws(f"{fed_proj_id}_spoke_alpha")
        beta_ws = self._make_ws(f"{fed_proj_id}_spoke_beta")

        for ws, title in (
            (hub_ws, "Central Hub"),
            (alpha_ws, "Spoke Alpha"),
            (beta_ws, "Spoke Beta"),
        ):
            self._build_valid_3tier_docs(ws, version="1.0.0", rule_count=2, project_title=title)
            self._write_text(
                ws,
                "docs/PROJECT_NEURONS.json",
                json.dumps(
                    {
                        "version": "v1.0.0",
                        "title": title,
                        "updated_at": "2026-01-10",
                        "neurons": {
                            "service_core": {
                                "name": "Service Core",
                                "description": f"{title} baseline governance",
                                "keywords": ["release", "policy", "baseline"],
                                "source_files": ["PROJECT_HANDOVER.md"],
                                "anchor_symbols": [],
                                "synaptic_links": [
                                    {
                                        "associated_rules": ["Rule 1"],
                                        "domain_archetype": "fed_governance",
                                        "invariants": ["Maintain federation baseline isolation"],
                                        "code_guards": [],
                                    }
                                ],
                            }
                        },
                        "synaptic_edges": [],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
            )
            neural_indexer.build_hippocampus_index(ws, force=True, quiet=True)

        rb.bind_federation(hub_ws, fed_proj_id, dept_id="central_hub", role="hub")
        rb.bind_federation(alpha_ws, fed_proj_id, dept_id="spoke_alpha", role="spoke")
        rb.bind_federation(beta_ws, fed_proj_id, dept_id="spoke_beta", role="spoke")
        return hub_ws, alpha_ws, beta_ws

    def test_c1_hub_broadcast_slot_superseding_and_three_way_spoke_forbidden(self) -> None:
        hub_ws, alpha_ws, _beta_ws = self._setup_star_federation("star_perm_test")

        # Hub publishes v1 and v2 into `slot="release_policy"`
        b1 = rb.memorize_node(
            hub_ws,
            title="Release Freeze v1",
            summary="Hold all external releases pending QA signoff v1.",
            tags=["policy"],
            allow_remote_embed=False,
            broadcast=True,
            slot="release_policy",
        )
        b2 = rb.memorize_node(
            hub_ws,
            title="Release Policy v2",
            summary="Greenlight staged rollout v2 after passing regression gates.",
            tags=["policy"],
            allow_remote_embed=False,
            broadcast=True,
            slot="release_policy",
        )
        self.assertTrue(b2["broadcast"])
        self.assertEqual(b2["slot"], "release_policy")
        self.assertEqual(b2["superseded_broadcasts"], 1)

        db_path = rb.resolve_right_brain_scope(hub_ws)["db_path"]
        with rb._open_db(db_path) as conn:
            r1 = conn.execute(
                "SELECT superseded_by, embed_pending FROM memory_nodes WHERE id = ?",
                (b1["node_id"],),
            ).fetchone()
            r2 = conn.execute(
                "SELECT superseded_by, tags_json FROM memory_nodes WHERE id = ?",
                (b2["node_id"],),
            ).fetchone()
            count_before = int(conn.execute("SELECT COUNT(*) FROM memory_nodes").fetchone()[0])

        self.assertEqual(int(r1["superseded_by"]), int(b2["node_id"]))
        self.assertEqual(int(r1["embed_pending"]), 0)
        self.assertIsNone(r2["superseded_by"])
        r2_tags = json.loads(r2["tags_json"])
        self.assertIn("hub_broadcast", r2_tags)
        self.assertIn("slot:release_policy", r2_tags)

        # Path 1: Python API — spoke_alpha forbidden (both `broadcast=True` and sneaking `hub_broadcast` tag)
        with self.assertRaises(PermissionError):
            rb.memorize_node(
                alpha_ws,
                title="Rogue Spoke Broadcast",
                summary="Unauthorized spoke broadcast via Python API.",
                allow_remote_embed=False,
                broadcast=True,
                slot="release_policy",
            )
        with self.assertRaises(PermissionError):
            rb.memorize_node(
                alpha_ws,
                title="Rogue Tag Broadcast",
                summary="Unauthorized spoke broadcast via raw tag.",
                tags=["hub_broadcast", "slot:release_policy"],
                allow_remote_embed=False,
            )

        # Path 2: CLI — `right_brain.py memorize --broadcast` rejected with non-zero exit code
        rb_script = os.path.join(TOOLS_DIR, "right_brain.py")
        cli_proc = self._run_cmd(
            [
                sys.executable,
                "-B",
                rb_script,
                "memorize",
                "--project-root",
                alpha_ws,
                "--title",
                "CLI Rogue Broadcast",
                "--summary",
                "Unauthorized spoke broadcast via CLI.",
                "--broadcast",
                "--slot",
                "release_policy",
                "--no-remote-embed",
            ],
            cwd=alpha_ws,
        )
        self.assertNotEqual(cli_proc.returncode, 0, "CLI spoke broadcast MUST exit non-zero")
        self.assertTrue(
            any(k in (cli_proc.stdout + cli_proc.stderr).lower() for k in ("spoke", "forbidden", "permission", "禁止")),
            cli_proc.stdout + cli_proc.stderr,
        )

        # Path 3: MCP — `right_brain_memorize` returns `BROADCAST_FORBIDDEN`
        mcp_resp = neural_mcp_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 201,
                "method": "tools/call",
                "params": {
                    "name": "right_brain_memorize",
                    "arguments": {
                        "project_root": alpha_ws,
                        "title": "MCP Rogue Broadcast",
                        "summary": "Unauthorized spoke broadcast via MCP.",
                        "broadcast": True,
                        "slot": "release_policy",
                    },
                },
            },
            alpha_ws,
        )
        self.assertIsNotNone(mcp_resp)
        self.assertTrue(mcp_resp["result"].get("isError", False), mcp_resp)
        mcp_payload = json.loads(mcp_resp["result"]["content"][0]["text"])
        self.assertFalse(mcp_payload.get("ok", True))
        self.assertEqual(mcp_payload.get("error_code"), "BROADCAST_FORBIDDEN")

        # Verify ZERO database mutation occurred across all 3 unauthorized attempts
        with rb._open_db(db_path) as conn:
            count_after = int(conn.execute("SELECT COUNT(*) FROM memory_nodes").fetchone()[0])
            active_b = conn.execute(
                "SELECT id FROM memory_nodes WHERE superseded_by IS NULL AND tags_json LIKE '%\"hub_broadcast\"%'"
            ).fetchall()
        self.assertEqual(count_before, count_after)
        self.assertEqual([int(r["id"]) for r in active_b], [int(b2["node_id"])])

    def test_c2_spoke_sees_hub_broadcast_never_sibling_or_hub_private_and_warmth_locked(self) -> None:
        hub_ws, alpha_ws, beta_ws = self._setup_star_federation("star_isolation_test")

        # Hub publishes 4 distinct slots (to verify <=3 slots & <=600 UTF-8 bytes banner truncation cap)
        for idx, slot_name in enumerate(("slot_one", "slot_two", "slot_three", "slot_four"), start=1):
            rb.memorize_node(
                hub_ws,
                title=f"Global Directive {idx}",
                summary=(
                    f"HUB_BROADCAST_DIRECTIVE_{idx} Mandatory baseline rule for every spoke repository "
                    + ("extra_padding_payload " * 8)
                ),
                tags=["directive"],
                allow_remote_embed=False,
                broadcast=True,
                slot=slot_name,
                created_at=1700000000.0 + idx * 10,
            )

        # Hub also writes a NON-broadcast private node (must NOT leak to spokes)
        rb.memorize_node(
            hub_ws,
            title="Hub Internal Budget Draft",
            summary="HUB_PRIVATE_INTERNAL_MARKER confidential executive memo not broadcasted.",
            tags=["internal"],
            allow_remote_embed=False,
            broadcast=False,
        )

        # Spoke Beta writes a private semantic node, an indexed doc, and recent warmth note
        rb.memorize_node(
            beta_ws,
            title="Beta Confidential Roadmap",
            summary="BETA_PRIVATE_NODE_MARKER secret launch plan strictly inside spoke_beta.",
            tags=["beta_secret"],
            allow_remote_embed=False,
        )
        rb.memorize_node(
            beta_ws,
            title="Beta Recent Warmth Chatter",
            summary="BETA_PRIVATE_WARMTH_MARKER recent team conversation inside spoke_beta.",
            tags=["warmth"],
            allow_remote_embed=False,
        )
        self._write_text(
            beta_ws,
            "notes/beta_confidential.md",
            "# Beta Secret Design\n\n## Hidden Spec\nBETA_PRIVATE_DOC_MARKER exclusive to spoke_beta.\n",
        )
        rb.index_documents(beta_ws, force=True, allow_remote_embed=False)

        # Spoke Alpha writes its own local node (should appear in its own warmth layer)
        rb.memorize_node(
            alpha_ws,
            title="Alpha Local Task",
            summary="ALPHA_OWN_WARMTH_MARKER local progress tracked in spoke_alpha.",
            tags=["alpha_local"],
            allow_remote_embed=False,
        )

        # 1) `list_active_hub_broadcasts` enforces <=3 slots & <=600 UTF-8 bytes
        bcast_info = rb.list_active_hub_broadcasts(alpha_ws, max_slots=3, max_bytes=600)
        self.assertTrue(bcast_info["federated"])
        self.assertLessEqual(len(bcast_info["broadcasts"]), 3)
        self.assertEqual(len(bcast_info["broadcasts"]), 3)
        formatted = bcast_info["formatted"]
        self.assertIn("📡 [联邦全局置顶状态广播]", formatted)
        self.assertLessEqual(len(formatted.encode("utf-8")), 600)

        # 2) `spoke_alpha` `recall_right_brain`: sees hub broadcast, ZERO leakage of spoke_beta or hub private
        rec_bcast = rb.recall_right_brain(
            alpha_ws,
            intent="HUB_BROADCAST_DIRECTIVE_4 Mandatory baseline",
            allow_remote_embed=False,
            min_score=0.05,
            top_k=5,
        )
        bcast_texts = " ".join(f"{h.get('title', '')} {h.get('summary', '')}" for h in rec_bcast["hits"])
        self.assertIn("HUB_BROADCAST_DIRECTIVE_4", bcast_texts)

        for forbidden_marker in (
            "BETA_PRIVATE_NODE_MARKER",
            "BETA_PRIVATE_DOC_MARKER",
            "BETA_PRIVATE_WARMTH_MARKER",
            "HUB_PRIVATE_INTERNAL_MARKER",
        ):
            rec_leak = rb.recall_right_brain(
                alpha_ws,
                intent=forbidden_marker,
                allow_remote_embed=False,
                min_score=0.01,
                top_k=10,
            )
            leak_blob = json.dumps(rec_leak["hits"], ensure_ascii=False)
            self.assertNotIn(
                forbidden_marker,
                leak_blob,
                f"spoke_alpha recall_right_brain MUST NEVER leak {forbidden_marker}",
            )

        # 3) `spoke_alpha` `neural_router.neural_wakeup`: top-pinned broadcast banner, <=3 slots, <=600 bytes, 0 leakage
        # Query uses title phrases from spoke_beta & hub private nodes without echoing the secret marker payloads
        wake_out = neural_router.neural_wakeup(
            intent="release policy Beta Confidential Roadmap Hub Internal Budget Draft",
            project_root=alpha_ws,
            include_right_brain=True,
        )
        self.assertIn("📡 [联邦全局置顶状态广播]", wake_out)
        # Extract the broadcast block lines starting from header until blank line
        bcast_start = wake_out.index("📡 [联邦全局置顶状态广播]")
        bcast_block = wake_out[bcast_start:].split("\n\n", 1)[0]
        bcast_slot_lines = [ln for ln in bcast_block.splitlines() if ln.strip().startswith("- [")]
        self.assertLessEqual(len(bcast_slot_lines), 3)
        self.assertLessEqual(len(bcast_block.encode("utf-8")), 600)
        for forbidden_marker in (
            "BETA_PRIVATE_NODE_MARKER",
            "BETA_PRIVATE_DOC_MARKER",
            "HUB_PRIVATE_INTERNAL_MARKER",
        ):
            self.assertNotIn(forbidden_marker, wake_out)

        # 4) `spoke_alpha` `context_guard_hook.handle_session_start`:
        #    sees pinned broadcast (<=3 slots, <=600 bytes) + own warmth, ZERO sibling/hub private leakage
        hook_res = context_guard_hook.handle_session_start(
            {"workspacePaths": [alpha_ws]},
            {"is_subagent": False},
        )
        steps = hook_res.get("injectSteps") or []
        self.assertTrue(steps, "SessionStart should inject briefing for federated spoke")
        sys_msg = steps[0]["systemMessage"]["systemMessage"]
        self.assertIn("📡 [联邦全局置顶状态广播]", sys_msg)
        hook_bcast_lines = []
        in_bcast = False
        for ln in sys_msg.splitlines():
            if ln.startswith("📡 [联邦全局置顶状态广播]"):
                in_bcast = True
                hook_bcast_lines.append(ln)
            elif in_bcast:
                if ln.strip().startswith("- ["):
                    hook_bcast_lines.append(ln)
                else:
                    break
        hook_bcast_block = "\n".join(hook_bcast_lines)
        self.assertLessEqual(len(hook_bcast_lines) - 1, 3)
        self.assertLessEqual(len(hook_bcast_block.encode("utf-8")), 600)

        # Warmth layer contains spoke_alpha's own node, never spoke_beta's or hub's private node
        self.assertIn("ALPHA_OWN_WARMTH_MARKER", sys_msg)
        for forbidden_marker in (
            "BETA_PRIVATE_WARMTH_MARKER",
            "BETA_PRIVATE_NODE_MARKER",
            "BETA_PRIVATE_DOC_MARKER",
            "HUB_PRIVATE_INTERNAL_MARKER",
        ):
            self.assertNotIn(forbidden_marker, sys_msg)

    def test_c3_standalone_repo_zero_broadcast_output_and_zero_side_effects(self) -> None:
        standalone_ws = self._make_ws("standalone_solo_repo")
        self._build_valid_3tier_docs(
            standalone_ws,
            version="1.0.0",
            rule_count=2,
            project_title="Standalone App",
        )
        self._write_text(
            standalone_ws,
            "docs/PROJECT_NEURONS.json",
            json.dumps(
                {
                    "version": "v1.0.0",
                    "title": "Standalone App",
                    "updated_at": "2026-01-10",
                    "neurons": {
                        "local_core": {
                            "name": "Local Core",
                            "description": "Standalone project core",
                            "keywords": ["architecture", "local"],
                            "source_files": ["PROJECT_HANDOVER.md"],
                            "anchor_symbols": [],
                            "synaptic_links": [
                                {
                                    "associated_rules": ["Rule 1"],
                                    "domain_archetype": "standalone_core",
                                    "invariants": ["Keep standalone local core independent of federation"],
                                    "code_guards": [],
                                }
                            ],
                        }
                    },
                    "synaptic_edges": [],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
        )
        neural_indexer.build_hippocampus_index(standalone_ws, force=True, quiet=True)
        rb.memorize_node(
            standalone_ws,
            title="Local Decision",
            summary="STANDALONE_LOCAL_DECISION kept strictly inside local repo cache.",
            allow_remote_embed=False,
        )

        # Ensure no federation config exists
        fed_cfg = os.path.join(standalone_ws, ".agents", "memory_federation.json")
        self.assertFalse(os.path.exists(fed_cfg))
        fed_root_existed_before = os.path.exists(self.fed_root)

        # 1) `list_active_hub_broadcasts` -> federated=False, empty output
        bcast = rb.list_active_hub_broadcasts(standalone_ws)
        self.assertFalse(bcast["federated"])
        self.assertEqual(bcast["broadcasts"], [])
        self.assertEqual(bcast["formatted"], "")

        # 2) `neural_wakeup` -> zero broadcast banner
        wake = neural_router.neural_wakeup(
            intent="architecture local",
            project_root=standalone_ws,
            include_right_brain=True,
        )
        self.assertNotIn("📡 [联邦全局置顶状态广播]", wake)
        self.assertNotIn("hub_broadcast", wake)

        # 3) `handle_session_start` -> zero broadcast banner, zero federation files created
        hook_res = context_guard_hook.handle_session_start(
            {"workspacePaths": [standalone_ws]},
            {"is_subagent": False},
        )
        steps = hook_res.get("injectSteps") or []
        if steps:
            sys_msg = steps[0]["systemMessage"]["systemMessage"]
            self.assertNotIn("📡 [联邦全局置顶状态广播]", sys_msg)
            self.assertIn("STANDALONE_LOCAL_DECISION", sys_msg)

        self.assertFalse(os.path.exists(fed_cfg), "Standalone repo must not create memory_federation.json")
        self.assertEqual(
            os.path.exists(self.fed_root),
            fed_root_existed_before,
            "Standalone repo must not create federation hub directory",
        )


if __name__ == "__main__":
    unittest.main()
