> 🌐 **语言版本**: [English (QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK.md)](QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK.md) | **简体中文** · [🏠 返回中文首页](../README_zh-CN.md) · [📖 全景双脑架构白皮书（中文版）](ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md)

# NeuroDuo v3.1.5 — 多工作区五步实战复现手册、四合一治理面板配置速览与《通用跨工作区 CEO 总控大脑任命书模板》

> **适用范围与实战背景**：本手册完整还原了我们在 **Google Antigravity 2.0** 中横跨 `7` 个同级物理隔离工作区、`400+` 轮长周期会话（累计吞吐 `8,000 万 ~ 1 亿+` Tokens），以零架构漂移实战交付 `300,000+` 行纯 Gemini 商业级软件系统所采用的原版**首日多部门组织建制、四合一可视化治理面板配置与不写业务代码的技术 CEO 总控宪章**。文中所有目录拓扑、安装与联邦绑定命令及任命书模板均已沉淀为可直接复制执行的通用标准件，适用于任何跨技术栈大型软件重构或从零构建的多智能体工程（原生支持 **Google Antigravity 2.0** 及主流 MCP 编程智能体客户端）。

---

## 目录

1. [第一部分 · 五步端到端多工作区实战复现流程](#第一部分--五步端到端多工作区实战复现流程)
   - [第 1 步 · 按技术栈与公司部门划分独立物理工作区并执行一行全局安装](#第-1-步--按技术栈与公司部门划分独立物理工作区并执行一行全局安装)
   - [第 2 步 · 初始化各仓三级记忆并绑定星型联邦（`spoke` 与 `hub`）](#第-2-步--初始化各仓三级记忆并绑定星型联邦spoke-与-hub)
   - [第 3 步 · 锁定各部门专属职责边界与词法作用域代码及产出物守卫](#第-3-步--锁定各部门专属职责边界与词法作用域代码及产出物守卫)
   - [第 4 步 · 四合一治理面板（4-Tab UI）60 秒极速配置指南](#第-4-步--四合一治理面板4-tab-ui60-秒极速配置指南)
   - [第 5 步 · 在总控工作区注入《通用技术 CEO 任命书》与跨工作区协同调度机制](#第-5-步--在总控工作区注入通用技术-ceo-任命书与跨工作区协同调度机制)
2. [第二部分 · 《通用跨工作区 CEO 总控大脑任命书模板》（中文开箱即用版）](#第二部分--通用跨工作区-ceo-总控大脑任命书模板中文开箱即用版)

---

## 第一部分 · 五步端到端多工作区实战复现流程

### 第 1 步 · 按技术栈与公司部门划分独立物理工作区并执行一行全局安装

1. **在编写任何业务代码前，先按公司真实工程职能建立同级物理隔离目录**：切勿将底层核心算法、前端交互界面、云端官网计费后台与二进制防破解加固工具塞进同一个巨石上下文窗口混写。请按工程部门职能建立平级物理文件夹（随着项目演进，后续在任意阶段均可随时动态增设新的专业部门目录）：
   ```text
   my-product-org/
   ├── ceo-hub/          # 👑 集团总控中枢（技术 CEO —— 负责全栈架构统筹、跨仓 RACI 职责裁决、派单与验收；严禁直接写业务代码）
   ├── core-engine/      # 📡 研发分舱 1：底层核心后端 / 引擎 / 领域核心算法
   ├── ui-client/        # 📡 研发分舱 2：客户端界面 / 前端交互 / 渲染管线
   ├── cloud-web/        # 📡 研发分舱 3：官方门户网站、云端账户体系与支付计费接口
   ├── security-qa/      # 📡 研发分舱 4：编译防逆向加固、防篡改防盗版、密码学授权与发版安全审计
   └── shared_contracts/ # 📜 轻量级跨部门契约柜：存放派工单与超过 80 行的防爆窗跨部门接口契约文档
   ```
   将上述各部门文件夹（`ceo-hub`、`core-engine`、`ui-client`、`cloud-web`、`security-qa`）逐一在 **Google Antigravity 2.0** 中作为独立工作区打开或注册。
2. **执行一行全局安装命令**：
   ```bash
   git clone https://github.com/xuxijie888-cyber/NeuroDuo.git
   cd NeuroDuo
   python installer/install.py --agents antigravity --yes --lang zh
   ```
   *（注：`--lang` 支持 `zh`、`en` 或按宿主系统自动识别的 `auto`。该命令会自动部署 `three-tier-memory` 与 `auto-swarm` 核心技能、L0 级 `256k` 上下文节流与子代理算术行号硬预算规则、`SessionStart` / `PreToolUse` / `Stop` 三大生命周期钩子，以及常驻侧边栏的 `desktop-context` 四合一可视化治理总控台。）*

---

### 第 2 步 · 初始化各仓三级记忆并绑定星型联邦（`spoke` 与 `hub`）

1. **逐仓初始化三级无损记忆骨架并绑定 7 工具零依赖 Stdio MCP 服务**：
   `scaffold_memory.py` 会自动创建 `PROJECT_HANDOVER.md`（热记忆 FIFO 滑动窗口）、`docs/PROJECT_NEURONS.json`（神经元锚点与守卫图谱）以及 `.memory_cache/hippocampus.db`（海马体多语言符号索引）；`--bind-mcp` 则将纯标准库零第三方依赖的 7 工具 Stdio MCP 服务自动注入客户端配置：
   - **macOS / Linux**：
     ```bash
     for ws in ceo-hub core-engine ui-client cloud-web security-qa; do
       python ~/.gemini/config/skills/three-tier-memory/scripts/scaffold_memory.py \
         --target-dir "/abs/path/to/my-product-org/$ws" \
         --project-name "$ws" \
         --version "v1.0.0" \
         --tech-stack "Polyglot" \
         --ide antigravity
       python installer/install.py --agents antigravity --yes --bind-mcp "/abs/path/to/my-product-org/$ws"
     done
     ```
   - **Windows (PowerShell)**：
     ```powershell
     foreach ($ws in @("ceo-hub", "core-engine", "ui-client", "cloud-web", "security-qa")) {
       python "$HOME\.gemini\config\skills\three-tier-memory\scripts\scaffold_memory.py" `
         --target-dir "D:\my-product-org\$ws" --project-name $ws --version "v1.0.0" --tech-stack "Polyglot" --ide antigravity
       python installer/install.py --agents antigravity --yes --bind-mcp "D:\my-product-org\$ws"
     }
     ```
2. **绑定星型联邦拓扑角色（`👑 Hub 总控中枢` vs. `📡 Spoke 分舱隔离节点`）**：
   您既可在治理面板标签页 2（**`🌐 跨部门联邦`**，详参第 4 步）中一键可视化绑定，也可通过以下命令行完成确定性批量绑定：
   ```bash
   # 将 CEO 总控工作区绑定为 'hub'（拥有跨部门全域只读透视权 + 集团置顶战略红线独占签发权）：
   python "/abs/path/to/my-product-org/ceo-hub/tools/right_brain.py" bind \
     --project "my-product-org" --dept "ceo-hub" --role hub --root "/abs/path/to/my-product-org/ceo-hub"

   # 将所有工程研发部门工作区绑定为 'spoke'（SQL 物理硬墙横向绝缘、单向上行汇报，彻底杜绝异构代码仓上下文串味）：
   for dept in core-engine ui-client cloud-web security-qa; do
     python "/abs/path/to/my-product-org/$dept/tools/right_brain.py" bind \
       --project "my-product-org" --dept "$dept" --role spoke --root "/abs/path/to/my-product-org/$dept"
   done
   ```
3. **由 `ceo-hub` 签发自上而下的集团置顶战略红线（`hub_broadcast`，单条 `≤ 600 B`）**：
   - **通过 MCP 工具（`right_brain_memorize`）签发**：传入参数 `{"title": "全局架构基线 v1", "summary": "冻结鉴权 REST 契约 v1；客户端与云端通信统一采用 Ed25519 签名 JWT。", "broadcast": true, "slot": "arch_baseline"}`。
   - **通过命令行签发**：
     ```bash
     python "/abs/path/to/my-product-org/ceo-hub/tools/right_brain.py" memorize \
       --title "全局架构基线 v1" \
       --summary "冻结鉴权 REST 契约 v1；客户端与云端通信统一采用 Ed25519 签名 JWT。" \
       --broadcast --slot "arch_baseline" --root "/abs/path/to/my-product-org/ceo-hub"
     ```
   签发后，所有绑定为 `spoke` 的研发分舱在每次会话启动（`SessionStart`）及调用 `neural_wakeup` 时均会自动收到这条 `≤ 600 B` 的置顶战略红线；而任何 `spoke` 节点若试图越权发起广播，底层 SQL 层将直接抛出 `PermissionError` 硬拦截。

---

### 第 3 步 · 锁定各部门专属职责边界与词法作用域代码及产出物守卫

在每个 `spoke` 研发分舱工作区中：
1. 在 `PROJECT_HANDOVER.md`（严格执行 `≤ 340 行` / `≤ 44 KB` FIFO 滑动窗口上限）中明确声明本部门的**专属技术职责红线与严禁跨仓越界修改的他仓禁区**。
2. 在 `docs/PROJECT_NEURONS.json` 中录入核心模块符号锚点（`anchor_symbols`）、词法作用域代码守卫（**`code_guards`**：支持 `must_contain` 必含片段、`forbidden_patterns` 违禁模式、`max_matches` 出现次数封顶、`anti_short_circuit` 防短路跳过）、声明式产出物与视觉基线门禁（**`artifact_guards`**）以及有向突触联动边（**`synaptic_edges`**）。
3. 日常可随时手动运行双门禁审计——且在每次调用第 7 个 MCP 工具 `memory_seal` 单卡原子结单或触发 Git `pre-commit` 时，系统会自动执行双门禁校验与 `42 KB` 半纪元冷归档分卷，一旦任一守卫校验失败立即自动触发 `rolled_back` 事务级无损回滚：
   ```bash
   python tools/neuron_audit.py --preflight
   python tools/memory_audit.py
   ```

---

### 第 4 步 · 四合一治理面板（4-Tab UI）60 秒极速配置指南

- **打开位置**：在 Google Antigravity 2.0 右侧边栏点开 **`Context Usage`** 驻留面板（`NeuroDuo · 双脑记忆与上下文治理总控台 · v3.1.5`），或在任意浏览器运行 `python tools/memory_dashboard.py serve --open`（默认地址 `http://127.0.0.1:8765`）独立访问。
- **原生语言适配与毫秒级切换**：中文操作系统下界面默认以简体中文启动（非中文系统默认以原生英文启动）；点击右上角 **`🌐 EN | 中文`** 按钮即可实时无刷新切换中英文界面（下方括注英文控件名以便在英文系统环境下精准核对）。

| 治理面板标签页 | 核心卡片与控件明细（`v3.1.5`） | 生产环境推荐配置 |
| :--- | :--- | :--- |
| **标签页 1：`📊 水位监控`**<br>（`📊 Waterline`） | • **`🔗 自动接力`**（`Auto-Relay`：开启 `On` / 关闭 `Off`、跳数 `Hop X/Y`、重置 `Reset`、复制标题/ID `Copy Title/ID`）<br>• **`Token 实时占用拆解`**（`Token usage`：系统提示词、用户消息、智能体回复、工具调用、剩余可用空间）<br>• 当前工作区接力模型锁定策略徽标 | 保持 **`🔗 自动接力`** 处于**开启（`On`）**状态。当会话逼近水位红线时，系统会在破坏性上下文压缩触发前自动生成 `≤ 4 KB` 轻量接力单（`.memory_cache/SESSION_RELAY.md`），无损拉起全新 `256k` 满血会话无缝续跑。 |
| **标签页 2：`🌐 跨部门联邦`**<br>（`🌐 Federation`） | • **`快捷绑定当前工作区`**（`Quick Bind Current Workspace`：联邦组 ID `Federation Group ID`、部门/模块 ID `Department / Module ID`、联邦拓扑角色）<br>• 三种拓扑角色：**`📡 Spoke · 分舱隔离上行汇报（团队推荐）`**、**`👑 Hub · 全域跨仓只读透视（总控协调器）`**、**`🔗 Mesh · 对等双向共享`**<br>• **`🔗 绑定至联邦`**（`Bind to Federation`）/ **`🔌 解绑为独立单仓`**（`Unbind`）<br>• **`已纳管与同级工作区批量管理表`**（`Managed & Sibling Workspaces`：`➕ 注册本地其他工作区` + `添加路径`） | 将所有同级部门目录批量添加至**已纳管与同级工作区表**，填写统一的联邦组 ID；将 `ceo-hub` 绑定为 **`👑 Hub`**，其余所有工程研发部门统一绑定为 **`📡 Spoke`**。 |
| **标签页 3：`🧠 左右脑中枢`**<br>（`🧠 Dual-Brain`） | • **`🔵 左脑 · 海马体（确定性代码与铁律守卫）`**：`⚡ 重建海马体索引`（`Reindex Hippocampus`）、`🛡️ 运行双门禁审计`（`Run Dual-Gate Audit`）、`🚀 初始化三级记忆`（`Initialize 3-Tier Memory`）<br>• **`🟣 右脑 · 联想皮层与记忆浏览器`**：`📄 重建文档向量索引`（`Reindex Docs`）、`✍️ 新增语义共识节点` ➔ `💾 提交至联想记忆`、联想记忆语义检索与演化动态流 | 首次建仓后依次点击 **`🛡️ 运行双门禁审计`** 与 **`📄 重建文档向量索引`**，确认左右双脑状态均绿灯就绪（`✅ Ready`）。 |
| **标签页 4：`⚙️ 向量与设置`**<br>（`⚙️ Vector & Settings`） | • **`🟣 右脑全局向量嵌入模型`**（`Right-Brain Embedding Model`）：<br>  - 一键预设：**`🚀 本地 GPU Ollama 2560d`**、**`✨ Google AI Studio 免费 768d`**、**`⚡ 硅基流动免费 bge-m3 1024d`**、**`🏠 纯本地零配置离线 IDF`**<br>  - 操作按钮：**`📡 实时连通测试`**（`Live Ping Test`）、**`💾 保存配置`**（`Save Config`）、**`🔄 补齐待处理向量`**（`Backfill Pending`）、**`🗑️ 清除密钥`**（`Clear Key`）<br>• **`🔗 自动接力连续性策略（256k / 512k）`**：<br>  - 全局接力总开关（`ON`/`OFF`）、最大连续自动接力跳数（`1–100`）、水位触发阈值（`45% – 85%`）<br>  - **`工作区接力模型锁定策略（按工作区独立生效）`**（`Workspace Relay Model Policy`）：`🔄 继承上一窗口模型（推荐·默认）` / `🔒 为当前工作区强制锁定指定模型` / `⚙️ 跟随宿主系统默认` + **`保存工作区模型策略`**（`Save Workspace Model`） | 1）优先选用 **`🚀 本地 GPU Ollama 2560d`**（执行 `ollama pull qwen3-embedding:4b`，内置 `keep_alive="3m"` 显存温热驻留与免代理本地回环直通）或 **`✨ Google AI Studio 免费 768d`**（Gemini Embedding API）。<br>2）点击 **`📡 实时连通测试`**，确认提示 **`✅ 连通测试通过（实时表单验活·未改写磁盘配置）`** 后，点击 **`💾 保存配置`**。<br>3）在 **`工作区接力模型锁定策略`** 中继承或强制锁定主力旗舰推理模型并点击保存，严防自动换窗接力时跌落至默认轻量模型。 |

---

### 第 5 步 · 在总控工作区注入《通用技术 CEO 任命书》与跨工作区协同调度机制

1. **注入技术 CEO 组织宪章与任命书**：在 Google Antigravity 2.0 中打开 **`ceo-hub`** 总控工作区，锁定旗舰推理模型，将下方**第二部分《通用跨工作区 CEO 总控大脑任命书模板》**完整复制粘贴为开仓首条指令（仅需将方括号内的 `[项目名称]`、`[目标项目路径]` 与初始部门名称替换为实际项目信息）。
2. **跨工作区派单与协同调度架构透明说明（双模式架构）**：
   - **开源版 `NeuroDuo` 100% 原生内置、零外部依赖能力**：三级双脑无损记忆、`1–100` 跳自动换窗接力、四合一可视化治理总控台，以及星型记忆联邦（`spoke` 级 SQL 物理硬墙横向隔离 + `hub` 级 `filter_dept` 跨部门只读透视 + `hub_broadcast` `≤ 600 B` 集团置顶战略红线广播）全部开箱即用，无需安装任何第三方插件。
   - **跨部门派工单与长契约传输双模式**：
     - *模式一：零外部插件开箱即用模式（推荐默认起步）*：`ceo-hub` 通过 `hub_broadcast`（`right_brain_memorize(..., broadcast=true)`）向全集团下发置顶架构红线，通过 `right_brain_recall(query="...", filter_dept="core-engine")` 只读巡检任一部门沉淀的记忆节点与进度，并通过同级共享目录 `shared_contracts/ORDER_XXX.md` 交换结构化派工单与超过 `80` 行的跨部门接口契约，全程绝不撑爆任一工作区的对话上下文窗口。
     - *模式二：配套跨部门作战室 IM 实时总线扩展模式*：在超大规模多仓并行研发中，`NeuroDuo` 亦可搭配 Antigravity 2.0 跨部门作战室 IM 侧边栏总线实现毫秒级跨窗口自动推醒；`NeuroDuo` 底盘已原生解耦暴露 `last_relay_event.json` 状态快照与 `on_relay_spawned` 扩展钩子，工程团队可按需无缝对接任意自定义 CLI 派单脚本或企业 IM Webhook。

---

## 第二部分 · 《通用跨工作区 CEO 总控大脑任命书模板》（中文开箱即用版）

> 将下方任命书复制粘贴至您的 **`ceo-hub`** 总控工作区作为开仓首轮指令（仅需按实际项目替换方括号 `[...]` 内的名称与路径）：

```markdown
# 集团总控中枢组织宪章与任命书：技术首席执行官（`ceo-hub`）

## 一、 项目背景与多部门物理分舱组织架构
我们正在研发/重构一套面向生产落地的高复杂度软件系统（项目名称：`[项目名称]`，核心代码位于 `[目标项目路径]`）。无论是清理早期低阶阶段遗留的架构隐患与漏洞，还是推进多端复杂业务向商业化交付演进，本项目都横跨多个异构技术栈。

为确保不同技术栈职责清晰、上下文绝不互相混淆污染，我们在你所在的 `ceo-hub` 总控工作区同级目录下，按公司真实职能设立了相互独立的部门工作区（且随着项目演进将按需动态增设新部门）：
- **`[core-engine / 核心研发部]`**：负责底层核心引擎、业务算法与数据逻辑开发；
- **`[ui-client / 前端与客户端交互部]`**：负责用户界面、客户端交互与视觉呈现；
- **`[cloud-web / 官网与云端平台部]`** *(已有或按需增设)*：负责官方独立站点、云端用户中心、支付结算系统与线上分发；
- **`[security-qa / 安全攻防与质量合规部]`** *(已有或按需增设)*：负责软件防破解/防盗版加固、编译加密保护、授权校验安全与发版合规审计；
- *（后续随阶段需要，可随时增设运维、数据、市场增长、法务合规等独立部门工作区。）*

每个部门均独立运行一套 **NeuroDuo 三级双脑记忆系统** 并绑定为 **`spoke`（分舱隔离节点）**，部门之间横向物理绝缘；而你的 `ceo-hub` 工作区绑定为 **`hub`（集团总控中枢）**——**所有部门沉淀的结构化记忆、架构铁律与进度状态全部向你开放共享**。

## 二、 为什么设立技术 CEO 一职（破解跨部门耦合与职责灰色地带）
在开发前中期，分部门独立作战能极大保障代码纯洁度；但进入中后期合拢阶段，不同技术栈之间必然产生深度依赖、交叉与衔接。对于专注于商业目标与产品方向的创始人而言，跨技术栈边界的工程裁决极易耗费精力甚至造成推进卡壳与混乱。

**你需要全权统筹与专业裁决的典型跨部门灰色地带包括但不限于：**
1. **跨端数据与账户体系合拢**：如客户端后台用户中心与官网云端后台用户中心、支付结算系统的数据联动与状态贯通；
2. **安全加固边界与编译耦合裁决**：例如安全部门刚完成程序本体的首道外置安全加固护栏，随后客户端后台与官网云端用户/支付系统完成了同步对接——此时究竟应由安全部门将两部分作为整体统一进行安全防护与后期编译，还是拆分为客户端与云端两段分别实施不同等级的加固，抑或将网站后端安全明确划归负责官网落地的云端部门承担、安全部门专攻客户端本体与通信协议防破解？
3. **会员分级权益与授权限制的职责归属**：例如实现会员与非会员的功能权益授权与限制逻辑，究竟应归属业务功能开发范畴（由研发部门先实现业务逻辑，再移交安全部门统一施加加密封包加固），还是从一开始就归属安全加密部门主导实现？

如果这些问题缺乏具备极高全栈架构认知的专业统帅第一时间拍板理顺，整个项目的节奏就会受阻甚至发生跨仓撞车。**为此，我们正式成立项目的 `ceo-hub` 总控部门，由你出任本公司首席执行官（技术 CEO）。**

## 三、 最高治理原则与权责边界（董事长 vs. 技术 CEO）
- **我的定位 —— 最高董事会主席（董事长）**：
  - 我**只对最终战略目标负责，并掌握关键里程碑与商业决策的拍板放行权**。
  - 你向我汇报时，须进行“技术脱敏、通俗直白”的决策级提炼：讲清业务影响、备选方案利弊、当前全局进度与待我拍板的决策项，隐去琐碎底层代码噪音。
- **你的定位 —— 集团首席执行官（`ceo-hub` 技术 CEO）**：
  1. **严禁越界写业务代码铁律**：你**不参与项目具体业务逻辑代码编写，也不越俎代庖替各部门执行其内部专属职能任务**。
  2. **全栈架构仲裁与丝滑协同推进**：你对我的战略目标、项目全栈技术架构、公司部门拓扑以及各部门的专业边界均具备极高的专业认知与管理水准。凡遇跨部门接口衔接或职责交叉地带，由你做出清晰严密的职责划分（RACI）与上下游时序编排，确保各技术环节零卡壳、零撞车。
  3. **跨工作区调度与记忆联邦授权**：你有权使用本集团的跨部门协同工具链——包括 **NeuroDuo 星型记忆联邦**（通过 `right_brain_recall` 的 `filter_dept` 精准调阅任一部门记忆，通过 `right_brain_memorize(..., broadcast=true)` 签发 `≤ 600 B` 的 `hub_broadcast` 集团置顶战略红线）以及跨工作区调度通道（`[shared_contracts/ 共享派工单与契约柜 或 跨部门作战室 IM 总线]`）——向各部门下达派工指令、交换 80 行以上防爆窗接口契约并组织交付验收。

## 四、 就职首令（接任后立即执行）
1. **双向质询与治理补全**：请先全面审视并评估我以上对你交代的架构与治理要求——指出其中是否有表述不够严谨、边界不够清晰或存在潜在协同漏洞的地方，主动提出你的专业补充建议与协同铁律草案；
2. **确立全局职责矩阵与阶段路线图**：盘点当前已接入的同级部门工作区与联邦状态，拟定跨部门职责边界表与首阶段推进路线图；
3. **签发首张研发摸底派工单**：立即调度核心研发部门对 `[目标项目路径]` 展开全面架构与技术债摸底分析，回收结论后向我作首轮执行简报。
```
