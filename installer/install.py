#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
install.py - Universal Multi-Agent One-Click Installer (v3.1.5)
Package: Lossless Three-Tier Memory & Biomimetic Neural Router v3.1.5
         + Global 256k/128k/64k Anti-Compaction & Subagent Context Routing
==============================================================================
100% Python 3.8+ Standard Library (Zero Third-Party Dependencies).
Supported Agent Targets (7):
  1. antigravity  -> ~/.gemini/config/skills/three-tier-memory + rules/context-routing.md
  2. claude       -> ~/.claude/skills/three-tier-memory + ~/.claude/CLAUDE.md (idempotent block)
  3. codex        -> ~/.codex/skills/three-tier-memory + ~/.codex/AGENTS.md (idempotent block)
  4. gemini       -> ~/.gemini/skills/three-tier-memory + ~/.gemini/GEMINI.md (idempotent block)
  5. cursor       -> ~/.cursor/skills/three-tier-memory + ~/.cursor/rules/context-routing.mdc
  6. opencode     -> ~/.config/opencode/skills/three-tier-memory + ~/.config/opencode/AGENTS.md
  7. deepseek     -> ~/.deepseek-harness/ (or --deepseek-dir) + adapter + tools JSON + prompt addon
==============================================================================
"""

import sys

sys.dont_write_bytecode = True

import argparse
import ctypes
import hashlib
import json
import locale
import os
import re
import shutil
import signal
import stat
import subprocess
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

INSTALLER_VERSION = "v3.1.5"
BUNDLE_ROOT = os.path.dirname(os.path.abspath(__file__))
PAYLOAD_SKILLS_ROOT = os.path.join(BUNDLE_ROOT, "payload", "skills")
PAYLOAD_SKILL_DIR = os.path.join(PAYLOAD_SKILLS_ROOT, "three-tier-memory")
PAYLOAD_RULE_FILE = os.path.join(BUNDLE_ROOT, "payload", "rules", "context-routing.md")
PAYLOAD_DEEPSEEK_DIR = os.path.join(BUNDLE_ROOT, "payload", "deepseek")
ANTIGRAVITY_COMPANION_SKILLS: Tuple[str, ...] = ("auto-swarm",)

BEGIN_MARKER = "<!-- BEGIN: THREE-TIER-MEMORY-CONTEXT-ROUTING -->"
END_MARKER = "<!-- END: THREE-TIER-MEMORY-CONTEXT-ROUTING -->"

TOML_MCP_BEGIN = "# BEGIN: THREE-TIER-MEMORY-MCP"
TOML_MCP_END = "# END: THREE-TIER-MEMORY-MCP"
MCP_SERVER_NAME = "neural-memory-router"

AGENT_ORDER: List[str] = [
    "antigravity",
    "claude",
    "codex",
    "gemini",
    "cursor",
    "opencode",
    "deepseek",
]

AGENT_LABELS: Dict[str, str] = {
    "antigravity": "Google Antigravity IDE / CLI (~/.gemini/config/)",
    "claude": "Claude Code CLI / Anthropic + DeepSeek API (~/.claude/)",
    "codex": "OpenAI Codex CLI (~/.codex/)",
    "gemini": "Google Gemini CLI (~/.gemini/)",
    "cursor": "Cursor IDE (~/.cursor/)",
    "opencode": "OpenCode CLI - DeepSeek / Multi-Model (~/.config/opencode/)",
    "deepseek": "Custom / DIY DeepSeek API Harness (~/.deepseek-harness/)",
}


def norm_posix(path: str) -> str:
    return os.path.abspath(path).replace("\\", "/")


_INSTALLER_LANG: str = "en"


def detect_installer_lang(explicit: Optional[str] = None) -> str:
    """Detect installer UI language ('en' or 'zh') from CLI flag, env vars, OS API, or locale."""
    if explicit:
        norm = explicit.strip().lower()
        if norm in ("en", "zh"):
            return norm

    ttm_lang = (os.environ.get("TTM_LANG") or "").strip().lower()
    if ttm_lang in ("en", "zh"):
        return ttm_lang

    for env_key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = (os.environ.get(env_key) or "").strip().lower()
        if val:
            return "zh" if val.startswith("zh") else "en"

    if sys.platform.startswith("win"):
        try:
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "zh" if (int(lang_id) & 0xFF) == 0x04 else "en"
        except Exception:
            pass

    try:
        loc = locale.getlocale()[0]
        if loc and loc.strip().lower().startswith(("zh", "chinese")):
            return "zh"
    except Exception:
        pass
    return "en"


def _set_installer_lang(lang: Optional[str] = None) -> str:
    global _INSTALLER_LANG
    _INSTALLER_LANG = detect_installer_lang(lang)
    return _INSTALLER_LANG


def _msg(zh: str, en: str) -> str:
    return zh if _INSTALLER_LANG == "zh" else en


def preferred_python_cmd() -> str:
    if os.name == "nt":
        return "python"
    return "python3" if shutil.which("python3") else "python"


# ==============================================================================
# Native Global Context-Routing & Anti-Compaction Rules per Agent Harness
# ==============================================================================
GRANULARITY_LINE = (
    "**主窗禁深读、算术行号硬预算与子代理硬熔断（严禁单窗硬扛与“伪单特性伞包”）**：复杂任务下**主窗口自身对业务源码读取严禁超 `4 次 / 600 行`**（即使处于内置 Plan / `plan_execute_protocol` 规划模式，也严禁在主窗口亲自通读数千行源码，须仅靠 `neural_wakeup` / `locate_symbols` 取行号后立即委派只读子代理探路，退出规划后分批派施工子代理执行）；子代理净安全预算仅 `~150k Tokens`。"
    "① **只读调研封顶**：单只读子代理派单必读区间总和须 `≤ 1,600 行`、沙箱内累计读取严禁超 `2,500 行`（`≤ 12 次`读取，禁无坐标顺藤摸瓜爬全表，超标按行号段/神经元拆分为多路并行或改派带 `locate_symbols` 权限代理）；"
    "② **施工派单算术求和**：主窗口编写施工子代理 Prompt 前**必须将所有 `StartLine..EndLine` 行数相加**，单次施工派单必读总和须 **`≤ 1,200 行`、涉及不连续区块 `≤ 6 处`、预计局部编辑 `≤ 10 处`**（严禁将十余处跨区修改包装成“1 个大特性”强塞单代理），超出须硬拆为 `Stage 1A ➔ Stage 1B ➔ Stage 1C` 接力，且每棒交卷后主脑**必跑 `python tools/neural_indexer.py -q` 重刷零漂移行号**；"
    "③ **子代理 `PARTIAL_HANDOVER` 硬熔断与禁自检重读**：子代理执行中一旦累计读取逼近 `2,400 行`（`16 次`读取）或编辑达 `12 次` 仍未收尾，**严禁硬撑触发自动压缩**，须确保当前已改代码语法闭合后立即以 `PARTIAL_HANDOVER` 交卷汇报已完成与剩余坐标供主脑派新沙箱接力；改码自检优先用语法检查与 `git diff --stat`，严禁大段重读已改函数；"
    "④ **硬件水位熔断钩子与 `.memory_cache/SESSION_RELAY.md` 跨会话无损接力**：收到硬件水位告警（`185k` 预警 / `215k` 阻断扩读）或主窗口跨多阶段任务水位过高且无法单次派子代理收尾时，须将【总目标 + 已完成修改坐标 + 剩余待办清单 + 已锁定交互决策】写入 `.memory_cache/SESSION_RELAY.md` 并提示用户新开会话输入“继续”；新会话消费恢复后将其重命名为 `.memory_cache/SESSION_RELAY.consumed.md`。"
)

SYNC_SOP_LINE = (
    "收到“**同步记忆系统 / 封版归档**”指令时，按序闭环：① 更新热/冷记忆文档与单源锚点（冷主档超 `42 KB` 即分卷）；"
    "② **主动评估并按需补充 `PROJECT_NEURONS.json` 锚点、`code_guards` 与 `synaptic_edges`**；"
    "③ 跑绿 `neuron_audit.py --preflight` & `memory_audit.py`；④ 运行 `neural_indexer.py -q`（分卷后带 `--force`）刷新 `hippocampus.db`；⑤ 汇报同步明细。"
)


def build_claude_rule(skill_dir_posix: str) -> str:
    return f"""# 全局执行调度与上下文防压缩准则 (Three-Tier Memory & Context Routing v3.0)

每次收到任务请求时，先评估任务规模与上下文开销（兼容 Claude 原生窗口及通过 `ANTHROPIC_BASE_URL` 接入的 DeepSeek `64k/128k` 模型），按以下两级自动分流：

1. **轻量任务直办（省时省额度，禁过度派发）**
   - 单点问答、代码解释、或目标明确且涉及 `≤ 2` 个文件的小范围修改（预计工具读取总开销 `< 15k Tokens`）：**主对话窗口直接就地极速闭环**，禁止无意义唤醒 `Task` 子智能体。

2. **长链路 / 重度任务自动分包隔离与神经制导协同（严防主/子会话爆仓与套娃）**
   - 凡需跨大文件探路定位、涉及 `≥ 3` 个步骤/模块的长 SOP、需多轮编译/测试试错、或当前会话上下文较高时：
     - **主窗口仅担任总控指挥官**（负责阶段拆解、契约对齐与结果验收）；
     - **丘脑先导·带坐标派单**：若项目含神经路由（`neural_wakeup` / `locate_symbols` 或 `tools/neural_router.py`），派发纯只读 `Explore` 子代理前，**主脑必须先调一次唤醒获取精确行号区间（`StartLine..EndLine`）与关联铁律切片写入 Task Prompt**，杜绝子代理盲搜巨石源码爆窗；
     - **巨型调研分片并行**：十万行级跨多模块大调研须**按神经元/模块拆分为 2~3 个并行 `Task` 子代理分片执行**（需动态反查 `hippocampus.db` 时改派具备 Bash/MCP 权限的 `general-purpose` 子代理）；
     - {GRANULARITY_LINE}
     - **阶段施工闭环与禁递归套娃**：按独立子阶段派发 `general-purpose` 子智能体完成改码与双门禁自测，仅回传 `≤ 1k Tokens` 精炼结论；**仅顶层主窗口可调用 `Task` 派单，子智能体自身严禁递归套娃再派孙代理**。

3. **工具调用严节流（严控 Tool Outputs 膨胀与进程挂死）**
   - **禁盲读巨型文件**：读取 `> 500` 行的文件前，优先调用 `neural_wakeup` / `locate_symbols`（或 `Grep`）确定精确行号区间，再用 `Read`（指定 `offset` 与 `limit`）按需切片读取；改码一律用局部 `Edit`，禁止用 `Write` 全量重吐长源码。
   - **终端日志静默截断与防挂死**：通过 `Bash` 运行测试、构建、审计命令时，优先启用 `-q` / `--quiet` 或仅截取报错与摘要行；自动化脚本调用子进程必须关闭 `stdin`（`DEVNULL`）并设置 `timeout`。

4. **三级记忆脚手架与「同步记忆系统」一键闭环 (`three-tier-memory` v3.0)**
   - 技能脚本路径：`~/.claude/skills/three-tier-memory/scripts/scaffold_memory.py`（当前绝对路径：`{skill_dir_posix}/scripts/scaffold_memory.py`）
   - 为新项目一键建库：`python "{skill_dir_posix}/scripts/scaffold_memory.py" --target-dir "." --ide "claude"`
   - {SYNC_SOP_LINE}"""


def build_codex_rule(skill_dir_posix: str) -> str:
    return f"""# 全局执行调度与上下文防压缩准则 (Three-Tier Memory & Context Routing v3.0)

每次收到任务请求时，先评估任务规模与上下文开销，按以下两级自动分流：

1. **轻量任务直办（省时省额度，禁过度拆分）**
   - 单点问答、代码解释、或目标明确且涉及 `≤ 2` 个文件的小范围修改（预计读取总开销 `< 15k Tokens`）：**主会话直接就地极速闭环**。

2. **长链路 / 重度任务自动分包隔离与神经制导协同（严防主/子会话爆仓与套娃）**
   - 凡需跨大文件探路定位、涉及 `≥ 3` 个步骤/模块的长 SOP、或需多轮编译测试排障时：
     - **主会话仅担任总控指挥官**（负责阶段拆解、契约对齐与结果验收）；
     - **丘脑先导·带坐标派单**：若项目含神经路由，主会话派发只读调研子任务前，**必须先运行一次 `neural_wakeup` / `locate_symbols`**，将精确 `StartLine..EndLine` 与关联铁律切片写入子任务描述；十万行级跨多模块大调研**按神经元边界拆分为 2~3 个并行子任务分片执行**；
     - {GRANULARITY_LINE}
     - **单层分包锁死与门禁闭环**：子代理在独立上下文完成模块改码与双门禁自测后仅回传 `≤ 1k Tokens` 精炼结论；**仅顶层主会话可派发子代理，子代理自身严禁递归套娃再派孙代理**。

3. **工具调用严节流（严控上下文膨胀与进程挂死）**
   - **禁盲读巨型文件**：读取 `> 500` 行的源码或归档前，优先调用 `neural_wakeup` / `locate_symbols`（或 `rg -n`）确定精确起止行号，再按行号切片读取（如 `sed -n 'Start,Endp'` 或分页读取）；修改既有文件一律用 `apply_patch` 局部增量补丁，严禁整文件全量覆写。
   - **终端日志静默截断与防挂死**：运行测试、构建、审计命令时，优先启用 `-q` / `--quiet` 或仅截取报错与末尾摘要；自动化脚本调用子进程必须显式关闭 `stdin`（`DEVNULL`）并设置 `timeout`。

4. **三级记忆脚手架与「同步记忆系统」一键闭环 (`three-tier-memory` v3.0)**
   - 技能脚本路径：`~/.codex/skills/three-tier-memory/scripts/scaffold_memory.py`（当前绝对路径：`{skill_dir_posix}/scripts/scaffold_memory.py`）
   - 为新项目一键建库：`python "{skill_dir_posix}/scripts/scaffold_memory.py" --target-dir "." --ide "codex"`
   - {SYNC_SOP_LINE}"""


def build_gemini_rule(skill_dir_posix: str) -> str:
    return f"""# 全局执行调度与 256k 上下文节流准则 (Three-Tier Memory & Context Routing v3.0)

每次收到任务请求时，先评估任务规模与上下文开销，按以下两级自动分流：

1. **轻量任务直办（省时省额度，禁过度拆分）**
   - 单点问答、代码解释、或目标明确且涉及 `≤ 2` 个文件的小范围修改（预计工具读取总开销 `< 15k Tokens`）：**主对话窗口直接就地极速闭环**。

2. **长链路 / 重度任务自动分包隔离与神经制导协同（严防主/子会话爆仓与套娃）**
   - 凡需跨大文件探路定位、涉及 `≥ 3` 个步骤/模块的长 SOP、或需多轮编译/测试试错时：
     - **主窗口担任总控指挥官**（负责阶段拆解、契约对齐与结果验收）；
     - **丘脑先导·带坐标派单**：派发只读子智能体前，**主脑先调一次 `neural_wakeup` / `locate_symbols` 获取精确 `StartLine..EndLine` 与铁律切片写入派单指令**；十万行级跨模块大调研**按神经元拆分为 2~3 个并行子任务分片执行**；
     - {GRANULARITY_LINE}
     - **单层分包锁死**：子会话完成改码与双门禁自测后仅向主窗口回传 `≤ 1k Tokens` 精炼结论；**仅顶层主窗口可委派子智能体，子智能体自身严禁递归套娃**。

3. **工具调用严节流（严控 Tool calls 膨胀与进程挂死）**
   - **禁盲读巨型文件**：读取 `> 500` 行的文件前，优先调用 `neural_wakeup` / `locate_symbols` 确定行号区间，使用 `read_file`（配合 `offset` / `limit`）按需切片读取；改码一律用局部增量替换（`replace`），禁止用 `write_file` 全量重吐长源码。
   - **终端日志静默截断与防挂死**：运行测试、构建、审计命令时，优先启用 `-q` / `--quiet` 或仅截取报错与关键结论；脚本调用子进程必须关闭 `stdin`（`DEVNULL`）并设置 `timeout`。

4. **三级记忆脚手架与「同步记忆系统」一键闭环 (`three-tier-memory` v3.0)**
   - 技能脚本路径：`~/.gemini/skills/three-tier-memory/scripts/scaffold_memory.py`（当前绝对路径：`{skill_dir_posix}/scripts/scaffold_memory.py`）
   - 为新项目一键建库：`python "{skill_dir_posix}/scripts/scaffold_memory.py" --target-dir "." --ide "gemini"`
   - {SYNC_SOP_LINE}"""


def build_cursor_mdc_rule(skill_dir_posix: str) -> str:
    return f"""---
description: 全局上下文防自动压缩、神经制导子智能体分流与三级记忆准则 (v3.0)
globs:
alwaysApply: true
---

# 全局执行调度与长上下文节流准则 (Three-Tier Memory & Context Routing v3.0)

每次收到任务请求时，先评估任务规模与上下文开销，按以下两级自动分流：

1. **轻量任务直办（省时省额度，禁过度派发）**
   - 单点问答、代码解释、或目标明确且涉及 `≤ 2` 个文件的小范围修改（预计工具读取总开销 `< 15k Tokens`）：**当前主窗口直接就地极速闭环**。

2. **长链路 / 重度任务自动分包隔离与神经制导协同（严防主/子窗口爆仓与套娃）**
   - 凡需跨大文件探路定位、涉及 `≥ 3` 个步骤/模块的长 SOP、或需多轮编译/测试试错时：
     - **主窗口仅担任总控指挥官**（负责阶段拆解、契约对齐与结果验收）；
     - **丘脑先导·带坐标派单**：若项目含神经路由，向只读子代理派单前**主脑先调一次 `neural_wakeup` / `locate_symbols` 将精确 `StartLine..EndLine` 与铁律摘要写入任务指令**；十万行级大调研**按神经元分片并行派发**；
     - {GRANULARITY_LINE}
     - **单层分包锁死**：施工子代理在独立沙箱内跑通双门禁后仅向主窗口汇总 `≤ 1k Tokens` 精炼结论；**仅顶层主窗口可派发子代理，子代理严禁递归套娃**。

3. **工具调用严节流（严控 Tool calls 膨胀与进程挂死）**
   - **禁盲读巨型文件**：读取 `> 500` 行的文件前，优先调用 `neural_wakeup` / `locate_symbols` 或精确搜索确定行号区间（按起止行切片读取）；改码一律用局部增量编辑，禁止全量覆写长源码。
   - **终端日志静默截断与防挂死**：运行测试、构建、审计命令时，优先启用 `-q` / `--quiet` 或仅截取报错与关键结论；脚本调用子进程必须关闭 `stdin`（`DEVNULL`）并设置 `timeout`。

4. **三级记忆脚手架与「同步记忆系统」一键闭环 (`three-tier-memory` v3.0)**
   - 技能脚本路径：`~/.cursor/skills/three-tier-memory/scripts/scaffold_memory.py`（当前绝对路径：`{skill_dir_posix}/scripts/scaffold_memory.py`）
   - 为新项目一键建库：`python "{skill_dir_posix}/scripts/scaffold_memory.py" --target-dir "." --ide "cursor"`
   - {SYNC_SOP_LINE}
"""


def build_opencode_rule(skill_dir_posix: str) -> str:
    return f"""# 全局执行调度与 64k/128k/256k 防压缩准则 (Three-Tier Memory & Context Routing v3.0)

每次收到任务请求时，先评估任务规模与上下文开销（特别适配 DeepSeek-V3 / R1 `64k/128k` 及多模型终端会话），按以下两级自动分流：

1. **轻量任务直办（省时省 Token，禁过度派发）**
   - 单点问答、代码解释、或目标明确且涉及 `≤ 2` 个文件的小范围修改（预计工具读取总开销 `< 12k Tokens`）：**主会话直接就地极速闭环**，禁止启动多余 `task` 子代理。

2. **长链路 / 重度任务自动分包隔离与神经制导协同（严防主/子窗口爆仓与套娃）**
   - 凡需跨大文件探路定位、涉及 `≥ 3` 个步骤/模块的长 SOP、或需多轮编译/测试试错时：
     - **主会话仅担任总控指挥官**（负责阶段拆解、契约对齐与结果验收）；
     - **丘脑先导·带坐标派单**：通过 `task` 派发只读 `explore` 子代理前，**主会话先运行一次 `neural_wakeup` / `locate-symbols` 获取精确 `StartLine..EndLine` 与铁律切片写入派单描述**；十万行级大调研**按神经元拆分为 2~3 个并行 `task` 分片执行**（需动态反查 `hippocampus.db` 时派发具备工具权限的 `general` 子代理）；
     - {GRANULARITY_LINE}
     - **阶段施工与单层防套娃**：通过 `task` 调用 `general` 子代理在独立子上下文完成改码与双门禁自测，仅返回 `≤ 1k Tokens` 精炼摘要；**仅顶层主会话可调用 `task` 派单，子代理严禁递归套娃**。

3. **工具调用严节流（严控上下文、8k 输出红线与进程挂死）**
   - **禁盲读巨型文件**：读取 `> 500` 行的文件前，先运行 `python tools/neural_router.py wakeup` / `locate-symbols` 获取精确行号区间，再用 `read`（指定 `offset` 与 `limit`）按需切片读取；改码一律用局部 `edit` / `patch`，严禁用 `write` 全量重吐长源码。
   - **终端日志静默截断与防挂死**：通过 `bash` 运行测试、构建、审计命令时，优先附加 `-q` / `--quiet` 或仅截取报错与摘要行；脚本调用子进程必须关闭 `stdin`（`DEVNULL`）并设置 `timeout`。

4. **三级记忆脚手架与「同步记忆系统」一键闭环 (`three-tier-memory` v3.0)**
   - 技能脚本路径：`~/.config/opencode/skills/three-tier-memory/scripts/scaffold_memory.py`（当前绝对路径：`{skill_dir_posix}/scripts/scaffold_memory.py`）
   - 为新项目一键建库：`python "{skill_dir_posix}/scripts/scaffold_memory.py" --target-dir "." --ide "opencode"`
   - {SYNC_SOP_LINE}"""


def build_deepseek_agents_rule(skill_dir_posix: str) -> str:
    return f"""# DeepSeek Harness 全局记忆路由与 64k/128k 防爆窗准则 (v3.0)

1. **两级分流、丘脑制导派单与单层防套娃**：`≤ 2` 个文件且 `< 10k Tokens` 的轻量修改在主会话直接闭环；`≥ 3` 步复杂 SOP 或跨巨石文件探路时，主会话先调一次 `neural_wakeup` / `locate_symbols` 将精确 `StartLine..EndLine` 与铁律切片写入子任务 Prompt（十万行大调研按神经元分片并行）；{GRANULARITY_LINE} 子会话跑通双门禁后仅回收 `≤ 800 Tokens` 精炼摘要；**仅顶层主会话可派生子任务，严禁子会话递归套娃**。
2. **编码前强制丘脑突触唤醒**：触碰 `> 500` 行源码前，优先调用 `neural_wakeup` 工具（或 `python tools/neural_router.py wakeup -i "<意图>" -t "<文件:行号>"`）获取精确 `StartLine..EndLine` 与 `< 6 KB` 外科手术铁律胶囊；按需调用 `locate_symbols` 与 `slice_rules`。
3. **切片读取、增量编辑与防挂死**：仅按起止行号切片读取源码；一律使用局部增量补丁编辑，严禁全量重吐整份源码文件（严防触发 `8k` 输出上限截断）；终端命令一律启用 `-q` / `--quiet` 静默输出，脚本调用子进程必须关闭 `stdin`（`DEVNULL`）并设置 `timeout`。
4. **一键脚手架与「同步记忆系统」口令**：`python "{skill_dir_posix}/scripts/scaffold_memory.py" --target-dir "." --ide "deepseek"`；{SYNC_SOP_LINE}"""


# ==============================================================================
# Idempotent Marker Block Operations (Non-Destructive Merge & Uninstall)
# ==============================================================================
def upsert_marked_block(file_path: str, body: str) -> str:
    parent = os.path.dirname(os.path.abspath(file_path))
    os.makedirs(parent, exist_ok=True)
    block = f"{BEGIN_MARKER}\n{body.strip()}\n{END_MARKER}"

    existing = ""
    if os.path.isfile(file_path):
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            existing = f.read()

    b_idx = existing.find(BEGIN_MARKER)
    e_idx = existing.find(END_MARKER)
    if b_idx != -1 and e_idx != -1 and e_idx > b_idx:
        after_end = e_idx + len(END_MARKER)
        updated = existing[:b_idx] + block + existing[after_end:]
        if not updated.endswith("\n"):
            updated += "\n"
        status = "unchanged" if updated == existing else "updated"
    else:
        trimmed = existing.rstrip()
        if trimmed:
            updated = trimmed + "\n\n" + block + "\n"
            status = "merged"
        else:
            updated = block + "\n"
            status = "created"

    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(updated)
    return status


def remove_marked_block(file_path: str) -> str:
    if not os.path.isfile(file_path):
        return "absent"
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        existing = f.read()

    b_idx = existing.find(BEGIN_MARKER)
    e_idx = existing.find(END_MARKER)
    if b_idx == -1 or e_idx == -1 or e_idx < b_idx:
        return "untouched"

    after_end = e_idx + len(END_MARKER)
    prefix = existing[:b_idx].rstrip()
    suffix = existing[after_end:].lstrip("\r\n")
    if prefix and suffix:
        cleaned = prefix + "\n\n" + suffix
    elif prefix:
        cleaned = prefix + "\n"
    elif suffix:
        cleaned = suffix
    else:
        cleaned = ""

    if not cleaned.strip():
        os.remove(file_path)
        return "removed_empty_file"

    if not cleaned.endswith("\n"):
        cleaned += "\n"
    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(cleaned)
    return "stripped_block"


# ==============================================================================
# Clean Skill Folder Deployment (with <SKILL_DIR> Normalized Path Injection)
# ==============================================================================
def install_skill_tree(skill_dest: str, src_dir: str = PAYLOAD_SKILL_DIR) -> str:
    if not os.path.isdir(src_dir):
        raise FileNotFoundError(f"Missing payload skill directory: {src_dir}")

    if os.path.exists(skill_dest):
        shutil.rmtree(skill_dest)
    os.makedirs(os.path.dirname(skill_dest), exist_ok=True)

    shutil.copytree(
        src_dir,
        skill_dest,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store"),
    )

    skill_posix = norm_posix(skill_dest)
    skill_md_path = os.path.join(skill_dest, "SKILL.md")
    if os.path.isfile(skill_md_path):
        with open(skill_md_path, "r", encoding="utf-8") as f:
            md_txt = f.read()
        md_txt = md_txt.replace("<SKILL_DIR>", skill_posix)
        with open(skill_md_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(md_txt)

    pre_commit_tmpl = os.path.join(skill_dest, "templates", "pre-commit.template")
    if os.path.isfile(pre_commit_tmpl):
        with open(pre_commit_tmpl, "rb") as f:
            raw = f.read().replace(b"\r\n", b"\n")
        with open(pre_commit_tmpl, "wb") as f:
            f.write(raw)

    return skill_posix


def install_companion_skill(skills_root: str, skill_name: str) -> Optional[str]:
    """Deploy a single managed companion skill subfolder without touching sibling user skills."""
    src_dir = os.path.join(PAYLOAD_SKILLS_ROOT, skill_name)
    if not os.path.isdir(src_dir):
        return None
    return install_skill_tree(os.path.join(skills_root, skill_name), src_dir=src_dir)


CONTEXT_MONITOR_RUNTIME_FILES: Tuple[str, ...] = (
    "plugin.json",
    "LICENSE",
    "README.md",
    "assets/logo.svg",
    "sidecars/context/sidecar.json",
    "sidecars/context/package.json",
    "sidecars/context/main.mjs",
    "sidecars/context/relay_engine.mjs",
    "sidecars/context/context_report.py",
    "sidecars/context/index.html",
)
CONTEXT_MONITOR_PRESERVE_TOP: Tuple[str, ...] = (".git", ".data", ".env", "node_modules")


def _rmtree_safe(target_dir: str) -> None:
    import stat

    def _retry_remove(func, path):
        try:
            os.chmod(path, stat.S_IWRITE)
            func(path)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(target_dir, onexc=lambda func, path, _exc: _retry_remove(func, path))
    else:
        shutil.rmtree(target_dir, onerror=lambda func, path, _exc_info: _retry_remove(func, path))


def resolve_context_monitor_payload_dir() -> Optional[str]:
    candidates = [
        os.path.join(BUNDLE_ROOT, "payload", "plugins", "desktop-context"),
        os.path.join(os.path.dirname(BUNDLE_ROOT), "plugins", "desktop-context"),
    ]
    for cand in candidates:
        if os.path.isdir(cand) and os.path.isfile(os.path.join(cand, "plugin.json")):
            return cand
    return None


def _ensure_antigravity_plugin_enabled(home_dir: str, plugin_name: str = "desktop-context") -> bool:
    cfg_path = os.path.join(home_dir, ".gemini", "config", "config.json")
    if not os.path.isfile(cfg_path):
        return False
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return False
    if not isinstance(data, dict):
        return False
    plugins = data.get("plugins")
    if not isinstance(plugins, dict):
        return False
    entry = plugins.get(plugin_name)
    if not isinstance(entry, dict) or entry.get("enabled") is not False:
        return False
    entry["enabled"] = True
    with open(cfg_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return True


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _atomic_copy_file_with_verify(src: str, dst: str) -> str:
    """Clear read-only bits if present, write sibling .tmp + os.replace atomically, then verify SHA-256."""
    dst_abs = os.path.abspath(dst)
    os.makedirs(os.path.dirname(dst_abs), exist_ok=True)
    with open(src, "rb") as f:
        src_bytes = f.read()
    src_sha = hashlib.sha256(src_bytes).hexdigest()

    if os.path.exists(dst_abs):
        try:
            st_mode = os.stat(dst_abs).st_mode
            os.chmod(dst_abs, st_mode | stat.S_IWRITE | stat.S_IWUSR)
        except OSError:
            pass

    tmp_path = f"{dst_abs}.{os.getpid()}.tmp"
    try:
        with open(tmp_path, "wb") as tf:
            tf.write(src_bytes)
            tf.flush()
        last_err: Optional[OSError] = None
        for attempt in range(3):
            try:
                os.replace(tmp_path, dst_abs)
                last_err = None
                break
            except PermissionError as exc:
                last_err = exc
                try:
                    os.chmod(dst_abs, stat.S_IWRITE | stat.S_IREAD)
                except OSError:
                    pass
                if attempt < 2:
                    time.sleep(0.05)
        if last_err is not None:
            raise last_err
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise

    dst_sha = _sha256_file(dst_abs)
    if dst_sha != src_sha:
        raise RuntimeError(
            f"SHA-256 verification failed after atomic copy for {norm_posix(dst_abs)}: "
            f"expected {src_sha}, got {dst_sha}"
        )
    return dst_sha


def _verify_dashboard_html_markers(html_path: str) -> None:
    with open(html_path, "r", encoding="utf-8", errors="replace") as f:
        html_txt = f.read()
    required_markers = ('value="ollama"', 'data-emb-preset="ollama"')
    missing = [m for m in required_markers if m not in html_txt]
    if missing:
        raise RuntimeError(
            f"Deployed dashboard HTML assertion failed ({norm_posix(html_path)}): "
            f"missing markers {missing}"
        )


def _parse_positive_int(val: Any) -> Optional[int]:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val if val > 0 else None
    if isinstance(val, str) and val.strip().isdigit():
        num = int(val.strip())
        return num if num > 0 else None
    return None


def _is_pid_alive(pid: int) -> bool:
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if sys.platform.startswith("win"):
        try:
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
            kernel32.OpenProcess.restype = ctypes.c_void_p
            kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
            kernel32.GetExitCodeProcess.restype = ctypes.c_int
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle.restype = ctypes.c_int
            handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
            if not handle:
                return ctypes.get_last_error() == 5  # ERROR_ACCESS_DENIED => alive
            try:
                exit_code = ctypes.c_uint32(0)
                if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    return False
                return int(exit_code.value) == STILL_ACTIVE
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    proc_stat = f"/proc/{int(pid)}/stat"
    if os.path.isfile(proc_stat):
        try:
            with open(proc_stat, "r", encoding="utf-8", errors="ignore") as f:
                raw_stat = f.read()
            rparen = raw_stat.rfind(")")
            if rparen != -1:
                fields = raw_stat[rparen + 1 :].strip().split()
                if fields and fields[0] == "Z":
                    return False
        except OSError:
            pass
    return True


def _get_process_cmdline(pid: int) -> str:
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return ""
    if sys.platform.startswith("win"):
        ps_exe = shutil.which("powershell") or shutil.which("pwsh") or "powershell"
        ps_cmd = f"(Get-CimInstance Win32_Process -Filter 'ProcessId = {int(pid)}').CommandLine"
        try:
            res = subprocess.run(
                [ps_exe, "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if res.returncode == 0:
                return (res.stdout or "").strip()
        except (OSError, subprocess.SubprocessError):
            return ""
        return ""
    try:
        res = subprocess.run(
            ["ps", "-p", str(int(pid)), "-o", "args="],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        if res.returncode == 0:
            return (res.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return ""


def _find_listening_pid_on_loopback_port(port: int) -> Optional[int]:
    port_num = _parse_positive_int(port)
    if port_num is None or port_num > 65535:
        return None
    target_addrs = {
        f"127.0.0.1:{port_num}",
        f"0.0.0.0:{port_num}",
        f"[::1]:{port_num}",
        f"[::]:{port_num}",
        f"*:{port_num}",
    }

    if sys.platform.startswith("win"):
        try:
            res = subprocess.run(
                ["netstat", "-ano"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if res.returncode == 0:
                for line in (res.stdout or "").splitlines():
                    parts = line.split()
                    if len(parts) < 5:
                        continue
                    if parts[0].upper() != "TCP":
                        continue
                    if parts[1].lower() not in target_addrs:
                        continue
                    if parts[3].upper() != "LISTENING":
                        continue
                    found = _parse_positive_int(parts[-1])
                    if found is not None:
                        return found
        except (OSError, subprocess.SubprocessError):
            return None
        return None

    if shutil.which("lsof"):
        try:
            res = subprocess.run(
                ["lsof", "-nP", f"-iTCP:{port_num}", "-sTCP:LISTEN", "-t"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if res.returncode == 0:
                for line in (res.stdout or "").splitlines():
                    found = _parse_positive_int(line.strip())
                    if found is not None:
                        return found
        except (OSError, subprocess.SubprocessError):
            pass

    if shutil.which("ss"):
        try:
            res = subprocess.run(
                ["ss", "-tlnp"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
            )
            if res.returncode == 0:
                for line in (res.stdout or "").splitlines():
                    if any(addr in line for addr in target_addrs):
                        m = re.search(r"pid=(\d+)", line)
                        if m:
                            found = _parse_positive_int(m.group(1))
                            if found is not None:
                                return found
        except (OSError, subprocess.SubprocessError):
            pass

    return None


def restart_resident_desktop_context_sidecar(home_dir: str) -> Dict[str, Any]:
    """Safely hot-restart an old resident desktop-context Sidecar scoped strictly to home_dir."""
    if not home_dir:
        return {
            "restarted": False,
            "method": "none",
            "pid": None,
            "source": "none",
            "skipped_pids": [],
        }
    scoped_home = os.path.abspath(home_dir)
    self_pid = os.getpid()
    parent_pid = os.getppid() if hasattr(os, "getppid") else -1

    candidates: List[Tuple[int, str]] = []
    seen_pids = set()
    skipped_pids: List[int] = []

    def _add_candidate(pid_val: Optional[int], source_label: str) -> None:
        if pid_val is None or pid_val <= 0:
            return
        if pid_val == self_pid or pid_val == parent_pid:
            return
        if pid_val not in seen_pids:
            seen_pids.add(pid_val)
            candidates.append((pid_val, source_label))

    # Source A: <home_dir>/.gemini/antigravity/context_relay/sidecar_endpoint.json
    endpoint_path = os.path.join(
        scoped_home, ".gemini", "antigravity", "context_relay", "sidecar_endpoint.json"
    )
    if os.path.isfile(endpoint_path):
        ep: Any = None
        try:
            with open(endpoint_path, "r", encoding="utf-8") as f:
                ep = json.load(f)
        except Exception:
            ep = None

        if isinstance(ep, dict):
            ep_pid = _parse_positive_int(ep.get("pid"))
            ep_port = _parse_positive_int(ep.get("port"))
            ep_host = str(ep.get("host") or "127.0.0.1").strip().lower()
            ep_token = str(ep.get("token") or "").strip()

            if (
                ep_port is not None
                and 1 <= ep_port <= 65535
                and ep_token
                and ep_host in ("127.0.0.1", "localhost", "::1", "[::1]")
            ):
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                req = urllib.request.Request(
                    f"http://127.0.0.1:{ep_port}/shutdown-for-upgrade",
                    data=b"{}",
                    method="POST",
                    headers={
                        "X-Relay-Token": ep_token,
                        "Content-Type": "application/json",
                    },
                )
                try:
                    with opener.open(req, timeout=1.5) as resp:
                        status_code = getattr(resp, "status", None) or resp.getcode()
                        body_raw = resp.read().decode("utf-8", errors="replace")
                    if status_code == 200:
                        try:
                            resp_data = json.loads(body_raw)
                        except Exception:
                            resp_data = {}
                        if isinstance(resp_data, dict) and resp_data.get("ok") is True:
                            target_pid = _parse_positive_int(resp_data.get("pid")) or ep_pid
                            if target_pid is not None:
                                deadline = time.monotonic() + 1.5
                                while time.monotonic() < deadline:
                                    if not _is_pid_alive(target_pid):
                                        break
                                    time.sleep(0.05)
                                if not _is_pid_alive(target_pid):
                                    print(
                                        _msg(
                                            f"🔄 [desktop-context] 已优雅热重启旧版驻留 Sidecar "
                                            f"(PID {target_pid}, /shutdown-for-upgrade)",
                                            f"🔄 [desktop-context] Gracefully hot-restarted resident Sidecar "
                                            f"(PID {target_pid}, /shutdown-for-upgrade)",
                                        )
                                    )
                                    return {
                                        "restarted": True,
                                        "method": "http_graceful",
                                        "pid": target_pid,
                                        "source": "endpoint_json",
                                        "skipped_pids": [],
                                    }
                                _add_candidate(target_pid, "endpoint_json")
                            else:
                                print(
                                    _msg(
                                        "🔄 [desktop-context] 已优雅热重启旧版驻留 Sidecar (/shutdown-for-upgrade)",
                                        "🔄 [desktop-context] Gracefully hot-restarted resident Sidecar (/shutdown-for-upgrade)",
                                    )
                                )
                                return {
                                    "restarted": True,
                                    "method": "http_graceful",
                                    "pid": None,
                                    "source": "endpoint_json",
                                    "skipped_pids": [],
                                }
                except urllib.error.HTTPError as http_err:
                    try:
                        http_err.close()
                    except Exception:
                        pass
                except Exception:
                    pass

            if ep_pid is not None:
                _add_candidate(ep_pid, "endpoint_json")

    # Source B (fallback when endpoint.json is absent or has no alive PID): sidecar.log port reverse lookup
    has_alive_candidate = any(_is_pid_alive(p) for p, _ in candidates)
    if not has_alive_candidate:
        log_path = os.path.join(
            scoped_home,
            ".gemini",
            "antigravity",
            "sidecar_data",
            "desktop-context",
            "context",
            "logs",
            "sidecar.log",
        )
        if os.path.isfile(log_path):
            try:
                file_size = os.path.getsize(log_path)
                with open(log_path, "rb") as lf:
                    if file_size > 65536:
                        lf.seek(file_size - 65536)
                    tail_txt = lf.read().decode("utf-8", errors="replace")
                port_matches = re.findall(
                    r"\[sidecar\]\s+listening\s+on\s+127\.0\.0\.1:(\d+)", tail_txt
                )
                if port_matches:
                    last_port = _parse_positive_int(port_matches[-1])
                    if last_port is not None:
                        found_pid = _find_listening_pid_on_loopback_port(last_port)
                        _add_candidate(found_pid, "sidecar_log")
            except OSError:
                pass

    # Single-PID cmdline fingerprint check ("main.mjs") before terminating (never global kill, never /T)
    for cand_pid, cand_source in candidates:
        if not _is_pid_alive(cand_pid):
            continue
        cmdline = _get_process_cmdline(cand_pid)
        if "main.mjs" not in cmdline.lower():
            skipped_pids.append(cand_pid)
            continue

        if sys.platform.startswith("win"):
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(cand_pid), "/F"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=5,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError):
                pass
        else:
            try:
                os.kill(cand_pid, signal.SIGTERM)
            except OSError:
                pass

        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            if not _is_pid_alive(cand_pid):
                break
            time.sleep(0.05)

        if not _is_pid_alive(cand_pid):
            print(
                _msg(
                    f"🔄 [desktop-context] 已精准热重启旧版驻留 Sidecar "
                    f"(PID {cand_pid}, source={cand_source}, 单进程指纹 main.mjs 核验通过)",
                    f"🔄 [desktop-context] Hot-restarted resident Sidecar "
                    f"(PID {cand_pid}, source={cand_source}, verified single-PID main.mjs fingerprint)",
                )
            )
            return {
                "restarted": True,
                "method": "pid_terminate",
                "pid": cand_pid,
                "source": cand_source,
                "skipped_pids": skipped_pids,
            }

    return {
        "restarted": False,
        "method": "none",
        "pid": None,
        "source": candidates[0][1] if candidates else "none",
        "skipped_pids": skipped_pids,
    }


def install_context_monitor_plugin(plugin_dest: str, home_dir: str) -> str:
    src_dir = resolve_context_monitor_payload_dir()
    if not src_dir:
        raise RuntimeError(
            "Missing desktop-context plugin payload directory (Fail-Closed: expected payload/plugins/desktop-context)"
        )

    os.makedirs(plugin_dest, exist_ok=True)
    expected_rel_files = set()
    expected_rel_dirs = set()

    for rel_posix in CONTEXT_MONITOR_RUNTIME_FILES:
        parts = rel_posix.split("/")
        src_file = os.path.join(src_dir, *parts)
        if not os.path.isfile(src_file):
            raise FileNotFoundError(f"Missing desktop-context runtime file: {src_file}")
        dst_file = os.path.join(plugin_dest, *parts)
        _atomic_copy_file_with_verify(src_file, dst_file)
        expected_rel_files.add(rel_posix)
        for idx in range(1, len(parts)):
            expected_rel_dirs.add("/".join(parts[:idx]))

    preserve_set = set(CONTEXT_MONITOR_PRESERVE_TOP)
    for dirpath, _dirnames, filenames in os.walk(plugin_dest, topdown=False):
        rel_dir = os.path.relpath(dirpath, plugin_dest)
        rel_dir_posix = "" if rel_dir == "." else rel_dir.replace(os.sep, "/").replace("\\", "/")
        top_part = "" if not rel_dir_posix else rel_dir_posix.split("/", 1)[0]
        if top_part in preserve_set:
            continue
        for fn in filenames:
            if not rel_dir_posix and fn in preserve_set:
                continue
            rel_file = fn if not rel_dir_posix else f"{rel_dir_posix}/{fn}"
            if rel_file not in expected_rel_files:
                fp = os.path.join(dirpath, fn)
                try:
                    os.remove(fp)
                except PermissionError:
                    try:
                        os.chmod(fp, stat.S_IWRITE)
                        os.remove(fp)
                    except OSError:
                        pass
                except OSError:
                    pass
        if rel_dir_posix and rel_dir_posix not in expected_rel_dirs:
            try:
                os.rmdir(dirpath)
            except OSError:
                pass

    dst_index_html = os.path.join(plugin_dest, "sidecars", "context", "index.html")
    _verify_dashboard_html_markers(dst_index_html)
    _ensure_antigravity_plugin_enabled(home_dir, "desktop-context")
    restart_resident_desktop_context_sidecar(home_dir)
    return norm_posix(plugin_dest)


def install_dashboard_web_asset(skill_dest: str) -> str:
    src_dir = resolve_context_monitor_payload_dir()
    if not src_dir:
        raise RuntimeError(
            "Missing desktop-context payload directory for standalone Web dashboard HTML (Fail-Closed)"
        )
    src_html = os.path.join(src_dir, "sidecars", "context", "index.html")
    if not os.path.isfile(src_html):
        raise FileNotFoundError(f"Missing standalone Web dashboard HTML source: {src_html}")
    dst_html = os.path.join(
        skill_dest, "plugins", "desktop-context", "sidecars", "context", "index.html"
    )
    _atomic_copy_file_with_verify(src_html, dst_html)
    _verify_dashboard_html_markers(dst_html)
    return norm_posix(dst_html)


def remove_empty_parents(path: str, stop_at: str) -> None:
    curr = os.path.abspath(path)
    stop_abs = os.path.abspath(stop_at)
    while curr and curr != stop_abs and curr.startswith(stop_abs):
        if os.path.isdir(curr) and not os.listdir(curr):
            try:
                os.rmdir(curr)
            except OSError:
                break
            curr = os.path.dirname(curr)
        else:
            break


# ==============================================================================
# Agent Auto-Detection & Interactive Selection
# ==============================================================================
def resolve_deepseek_base(home_dir: str, custom_deepseek_dir: Optional[str]) -> str:
    if custom_deepseek_dir:
        return os.path.abspath(custom_deepseek_dir)
    return os.path.join(home_dir, ".deepseek-harness")


def detect_installed_agents(
    home_dir: str,
    custom_deepseek_dir: Optional[str] = None,
    for_uninstall: bool = False,
) -> List[str]:
    detected: List[str] = []
    ds_base = resolve_deepseek_base(home_dir, custom_deepseek_dir)

    checks: List[Tuple[str, List[str]]] = [
        (
            "antigravity",
            [
                os.path.join(home_dir, ".gemini", "config"),
                os.path.join(home_dir, ".gemini", "antigravity"),
            ],
        ),
        (
            "claude",
            [
                os.path.join(home_dir, ".claude"),
                os.path.join(home_dir, ".claude.json"),
            ],
        ),
        ("codex", [os.path.join(home_dir, ".codex")]),
        (
            "gemini",
            [
                os.path.join(home_dir, ".gemini", "settings.json"),
                os.path.join(home_dir, ".gemini", "GEMINI.md"),
                os.path.join(home_dir, ".gemini", "skills"),
                os.path.join(home_dir, ".gemini", "extensions"),
            ],
        ),
        ("cursor", [os.path.join(home_dir, ".cursor")]),
        (
            "opencode",
            [
                os.path.join(home_dir, ".config", "opencode"),
                os.path.join(home_dir, ".local", "share", "opencode"),
            ],
        ),
        ("deepseek", [ds_base] if not custom_deepseek_dir else [ds_base, os.path.dirname(ds_base)]),
    ]

    for agent_name, paths in checks:
        if agent_name == "deepseek" and custom_deepseek_dir:
            detected.append("deepseek")
            continue
        if any(os.path.exists(p) for p in paths):
            detected.append(agent_name)

    if for_uninstall and not detected:
        return list(AGENT_ORDER)
    return detected


def prompt_interactive_agents(detected: List[str]) -> List[str]:
    default_targets = detected if detected else ["antigravity"]
    print("\n" + "=" * 74)
    print(
        _msg(
            f"🧠 Three-Tier Memory {INSTALLER_VERSION} + 256k/128k/64k Context-Routing 通用安装器",
            f"🧠 Three-Tier Memory {INSTALLER_VERSION} + 256k/128k/64k Context-Routing Universal Installer",
        )
    )
    print("=" * 74)
    for idx, name in enumerate(AGENT_ORDER, start=1):
        badge = (
            _msg("✅ [已检测到]", "✅ [Detected]")
            if name in detected
            else _msg("   [未检测到]", "   [Not Found]")
        )
        print(f"  [{idx}] {badge} {name:<12} - {AGENT_LABELS[name]}")
    print("-" * 74)
    print(
        _msg(
            "  [D] 仅安装已检测到的目标 (默认: " + ", ".join(default_targets) + ")",
            "  [D] Install detected targets only (default: " + ", ".join(default_targets) + ")",
        )
    )
    print(
        _msg(
            "  [A] 一次性安装全部 7 个 Agent 目标 (All)",
            "  [A] Install all 7 agent targets (All)",
        )
    )
    print(_msg("  [Q] 取消退出", "  [Q] Cancel and quit"))
    print("-" * 74)

    try:
        raw = input(
            _msg(
                "👉 请输入选项 [D / A / 逗号分隔编号如 1,2,7 / Q] (直接回车默认 D): ",
                "👉 Select option [D / A / comma-separated indices e.g. 1,2,7 / Q] (Enter for D): ",
            )
        ).strip()
    except EOFError:
        return default_targets

    if not raw or raw.lower() in ("d", "auto"):
        return default_targets
    if raw.lower() in ("a", "all", "*"):
        return list(AGENT_ORDER)
    if raw.lower() in ("q", "quit", "exit"):
        print(_msg("ℹ️ 已取消操作。", "ℹ️ Operation cancelled."))
        sys.exit(0)

    chosen: List[str] = []
    for token in re.split(r"[,;\s]+", raw):
        if not token:
            continue
        low = token.lower()
        if low.isdigit():
            pos = int(low)
            if 1 <= pos <= len(AGENT_ORDER):
                ag = AGENT_ORDER[pos - 1]
                if ag not in chosen:
                    chosen.append(ag)
            else:
                raise ValueError(
                    _msg(
                        f"无效的编号: {token} (有效范围 1~{len(AGENT_ORDER)})",
                        f"Invalid index: {token} (valid range: 1-{len(AGENT_ORDER)})",
                    )
                )
        elif low in AGENT_LABELS:
            if low not in chosen:
                chosen.append(low)
        else:
            raise ValueError(
                _msg(
                    f"未知的 Agent 名称或编号: {token}",
                    f"Unknown agent name or index: {token}",
                )
            )

    return chosen if chosen else default_targets


def resolve_target_agents(
    agents_arg: Optional[str],
    yes_flag: bool,
    home_dir: str,
    custom_deepseek_dir: Optional[str],
    uninstall_flag: bool,
) -> List[str]:
    is_tty = bool(sys.stdin and sys.stdin.isatty() and sys.stdout and sys.stdout.isatty())
    detected = detect_installed_agents(home_dir, custom_deepseek_dir, for_uninstall=uninstall_flag)

    if agents_arg is None:
        if is_tty and not yes_flag:
            return prompt_interactive_agents(detected)
        return detected if detected else ["antigravity"]

    spec = agents_arg.strip().lower()
    if spec == "all":
        return list(AGENT_ORDER)
    if spec == "auto":
        if detected:
            return detected
        if is_tty and not yes_flag:
            return prompt_interactive_agents(detected)
        return ["antigravity"]

    parsed: List[str] = []
    for item in spec.split(","):
        name = item.strip().lower()
        if not name:
            continue
        if name not in AGENT_LABELS:
            valid = ", ".join(["auto", "all"] + AGENT_ORDER)
            raise ValueError(
                _msg(
                    f"不支持的 --agents 目标 '{name}'。可选值: {valid}",
                    f"Unsupported --agents target '{name}'. Valid options: {valid}",
                )
            )
        if name not in parsed:
            parsed.append(name)
    if not parsed:
        raise ValueError(_msg("--agents 参数不能为空。", "--agents cannot be empty."))
    return parsed


# ==============================================================================
# Per-Agent Install & Uninstall Handlers
# ==============================================================================
ANTIGRAVITY_HOOK_KEY = "three-tier-memory-context-guard"


def build_antigravity_hook_entry(py_cmd: str) -> Dict[str, object]:
    base_cmd = f"{py_cmd} -B skills/three-tier-memory/scripts/context_guard_hook.py"
    return {
        "SessionStart": [
            {
                "type": "command",
                "command": f"{base_cmd} --event SessionStart",
                "timeout": 10,
            }
        ],
        "PreInvocation": [
            {
                "type": "command",
                "command": f"{base_cmd} --event PreInvocation",
                "timeout": 10,
            }
        ],
        "PreToolUse": [
            {
                "matcher": "read_file",
                "hooks": [
                    {
                        "type": "command",
                        "command": f"{base_cmd} --event PreToolUse",
                        "timeout": 10,
                    }
                ],
            },
            {
                "matcher": "run_command",
                "hooks": [
                    {
                        "type": "command",
                        "command": f"{base_cmd} --event PreToolUse",
                        "timeout": 5,
                    }
                ],
            },
        ],
        "Stop": [
            {
                "type": "command",
                "command": f"{base_cmd} --event Stop",
                "timeout": 10,
            }
        ],
    }


def upsert_antigravity_hooks(hooks_json_path: str, py_cmd: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(hooks_json_path)), exist_ok=True)
    data: Dict[str, object] = {}
    if os.path.isfile(hooks_json_path):
        try:
            with open(hooks_json_path, "r", encoding="utf-8") as f:
                raw = f.read().strip()
                if raw:
                    loaded = json.loads(raw)
                    if isinstance(loaded, dict):
                        data = loaded
        except Exception:
            data = {}

    data[ANTIGRAVITY_HOOK_KEY] = build_antigravity_hook_entry(py_cmd)
    with open(hooks_json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def remove_antigravity_hooks(hooks_json_path: str) -> None:
    if not os.path.isfile(hooks_json_path):
        return
    try:
        with open(hooks_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return
    if not isinstance(data, dict) or ANTIGRAVITY_HOOK_KEY not in data:
        return
    del data[ANTIGRAVITY_HOOK_KEY]
    if not data:
        os.remove(hooks_json_path)
    else:
        with open(hooks_json_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")


def install_agent(
    agent: str,
    home_dir: str,
    custom_deepseek_dir: Optional[str] = None,
    no_context_monitor: bool = False,
) -> None:
    if agent == "antigravity":
        skills_root = os.path.join(home_dir, ".gemini", "config", "skills")
        skill_dir = os.path.join(skills_root, "three-tier-memory")
        rule_file = os.path.join(home_dir, ".gemini", "config", "rules", "context-routing.md")
        hooks_file = os.path.join(home_dir, ".gemini", "config", "hooks.json")
        plugin_dir = os.path.join(home_dir, ".gemini", "config", "plugins", "desktop-context")
        skill_posix = install_skill_tree(skill_dir)
        companion_installed: List[Tuple[str, str]] = []
        for companion_name in ANTIGRAVITY_COMPANION_SKILLS:
            comp_posix = install_companion_skill(skills_root, companion_name)
            if comp_posix:
                companion_installed.append((companion_name, comp_posix))
        os.makedirs(os.path.dirname(rule_file), exist_ok=True)
        with open(PAYLOAD_RULE_FILE, "r", encoding="utf-8") as f:
            rule_txt = f.read()
        with open(rule_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(rule_txt if rule_txt.endswith("\n") else rule_txt + "\n")
        upsert_antigravity_hooks(hooks_file, preferred_python_cmd())
        print(f"✅ [antigravity] Skill -> {skill_posix}")
        for companion_name, comp_posix in companion_installed:
            print(f"                 Skill -> {comp_posix} ({companion_name})")
        print(f"                 Rule  -> {norm_posix(rule_file)} (trigger: always_on)")
        print(f"                 Hooks -> {norm_posix(hooks_file)} ({ANTIGRAVITY_HOOK_KEY})")
        if not no_context_monitor:
            if not resolve_context_monitor_payload_dir():
                raise RuntimeError(
                    _msg(
                        "[antigravity] 未找到 desktop-context 插件载荷 (payload/plugins/desktop-context)，拒绝静默跳过安装 (Fail-Closed)",
                        "[antigravity] Missing desktop-context plugin payload (payload/plugins/desktop-context); refusing to skip silently (Fail-Closed)",
                    )
                )
            plugin_posix = install_context_monitor_plugin(plugin_dir, home_dir)
            print(f"✅ [antigravity] Context Monitor Plugin ({INSTALLER_VERSION}) -> {plugin_posix}")
            print(
                _msg(
                    "                 Tip   -> 重开/刷新 Antigravity 侧边栏即可立享 Context Usage 四合一总控台",
                    "                 Tip   -> Reopen or refresh the Antigravity sidebar to launch the 4-in-1 Context Usage Hub",
                )
            )
        else:
            print(
                _msg(
                    "ℹ️  [antigravity] 已按 --no-context-monitor 跳过 desktop-context 上下文监视器安装",
                    "ℹ️  [antigravity] Skipped desktop-context monitor plugin installation (--no-context-monitor)",
                )
            )
        return

    if agent == "claude":
        skill_dir = os.path.join(home_dir, ".claude", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".claude", "CLAUDE.md")
        skill_posix = install_skill_tree(skill_dir)
        dash_html = None if no_context_monitor else install_dashboard_web_asset(skill_dir)
        st = upsert_marked_block(rule_file, build_claude_rule(skill_posix))
        print(f"✅ [claude]      Skill -> {skill_posix}")
        print(f"                 Rule  -> {norm_posix(rule_file)} ({st})")
        if dash_html:
            print(f"                 UI    -> {dash_html}")
        return

    if agent == "codex":
        skill_dir = os.path.join(home_dir, ".codex", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".codex", "AGENTS.md")
        skill_posix = install_skill_tree(skill_dir)
        dash_html = None if no_context_monitor else install_dashboard_web_asset(skill_dir)
        st = upsert_marked_block(rule_file, build_codex_rule(skill_posix))
        print(f"✅ [codex]       Skill -> {skill_posix}")
        print(f"                 Rule  -> {norm_posix(rule_file)} ({st})")
        if dash_html:
            print(f"                 UI    -> {dash_html}")
        return

    if agent == "gemini":
        skill_dir = os.path.join(home_dir, ".gemini", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".gemini", "GEMINI.md")
        skill_posix = install_skill_tree(skill_dir)
        dash_html = None if no_context_monitor else install_dashboard_web_asset(skill_dir)
        st = upsert_marked_block(rule_file, build_gemini_rule(skill_posix))
        print(f"✅ [gemini]      Skill -> {skill_posix}")
        print(f"                 Rule  -> {norm_posix(rule_file)} ({st})")
        if dash_html:
            print(f"                 UI    -> {dash_html}")
        return

    if agent == "cursor":
        skill_dir = os.path.join(home_dir, ".cursor", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".cursor", "rules", "context-routing.mdc")
        skill_posix = install_skill_tree(skill_dir)
        dash_html = None if no_context_monitor else install_dashboard_web_asset(skill_dir)
        os.makedirs(os.path.dirname(rule_file), exist_ok=True)
        with open(rule_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(build_cursor_mdc_rule(skill_posix))
        print(f"✅ [cursor]      Skill -> {skill_posix}")
        print(f"                 Rule  -> {norm_posix(rule_file)} (alwaysApply: true)")
        if dash_html:
            print(f"                 UI    -> {dash_html}")
        return

    if agent == "opencode":
        skill_dir = os.path.join(home_dir, ".config", "opencode", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".config", "opencode", "AGENTS.md")
        skill_posix = install_skill_tree(skill_dir)
        dash_html = None if no_context_monitor else install_dashboard_web_asset(skill_dir)
        st = upsert_marked_block(rule_file, build_opencode_rule(skill_posix))
        print(f"✅ [opencode]    Skill -> {skill_posix}")
        print(f"                 Rule  -> {norm_posix(rule_file)} ({st})")
        if dash_html:
            print(f"                 UI    -> {dash_html}")
        return

    if agent == "deepseek":
        ds_base = resolve_deepseek_base(home_dir, custom_deepseek_dir)
        skill_dir = os.path.join(ds_base, "skills", "three-tier-memory")
        skill_posix = install_skill_tree(skill_dir)
        dash_html = None if no_context_monitor else install_dashboard_web_asset(skill_dir)
        os.makedirs(ds_base, exist_ok=True)

        addon_src = os.path.join(PAYLOAD_DEEPSEEK_DIR, "SYSTEM_PROMPT_ADDON.md")
        addon_dst = os.path.join(ds_base, "SYSTEM_PROMPT_ADDON.md")
        with open(addon_src, "r", encoding="utf-8") as f:
            addon_txt = f.read().replace("<SKILL_DIR>", skill_posix)
        with open(addon_dst, "w", encoding="utf-8", newline="\n") as f:
            f.write(addon_txt)

        for fname in ("deepseek_function_tools.json", "deepseek_harness_adapter.py"):
            src_f = os.path.join(PAYLOAD_DEEPSEEK_DIR, fname)
            dst_f = os.path.join(ds_base, fname)
            with open(src_f, "r", encoding="utf-8") as f:
                txt = f.read()
            with open(dst_f, "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)

        agents_md = os.path.join(ds_base, "AGENTS.md")
        st = upsert_marked_block(agents_md, build_deepseek_agents_rule(skill_posix))
        print(f"✅ [deepseek]    Kit   -> {norm_posix(ds_base)}/")
        print(f"                 Files -> SYSTEM_PROMPT_ADDON.md, deepseek_function_tools.json, deepseek_harness_adapter.py, AGENTS.md ({st})")
        if dash_html:
            print(f"                 UI    -> {dash_html}")
        return


def uninstall_agent(agent: str, home_dir: str, custom_deepseek_dir: Optional[str] = None) -> None:
    if agent == "antigravity":
        skills_root = os.path.join(home_dir, ".gemini", "config", "skills")
        skill_dir = os.path.join(skills_root, "three-tier-memory")
        rule_file = os.path.join(home_dir, ".gemini", "config", "rules", "context-routing.md")
        hooks_file = os.path.join(home_dir, ".gemini", "config", "hooks.json")
        plugin_dir = os.path.join(home_dir, ".gemini", "config", "plugins", "desktop-context")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        for companion_name in ANTIGRAVITY_COMPANION_SKILLS:
            comp_dir = os.path.join(skills_root, companion_name)
            if os.path.exists(comp_dir):
                shutil.rmtree(comp_dir)
        if os.path.isfile(rule_file):
            os.remove(rule_file)
        remove_antigravity_hooks(hooks_file)
        if os.path.exists(plugin_dir):
            _rmtree_safe(plugin_dir)
        print(
            _msg(
                "🗑️  [antigravity] 已移除三层记忆技能、auto-swarm 编排技能、context-routing.md、hooks.json 水位熔断钩子与 desktop-context 插件",
                "🗑️  [antigravity] Removed three-tier-memory skill, auto-swarm skill, context-routing.md, hooks.json watermark guard hooks, and desktop-context plugin",
            )
        )
        return

    if agent == "claude":
        skill_dir = os.path.join(home_dir, ".claude", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".claude", "CLAUDE.md")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        st = remove_marked_block(rule_file)
        print(
            _msg(
                f"🗑️  [claude]      已移除技能目录；CLAUDE.md 状态: {st} (用户自定义规则 100% 保留)",
                f"🗑️  [claude]      Removed skill directory; CLAUDE.md status: {st} (100% of custom rules preserved)",
            )
        )
        return

    if agent == "codex":
        skill_dir = os.path.join(home_dir, ".codex", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".codex", "AGENTS.md")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        st = remove_marked_block(rule_file)
        print(
            _msg(
                f"🗑️  [codex]       已移除技能目录；AGENTS.md 状态: {st} (用户自定义规则 100% 保留)",
                f"🗑️  [codex]       Removed skill directory; AGENTS.md status: {st} (100% of custom rules preserved)",
            )
        )
        return

    if agent == "gemini":
        skill_dir = os.path.join(home_dir, ".gemini", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".gemini", "GEMINI.md")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        st = remove_marked_block(rule_file)
        print(
            _msg(
                f"🗑️  [gemini]      已移除技能目录；GEMINI.md 状态: {st}",
                f"🗑️  [gemini]      Removed skill directory; GEMINI.md status: {st}",
            )
        )
        return

    if agent == "cursor":
        skill_dir = os.path.join(home_dir, ".cursor", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".cursor", "rules", "context-routing.mdc")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        if os.path.isfile(rule_file):
            os.remove(rule_file)
        print(
            _msg(
                "🗑️  [cursor]      已移除技能目录与 context-routing.mdc",
                "🗑️  [cursor]      Removed skill directory and context-routing.mdc",
            )
        )
        return

    if agent == "opencode":
        skill_dir = os.path.join(home_dir, ".config", "opencode", "skills", "three-tier-memory")
        rule_file = os.path.join(home_dir, ".config", "opencode", "AGENTS.md")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        st = remove_marked_block(rule_file)
        print(
            _msg(
                f"🗑️  [opencode]    已移除技能目录；AGENTS.md 状态: {st}",
                f"🗑️  [opencode]    Removed skill directory; AGENTS.md status: {st}",
            )
        )
        return

    if agent == "deepseek":
        ds_base = resolve_deepseek_base(home_dir, custom_deepseek_dir)
        skill_dir = os.path.join(ds_base, "skills", "three-tier-memory")
        if os.path.exists(skill_dir):
            shutil.rmtree(skill_dir)
        for fname in (
            "SYSTEM_PROMPT_ADDON.md",
            "deepseek_function_tools.json",
            "deepseek_harness_adapter.py",
        ):
            fp = os.path.join(ds_base, fname)
            if os.path.isfile(fp):
                os.remove(fp)
        st = remove_marked_block(os.path.join(ds_base, "AGENTS.md"))
        remove_empty_parents(os.path.join(ds_base, "skills"), stop_at=home_dir)
        print(
            _msg(
                f"🗑️  [deepseek]    已清理套件目录 {norm_posix(ds_base)}；AGENTS.md 状态: {st}",
                f"🗑️  [deepseek]    Cleaned harness kit directory {norm_posix(ds_base)}; AGENTS.md status: {st}",
            )
        )
        return


# ==============================================================================
# Non-Destructive MCP Registration (--bind-mcp) & Project Init (--init-project)
# ==============================================================================
def upsert_json_mcp_server(json_path: str, server_name: str, entry: Dict[str, object]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    data: Dict[str, object] = {}
    if os.path.isfile(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            raw = f.read().strip()
            if raw:
                loaded = json.loads(raw)
                if isinstance(loaded, dict):
                    data = loaded

    mcp_map = data.get("mcpServers")
    if not isinstance(mcp_map, dict):
        mcp_map = {}
        data["mcpServers"] = mcp_map
    mcp_map[server_name] = entry

    with open(json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def remove_json_mcp_server(json_path: str, server_name: str) -> None:
    if not os.path.isfile(json_path):
        return
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return
    if not isinstance(data, dict):
        return
    mcp_map = data.get("mcpServers")
    if isinstance(mcp_map, dict) and server_name in mcp_map:
        del mcp_map[server_name]
        with open(json_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")


def upsert_codex_toml_mcp(toml_path: str, py_cmd: str, args_list: List[str]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(toml_path)), exist_ok=True)
    args_toml = ", ".join(json.dumps(a, ensure_ascii=False) for a in args_list)
    block = (
        f"{TOML_MCP_BEGIN}\n"
        f"[mcp_servers.{MCP_SERVER_NAME}]\n"
        f"command = {json.dumps(py_cmd)}\n"
        f"args = [{args_toml}]\n"
        f"{TOML_MCP_END}"
    )

    existing = ""
    if os.path.isfile(toml_path):
        with open(toml_path, "r", encoding="utf-8", errors="replace") as f:
            existing = f.read()

    b_idx = existing.find(TOML_MCP_BEGIN)
    e_idx = existing.find(TOML_MCP_END)
    if b_idx != -1 and e_idx != -1 and e_idx > b_idx:
        updated = existing[:b_idx] + block + existing[e_idx + len(TOML_MCP_END) :]
    else:
        sec_re = re.compile(
            r"(?ms)^\[mcp_servers\.(?:\"neural-memory-router\"|neural-memory-router)\]\s*\n.*?(?=^\[|\Z)"
        )
        if sec_re.search(existing):
            updated = sec_re.sub(lambda _m: block + "\n", existing, count=1)
        else:
            trimmed = existing.rstrip()
            updated = (trimmed + "\n\n" + block + "\n") if trimmed else (block + "\n")

    if not updated.endswith("\n"):
        updated += "\n"
    with open(toml_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(updated)


def remove_codex_toml_mcp(toml_path: str) -> None:
    if not os.path.isfile(toml_path):
        return
    with open(toml_path, "r", encoding="utf-8", errors="replace") as f:
        existing = f.read()
    b_idx = existing.find(TOML_MCP_BEGIN)
    e_idx = existing.find(TOML_MCP_END)
    if b_idx == -1 or e_idx == -1 or e_idx < b_idx:
        return
    prefix = existing[:b_idx].rstrip()
    suffix = existing[e_idx + len(TOML_MCP_END) :].lstrip("\r\n")
    cleaned = (prefix + "\n\n" + suffix) if (prefix and suffix) else (prefix + "\n" if prefix else suffix)
    if not cleaned.strip():
        os.remove(toml_path)
    else:
        with open(toml_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(cleaned if cleaned.endswith("\n") else cleaned + "\n")


def bind_mcp_for_agents(
    project_dir: str,
    agents: List[str],
    home_dir: str,
    uninstall: bool = False,
) -> None:
    proj_abs = os.path.abspath(project_dir)
    proj_posix = norm_posix(proj_abs)
    mcp_script = f"{proj_posix}/tools/neural_mcp_server.py"
    py_cmd = preferred_python_cmd()
    args_list = [mcp_script, "--project-root", proj_posix]
    entry = {"command": py_cmd, "args": args_list}

    json_targets: List[Tuple[str, str]] = []
    if "antigravity" in agents:
        json_targets.append(("antigravity", os.path.join(home_dir, ".gemini", "config", "mcp_config.json")))
    if "claude" in agents:
        json_targets.append(("claude", os.path.join(proj_abs, ".mcp.json")))
    if "gemini" in agents:
        json_targets.append(("gemini", os.path.join(home_dir, ".gemini", "settings.json")))
    if "cursor" in agents:
        json_targets.append(("cursor", os.path.join(home_dir, ".cursor", "mcp.json")))

    for ag_name, cfg_path in json_targets:
        if uninstall:
            remove_json_mcp_server(cfg_path, MCP_SERVER_NAME)
            print(
                _msg(
                    f"🔌 [{ag_name}] 已从 {norm_posix(cfg_path)} 移除 MCP 服务 {MCP_SERVER_NAME}",
                    f"🔌 [{ag_name}] Removed MCP server {MCP_SERVER_NAME} from {norm_posix(cfg_path)}",
                )
            )
        else:
            upsert_json_mcp_server(cfg_path, MCP_SERVER_NAME, entry)
            print(
                _msg(
                    f"🔌 [{ag_name}] 已无损挂载 MCP 服务 -> {norm_posix(cfg_path)}",
                    f"🔌 [{ag_name}] Non-destructively registered MCP server -> {norm_posix(cfg_path)}",
                )
            )

    if "codex" in agents:
        codex_toml = os.path.join(home_dir, ".codex", "config.toml")
        if uninstall:
            remove_codex_toml_mcp(codex_toml)
            print(
                _msg(
                    f"🔌 [codex] 已从 {norm_posix(codex_toml)} 移除 MCP 服务 {MCP_SERVER_NAME}",
                    f"🔌 [codex] Removed MCP server {MCP_SERVER_NAME} from {norm_posix(codex_toml)}",
                )
            )
        else:
            upsert_codex_toml_mcp(codex_toml, py_cmd, args_list)
            print(
                _msg(
                    f"🔌 [codex] 已无损挂载 MCP 服务 -> {norm_posix(codex_toml)}",
                    f"🔌 [codex] Non-destructively registered MCP server -> {norm_posix(codex_toml)}",
                )
            )


def run_init_project(project_dir: str) -> None:
    proj_abs = os.path.abspath(project_dir)
    os.makedirs(proj_abs, exist_ok=True)
    scaffold_py = os.path.join(PAYLOAD_SKILL_DIR, "scripts", "scaffold_memory.py")
    if not os.path.isfile(scaffold_py):
        raise FileNotFoundError(f"Missing scaffold script: {scaffold_py}")

    proj_name = os.path.basename(proj_abs.rstrip("/\\")) or "MyProject"
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [
        sys.executable,
        "-B",
        scaffold_py,
        "--target-dir",
        proj_abs,
        "--project-name",
        proj_name,
        "--ide",
        "all",
    ]
    print(
        _msg(
            f"\n🏗️  正在初始化项目 {INSTALLER_VERSION} 三级记忆与神经路由底盘: {norm_posix(proj_abs)}",
            f"\n🏗️  Initializing Three-Tier Memory & Neural Router {INSTALLER_VERSION} chassis: {norm_posix(proj_abs)}",
        )
    )
    res = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, timeout=30, check=False)
    if res.returncode != 0:
        raise RuntimeError(
            _msg(
                f"scaffold_memory.py 执行失败 (exit code {res.returncode})",
                f"scaffold_memory.py failed (exit code {res.returncode})",
            )
        )


# ==============================================================================
# CLI Entrypoint
# ==============================================================================
def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            f"Three-Tier Memory {INSTALLER_VERSION} + 256k/128k/64k Context-Routing "
            "Universal Multi-Agent Installer | 跨平台一键多智能体安装器"
        )
    )
    p.add_argument(
        "--lang",
        choices=("auto", "en", "zh"),
        default="auto",
        help="Output language: auto (detect from OS locale), en, or zh | 输出语言：auto（自动识别系统语言）/ en / zh",
    )
    p.add_argument(
        "--agents",
        default=None,
        help=(
            "Target agents: auto | all | comma-separated list "
            "(antigravity,claude,codex,gemini,cursor,opencode,deepseek) | "
            "目标智能体：auto | all | 逗号分隔列表"
        ),
    )
    p.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help=(
            "Non-interactive mode (auto-detects installed agents when --agents is omitted) | "
            "零交互静默执行（未指定 --agents 时默认按 auto 自动探测安装）"
        ),
    )
    p.add_argument(
        "--home",
        default=None,
        help=(
            "Custom home directory <HOME> for sandbox testing or multi-user setups (defaults to ~) | "
            "自定义用户主目录 <HOME>（用于沙箱隔离测试或多用户配置，默认当前系统 ~）"
        ),
    )
    p.add_argument(
        "--deepseek-dir",
        default=None,
        help=(
            "Custom DeepSeek Harness target directory (defaults to <HOME>/.deepseek-harness) | "
            "自定义 DeepSeek Harness 投放目录（默认 <HOME>/.deepseek-harness）"
        ),
    )
    p.add_argument(
        "--init-project",
        default=None,
        metavar="PROJECT_DIR",
        help=(
            "Initialize three-tier memory scaffold in <PROJECT_DIR> via scaffold_memory.py --ide all | "
            "一键在目标项目执行 scaffold_memory.py --target-dir <PROJECT_DIR> --ide all"
        ),
    )
    p.add_argument(
        "--bind-mcp",
        default=None,
        metavar="PROJECT_DIR",
        help=(
            "Non-destructively register <PROJECT_DIR>/tools/neural_mcp_server.py in target agent MCP configs | "
            "将 <PROJECT_DIR>/tools/neural_mcp_server.py 无损注册到目标智能体 MCP 配置文件"
        ),
    )
    p.add_argument(
        "--no-context-monitor",
        action="store_true",
        help=(
            "Skip desktop-context monitor plugin and standalone Web dashboard installation (enabled by default) | "
            "跳过 desktop-context 上下文监视器插件与独立 Web 总控台静态页自动安装（默认一键全自动安装）"
        ),
    )
    p.add_argument(
        "--uninstall",
        action="store_true",
        help=(
            "Non-destructively uninstall three-tier-memory skills, desktop-context plugin, and marked rule blocks "
            "(preserves 100%% of user rules) | "
            "无损卸载 three-tier-memory 技能目录、desktop-context 插件与标记规则块（100%% 保留用户手写规则）"
        ),
    )
    return p


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()
    _set_installer_lang(args.lang)

    home_dir = os.path.abspath(os.path.expanduser(args.home)) if args.home else os.path.abspath(os.path.expanduser("~"))
    try:
        targets = resolve_target_agents(
            agents_arg=args.agents,
            yes_flag=args.yes,
            home_dir=home_dir,
            custom_deepseek_dir=args.deepseek_dir,
            uninstall_flag=args.uninstall,
        )
    except ValueError as exc:
        sys.stderr.write(_msg(f"❌ 参数错误: {exc}\n", f"❌ Argument error: {exc}\n"))
        return 2

    action_label = (
        _msg("无损卸载 (Uninstall)", "Uninstall")
        if args.uninstall
        else _msg("一键部署 (Install / Upgrade)", "Install / Upgrade")
    )
    print(
        _msg(
            f"🚀 [{action_label}] {INSTALLER_VERSION} | HOME={norm_posix(home_dir)} | 目标智能体: {', '.join(targets)}",
            f"🚀 [{action_label}] {INSTALLER_VERSION} | HOME={norm_posix(home_dir)} | Targets: {', '.join(targets)}",
        )
    )

    try:
        for ag in targets:
            if args.uninstall:
                uninstall_agent(ag, home_dir, custom_deepseek_dir=args.deepseek_dir)
            else:
                install_agent(
                    ag,
                    home_dir,
                    custom_deepseek_dir=args.deepseek_dir,
                    no_context_monitor=args.no_context_monitor,
                )

        if args.init_project and not args.uninstall:
            run_init_project(args.init_project)

        if args.bind_mcp:
            bind_mcp_for_agents(args.bind_mcp, targets, home_dir, uninstall=args.uninstall)
    except (RuntimeError, FileNotFoundError) as exc:
        sys.stderr.write(
            _msg(
                f"❌ 安装器终止 ({INSTALLER_VERSION}): {exc}\n",
                f"❌ Installer aborted ({INSTALLER_VERSION}): {exc}\n",
            )
        )
        return 1

    if args.uninstall:
        print(
            _msg(
                f"✨ 操作全部完成！({INSTALLER_VERSION} 无损卸载)",
                f"✨ Done! ({INSTALLER_VERSION} non-destructive uninstall complete)",
            )
        )
    else:
        print(
            _msg(
                f"✨ 操作全部完成！已部署版本: {INSTALLER_VERSION} | 目标智能体: {', '.join(targets)}",
                f"✨ Done! Deployed version: {INSTALLER_VERSION} | Targets: {', '.join(targets)}",
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
