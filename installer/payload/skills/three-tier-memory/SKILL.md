---
name: three-tier-memory
description: 工业级三级记忆滑动窗口底盘与仿生左右脑神经路由体系 v3.1.5 (Lossless 3-Tier Memory & Biomimetic Neural Router) 规范与一键脚手架。支持热记忆滑动窗口、45KB 字节墙分卷、海马体多格式代码与 Markdown/JSON/YAML/TOML/SQL/Shell 符号索引、丘脑有向突触扩散与离线同义词桥接、artifact_guards 声明式产出物与视觉基线门禁、单卡原子结单 memory_seal (7 工具 Stdio MCP)、星型联邦 hub_broadcast、20,000 全库向量 NumPy 批量直扫、本地 GPU Ollama + qwen3-embedding:4b (2560 维、--keep-alive 3m、免 NO_PROXY 回环直通) 离线向量引擎、图形面板 Tab 4 实时表单免保存 Ping 验活、Ollama 2560d 一键预设与前后端跨驱动源防串味纠偏，以及覆盖升级自动精准热重启驻留 Sidecar（POST /shutdown-for-upgrade + 单 PID main.mjs 指纹校验）、WebView 零缓存响应头与物理三源镜像原子校验。当用户提到“建立记忆系统”、“交接文档”、“项目记忆”、“防遗忘”、“神经路由”或初始化/升级项目记忆时使用。
---

# 工业级三级记忆中枢 + 仿生神经路由体系 (v3.1.5)

本规范专为 **十万行级源码、数百至上千条工程铁律的超长周期 AI 协同研发工程** 设计。彻底根治传统定长记忆在演进后期的 **写入侧熵增死锁**、**单次 `read_file` 45KB 截断盲区**、**巨石文件盲扫与全脑神经元误爆** 以及 **256k 长会话自动压缩遗忘** 四大顽疾。

---

## 一、v3.1.5 全栈仿生分层拓扑

```text
Lossless 3-Tier Memory + Biomimetic Neural Router Architecture (v3.1.5)
├─ 🧠 第零级 (L0): 脑干常驻层 (.agents/rules/neural-memory-router.md，~1.0k Tokens)
│   └─ trigger: always_on，免疫 256k 对话自动压缩；强制先调丘脑唤醒、禁盲扫巨石源码、提交前必过双门禁
├─ ⚡ 神经路由与全脑协同层: 丘脑/海马体左脑精确路由 + 右脑语义情景联邦 + 单卡原子结单 (零强制依赖 Python 标准库)
│   ├─ tools/neural_indexer.py    # 毫秒级增量编译 .memory_cache/hippocampus.db (代码/Markdown/JSON/YAML/TOML/SQL/Shell 符号 + byte_offset + FTS5)
│   ├─ tools/neural_router.py     # CLI/API: wakeup / slice-rules / locate-symbols (< 6 KB 微胶囊 + 离线双语/图谱同义词桥接 + 胼胝体融合)
│   ├─ tools/right_brain.py       # 右脑: 章节树 + 情景/语义结晶 + --collapse-relays + hub_broadcast + 20,000 全库向量 NumPy 直扫 + 本地 Ollama/云端向量
│   ├─ tools/memory_seal.py       # 单卡一键原子结单分账引擎 (或 scripts/seal_memory.py: 四档同步+42KB预检分卷+双门禁回滚+双脑刷新)
│   └─ tools/neural_mcp_server.py # Stdio MCP Server (左脑 3 工具 + 右脑 3 工具 + 第 7 工具 memory_seal 共 7 工具)
├─ 🔥 第一级 (Tier-1): 热记忆·滑动窗口中枢 (PROJECT_HANDOVER.md，恒定 <= 340 行 & <= 44 KB)
│   ├─ 1. 项目定位与核心技术架构 (核心模块、神经元映射、数据流拓扑)
│   ├─ 2. N 大底层工程铁律精炼速查清单 (神经域簇不变量总纲 + 最近活跃铁律滚动窗口 30~45 条，进一退一)
│   ├─ 3. 近期核心版本演进精要 | 4. 下一步推进路线 | 5. 新会话无缝交接引导词 (<= 18 行)
├─ 📡 第 1.5 级 (Tier-1.5): 全量铁律单行雷达总表 (docs/RULES_RADAR_INDEX.md)
│   └─ 100% 收录 Rule 1 ~ 最新编号的单行高密度避坑雷达与冷分卷映射，支撑 Rule 1000+ 零信息丢失
├─ ❄️ 第二级 (Tier-2): 冷记忆·字节墙受控分卷库 (活跃主档严格 <= 44~45 KB，100% 适配单次 read_file)
│   ├─ docs/CRITICAL_RULES_ARCHIVE.md # 当前活跃纪元详案 (<= 800 行 & <= 45.0 KB = 46,080 B)
│   ├─ docs/rules/RULES_XXX_YYY.md    # 半纪元/百条纪元固化分卷 (由海马体 byte_offset O(1) 毫秒级直切)
│   ├─ docs/CHANGELOG_ARCHIVE.md      # 近代活跃版本演进详案 (<= 1,200 行 & <= 45.0 KB)
│   └─ docs/changelogs/               # 早期与中期阶段归档分卷
└─ 🪨 第三级 (Tier-3): 基底层·有向突触图谱与版本化 Git 双核门禁
    ├─ docs/PROJECT_NEURONS.json      # Schema v3.0: neurons + anchor_symbols + code_guards + synaptic_edges
    └─ tools/githooks/pre-commit      # 纯 LF 受控钩子: 暂存区自动联检 neuron_audit.py & memory_audit.py
```

---

## 二、六大底层核心运作铁律 (v3.1.5)

### 铁律 1：热记忆“滑动窗口”解除定长死锁 (`<= 340 行 & <= 44 KB`)
- **进一退一动态呼吸**：`PROJECT_HANDOVER.md` 第二节只保留 **神经域簇不变量导览 + 最近活跃铁律滚动窗口（30~45 条）**。每新增 `Rule N+1`，将滑出窗口的旧条目留存于 `docs/RULES_RADAR_INDEX.md`，使热记忆体积永久恒定在 `~24 ~ 34 KB`，即使迭代至 `Rule 1000+` 也绝不触发写侧爆表死锁。

### 铁律 2：二级冷归档“行数 + 45KB UTF-8 字节墙”双控分卷
- Agent 的 `read_file` 单次调用硬上限为 **800 行 或 46,080 Bytes (45.0 KB)**。仅控行数会导致高密度技术中文在 300 行即突破 75 KB 被静默截断。
- **双控红线**：`docs/CRITICAL_RULES_ARCHIVE.md`（`<= 800 行`）与 `docs/CHANGELOG_ARCHIVE.md`（`<= 1,200 行`）的 UTF-8 体积均严禁超过 **45.0 KB**（预警线 **42.0 KB**）；逼近预警线时立即执行半纪元分卷。

### 铁律 3：编码前强制「丘脑突触唤醒 + 海马体精准直读」
- **严禁盲扫巨石文件**：修改复杂代码前，优先调用 `neural_wakeup(intent, targets)`：
  1. **靶心定位 + 侧抑制 (Lateral Inhibition)**：精确识别宿主函数（如 65,000 行文件中的 `L4224..L5522`），静默无关神经元，彻底消除全脑扇出噪音；
  2. **1 跳有向突触扩散 (Spreading Activation)**：沿 `synaptic_edges` 推送高权重下游耦合契约预警；
  3. **冷库 `byte_offset` 切片**：毫秒级附带 Top 关联 `Rule` 的底层防线原文，总输出严格收敛于 `< 6 KB`。

### 铁律 4：全域真实作用域守卫、产出物基线门禁与状态机注释剥离 (`neuron_audit.py` v3.1.5)
- 废除固定行数截断窗口，采用全文件 Ruby（`module/class/def..end` + Heredoc 免疫）、Python（缩进栈 + 三引号免疫）、C/JS/TS/Go/Rust/HTML（花括号深度栈）及全品类 `Markdown / JSON / YAML / TOML / SQL / Shell` 章节与键值区间解析器提取完整作用域（支持 `code_guards.scope`）；
- 剥离行尾 `#`、`//` 与 `=begin..=end`、`/*..*/` 块注释，同时保护字符串字面量与 Ruby `"#{expr}"` 插值，以精确标识符边界匹配杜绝子串误报；
- 支持 `artifact_guards` 声明式产出物门禁（文件体积、JSON 指标断言与零依赖图像宽高/ROI 视觉基线校验，运行 `python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts` 触发）。

### 铁律 5：跨文档单源事实 (SSoT) 与神经图谱闭合对账 (`memory_audit.py` v3.0)
- 自动核验 `PROJECT_HANDOVER.md`、`docs/RULES_RADAR_INDEX.md`、`docs/CRITICAL_RULES_ARCHIVE.md`、`docs/CHANGELOG_ARCHIVE.md` 及核心源码入口的版本号与最高 `Rule` 编号 100% 对齐，并阻断 `PROJECT_NEURONS.json` 中的任何越界或悬空 `Rule` 引用。

### 铁律 6：L0 脑干「256k 防压缩、神经制导派单与子沙箱防套娃纪律」+ Git `pre-commit` 双门禁
- `.agents/rules/neural-memory-router.md` 设置 `trigger: always_on` 常驻系统提示层（天然免疫自动压缩），硬性执行 **256k 防压缩与神经制导子代理协同纪律**：
  1. **长 SOP 强制子智能体分包 + 主窗读取硬封顶 + 算术行号硬预算 + `PARTIAL_HANDOVER` 熔断**：凡涉及 `>= 3` 个步骤/模块或需多轮调试的复杂任务，顶层主窗口仅负责“总控拆解与阶段验收”，**主窗口自身对业务源码读取严禁超 `4 次 / 600 行`**（即使处于 `Orchestrator` 内置 `plan_execute_protocol` / `exit_plan_mode` 规划态，也严禁在主窗口通读数千行源码，须靠 `neural_wakeup` / `locate_symbols` 取行号后委派 `research` 子代理探路并立即 `exit_plan_mode` 分阶段派 `self` 子沙箱施工）。派发纯只读子代理（如 `research` / `Explore`，无命令行与 MCP 权限）前，**主脑必须先调一次 `neural_wakeup` / `locate_symbols` 获取精确 `StartLine..EndLine` 与铁律切片写入派单 Prompt**（单只读代理派单必读总和 `<= 1,600 行`、沙箱累计读取 `<= 2,500 行 / <= 12 次`，禁顺藤摸瓜爬全表；跨度过大按行号段/神经元拆分为多路并行或改派带 `locate_symbols` 权限代理）；主脑编写施工子代理 Prompt 前**必须将所有 `StartLine..EndLine` 行数相加**，单次施工派单必读总和须 **`<= 1,200 行`、不连续区块 `<= 6 处`、预计局部修改 `<= 10 处`**（严禁将十余处跨区修改冠以“1 个大特性”强塞单代理），超出须硬拆为 `Stage 1A -> Stage 1B -> Stage 1C` 接力，阶段交接时主脑先运行 `python tools/neural_indexer.py -q` 重刷零漂移行号再派下一棒；子代理执行中若累计读取逼近 `2,400 行`（`16 次`）或编辑达 `12 次` 仍未收尾，**严禁硬撑触发自动压缩**，须确保当前已改代码语法闭合后立即以 `PARTIAL_HANDOVER` 交卷汇报已完成与剩余坐标供主脑派新沙箱接力；施工子代理跑通双门禁后仅汇报 `<= 1k Tokens` 精炼摘要；**单层分包锁死，子代理自身严禁递归套娃再派生孙代理**；
  2. **禁大文件盲读、全量重吐与自检大段重读**：对 `> 500` 行源码或冷分卷严禁整段盲扫，先调 `neural_wakeup` / `locate_symbols` / `slice_rules` 获取精确区间按需读取；修改既有源码一律使用局部增量编辑（`edit_file` / `Edit` / `apply_patch`），严禁用全量覆写重吐全文件；改码自检优先用语法检查、门禁脚本与 `git diff --stat`，严禁把改过的数百行函数重新 `read_file` 通读一遍；
  3. **终端输出静默截流与子进程防挂死**：运行测试、构建、审计命令时严禁向 stdout 倾倒长篇正常日志（优先加 `-q` / `--quiet` 或仅截取报错与摘要行）；自动化脚本调用子进程必须显式关闭 `stdin`（如 `DEVNULL`）并设置 `timeout`，严防后台永久挂起；
  4. **256k 硬件水位熔断传感器 Hook (`hooks.json` + `context_guard_hook.py`) 与 `.memory_cache/SESSION_RELAY.md` 跨会话无损接力**：Antigravity 全局挂载 `SessionStart` / `PreInvocation` / `PreToolUse` 水位传感器（`185k` 预警 / `215k` 拦截扩读且精准识别 `STEP_CHECKPOINT` 压缩后水位重置）。收到硬件水位告警或主窗口推进跨阶段大任务水位过高且无法单次派子代理收尾时，须将【总目标 + 已完成修改坐标 + 剩余待办清单 + 已锁定交互决策】写入 `.memory_cache/SESSION_RELAY.md` 并提示用户新开会话输入“继续”；新会话自动挂载并消费该文件后将其重命名为 `.memory_cache/SESSION_RELAY.consumed.md`。
- 提交时 `tools/githooks/pre-commit` 自动针对暂存区快照（`--staged`）联检 `neuron_audit.py` 与 `memory_audit.py`。

---

## 三、一键初始化与 MCP 挂载工作流

### 1. 为新项目一键部署完整 v3.1.5 体系
将 `<SKILL_DIR>` 替换为本技能所在目录（例如 `~/.gemini/config/skills/three-tier-memory`、`~/.claude/skills/three-tier-memory` 或 `~/.codex/skills/three-tier-memory`；macOS/Linux 可将 `python` 替换为 `python3`）：
```bash
python "<SKILL_DIR>/scripts/scaffold_memory.py" \
    --target-dir "." \
    --project-name "YourProject" \
    --version "v1.0.0" \
    --tech-stack "TypeScript, Python" \
    --ide "all"
```
> 自动生成热/冷记忆、雷达总表、`PROJECT_NEURONS.json` v3.0（含 `artifact_guards` 产出物门禁支持）、`tools/` 七大核心引擎脚本（含右脑 `right_brain.py` 与单卡原子结单 `memory_seal.py`）、跨平台纯 LF `pre-commit`（自动探测 `python3`/`python`）、全主流 AI 编程工具规则桥接（Antigravity `.agents/rules/`、Claude Code `CLAUDE.md`、Codex/OpenCode/DeepSeek `AGENTS.md`、Gemini CLI `GEMINI.md`、Cursor `.cursor/rules/`、Windsurf、Kiro、Copilot），并预编译 `.memory_cache/hippocampus.db`。

### 2. 挂载本地 Stdio MCP 路由服务（跨 Agent 通用）
在对应客户端的 MCP 配置文件中添加（Antigravity: `~/.gemini/config/mcp_config.json`；Gemini CLI: `~/.gemini/settings.json`；Claude Code: 项目 `.mcp.json` 或 `~/.claude.json`；Cursor: `.cursor/mcp.json`；Codex/OpenCode: 对应 MCP 配置；macOS/Linux 下可将 `"command"` 设为 `"python3"`）：
```json
{
  "mcpServers": {
    "neural-memory-router": {
      "command": "python",
      "args": [
        "<PROJECT_ROOT>/tools/neural_mcp_server.py",
        "--project-root",
        "<PROJECT_ROOT>"
      ]
    }
  }
}
```

### 3. 日常研发与提交前门禁命令速查
```bash
# 1) 编码前：丘脑突触唤醒 / 符号定位 / 冷库规则直切 (macOS/Linux 可用 python3)
python tools/neural_router.py wakeup -i "修改意图描述" -t "src/core.py:500"
python tools/neural_router.py locate-symbols target_function_name
python tools/neural_router.py slice-rules 1 2

# 2) 「同步记忆系统 / 封版归档」五步一键原子闭环（推荐单卡一键原子结单，或手工分步校核）
python tools/memory_seal.py --card .memory_cache/seal_card.json --auto-split --pretty
# （等价通过第 7 MCP 工具 `memory_seal` 调用，或技能脚本 `scripts/seal_memory.py`；双门禁失败自动回滚）
# 独立双核物理门禁 + 产出物/视觉基线契约（严格模式）+ 海马体全量刷新：
python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts
python tools/memory_audit.py --strict-drift
python tools/neural_indexer.py -q
```

### 4. 🟣 右脑速查（文稿章节树 + 万级全库向量直扫 + 本地 GPU 离线引擎 + 星型联邦与 `hub_broadcast`）
- **免配置默认模式 + 万级全库直扫**：默认启用本地 `local_idf` + SQLite FTS5，并内置离线双语/图谱同义词桥接；全库向量直扫基线扩展至 **`20,000`** 条（存在 NumPy 时自动启用连续矩阵批量点积 `_batch_dot_blobs_with_query` 毫秒级直扫，云端跨洋冷握手超时加固至 `4.5s`）。
- **推荐主力：本地 GPU 零成本离线向量引擎（`Ollama` + `qwen3-embedding:4b`，2560 维）**：
  - 具备 `--keep-alive 3m` 闲置 3 分钟自动释放显存、`<0.35s` 未启动本机回环 TCP 预探针极速短路降级、`15s/120s` 显存冷加载超时宽限，以及本机回环 `ProxyHandler({})` **开箱免配 `NO_PROXY` 直通**；配置以 `0600` 权限存放在仓库外 `~/.gemini/config/right_brain_config.json`，全项目通用：
- **图形面板 Tab 4 实时表单免保存 Ping 验活与跨驱动源防串味 (`v3.1.4`)**：
  - `⚙️ 向量与设置` 新增「**🚀 本地显卡 Ollama 2560d**」一键预设按钮；支持基于当前表单实时参数的**免保存即点即测 Ping 验活**（留空 API Key 自动复用磁盘已存密钥，表单密钥经 `0600` 临时文件安全透传），精准展示驱动源 / 模型 / 接口地址 / 维度 / 耗时或经脱敏的具体 HTTP 状态码 / 服务未启动 / 超时原因；前后端联动执行跨驱动源切换防串味纠偏（自动清理异源残留模型名与接口地址，兼容 `AQ.*` 官方 Google Key）。
- **覆盖升级精准热重启、WebView 零缓存与三源物理镜像 (`v3.1.5`)**：
  - 安装器覆盖升级与母仓热推自动执行驻留 Sidecar 精准热重启（优先 `POST /shutdown-for-upgrade` 令牌鉴权优雅退场，历史版本按 `sidecar_endpoint.json` / `sidecar.log` 作用域双源 PID 反查 + 单 PID `main.mjs` 指纹校验零误杀）；WebView 与独立总控台统一注入 `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` + `X-TTM-UI-Version` 零缓存响应头并在面板展示版本号徽标；`installer/payload/plugins/desktop-context/` 10 文件物理镜像与母仓及发行包强制 SHA-256 三源全等，缺载荷 Fail-Closed 并执行原子写后 SHA-256 与 UI 关键锚点回读自检。
  ```bash
  # 配置本地 GPU Ollama 2560 维离线向量引擎（亦支持 --provider gemini / --provider openai 云端备选）
  python tools/right_brain.py config --provider ollama --base-url "http://127.0.0.1:11434" --model "qwen3-embedding:4b" --keep-alive 3m

  # 一键真实连通性验活（看到 live_ping: OK ... dim=2560 即 100% 跑通）
  python tools/right_brain.py status --root . --ping

  # 跨模型/从 local_idf 升级后，一键全库换芯重算向量
  python tools/right_brain.py backfill-embeddings --root . --limit 2000
  ```
- **星型联邦绑定、接力折叠与 `hub_broadcast` 置顶状态槽广播**（支持 `spoke | hub | mesh` 三档角色与 SQL 物理硬墙隔离防串味）：
  ```bash
  # 绑定同项目多部门星型联邦（spoke 只读本部门+hub广播 / hub 全域只读+定向广播）
  python tools/right_brain.py bind --project "your-project" --dept "core-team" --role spoke

  # 里程碑结晶并折叠在途接力检查点
  python tools/right_brain.py memorize --title "阶段方案定版" --summary "核心结论" --collapse-relays

  # hub 节点发布全局置顶状态槽单向广播（按 --slot 幂等覆写）并查看生效广播
  python tools/right_brain.py memorize --title "阶段发布公告" --summary "统一约束与窗口说明" --broadcast --slot "release_policy"
  python tools/right_brain.py broadcasts --root .
  ```
- **MCP 7 工具直调**：左脑 3 工具（`neural_wakeup` / `locate_symbols` / `slice_rules`）+ 右脑 3 工具（`right_brain_memorize` 含 `supersedes_ids`、`--collapse-relays` 与 `hub_broadcast`、`right_brain_recall`、`right_brain_federation`）+ 第 7 工具 `memory_seal`（单卡原子结单分账）。

---

## 四、进阶参考文档
- 架构原理与仿生路由机制详解：[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- 滑动窗口归档、半纪元分卷与 v2->v3 迁移实战：[docs/BEST_PRACTICES.md](docs/BEST_PRACTICES.md)
