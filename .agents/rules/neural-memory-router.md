---
description: L0 脑干常驻神经记忆路由与 256k 防压缩母仓契约 (v3.1.2)：强制通过丘脑突触路由器获取精确行号与铁律微胶囊，严守子代理算术行号预算、PARTIAL_HANDOVER 熔断与 256k 硬件水位 Hook 守护，通过 tools/sync_and_pack.py 维护母仓与本机 ~/.gemini/config/ 双向同步，提交前必过双门禁。
trigger: always_on
---

# 🧠 L0 脑干常驻本能：Lossless 3-Tier Memory 母仓路由与 256k 防压缩契约 (v3.1.5)

本工作区为 **`Lossless 3-Tier Memory & Context Governance Hub`** 研发母仓，统一收纳三级记忆核心引擎、7 端通用一键安装器 (`installer/`) 与 `desktop-context` 256k 监控侧边栏源码 (`plugins/desktop-context/`)。本规则常驻 L0 系统层，**免疫长上下文自动压缩**。

## 1. 编码与排障前：强制先调「丘脑突触唤醒」（严禁盲扫巨石文件）
- **第一步必做**：优先调用本地 MCP 工具 `neural_wakeup`（若 MCP 未加载则运行 CLI 等价命令，macOS/Linux 可将 `python` 换为 `python3`）：
  - **MCP 调用**：`neural_wakeup(intent="<任务意图>", targets=["<文件名:行号 或 函数名>"])`
  - **CLI 等价**：`python tools/neural_router.py wakeup -i "<任务意图>" -t "<文件:行号或函数名>"`
- **按需精调**：
  - 查函数/类精确定义行号：`locate_symbols(query="<函数名>")` 或 `python tools/neural_router.py locate-symbols <函数名>`，随后仅按精确行号区间读取目标代码。
  - 调阅某条历史铁律完整推导：`slice_rules(rule_ids=[1, 2])` 或 `python tools/neural_router.py slice-rules 1 2`（毫秒级 `byte_offset` 直切）。
- **对话发生长上下文自动压缩后**：若丢失早前细节，立即重调一次 `neural_wakeup` `0.1 秒` 满血重装靶标上下文。

## 2. 长上下文防压缩、神经制导派单与子沙箱隔离纪律（硬性红线，严防主/子窗口爆仓与套娃）
1. **【长 SOP 分包 + 主脑读取硬封顶 + 丘脑先导带坐标派单】**：凡涉及 **≥ 3 个步骤/模块**或需多轮调试的复杂任务，顶层主窗口仅承担“**总控拆解与阶段验收**”：
   - **主窗口自身源码读取硬封顶（`≤ 4 次 / ≤ 600 行`）与 `Orchestrator` 接管**：复杂任务下主窗口自身对业务源码的 `read_file` **累计严禁超过 `4 次`（总计 `≤ 600 行`）**，仅靠 `neural_wakeup` / `locate_symbols` 获取起止行号后**必须立即调用 `invoke_subagent` 派子代理深读**；若处于带 `plan_execute_protocol` / `exit_plan_mode` 的 `Orchestrator` 模式，本规则优先级更高——**严禁在主窗口 `Exploring` 阶段亲自通读数千行源码**，Plan 阶段调研须委派 `research` 子代理完成并立即 `exit_plan_mode`，由执行阶段按 `Stage 1A ➔ Stage 1B` 派发 `self` 子沙箱施工（严禁在主窗口直接堆叠数十次读写）；
   - **主脑先唤醒再派单 + 只读调研累计封顶**：向纯只读子智能体（如 `research` / `Explore`，无 CLI/MCP 权限）派单前，**主脑必须先调用一次 `neural_wakeup` / `locate_symbols`**，将精确源码行号区间（`StartLine..EndLine`）与核心铁律切片写入 Prompt；**单只读子代理派单必读区间总和须 `≤ 1,600 行`、沙箱内累计 `read_file` 严禁超过 `2,500 行`（`≤ 12 次`调用）**，严禁无坐标顺藤摸瓜爬全表；
   - **大调研按神经元/行号段分片并行**：跨多模块或单巨石文件跨度 `> 1,600 行` 的大调研严禁单子代理硬扛，须**拆分为 2~3 个并行子代理分片执行**（若中途需动态反查未知符号行号，派发具备 `locate_symbols` 权限的 `self` / `general-purpose` 子代理）；
   - **派单前算术行号求和硬预算与阶段间行号重校准（禁“伪单特性伞包”）**：子代理扣除底噪与客户端提前压缩缓冲后净安全预算仅 `~150k Tokens`。主脑编写施工子代理 Prompt 前，**必须将 Prompt 内列出的所有 `StartLine..EndLine` 行数算术求和**：单施工子代理**派单必读总和必须 `≤ 1,200 行`、涉及不连续区块 `≤ 6 处`、预计局部编辑 `≤ 10 处`**（严禁将十余处跨区修改冠以“1 个大特性”强塞单代理）！超标须硬拆为 `Stage 1A ➔ Stage 1B ➔ Stage 1C` 顺序接力；前序子代理改完大文件交卷后，主脑派下一棒前**必须先运行 `python tools/neural_indexer.py -q` 重刷海马体并重取最新零漂移行号**；
   - **子代理内部硬熔断与无损分段交棒（`PARTIAL_HANDOVER`）**：子代理在沙箱执行中一旦**累计读取逼近 `2,400 行`（或 `read_file` 达 `16 次`）或局部编辑达 `12 次`** 而任务未全部完成，**严禁死磕硬撑触发 `256k` 自动压缩**！必须立即收尾当前已改逻辑并跑通语法校验，主动以 `PARTIAL_HANDOVER` 交卷汇报「已完成坐标 + 剩余待改坐标」，由主脑重刷行号后派新子代理接力；
   - **256k 硬件水位钩子与 `.memory_cache/SESSION_RELAY.md` 自动跨会话无损接力**：系统挂载有 `256k` 硬件水位钩子（`185k` 预警 / `215k` 拦截扩读 / `Stop` 自动接力）。收到硬件水位告警或主窗口推进跨阶段大任务水位过高时，若无法通过单次 `invoke_subagent` 收尾，须将首行 `<!-- AUTO_RELAY: READY -->` 及【总目标 + 已完成修改坐标 + 剩余待办清单 + 已锁定交互决策】写入 `.memory_cache/SESSION_RELAY.md` 后直接结束本轮回复，由 `Stop` 钩子联动 `desktop-context` Sidecar 自动拉起全新 `256k` 会话接力（纯 CLI 或关闭自动接力时提示用户新开会话输入“继续”）；新会话消费恢复后须将其重命名为 `.memory_cache/SESSION_RELAY.consumed.md`；
   - **施工门禁闭环与单层防套娃**：独立子阶段改码派发 `self` / `general-purpose` 子代理在沙箱内完成修改并跑通双门禁后，仅向主窗口汇报 **`≤ 1k Tokens`** 精炼结论；**仅顶层主窗口可派发子智能体，子智能体自身严禁递归套娃再派生孙智能体**。
2. **【禁大文件盲读、禁手写扫行脚本、禁全量重吐与禁自检重读】**：对 **`> 500` 行**的源码或冷分卷，严禁整段盲扫或绕过符号索引手写临时扫行脚本，必须先通过 `neural_wakeup` / `locate_symbols` / `slice_rules` 获取精确行号或切片按需读取；修改既有源码**一律用局部增量编辑（`edit_file` / `Edit` / `apply_patch`），严禁用全量覆写（`write_file` / `Write`）重吐全文件**；改码自检优先依赖语法检查、门禁脚本与 `git diff --stat`，**严禁改完后再把数百行函数重新 `read_file` 通读一遍**。
3. **【终端输出静默截流与子进程防挂死】**：运行测试、构建、审计命令时，**严禁向标准输出倾倒长篇正常日志**（优先加 `--quiet` / `-q` 或仅截取报错与摘要行）；自动化脚本调用子进程必须显式关闭标准输入（`stdin=DEVNULL`）并设置 `timeout`。

## 3. 分层记忆架构与写入侧滑动窗口纪律
1. **Tier-1 滑动窗口热中枢 (`PROJECT_HANDOVER.md`, 恒定 `<= 340 行 & <= 44 KB`)**：仅保留架构总纲、神经域簇不变量导览与**最近活跃铁律滚动窗口（上限 `40~45` 条）**。新增 `Rule N+1` 超出窗口时执行“进一退一”，滑出条目永久留存于 `docs/RULES_RADAR_INDEX.md`。
2. **Tier-1.5 全量铁律单行雷达索引 (`docs/RULES_RADAR_INDEX.md`)**：收录 `Rule 1 ~ 最新` 全量单行高密度避坑雷达与冷分卷映射，零信息丢失。
3. **Tier-2/3 冷归档分卷库 (`docs/CRITICAL_RULES_ARCHIVE.md` & `docs/CHANGELOG_ARCHIVE.md`)**：活跃冷主档严格受控于 **`<= 44 KB` (`< 46,080 B` 单次读取硬上限)** 且 `< 800 / 1,200 行`；超限时按半纪元归档至 `docs/rules/` 或 `docs/changelogs/`。
4. **有向突触图谱 (`docs/PROJECT_NEURONS.json` v3.0)**：维护核心神经元、`code_guards` 作用域守卫与 `synaptic_edges` 跨中枢有向权重边；海马体索引 `.memory_cache/hippocampus.db` 由 `tools/neural_indexer.py` 自动增量维护（已入 `.gitignore`）。

## 4. 根目录卫生与提交前双核物理门禁（零妥协红线）
- **根目录防污染**：根目录受 Git 跟踪文件严禁超过 `32` 个，严禁在根目录遗留 `check_* / test_* / tmp_* / walkthrough.md`。
- **单源对账与双门禁验收**：每次完成功能或架构演进、准备提交前，**必须**依次运行并确保 `0 错误、0 警告`：
  1. `python tools/neuron_audit.py --preflight`（或 `--validate`）
  2. `python tools/memory_audit.py`
  3. `python tools/neural_indexer.py -q`（静默刷新海马体索引缓存）

## 5. 口令联动：「同步记忆系统 / 封版归档」五步一键原子闭环 SOP
仅在用户明确要求“**同步记忆系统 / 同步记忆库 / 封版归档**”时触发（日常调试迭代勿擅自篡改版本号与铁律），触发后**必须按序全量闭环**：
1. **三级文档与 45KB 字节墙治理**：同步更新 `docs/CRITICAL_RULES_ARCHIVE.md`、`docs/CHANGELOG_ARCHIVE.md`、`docs/RULES_RADAR_INDEX.md` 与 `PROJECT_HANDOVER.md`（热窗口进一退一 + 更新所有版本/最高 Rule 号与入口源码锚点；冷主档逼近 `42~45 KB` 立即半纪元分卷）；
2. **神经拓扑主动审计补齐 (`docs/PROJECT_NEURONS.json`)**：核查本轮新增/修改的核心函数与底层不变量，按需补充 `anchor_symbols`、`code_guards` 正则守卫与跨模块 `synaptic_edges` 有向突触边（若无新增底层契约须在回复中明示）；
3. **双核物理门禁验收**：运行 `python tools/neuron_audit.py --preflight` 与 `python tools/memory_audit.py` 确保 `0 错误、0 警告`；
4. **海马体全量刷新**：运行 `python tools/neural_indexer.py -q`（若发生过冷文档分卷切分或跨文件大重构，强制带 `--force` 参数）刷新 `.memory_cache/hippocampus.db`；
5. **交卷汇报**：在回复中列出本次同步的版本号、Rule 编号、`PROJECT_NEURONS.json` 增改项、双门禁结果与海马体收录统计。

## 6. 母仓与本机全局生效环境双向同步约定 (`tools/sync_and_pack.py`)
- **母仓单源版本锚点**：`tools/sync_and_pack.py` 中的 `VERSION` 与三级记忆文档保持 100% 单源对齐，且全程通过 `os.path.expanduser("~")` 动态解析路径，**严禁在任何源码、模板或文档中硬编码个人用户名路径**。
- **双向同步与打包冒烟指令**：
  1. **母仓修改后重打包 + 7 端隔离冒烟验收**：`python tools/sync_and_pack.py --pack --verify`（自动构建 `dist/three-tier-memory-v3.0-universal-bundle.zip`，强控 `.sh` / `pre-commit*` 纯 LF 行尾与 `0o100755` 权限，并在临时沙箱验证 7 端部署、`install_windows.ps1` 防挂死与 `desktop-context` 单测）。
  2. **母仓推送至本机全局生效 (`~/.gemini/config/`)**：`python tools/sync_and_pack.py --push-live`（将 `installer/payload/{skills,rules}` 与 `plugins/desktop-context` 推送至本机真实运行目录）。
  3. **本机线上热修拉回母仓归档**：`python tools/sync_and_pack.py --pull-live`（从 `~/.gemini/config/` 拉回母仓并同步 `tools/` 引擎脚本，随后跑通双门禁入库）。
