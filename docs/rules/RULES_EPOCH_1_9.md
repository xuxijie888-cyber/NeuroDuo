# Lossless 3-Tier Memory & Context Governance Hub - 底层工程血泪规则历史归档分卷 (Rule 1 ~ Rule 9)

> **纪元归档定位 (`v3.0.0 ~ v3.0.2`)**：本分卷封存母仓第 1 ~ 9 条底层工程血泪规则的完整详案（因半纪元归档切分自 `docs/CRITICAL_RULES_ARCHIVE.md`）。
> - **当前活跃纪元详案 (Rule 10 ~ Rule 20)**：详见 [CRITICAL_RULES_ARCHIVE.md](../CRITICAL_RULES_ARCHIVE.md)
> - **全量单行雷达总表 (Rule 1 ~ Rule 20)**：详见 [RULES_RADAR_INDEX.md](../RULES_RADAR_INDEX.md)

---

### Rule 1: 热记忆进一退一滑动窗口与二级冷归档 45KB UTF-8 字节墙双控分卷契约 (CRITICAL·v3.0.0)
- **踩坑血泪**：
  1. **写侧定长死锁**：传统全量堆叠模式在项目迭代至数十上百条规则后，`PROJECT_HANDOVER.md` 必然突破行数硬红线，导致“不删旧规则无法提交、删旧规则丢失历史记忆”的熵增死锁；
  2. **读侧 45KB 静默截断盲区**：主流 Agent 的 `read_file` 单次调用硬上限为 **`800 行` 或 `46,080 Bytes (45.0 KB)`**。高密度中文技术文档在 ~350 行即可突破 `50~75 KB`，仅控制行数会导致后半段铁律被静默截断漏读。
- **底层防线与工业级规范**：
  1. **Tier-1 热中枢滑动窗口 (`<= 340 行 & <= 44.0 KB`)**：`PROJECT_HANDOVER.md` 第二节仅保留神经域簇不变量总纲与最近活跃铁律滚动窗口（`30~45` 条，进一退一），滑出条目永久沉淀于 `docs/RULES_RADAR_INDEX.md`（Tier-1.5 全量单行雷达总表，支撑 `Rule 1000+` 零丢失）；
  2. **Tier-2 冷归档行+字节双控红线**：`docs/CRITICAL_RULES_ARCHIVE.md`（`<= 800 行`）与 `docs/CHANGELOG_ARCHIVE.md`（`<= 1,200 行`）的 UTF-8 净体积均严禁突破 **`45.0 KB (46,080 B)`**（预警线 **`42.0 KB = 43,008 B`**），逼近预警线时立即切分半纪元分卷至 `docs/rules/` 或 `docs/changelogs/`；
  3. **物理门禁强校验**：由 `verify_memory_health.py` / `tools/memory_audit.py` 的 `READ_WINDOW_HARD_BYTES = 46080` 与 `HOT_V3_HARD_BYTES = 45056` 双重拦截。

### Rule 2: `neuron_audit.py` 全域真实词法/缩进作用域解析与状态机字符串/注释剥离防线 (CRITICAL·v3.0.0)
- **踩坑血泪**：
  1. **字符串内 `//` 误截断缺陷**：早期朴素正则注释剥离器遇到字符串字面量内的 URL（如 `"https://json-schema.org/..."`）或正则文本中的 `//` 时，将其误判为单行注释起点，直接截断整行有效代码，引发作用域花括号计数失衡与守卫漏检；
  2. **块注释闭合后同行漏扫缺陷**：处理 `/* comment */ code_after()` 时，旧状态机在闭合 `*/` 后直接跳至下一行，导致同行尾随的花括号或关键调用被吞没；同时固定行数窗口无法覆盖数千行巨型函数。
- **底层防线与工业级规范**：
  1. **字符级词法状态机剥离**：在 `neuron_audit.py` 中针对 Ruby（保护 `""`/`''`/Heredoc/`#{expr}` 插值与 `=begin..=end`）、Python（保护三引号 docstring/多行字符串与缩进栈）及 C/JS/TS/Go/Rust/HTML（花括号深度栈，逐字符跟踪单双引号/模板反引号转义，闭合 `*/` 后原地继续扫描同行剩余字符）实现零误伤注释/字面量剥离；
  2. **全文件真实作用域提取与边界匹配**：废除固定行数截断窗口，提取函数/类完整 `start_line..end_line` 区间，并通过 `compile_symbol_boundary_regex` 强制标识符词法边界匹配，杜绝子串假阳性。

### Rule 3: 海马体 SQLite FTS5 `byte_offset` O(1) 冷库毫秒直切与丘脑突触扩散契约 (CRITICAL·v3.0.0)
- **踩坑血泪**：
  1. **巨石文件盲扫爆窗**：在数万行单文件工程中，Agent 为寻找一个函数定义往往连续多次大范围 `read_file` 或全库盲搜，仅探路阶段就消耗数十 kB 上下文；
  2. **全脑神经元误爆噪音**：无抑制的关键词广播会把无关模块的规则全部塞入提示词，淹没真正致命的靶标不变量。
- **底层防线与工业级规范**：
  1. **海马体编译索引 (`neural_indexer.py`)**：零第三方依赖构建 `.memory_cache/hippocampus.db`，建立 `code_symbols`（精确 `start_line..end_line`）与 `rules_catalog`（精确 UTF-8 `byte_offset` + `byte_len`）双核 SQLite FTS5 倒排索引，增量刷新耗时 `< 200 ms`；
  2. **丘脑侧抑制 + 1 跳有向突触扩散 (`neural_router.py` & `neural_mcp_server.py`)**：`neural_wakeup(intent, targets)` 优先锁定靶心宿主函数与宿主神经元，侧抑制静默低分噪音神经元，沿 `synaptic_edges` 执行 1 跳有向权重扩散预警下游耦合契约，并通过 `_read_cold_byte_slice` O(1) 直切 Top 关联铁律，总输出严格收敛于 **`< 6 KB`** 外科手术记忆微胶囊。

### Rule 4: 7 端通用一键安装包幂等标记块无损合并与个人隐私路径清零红线 (CRITICAL·v3.0.0)
- **踩坑血泪**：
  1. **暴力覆盖损毁用户全局配置**：多智能体开发者在 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、`~/.gemini/GEMINI.md` 或 MCP 配置文件中存有大量个人工作流指令，若安装器直接整文件覆写会造成不可逆配置丢失；
  2. **打包泄露个人用户名路径**：若模板、规则或同步脚本硬编码开发机绝对路径（如 `C:\Users\<个人名>\...`），分发安装后不仅跨机失效，更直接造成个人隐私泄露。
- **底层防线与工业级规范**：
  1. **7 端幂等标记块手术刀合并 (`installer/install.py`)**：统一适配 `antigravity`、`claude`、`codex`、`gemini`、`cursor`、`opencode`、`deepseek` 七大终端；对共享 Markdown 规则文件采用 `<!-- BEGIN: THREE-TIER-MEMORY-CONTEXT-ROUTING -->` .. `<!-- END: THREE-TIER-MEMORY-CONTEXT-ROUTING -->`（TOML 采用 `# BEGIN/END: THREE-TIER-MEMORY-MCP`）执行幂等更新与 `--uninstall` 零残留剥离，100% 保留用户手写内容；
  2. **隐私路径清零硬门禁**：全仓源码、文档与 `tools/sync_and_pack.py` 严禁出现任何个人用户名字符串，一律使用 `os.path.expanduser("~")` 或 `<HOME>` / `~` 占位符，并由 `sync_and_pack.py --verify` 自动扫描拦截。

### Rule 5: 跨平台启动器与子进程防挂死红线 (CRITICAL·v3.0.1)
- **踩坑血泪**：
  1. **PowerShell 单元素数组切片退化致 `python -` 永久挂死**：在 PowerShell 中对二元数组切片 `$PyCmd[1..($PyCmd.Length-1)]` 当仅剩单元素 `"-B"` 时会自动退化为标量字符串 `"-B"`；随后使用 `@PrefixArgs` 展开传参会把字符串按字符拆成 `'-'` 与 `'B'` 两个参数！`python -` 立即进入交互式等待标准输入 (`stdin`) 模式，导致自动化安装进程永久静默挂死；
  2. **Windows PowerShell 5.1 无 BOM UTF-8 中文标点吞引号报错**：WinPS 5.1 默认按系统 ANSI (GBK) 解码无 BOM `.ps1` 脚本，脚本内中文句号/全角字符尾字节会吞噬紧随其后的 ASCII 双引号 `"`，直接报语法未闭合错误。
- **底层防线与工业级规范**：
  1. **启动器纯 ASCII 显式分支传参 (`installer/install_windows.ps1`)**：启动器脚本保持纯 ASCII 字符集（零编码歧义），废除动态数组切片 `@PrefixArgs` Splatting，改用显式 `$PythonExe` + `$ExtraFlag` 条件分支直接调用 `& $PythonExe -B $ScriptPath @args`；Unix `.sh` 与 `pre-commit*` 打包时强制纯 LF 行尾与 `0o100755` 权限位；
  2. **子进程防挂死铁律**：全仓自动化校验、安装与构建脚本调用 `subprocess.run` 时，**必须显式传入 `stdin=subprocess.DEVNULL` 与合理 `timeout` 上限**，从根源消灭后台等待输入永久挂起风险。

### Rule 6: 256k 防压缩神经制导派单与巨石单文件施工颗粒度硬限 (CRITICAL·v3.0.1)
- **踩坑血泪**：
  1. **只读子代理盲搜爆窗与套娃风暴**：未携带坐标派发纯只读子代理探索巨石仓库时，子代理因无海马体索引而反复盲读爆窗；子代理若再递归调用 `invoke_subagent` 更会引发多级上下文失控；
  2. **按巨石单文件名一刀切派单导致后半程漂移爆窗**：面对 `> 3,000` 行（乃至数万行）的巨石单文件，若按“一个文件派一个子代理”将 `>= 3` 个复杂子特性一次性塞给同一施工子代理，其累计读取与多轮编辑极易突破 `256k` 压缩线，且前序大改会导致后续行号整体漂移。
- **底层防线与工业级规范**：
  1. **丘脑先导带坐标派单 + 大调研按神经元分片**：派发纯只读 `research` / `Explore` 子代理前，主脑**必须先调一次 `neural_wakeup` / `locate_symbols`** 将精确 `StartLine..EndLine` 与铁律切片写入派单 Prompt；跨多域巨型调研按神经元拆分为 `2~3` 个并行子代理分片执行；
  2. **巨石单文件施工颗粒度上限与行号重校准**：对 `> 3,000` 行的巨型单文件，**严禁按文件名一刀切塞入 `>= 3` 个复杂子特性**！单个施工子代理单次最多承载 **`1~2` 个紧耦合子特性**（预计局部修改 `<= 15` 处、累计读取 `< 3,500` 行），超出必须拆分为 `Stage 1A ➔ Stage 1B` 顺序接力；前序子代理交卷后，主脑派下一棒前**必须先运行 `python tools/neural_indexer.py -q` 重刷零漂移行号**（严禁手写临时扫行脚本）；
  3. **单层分包锁死**：仅顶层主对话窗口允许派发子代理，任何受派子代理严禁递归派生孙代理。

### Rule 7: 手动触发「同步记忆系统 / 封版归档」五步一键原子闭环 SOP (CRITICAL·v3.0.1)
- **踩坑血泪**：
  1. **日常微调频繁升版污染演进轨迹，或封版时漏改神经元图谱**：若每次局部调试都随意递增版本号会导致归档噪音泛滥；反之在重大特性落地后若仅改 Markdown 而漏更 `PROJECT_NEURONS.json` 或漏刷 `hippocampus.db`，会导致神经守卫与海马体索引滞后于真实代码。
- **底层防线与工业级规范**：
  1. **口令受控触发**：日常调试期间勿擅自递增版本号；一旦用户明确下达“**同步记忆系统 / 封版归档**”指令（或准备正式基线提交），必须严格按五步原子闭环执行：
     - **Step 1**：同步更新三级记忆文档（热中枢滑动窗口进一退一、全量雷达总表、冷归档详案/日志）及单源版本锚点（母仓含 `tools/sync_and_pack.py` 的 `VERSION`），核查 `42~45 KB` 字节水位；
     - **Step 2**：主动评估本轮新增核心函数与底层不变量，按需增补 `docs/PROJECT_NEURONS.json` 的 `anchor_symbols`、`code_guards` 与 `synaptic_edges`；
     - **Step 3**：跑绿 `python tools/neuron_audit.py --preflight` 与 `python tools/memory_audit.py`（`0 错误、0 警告`）；
     - **Step 4**：运行 `python tools/neural_indexer.py -q`（发生分卷切分或大重构时带 `--force`）刷新 `hippocampus.db`；
     - **Step 5**：向用户汇报同步版本号、Rule 编号、神经图谱增改项与双门禁/海马体统计。

### Rule 8: `desktop-context` 侧边栏客户端 `256k` 硬锁水位监控、`◈` 压缩摘要徽章与 `[256.0k | 1.0M]` 双标尺切换契约 (CRITICAL·v3.0.0)
- **踩坑血泪**：
  1. **服务端 1M 窗口假象掩盖客户端 256k 自动压缩悬崖**：模型物理窗口虽标称 `1.0M` Tokens，但客户端请求预算（`cwm.int(4)` / `max_context_tokens`）往往硬锁在 `256.0k`；传统监控面板直接按 `200k / 1.0M = 20%` 显示“充裕”，导致用户在毫无预警的情况下撞上 `256k` 自动上下文压缩丢失关键细节；
  2. **自动压缩后 Token 归属失真**：历史对话发生 Checkpoint 压缩摘要后，若不单独剥离压缩摘要体积，用户无法感知当前会话已发生过有损压缩。
- **底层防线与工业级规范**：
  1. **预算硬锁精准解算 (`plugins/desktop-context/sidecars/context/context_report.py`)**：通过 `request_budget` 提取 protobuf `cwm.int(4)` 客户端请求预算，在 `collect_stats` 中严格计算 `effective_limit`、`usable_free`（距 `256k` 压缩线真实剩余空间）与 `reserved`（`>256k` 客户端硬锁不可用区，`⛝ Client cap locked`），并独立统计 `◈ Compacted summary`（`compaction_tokens` + `checkpoint_summary_tokens`）；
  2. **双标尺实时切换 UI (`sidecars/context/index.html`)**：侧边栏顶部提供 `[256.0k | 1.0M]` (`scaleToggle`: `budget` vs `native`) 一键切换开关，默认聚焦真实可用预算百分比并在 `>= 75%` / `>= 90%` 触发压缩预警横幅（`⚠ Near auto-compact` / `▲ Auto-compact imminent`）。

### Rule 9: 子代理算术行号硬预算、沙箱 `PARTIAL_HANDOVER` 熔断与 `Orchestrator` 模式接管防爆窗红线 (CRITICAL·v3.0.2)
- **踩坑血泪**：
  1. **内置 `Orchestrator` 规划态单窗盲读爆仓**：当客户端处于内置 `Orchestrator` 的 `Exploring` / `<plan_execute_protocol>` 阶段时，模型默认倾向于在主窗口连续调用十余次 `read_file` 通读数千行源码以编写详尽计划，在尚未进入执行阶段前已耗尽主窗口大半预算；
  2. **“伪单特性伞包”击穿子沙箱 `~150k` 净动态安全区**：子代理扣除系统提示词与工具 Schema 底噪（`~29k`）及客户端提前压缩缓冲（`~210k` 触发）后，真实净动态安全区仅 `~150k Tokens`；若将横跨巨石文件十余处修改包装成“1 个大特性”强塞单子代理，或改完后把数百行函数重新 `read_file` 通读自检，必然在沙箱内触发 `256k` 自动压缩导致失忆重读死循环。
- **底层防线与工业级规范**：
  1. **主窗口自读硬封顶与 `Orchestrator` 协议接管**：复杂任务下主窗口对业务源码 `read_file` 累计严禁超过 **`4 次 / 600 行`**；`<user_rules>` 与 L0 脑干规则显式接管内置 `<plan_execute_protocol>` / `exit_plan_mode`，严禁在主窗口 `Exploring` 阶段通读数千行源码，Plan 探路必须委派 `research` 子代理完成并立即调用 `exit_plan_mode`，由执行态按 `Stage 1A ➔ Stage 1B` 分批派发 `self` 子沙箱施工；
  2. **派单前算术行号求和预算与零漂移重校准**：只读 `research` 子代理派单必读总和须 **`<= 1,600 行`**（沙箱累计 `<= 2,500 行 / 12 次`）；施工 `self` 子代理派单前必须将所有 `StartLine..EndLine` 行数算术相加，必读总和须 **`<= 1,200 行`、涉及不连续区块 `<= 6 处`、预计局部编辑 `<= 10 处`**，阶段交棒前主脑必跑 `python tools/neural_indexer.py -q` 重取零漂移行号；
  3. **子沙箱内部硬熔断 (`PARTIAL_HANDOVER`) 与禁自检重读**：子代理执行中一旦累计 `read_file` 逼近 **`2,400 行`（`16 次`）** 或 `edit_file` 达 **`12 次`** 仍未收尾，严禁硬撑触发 `256k` 压缩，必须确保当前已改代码语法闭合后立即以 `PARTIAL_HANDOVER` 分段交卷（汇报已完成坐标 + 剩余待改坐标）；改码核验一律走语法门禁与 `git diff --stat`（或 `<= 40 行` 极窄切片），严禁大段重读已改函数。
