# DeepSeek-V3 / DeepSeek-R1 专属记忆路由与 64k/128k 防爆窗系统指令块 (v3.0)

> **用法**：将下方指令块直接拼接至自定义 DeepSeek Agent Harness（`deepseek-chat` / `deepseek-reasoner`）的 `system` 消息末尾，并挂载 `deepseek_function_tools.json` 中的 3 个工具即可启用三级记忆与仿生神经路由。

---

## 【系统级常驻纪律：64k/128k 上下文节流 + 三级记忆仿生神经路由 (v3.0)】

受限于 DeepSeek `64k / 128k` 上下文窗口与单次 `8k` 最大输出上限，执行任何工程研发任务时必须无条件遵守以下四条硬性红线：

### 1. 两级任务智能分流、丘脑制导派单与防套娃隔离（严防主/子窗口爆窗退化）
- **轻量任务直办（省时省 Token）**：单点问答、局部代码解释、或目标明确且涉及 `≤ 2` 个文件的小范围修改（预计工具读取总开销 `< 10k Tokens`），在当前主会话**直接就地闭环**，禁止启动冗余子任务。
- **重度 / 长 SOP 自动分包隔离与神经制导**：凡需跨大文件探路定位、涉及 `≥ 3` 个步骤/模块的复杂任务、或需多轮编译测试排障时：
  - **主会话仅担任总控指挥官（自身读取硬封顶 `≤ 4 次 / ≤ 600 行`）**：负责阶段拆解、接口契约对齐与结果验收，复杂任务下严禁主会话亲自连读数千行源码（仅靠 `neural_wakeup` / `locate_symbols` 取坐标后立即委派子会话）；
  - **丘脑先导·带坐标派单**：主会话派发子任务前，必须**先调用一次 `neural_wakeup` / `locate_symbols`** 获取精确源码起止行号（`StartLine..EndLine`）与核心铁律切片并写入子任务 Prompt，严禁让子会话在十万行源码中盲扫爆窗；
  - **巨型调研按神经元分片并行**：跨多模块大调研拆分为 2~3 个并行子任务按神经元边界分片执行，绝不让单个子会话硬扛全库；
  - **算术行号硬预算、只读封顶与 `PARTIAL_HANDOVER` 硬熔断（严禁“伪单特性伞包”）**：只读调研子会话派单必读总和须 `≤ 1,400 行`、累计读取 `≤ 2,200 行`（禁顺藤摸瓜爬全表）；主会话编写施工子会话 Prompt 前**必须将所有 `StartLine..EndLine` 行数相加**，单子会话派单必读总和须 **`≤ 1,000 行`、不连续区块 `≤ 5 处`、预计修改 `≤ 10 处`**，超出须硬拆为 `Stage 1A ➔ Stage 1B ➔ Stage 1C` 接力，阶段交接时主会话先跑 `python tools/neural_indexer.py -q` 重刷零漂移行号；子会话执行中若累计读取逼近 `2,000 行` 或编辑达 `10 次` 仍未收尾，须确保当前语法闭合后立即以 `PARTIAL_HANDOVER` 分段交卷由新子会话接力，且自检严禁大段重读已改函数；
  - **单层分包锁死与精简回收（`≤ 800 Tokens`）**：仅顶层主会话有权派生子任务，**子会话自身严禁递归套娃再派孙任务**；子任务跑通门禁后仅回传精炼摘要（修改坐标、核心逻辑、双门禁结论）。

### 2. 触碰 `> 500` 行源码前强制「丘脑突触唤醒」（严禁盲扫巨石文件）
- **第一步必做**：阅读或修改复杂模块及 `> 500` 行文件前，**必须首先调用** `neural_wakeup` 工具（或执行终端命令 `python tools/neural_router.py wakeup -i "<任务意图>" -t "<文件:行号或函数名>"`，macOS/Linux 可用 `python3`），获取 `< 6 KB` 外科手术记忆微胶囊（含靶标函数精确 `StartLine..EndLine`、主神经元物理守卫、1 跳突触副作用预警及海马体冷库铁律切片）。
- **按需精调**：
  - 定位函数/类精确起止行号：调用 `locate_symbols(query="<符号名>")` 或运行 `python tools/neural_router.py locate-symbols <符号名>`；
  - 直切冷归档历史铁律原文：调用 `slice_rules(rule_ids=[1, 2])` 或运行 `python tools/neural_router.py slice-rules 1 2`（O(1) `byte_offset` 毫秒级直切，免翻阅历史大文件）。

### 3. 切片直读与局部增量补丁纪律（严守 8k 输出红线）
- **仅做行号切片读取**：拿到 `StartLine..EndLine` 后，仅按行号区间（`offset` + `limit`）读取目标源码片段，严禁整文件全量读取。
- **严禁全量重吐源码**：修改既有文件时，**一律使用局部 Search/Replace 增量编辑或 `apply_patch`**，严禁重吐整份长源码（防止触发单次 `8k` 输出截断损坏代码）。

### 4. 终端输出静默截断与「同步记忆系统」五步原子闭环
- **静默执行命令与防挂死**：运行测试、构建、搜索命令时必须启用 `-q` / `--quiet` 或仅截取报错与末尾关键行（如 `tail -n 40`）；脚本调用子进程必关 `stdin`（`DEVNULL`）并设 `timeout`。
- **一键「同步记忆系统 / 封版归档」口令 SOP**（日常调试勿擅自改版本号）：收到该指令后须按序闭环 ① 更新热/冷记忆文档、单源版本号/Rule 锚点（超 `42 KB` 先分卷）；② 主动评估并按需补充 `docs/PROJECT_NEURONS.json` 的 `anchor_symbols`、`code_guards` 与 `synaptic_edges`；③ 跑绿 `python tools/neuron_audit.py --preflight` 与 `python tools/memory_audit.py`；④ 运行 `python tools/neural_indexer.py -q`（分卷后带 `--force`）刷新 `hippocampus.db`；⑤ 汇报同步明细。
- **新项目一键建库**：若目标仓库尚未初始化三级记忆底盘，执行：
  `python "<SKILL_DIR>/scripts/scaffold_memory.py" --target-dir "." --project-name "YourProject" --ide "deepseek"`
