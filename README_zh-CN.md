# NeuroDuo 双脑无损三级记忆与上下文治理中枢 (`v3.1.5`)

> 🌐 **语言版本**: [English (README.md)](README.md) | **简体中文** · 📖 [全景双脑架构白皮书（中文版）](docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md) · 🚀 [五步多工作区实战与通用 CEO 任命书手册（中文版）](docs/QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md) · 🖼️ [在线无极缩放三页架构看图台](https://xuxijie888-cyber.github.io/NeuroDuo/)

> **NeuroDuo · 仿生双脑记忆（`v3.1.5` 正式开源版）** —— *面向长周期自主 AI 智能体的仿生左右脑前置检索记忆、丘脑扩散激活路由与跨会话无限满血接力底座。*  
> **[🔍 启动在线三页全景无极缩放架构看图台（`50%–500%` 矢量缩放）](https://xuxijie888-cyber.github.io/NeuroDuo/)**  
> 📄 **全景双脑架构白皮书（三页 1:1 全颗粒度中文架构图 · 十大工业级护城河 · 16 维度四代演进总表）**：[`docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md`](docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md)  
> 🌐 **官网历史版本参照声明（`v3.0.12` 演进归档）**：[https://ssso.top](https://ssso.top) 与 [https://ssso.top/blueprint.html](https://ssso.top/blueprint.html) —— 官网刻意保留在早期的 `v3.0.12` 历史版本未作更新，仅作为架构演进直观对照归档；最新 `v3.1.5` 完整双脑架构、本地显卡 `2560d` 向量引擎与驻留热升级实现，请一律以本 GitHub 仓库源码及 [`docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md`](docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md) 白皮书为准。  
> ⚖️ **开源协议**：[Apache-2.0](LICENSE) · **运行底座**：Python 3.8+ 纯标准库（`0` 强制第三方依赖） · **母仓自举门禁**：`31/31` 条铁律（`100%` 直守） · `185` 道物理守卫 · `197/197` 项单元测试全绿
>
> ⚠️ **客户端适配范围重要声明（Google Antigravity 2.0 原生深度适配）**：  
> 由于个人维护精力有限，目前整套生态中的所有可视化图形面板与深度运行时协同组件——包括**双脑四合一控制面板与自动换窗接力驻留插件（`desktop-context` Sidecar）**以及配套的**跨工作区作战室 IM 协同总线**——均**仅针对 Google Antigravity 2.0（谷歌反重力 2.0）完成了深度原生适配**。其他客户端（Claude Code / Codex / Gemini CLI / Cursor / OpenCode / DeepSeek）目前仅提供底层通用无头命令行（CLI）脚本、提示词规则模板与 7 工具 Stdio MCP 核心引擎接口，尚未移植适配可视化控制面板与 IDE 驻留组件，需开发者与开源社区自行移植适配。

本仓库是**无损三级滑动记忆与仿生左右脑神经路由体系（`NeuroDuo v3.1.5`）**的统一工程母仓（完整覆盖 `Rule 1 ~ Rule 31`：**五大跨行业通用支柱**——左脑 `Markdown / JSON / YAML / TOML / SQL / Shell` 章节与键值级多格式符号索引及 `code_guards.scope`、右脑 `--collapse-relays` 过程检查点折叠与离线双语/图谱同义词桥接、声明式 `artifact_guards` 文件/JSON 指标/零依赖图像 ROI 视觉基线门禁、单卡原子结单分账引擎 `memory_seal.py` / `seal_memory.py` + 第 7 个 MCP 工具 `memory_seal`，以及星型联邦 `hub_broadcast` 全局置顶状态槽；**`20,000` 级全库向量直扫**——NumPy 连续矩阵批量点积 `_batch_dot_blobs_with_query` 与 `4.5s` 云端跨洋冷握手超时加固；**本地 GPU 零成本离线向量引擎**——`Ollama` + `qwen3-embedding:4b` `2560` 维高精向量、`--keep-alive 3m` 闲置显存自动释放、`<0.35s` 本机 TCP 预探针极速短路降级、`15s/120s` 分层冷加载宽限与免配 `NO_PROXY` 的 `ProxyHandler({})` 本机回环直通；**`v3.1.4` 面板实时表单免保存 Ping 验活与跨驱动源防串味**——Tab 4 一键「`🚀 本地显卡 Ollama 2560d`」预设、免保存即点即测脱敏诊断与磁盘密钥自动复用、前后端跨源残留清洗及 `AQ.*` 官方 Google Key 全面兼容；**`v3.1.5` 覆盖升级驻留 Sidecar 精准热重启、WebView 零缓存与物理三源镜像**——鉴权 `POST /shutdown-for-upgrade` + 单 PID `main.mjs` 命令行指纹核验优雅退场、WebView 与独立控制台强制 `no-store` 四响应头 + `X-TTM-UI-Version` 面板版本号徽标，以及 `installer/payload/plugins/desktop-context/` 10 文件 Fail-Closed 物理三源 SHA-256 镜像与写后原子校验），同时内置**四合一可插拔可视化治理总控台（`memory_dashboard.py`）**、**7 端一体化通用安装器（默认打包 `desktop-context` 10 个零依赖运行文件）**、**全局 `256k/128k/64k` 防压缩上下文路由规则 + 硬件水位守卫 + `PreToolUse(run_command)` 物理防卡死底座（`NotificationTimeoutSeconds=180` 看门狗）**，以及 **Antigravity `desktop-context` `256k` 预算封顶、`45%~85%` 弹性水位滑块、子代理实时监控与跨会话自动换窗接力驻留插件**。

- **100% Python 3.8+ 纯标准库运行** —— 零强制第三方运行时依赖（环境中存在 NumPy 时自动启用万级向量批量矩阵点积硬件加速）。
- **隐私洁净与跨行业开箱通用** —— 全仓零硬编码个人用户路径（统一采用 `~` / `%USERPROFILE%` 动态解析），零特定行业业务黑话耦合。

---

## 🏆 工业级生产极限实证（`300,000+` 行纯 Gemini 商业代码实战检验）

NeuroDuo 绝非实验室概念玩具。在正式开源前，它已在真实高复杂度商业生产环境中连续服役 **5 个月**，独立支撑了一套 **`300,000+` 行代码 100% 纯由 Google Gemini 在 Google Antigravity 2.0 中编写的商业级计算几何/CAD 引擎与云端商业化平台**。在连续跨越 **`400+` 个全新对话窗口**、闭环交付 **`205` 张正式派工单**的超长周期实战中，累计结晶 **`397` 条领域铁律**与 **`1,700+` 道机检物理防退化守卫（全程零架构偏差、零历史故障回退）**，并通过「星型联邦 SQL 物理硬墙 + `hub_broadcast` 置顶状态槽 + 作战室 IM 协同总线」驱动 **`7` 大独立部门工作区（`1` 个 CEO 总控中枢 + `6` 大专业分舱）**高并发零串味自主协同。

| 生产实证与自举核心指标 | 实测验证规模 | 核心架构保障机制 |
| :--- | :--- | :--- |
| **纯 AI 商业生产工程体量** | **`300,000+` 行代码**（`100%` Google Gemini / Antigravity 2.0） | 左脑多语言 AST/文档海马体（`21.5×` `FileAnalysisCache` 提速）+ `< 6 KB` 外科手术微胶囊 |
| **跨窗口超长周期连续演进** | **连续 `5` 个月 · `400+` 全新窗口 · `205` 张正式工单** | `O(1)` 四态同源自动换窗接力（`Hop 1..100`）+ `≤ 3,800 B` 薄交接单 + `--collapse-relays` |
| **领域不变量与物理防退化体系** | **`397` 条领域铁律 · `1,700+` 道物理守卫（`0` 架构漂移）** | 词法作用域 `code_guards` + 防旁路 `forbidden_patterns` + 声明式 `artifact_guards` + `memory_seal` |
| **多智能体组织协同拓扑规模** | **`7` 大独立部门工作区（`1` 个 CEO 中枢 + `6` 大分舱）** | 星型联邦 SQL 物理硬墙（`spoke \| hub \| mesh`）+ `≤ 600 B` `hub_broadcast` + 作战室 IM 总线 |
| **NeuroDuo `v3.1.5` 母仓自举基线** | **`Rule 1~31`（`100%` 直守）· `182+3` 道守卫 · `197/197` 单测** | `407.3 KB`（`41` 文件）7 端纯 LF 发行包 + 物理三源 SHA-256 镜像 + 本地 GPU `2560d` Ollama 引擎 |

### 🏛️ 7 大独立工作区星型联邦协同拓扑（`1` 个 CEO 总控中枢 + `6` 大专业分舱）
1. **`👑 0 号中枢 · 集团总控决策中枢（CEO Hub）`** —— `role: hub` 全域只读透视全部 6 大专业分舱进展（支持 `filter_dept` 点名精准钻取），独占 `hub_broadcast`（`≤ 600 B`）全局战略红线状态槽签发权，统筹正式派工单编排与里程碑验收。
2. **`📡 1 号分舱 · 核心计算几何与 CAD 引擎主研分舱 [300k+ 行代码]`** —— `role: spoke` 物理隔离核心几何算法主线，`397` 条领域铁律与 `1,700+` 道作用域物理守卫实时护航，搭载本地 `2560d` GPU 向量召回。
3. **`📡 2 号分舱 · 安全加密与密码学合规分舱`** —— `role: spoke` 物理隔离硬件指纹授权、反篡改编译硬化、密钥脱敏扫描与防旁路发版审计门禁。
4. **`📡 3 号分舱 · 云端 Web 与全球 SEO/GEO 增长工程分舱`** —— `role: spoke` 物理隔离多语种云端门户、声明式 `artifact_guards` 交付物校验与视觉 ROI 基线门禁。
5. **`📡 4 号分舱 · 商业化计费与增长运营分舱`** —— `role: spoke` 物理隔离支付订阅网关、多梯度权益定价与转化运营策略，与底层核心研发草稿保持零横向串味。
6. **`📡 5 号分舱 · 双脑神经记忆核心自举研发分舱 [v3.1.5]`** —— `role: spoke` 自举演进 `NeuroDuo v3.1.5` 母仓（`31/31` 条铁律、`182` 道代码守卫 + `3` 道产出物守卫、`197/197` 项单测、`407.3 KB` 7 端物理三源 SHA-256 发行包）。
7. **`📡 6 号分舱 · 跨工作区作战室 IM 与协同总线分舱`** —— `role: spoke` 支撑亚秒级跨工作区 `@点名` 唤醒总线、超 `80` 行防爆窗共享契约柜（严禁跨仓直接强写源码）与甘特图工单全生命周期流转。

---

## 🧬 为什么叫“仿生双脑记忆”？—— 源自脑科学的三大工程同构机制

**NeuroDuo（仿生双脑记忆）**的命名并非修辞比喻，而是直接源自其与人类生物大脑在记忆编码、联想唤醒与睡眠巩固机制上的底层架构同构：

- **⚡ 联想突触网络、双向反馈回路与“逆行致敏”唤醒**：人类大脑回忆经验从来不像传统全文检索（BM25）那样“按字面关键词查字典”，也不像扁平向量 RAG 那样仅在“孤立、缺乏因果拓扑的语义碎片”中匹配相似段落，而是由无数**神经元（节点）与神经突触（有向连接）**交织成一张活的联想神经网络——一旦某个局部神经元被线索激活，信号不仅会沿顺向通路传导，还会通过大脑皮层与海马体之间的**双向反馈回路与逆行化学致敏机制**协同完成关联记忆印迹的模式补全。NeuroDuo 在工程上精确复现了这一神经回路：将代码模块、配置章节、历史踩坑教训与领域铁律建模为**神经元**，并用有向**神经突触（`synaptic_edges` 与跨皮层突触链）**显式刻画它们的因果与耦合关系。当智能体锁定某处局部模块或符号时，激活不会止步于字面或向量相似度，而是**顺向做受控 1 跳传导以预警下游受影响区域，同时沿入边追溯触发上游逆行致敏唤醒（`Dirty_Upstream ➔ Active`）**——自动连带唤醒直接耦合的上游未封版改动风险、下游副作用区以及数月前沉淀的防退化铁律，哪怕当前提问中只字未提那些关联模块的名称，也能从根源上杜绝“改东坏西”。
- **🛡️ 丘脑侧抑制门控（防止全脑信息过载）**：在人类大脑中，如果任由每一个相连突触无节制放电扩散，单一刺激就会引发全脑“癫痫式”的信息风暴；生物大脑依靠**丘脑门控与侧抑制机制**压制边缘噪声，只让最核心的神经回路进入当前工作意识。同理，NeuroDuo 的丘脑路由器在完成双向突触扩散激活后，会主动侧抑制剪除低显著度分支，将整条激活回路高度浓缩为一颗高信噪比的外科手术级“工作记忆微胶囊”（恒定 `< 4.5k Tokens` / `≤ 6 KB`），既绝不漏掉致命耦合隐患，又绝不冲垮上下文窗口。
- **🧠 左右脑半球分工与“睡眠记忆巩固”**：镜像模仿人类大脑左右半球偏侧化分工——理性的**左脑（`hippocampus.db` 结构化海马体）**掌管精确符号坐标与硬性逻辑防线，感性的**右脑（`right_brain.db` 情景与语义双皮层）**负责保留跨会话的对话余温与认知更新演化链（通过 `superseded_by` 压制过时旧假设，正如人类记忆再巩固修正旧认知），由**胼胝体**路由器统一桥接；并配合周期性的**睡眠记忆巩固**（`--collapse-relays` 检查点折叠与后台防抖批量向量结晶），将 `400+` 轮短期碎片接力自动折叠沉淀为持久的长期结晶记忆，使系统越用越敏锐。

---

## 🧠 NeuroDuo `v3.1.5` 三页全景双脑架构图

> **[🔍 启动在线三页全景无极缩放架构看图台（`50%–500%` 矢量缩放）](https://xuxijie888-cyber.github.io/NeuroDuo/)** —— *专为竖屏深度阅读重构的纯矢量 SVG 画布，支持鼠标滚轮以光标为中心 `50%–500%` 无极缩放、拖拽平移、中英双语即时切换，以及纯矢量 SVG 与 `3×` Retina 4K 超清 PNG 下载。*  
> 📖 **完整三页全景双脑架构白皮书（1:1 全颗粒度中文架构图 + 十大工业级护城河 + 16 维度 `v3.0.6 ➔ v3.0.12 ➔ v3.1.0 ➔ v3.1.5` 四代演进总表）**：请查阅 [`docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md`](docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md)。

### 图一：五层双脑前置检索、五大通用支柱、本地 2560d GPU 向量、驻留热升级与三位一体+产出物+单卡结单闭环全景架构图 (`v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.svg">
    <img src="docs/diagrams/diagram1_zh.svg" alt="NeuroDuo v3.1.5 图一（中文全景架构图）" width="100%" />
  </a>
</p>

> 🔍 **无极缩放与高清原图：** [在线 50%–500% 交互无极缩放看图台](https://xuxijie888-cyber.github.io/NeuroDuo/) · [高清纯矢量原图 SVG](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.svg) · [3× Retina 4K 超清 PNG](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.png)

<details>
<summary>📐 点击展开可编辑紧凑版 Mermaid 源码（竖向防拥挤重构版 · 零信息删减）</summary>

```mermaid
flowchart TD
    classDef l1 fill:#e0f2fe,stroke:#0284c7,stroke-width:2px,color:#0c4a6e
    classDef guard fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef upgrade fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    classDef thalamus fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef leftBrain fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
    classDef rightBrain fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#581c87
    classDef gpuNode fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#134e4a
    classDef store fill:#f1f5f9,stroke:#475569,stroke-width:1.5px,color:#0f172a
    classDef gate fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    subgraph L1["第1层：7端一体化离线接入 · L0 脑干四级编排 · 开窗三明治简报 (SessionStart ≤1500字)"]
        L1_Pkg["7端通用离线包 (407.3 KB / 41文件 · 纯LF)<br/>Antigravity · Claude Code · Codex · Gemini CLI · Cursor · OpenCode · DeepSeek<br/>内嵌 desktop-context 10文件物理三源 SHA-256 镜像 (Rule 4, 16, 31)"]
        L1_Brain["L0 脑干常驻规则 (always_on 免疫 256k 压缩)<br/>L1 ➔ L2 (invoke_subagent) ➔ L3-A (run_workflow) ➔ L3-B (auto-swarm)<br/>主窗读盘 ≤4次/600行 · 子代理算术行号硬预算<br/>PARTIAL_HANDOVER 分段交棒熔断 (Rule 6, 9, 23)"]
        L1_Sand["SessionStart 三明治简报 (≤1500字 · 0网络开销)<br/>① hub_broadcast 全局置顶状态槽 (≤600B · 非联邦0开销早退)<br/>② 北极星骨架 + Git 未封版在途致敏<br/>+ 角色隔离 3 条对话余温 (Rule 14, 15, 26)"]
        L1_Pkg --> L1_Brain
        L1_Pkg --> L1_Sand
    end

    subgraph Gearbox["旁路双护航：全局防卡死闸门 · 硬件水位熔断 · 4-Tab 零缓存总控台 · 驻留热升级引擎"]
        GB_Hang["PreToolUse(run_command) 零DB防卡死双闸门 (Rule 18)<br/>引号感知管道解析毫秒硬拦 non-TTY stdin 死锁<br/>(rg / grep / findstr / pause / more / 交互 git commit)<br/>非守护缺省自动 overwrite 注入 180s 看门狗<br/>主对话窗口与全部子代理 100% 实时生效"]
        GB_UI["4-Tab 零缓存治理总控台 (Sidecar /api/hub & Web 同源 · v3.1.5)<br/>强制 Cache-Control: no-store 四头 + X-TTM-UI-Version 徽标<br/>Tab 4 实时免保存 Ping (temp_cfg 复用磁盘密钥 · adapter.ping 脱敏)<br/>'🚀 本地显卡 Ollama 2560d' 预设 · #emb-provider 防串味 (AQ.*)<br/>mode 0o600 --request-file 密钥落盘隔离 (Rule 14, 30, 31)"]
        GB_Hook["context_guard_hook.py 水位传感器与 7 重兜底 (Rule 10, 25)<br/>trajectory_metadata_blob 判子代理 · file:// 清洗 · 256KB 日志<br/>弹性滑块 45–85% · 大窗分段联动 62% ➔ 70% ➔ 78%<br/>方案 A 7 重门禁自动合成 ≤3,800B 保守 STANDBY_READY 薄交接单<br/>Stop 生命周期自动/手动四态同源双脑保鲜"]
        GB_Upgrade["install.py / sync_and_pack.py 覆盖升级与三源镜像 (Rule 29, 31)<br/>10 文件 Fail-Closed · _atomic_copy_file_with_verify SHA-256 + UI 锚点<br/>home_dir 作用域热重启: ProxyHandler({}) 调 /shutdown-for-upgrade<br/>回退源A (sidecar_endpoint.json) + 源B (sidecar.log)<br/>核验命令行含 main.mjs ➔ 仅终止单 PID (严禁 /T /IM)"]
        GB_Sidecar["desktop-context Sidecar 双后台守护 (relay_engine.mjs + main.mjs)<br/>isCurrentEndpointOwner 僵尸栅栏与重连 · resolveRelaySpawnModel 模型锁<br/>agentapi 1–100 跳满血接力 · emitRelaySpawnedExtensions 零耦合事件钩子<br/>startAutoBackfillDaemon (15s防抖/120s) · POST /shutdown-for-upgrade"]
        GB_Hang -->|"PreInvocation 水位检查 & Stop"| GB_Hook
        GB_UI -->|"零缓存策略与免保存 Ping"| GB_Hook
        GB_Hang ~~~ GB_Upgrade
        GB_Hook -->|"Stop 四态同源: 刷左脑 + 沉淀检查点<br/>+ 0.35s 轻推 /poke-backfill & /poke-relay"| GB_Sidecar
        GB_Upgrade -.->|"鉴权退场 / 单 PID main.mjs<br/>热重启 + 三源 SHA-256 校验"| GB_Sidecar
    end

    subgraph L2["第2层：丘脑与胼胝体联合路由器 (neural_mcp_server.py · 7 工具零依赖 Stdio MCP)"]
        L2_MCP["7 工具零依赖 Stdio MCP 路由总线 (Rule 3, 13, 21, 26)<br/>🔵 左脑 3 工具: neural_wakeup · locate_symbols · slice_rules<br/>🟣 右脑 3 工具: right_brain_recall · right_brain_memorize · right_brain_status<br/>🧾 第 7 工具: memory_seal (单卡一键原子结单分账与事务回滚)"]
        L2_Thal["丘脑侧抑制 + 定点全量展开 + 双向突触共振 + 离线同义词桥接<br/>--target 精确命中 target_matched 置顶全量展开免折叠 · 微胶囊恒定 ≤ 6 KB<br/>Dirty_Upstream ➔ Active 反向点火透传胼胝体<br/>expand_offline_synonyms 零网络中英同义词阻尼桥接"]
        L2_MCP --> L2_Thal
    end

    subgraph L3["第3层（前置防洪大坝）：双半球神经突触导航 · 万级 NumPy 直扫 · 本地 2560d GPU 底座"]
        subgraph LeftNav["🔵 左脑前排：多语言代码与配置海马体"]
            L3_Hippo["🗄️ hippocampus.db (SQLite FTS5 + byte_offset)<br/>多语言 AST/缩进符号 + MD 标题栈 / JSON / YAML / TOML / SQL / Shell<br/>Rule 1–31 精确 byte_offset 直切 · 5 中枢 / 11 条有向突触<br/>FileAnalysisCache 两阶段 O(1) 检索 (21.5× 提速) · 永排 chat_archive 与冷分卷"]
        end
        subgraph RightNav["🟣 右脑前排：双皮层与 20,000 全库直扫"]
            L3_Right["🗄️ right_brain.db (皮层A文稿树 + 皮层B情景网)<br/>20,000 全库向量直扫 (12k 词法 + 8k 锚点槽 · 超 20k 优先 is_semantic)<br/>_batch_dot_blobs_with_query NumPy BLAS 矩阵点积 (≈1.13ms/1k · 纯Python回退)<br/>双覆盖索引跳过 12KB overflow 页 (13.8× · 88.6ms) + episodic_archived 零删归档<br/>--collapse-relays 检查点折叠 · spoke / hub / mesh SQL 硬墙 & hub_broadcast 穿透"]
        end
        subgraph LocalGPU["⚡ 主权本地 GPU 2560d 与跨源免代理向量底座"]
            L3_GPU["本地 GPU: Ollama + qwen3-embedding:4b (2560d) · DEFAULT_OLLAMA_KEEP_ALIVE='3m' 自动释显存 · 15s/120s 冷加载<br/>≤0.35s 双栈 _probe_local_tcp_reachable 离线 ≤0.5s 零 urlopen 秒降 local_idf · _LOOPBACK_NO_PROXY_OPENER 免代理回环<br/>云端远端: Gemini 50× / OpenAI 32× · 4.5s 冷握手保留系统代理 · _resolve_active_backend 防跨源串味 (Rule 17, 27–30)"]
        end
        L3_Hippo ~~~ L3_GPU
        L3_Right <-->|"单条/50×批量嵌入 · 15s 防抖回填 · 跨源残留清洗"| L3_GPU
    end

    subgraph L4["第4层（后置无限冷热资产仓）：默认占 0 Token · 仅接受前置 O(1) 外科手术直切"]
        subgraph LeftStore["📦 左脑冷热记忆与受控代码仓"]
            L4_Tier["三级滑动记忆底盘 (45KB UTF-8 字节墙双控)<br/>Tier-1: PROJECT_HANDOVER.md (≤340行 & ≤44KB)<br/>Tier-1.5: RULES_RADAR_INDEX.md (31条全量单行雷达)<br/>Tier-2/3: CRITICAL_RULES_ARCHIVE.md (≤45KB) + docs/rules/ 半纪元分卷"]
            L4_Code["多语言源码 · MD/JSON/YAML/TOML/SQL/Shell 配置仓<br/>全量回归单测套件 (197/197 PASS: 136 引擎 + 61 Sidecar)"]
            L4_Tier ~~~ L4_Code
        end
        subgraph RightStore["🗂️ 右脑文稿树与增量情景流"]
            L4_Docs["结构化与非结构化文稿章节树<br/>(永久排除 chat_archive 防历史废话污染)"]
            L4_Epis["Stop 增量情景流 (episodic_archived 禁物理 DELETE)<br/>SHA1 去重 3 跳接力链 + 方案 A 7 重门禁薄交接单 (≤3,800B STANDBY_READY)"]
            L4_Docs ~~~ L4_Epis
        end
    end

    subgraph L5["第5层：五维防退化写回门禁与单卡原子结单闭环 (v3.1.5)"]
        L5_Static["1️⃣ 静态作用域与 SSoT 漂移门禁 (neuron_audit + memory_audit)<br/>182 道 code_guards.scope (103 双向 / 88 防旁路 / 防前置短路 anti_short_circuit)<br/>asset_hygiene_guards (走 read_file_snapshot 识别 git rm --cached)<br/>--strict-drift: 11 项 ssot_version_files (17/17 版本 · 7/7 铁律 · 0 漂移)"]
        L5_DebtArt["2️⃣ 守卫债务体检与声明式产出物/视觉门禁 (Rule 19, 26)<br/>--guard-debt --strict-antipattern: 31/31 = 100.0% 直守 · 0 孤儿 · 0 缺口<br/>3 道 artifact_guards (3/3 STRICT PASS): json_metric / file_check / image_check 尺寸与 ROI"]
        L5_Behav["3️⃣ 动态行为回归门禁 (--preflight --run-tests / pre-commit --auto-tests)<br/>按命中神经元/突触边去重触发关联行为单测 (197/197 PASS)<br/>强制 stdin=DEVNULL + timeout 防子进程挂死"]
        L5_Seal["4️⃣ memory_seal 第 7 MCP 工具单卡原子结单引擎 (Rule 26)<br/>单卡 JSON ➔ 四档同步 + 42KB 预检 --auto-split 半纪元切卷 + --collapse-relays<br/>串联全量门禁校验: 任一失败立即 rolled_back 事务全量回滚零脏盘"]
        L5_Static -->|"门禁 1 ➔ 3"| L5_Behav
        L5_DebtArt -->|"门禁 2 ➔ 3"| L5_Behav
        L5_DebtArt -->|"五维全绿 ➔ 原子结单"| L5_Seal
    end

    L1_Brain -->|"[1] 终端命令先经零DB<br/>防卡死与 180s 看门狗"| GB_Hang
    L1_Sand ~~~ GB_UI

    GB_Sidecar -->|"[2] 编码/排障/规划前强制<br/>调 MCP 先唤醒 (L1 ➔ L2)"| L2_MCP
    GB_Sidecar -.->|"Stop 同源刷左脑行号 &<br/>Sidecar 15s 防抖批量 embed_backfill_all"| L3_GPU

    L2_Thal -->|"左脑精确符号/铁律<br/>+ 离线同义词"| L3_Hippo
    L2_Thal -->|"右脑语义背景 +<br/>coupled_neurons"| L3_Right

    L3_GPU ~~~ L4_Tier
    L3_GPU ~~~ L4_Docs
    L3_Hippo -->|"[3A] byte_offset 直切铁律 &<br/>[3B] Start..End 源码切片"| L4_Tier
    L3_Right -->|"[3C] 精确章节突触 · [3D] 共识/广播<br/>+ Stop 增量情景卡与薄交接单"| L4_Docs

    L4_Code -.->|"提交/结单前触发: 45KB 字节墙、<br/>182 作用域守卫与 SSoT 对账"| L5_Static
    L4_Epis -.->|"第 7 工具 memory_seal 原子提交、<br/>3/3 产出物视觉门禁与检查点折叠"| L5_DebtArt
    L3_Hippo -.-|"↑ 结单全绿: 重刷左脑<br/>+ 沉淀共识"| L5_Behav
    L3_Right -.-|"↑ 结单全绿: 沉淀结晶<br/>与折叠检查点"| L5_Seal

    class L1_Pkg,L1_Brain,L1_Sand l1
    class GB_Hang,GB_Hook,GB_UI,GB_Sidecar guard
    class GB_Upgrade upgrade
    class L2_MCP,L2_Thal thalamus
    class L3_Hippo leftBrain
    class L3_Right rightBrain
    class L3_GPU gpuNode
    class L4_Tier,L4_Code,L4_Docs,L4_Epis store
    class L5_Static,L5_DebtArt,L5_Behav,L5_Seal gate

    style L1 fill:#f0f9ff,stroke:#0284c7,stroke-width:1.5px,color:#0c4a6e
    style Gearbox fill:#fffbeb,stroke:#d97706,stroke-width:1.5px,color:#78350f
    style L2 fill:#f5f3ff,stroke:#7c3aed,stroke-width:1.5px,color:#3b0764
    style L3 fill:#faf5ff,stroke:#6d28d9,stroke-width:1.5px,color:#4c1d95
    style LeftNav fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a
    style RightNav fill:#fdf4ff,stroke:#9333ea,stroke-width:1.5px,color:#581c87
    style LocalGPU fill:#f0fdfa,stroke:#0d9488,stroke-width:1.5px,color:#134e4a
    style L4 fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a
    style LeftStore fill:#f1f5f9,stroke:#475569,stroke-width:1px,color:#0f172a
    style RightStore fill:#f8fafc,stroke:#64748b,stroke-width:1px,color:#0f172a
    style L5 fill:#f0fdf4,stroke:#16a34a,stroke-width:1.5px,color:#14532d
```

</details>

### 图二：`O(1)` 自动/手动四态同源跨窗接力（`Hop 1..100`）、按工作区模型锁定、防卡死看门狗、单卡原子结单 `memory_seal` 与覆盖升级精准热重启完整闭环时序图 (`v3.1.5` · `39` 步)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.svg">
    <img src="docs/diagrams/diagram2_zh.svg" alt="NeuroDuo v3.1.5 图二（中文全景架构图）" width="100%" />
  </a>
</p>

> 🔍 **无极缩放与高清原图：** [在线 50%–500% 交互无极缩放看图台](https://xuxijie888-cyber.github.io/NeuroDuo/) · [高清纯矢量原图 SVG](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.svg) · [3× Retina 4K 超清 PNG](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.png)

<details>
<summary>📐 点击展开可编辑紧凑版 Mermaid 源码（竖向防拥挤重构版 · 零信息删减）</summary>

```mermaid
sequenceDiagram
    autonumber
    participant User as 👤 人类<br/>指挥官
    participant W1 as 前序窗口<br/>(主/子代理)
    participant Hook as context_guard<br/>_hook.py
    participant Console as 4-Tab总控台<br/>(UI+Dash)
    participant Brain as 双脑数据库<br/>(左+右+2560d)
    participant SealGate as 五维门禁与<br/>memory_seal
    participant Sidecar as desktop-context<br/>驻留Sidecar
    participant Installer as install.py /<br/>sync_and_pack
    participant W2 as 满血新窗口<br/>(0 Token)

    rect rgba(224, 242, 254, 0.42)
        Note over User,Brain: Phase 1 — 开窗三明治唤醒 (含 hub_broadcast 600B 置顶槽与在途致敏)
        User->>W1: 启动复杂跨阶段工程任务
        W1->>Hook: 触发 SessionStart (file:// URI 清洗 + 原生 trajectory_metadata_blob 识别)
        Hook-->>W1: 注入 ≤1500字三明治简报 (hub_broadcast 600B 置顶层 + 北极星 + 在途致敏 + 角色隔离 3 条余温)
        W1->>Brain: 调 neural_wakeup (带 --target 精确置顶全量展开 + 离线中英同义词桥接)
        Brain-->>W1: 返回 <6KB 外科手术微胶囊 (最新 Start..End 行号 + Dirty_Upstream 反向突触 + 耦合共识)
    end

    rect rgba(254, 243, 199, 0.42)
        Note over W1,Sidecar: Phase 2 — 零 DB 防卡死、本地 2560d 免代理直通检索与 Tab 4 实时免保存 Ping
        W1->>Hook: 调用 run_command 触发 PreToolUse (零 DB 引号感知快路径)
        alt 死锁硬拦截
            Hook-->>W1: 命中 non-TTY 阻塞 (无管道 rg/pause/交互 git commit) ➔ 毫秒硬拦 decision='deny' + 安全替代 (Select-String / locate-symbols)
        else 正常命令
            Hook-->>W1: 合法非守护命令且缺省超时 ➔ decision='allow' + overwrite NotificationTimeoutSeconds=180 (3分钟防卡死看门狗)
        end
        W1->>Brain: 调 right_brain_recall 跨轮语义召回 (20,000 全库直扫 + NumPy BLAS 矩阵点积)
        alt 回环 Ollama <0.35s 双栈 TCP 可达
            Brain-->>W1: 127.0.0.1/localhost/::1 走 ProxyHandler({}) 免代理直通 Ollama 2560d (keep_alive='3m' · 15s/120s) 返回 Top-K
        else 本地服务离线 (<0.5s 零 urlopen 短路)
            Brain-->>W1: 标记 embed_pending=1 并无缝降级 local_idf + expand_offline_synonyms 保障零阻塞
        end
        User->>Console: Tab 4 点选 '🚀 本地显卡 Ollama 2560d' 预设或修改表单后点击免保存 Ping
        Console->>Sidecar: 前端防串味清洗后透传实时载荷 (含 api_key 时 main.mjs 写 mode 0o600 --request-file)
        Sidecar->>Console: memory_dashboard.py 基于 temp_cfg (留空复用磁盘密钥) 直调 adapter.ping() 并在 finally 销毁临时文件
        Console-->>User: 展示脱敏结构化诊断 (effective_provider · dim · latency_ms · error_kind · http_status · 零改磁盘)
    end

    rect rgba(220, 252, 231, 0.42)
        Note over W1,SealGate: Phase 3 — memory_seal 第 7 MCP 工具单卡原子结单与事务回滚保护
        W1->>SealGate: 提交单张结构化 JSON 结单卡调用 memory_seal (带 --auto-split 与 --collapse-relays)
        SealGate->>SealGate: 预检冷主档 42KB 字节墙 (必要时自动半纪元分卷) + 原子写入四档记忆与 11 项 SSoT 锚点
        SealGate->>SealGate: 串联全量门禁: neuron_audit (182守卫+3/3 artifact_guards+31/31债务) + memory_audit (--strict-drift) + --run-tests (197/197)
        alt 五维门禁 0 错 0 警放行
            SealGate->>Brain: 增量/--force 重刷 hippocampus.db + 沉淀右脑语义结晶并折叠在途 relay_checkpoint
            SealGate-->>W1: 返回 SEAL_COMMITTED 原子结单凭证 (版本号 · Rule 编号 · 统计摘要)
        else 任一门禁校验失败
            SealGate-->>W1: 静态/产出物/SSoT/单测任一不过 ➔ 立即触发 rolled_back 事务全量回滚 (恢复快照 · 严禁半成品脏盘)
        end
    end

    rect rgba(243, 232, 255, 0.42)
        Note over W1,W2: Phase 4 — 水位分段熔断、7 重门禁兜底换窗与 Sidecar 僵尸栅栏 + 工作区模型锁定
        W1->>Hook: 触发 PreInvocation 检查水位 (大窗自动联动 eff_warn=62% ➔ eff_soft=70% ➔ eff_hard=78%)
        Hook-->>W1: 取消弱豁免语强提示收尾并落盘 ≤4KB 薄 SESSION_RELAY.md (首行 AUTO_RELAY READY)
        W1->>Hook: 回合结束触发 Stop 生命周期钩子 (自动 / 手动四态 100% 同源)
        Hook->>Brain: 增量刷左脑行号 + SHA1 去重沉淀 3 跳检查点与新情景卡 (embed_pending=1)
        Hook--)Sidecar: 0.35s Fail-Open 轻推 POST /poke-backfill (15s 防抖触发 embed_backfill_all 50× 补算)
        alt 7重门禁通过
            Hook->>Hook: 超 eff_soft 且校验非子代理 · 无 OFF · 防循环锁 · ≤max_hops ➔ 自动合成 ≤3,800B 保守 STANDBY_READY 薄交接单
        else 手工/未超线
            Hook->>Hook: 已有手工交接单或未达阈值 ➔ 按指纹幂等去重校验入队状态 (人类发言自动归零跳数)
        end
        Hook->>Sidecar: 原子入队 relay_state.json + POST /poke-relay (携带 x-relay-token)
        Sidecar->>Sidecar: isCurrentEndpointOwner 僵尸栅栏验活 + resolveRelaySpawnModel 工作区锁定模型 (pinned > inherit > system)
        Sidecar->>W2: 经 agentapi 拉起满血新窗口 W2 保留同项目 ANTIGRAVITY_PROJECT_ID
        Sidecar--)Sidecar: emitRelaySpawnedExtensions 零耦合写 last_relay_event.json / relay_events.jsonl 并派发 on_relay_spawned 钩子
        W2->>Hook: 触发 SessionStart ➔ 注入三明治简报 ➔ 仅读薄交接单并重命名 .consumed.md ➔ ≈3k Tokens 轻装接续
    end

    rect rgba(255, 237, 213, 0.48)
        Note over User,Installer: Phase 5 — 覆盖升级三源校验、单 PID main.mjs 精准热重启与 no-store 零缓存强刷 (Rule 31)
        User->>Installer: 执行 install.py 覆盖安装或 sync_and_pack.py --push-live
        Installer->>Installer: 校验 10 文件载荷完整 (Fail-Closed) + _atomic_copy_file_with_verify 写后 SHA-256 + HTML 锚点回读断言
        Installer->>Sidecar: 限定目标 home_dir 经 ProxyHandler({}) 回环直连调 POST /shutdown-for-upgrade (附 x-relay-token)
        alt 验权通过
            Sidecar-->>Installer: 新版驻留 Sidecar 返回 200 shutting_down=true 并调 handleSuperseded('installer_upgrade_restart') 优雅退场
        else 旧版回退
            Installer->>Installer: 超时或历史旧版 ➔ 源A (sidecar_endpoint.json) + 源B (sidecar.log) 查监听 PID ➔ 验含 main.mjs ➔ 仅杀单 PID (禁 /T /IM)
        end
        Installer-->>Console: 拉起全新 v3.1.5 Sidecar ➔ app.page('/') 与 _send_html 输出 no-store 四头 + X-TTM-UI-Version v3.1.5 强刷零旧缓存
    end
```

</details>

### 图三：7 大独立部门星型联邦（`1 CEO Hub + 6 专业分舱` · `spoke | hub | mesh`）SQL 物理硬墙、`hub_broadcast` 600B 全局置顶状态槽与作战室 IM 总线零串味协同拓扑图 (`v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.svg">
    <img src="docs/diagrams/diagram3_zh.svg" alt="NeuroDuo v3.1.5 图三（中文全景架构图）" width="100%" />
  </a>
</p>

> 🔍 **无极缩放与高清原图：** [在线 50%–500% 交互无极缩放看图台](https://xuxijie888-cyber.github.io/NeuroDuo/) · [高清纯矢量原图 SVG](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.svg) · [3× Retina 4K 超清 PNG](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.png)

<details>
<summary>📐 点击展开可编辑紧凑版 Mermaid 源码（竖向防拥挤重构版 · 零信息删减）</summary>

```mermaid
flowchart TB
    classDef spoke fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
    classDef spokeBus fill:#e0e7ff,stroke:#4338ca,stroke-width:2px,color:#1e1b4b
    classDef meshNode fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#134e4a
    classDef wall fill:#fee2e2,stroke:#dc2626,stroke-width:2.5px,color:#7f1d1d
    classDef fedEngine fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#581c87
    classDef broadcast fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef hub fill:#fef9c3,stroke:#ca8a04,stroke-width:2.5px,color:#713f12
    classDef bus fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    subgraph TopTier["🏛️ 第1层：集团总控协调中枢与显式协同控制面 (1 Hub + 跨工作区派工/契约总线)"]
        Coordinator["👑 Coordinator / CEO Hub (集团总控中枢 · role: hub)<br/>全域只读汇聚全部门进展 · 支持 filter_dept 点名精准钻取<br/>独占 hub_broadcast 置顶状态槽签发权 · 绝不横向倒灌私密草稿<br/>经右侧显式协同控制面签发跨分舱任务派工单与 80+ 行大契约"]
        TaskBus["🏛️ 显式协同控制面 (Explicit Control Plane / Task Bus)<br/>任务派工单 (Task Orders) + 80+行防爆窗共享契约柜 + 甘特里程碑基线<br/>经零耦合事件流 (last_relay_event.json / on_relay_spawned) 对接外围平台"]
    end

    subgraph FedDB["🗄️ 第2层：同项目共享联邦右脑中枢 (~/.gemini/memory_federation/{project}/right_brain.db)"]
        BroadcastSlot["📢 hub_broadcast 幂等置顶状态槽引擎 (Rule 26)<br/>按 slot 键签发全局战略红线 · 旧槽自动标 superseded_by<br/>SessionStart _extract_hub_broadcast_layer 截断 ≤600B<br/>(非联邦独立工作区 0 开销早退)"]
        VecCore["⚡ 20,000 全库直扫 + 2560d 本地 GPU + P2 覆盖索引<br/>NumPy BLAS 点积 (≈1.13ms/1k) · Ollama keep_alive='3m'<br/>ProxyHandler({}) 免代理直通 · expand_offline_synonyms<br/>episodic_archived 零删冷归档 (13.8×) · 15s 防抖批量补算<br/>embed_backfill_all 按 db_path 去重 (Rule 17, 24, 27–29)"]
        SQLWall["🧱 SQL 物理硬墙与权限仲裁器 (Rule 16, 26)<br/>① spoke 主查询 / corpus_df / 1跳 doc_synapses & memory_edges / 3跳接力链 / SessionStart 余温<br/>严格强锁本舱 dept_id & workspace_key (新分舱不足 3 条绝不跨部补齐)<br/>② spoke 尝试越权发送 hub_broadcast ➔ 立即抛出 PermissionError 物理硬拒<br/>③ 精准穿透放行激活态 hub_broadcast 全局置顶红线及 hub 全域只读汇聚查询"]
        BroadcastSlot <-->|"只读穿透放行激活态置顶槽"| SQLWall
        VecCore <-->|"向量检索与 15s 后台睡眠整理"| SQLWall
    end

    subgraph Spokes["📡 第3层：职能执行工作区层 (role: spoke · 6 大专业研发分舱 · SQL 物理硬墙绝缘)"]
        SpokeBus["🔌 6 大职能分舱联邦读写与协同接入网关总线 (统配 NeuroDuo v3.1.5 五大支柱与防卡死门禁)<br/>↑ 自下而上单向写入沉淀 (含 --collapse-relays 折叠)  ·  ↓ 接收 ≤600B 置顶红线与跨分舱派工单/共享契约"]
        S1["📡 S1: 核心计算几何与 CAD 主研部<br/>[300k+ LoC 核心生产主线]<br/>spoke 隔离 · 397 条领域铁律<br/>1,700+ 道物理守卫实时护航"]
        S2["📡 S2: 安全加密与合规封包部<br/>[安全加固与发版审计分舱]<br/>spoke 隔离 · 编译加密硬化<br/>硬件指纹授权与发版安全审计"]
        S3["📡 S3: 云端官网与全球增长部<br/>[高可用分发与 SEO/GEO 分舱]<br/>spoke 隔离 · 高可用双源分发<br/>全球搜索与生成式引擎优化"]
        S4["📡 S4: 商业化定价与增长运营部<br/>[多梯度商业变现分舱]<br/>spoke 隔离 · 多梯度权益架构<br/>定价策略与商业化增长执行"]
        S5["📡 S5: 神经记忆核心研发部 [v3.1.5]<br/>[双脑架构自举演进分舱]<br/>spoke 隔离 · 31/31 铁律 · 185 守卫<br/>197/197 单测 · 407.3 KB 7端离线包"]
        S6["📡 S6: 跨工作区作战室协同总线部<br/>[多智能体 IM 总线分舱]<br/>spoke 隔离 · 跨窗毫秒级唤醒<br/>205 张工单与 80+ 行防爆窗契约柜"]

        SpokeBus --> S1 & S2 & S3
        S1 --- S4
        S2 --- S5
        S3 --- S6
    end

    subgraph MeshZone["🔗 第4层：可选对等协作区 (role: mesh · 仅限显式授权紧密耦合小组)"]
        M1["🔗 Mesh Squad A ↔ Mesh Squad B (显式授权对等双向共享)<br/>同项目授权小组内共享情景与语义结晶 · 仍受 chat_archive 排污与 20,000 直扫保护"]
    end

    Coordinator -->|"自上而下按 slot 幂等签发 hub_broadcast"| BroadcastSlot
    TaskBus ~~~ VecCore
    Coordinator <-->|"全域只读汇聚透视 (支持 filter_dept)"| SQLWall

    SQLWall <-->|"↑ 分舱单向写入沉淀 (--collapse-relays)<br/>🧱 dept_id & workspace_key 物理硬墙"| SpokeBus
    BroadcastSlot -.->|"↓ SessionStart ≤600B 置顶状态槽穿透下发"| SpokeBus
    TaskBus -.->|"↓ 显式跨分舱任务派工与 80+ 行共享契约交付"| SpokeBus

    S5 ~~~ M1
    SQLWall <-->|"显式授权 role: mesh 双向共享通道"| M1

    class SpokeBus spokeBus
    class S1,S2,S3,S4,S5,S6 spoke
    class M1 meshNode
    class SQLWall wall
    class BroadcastSlot broadcast
    class VecCore fedEngine
    class Coordinator hub
    class TaskBus bus

    style TopTier fill:#fefce8,stroke:#ca8a04,stroke-width:1.5px,color:#713f12
    style FedDB fill:#faf5ff,stroke:#7c3aed,stroke-width:1.5px,color:#4c1d95
    style Spokes fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a
    style MeshZone fill:#f0fdfa,stroke:#0d9488,stroke-width:1.5px,color:#134e4a
```

</details>

> 📘 **深度中文架构白皮书与多智能体实战指南**：
> - **全景双脑架构白皮书（三页 1:1 全颗粒度中文架构图、十大工业级护城河与 16 维度四代演进总表）**：**[`docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md`](docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md)**
> - **五步多工作区联邦实战与通用技术 CEO 任命书手册**：**[`docs/QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md`](docs/QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md)**

---

## 📂 仓库目录结构

```text
NeuroDuo/
├── PROJECT_HANDOVER.md                             # Tier-1 热记忆滑动窗口总纲（新会话启动首选入口）
├── .agents/rules/neural-memory-router.md           # L0 脑干级常驻路由规则（always_on，免疫 256k 自动压缩）
├── docs/
│   ├── ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md      # 全景双脑架构白皮书（中文独立版 · 十大护城河与四代演进表）
│   ├── QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md# 五步跨工作区联邦实战与通用技术 CEO 任命书手册（中文版）
│   ├── RULES_RADAR_INDEX.md                        # Tier-1.5 全量单行避坑雷达索引（Rule 1 ~ Rule 31）
│   ├── CRITICAL_RULES_ARCHIVE.md                   # Tier-2 活跃冷记忆铁律主档（严控 <= 45.0 KB 字节硬墙）
│   ├── CHANGELOG_ARCHIVE.md                        # Tier-2 活跃版本变更演进归档
│   └── PROJECT_NEURONS.json                        # Tier-3 有向神经突触图谱与作用域/产出物物理门禁（v3.1.5）
├── installer/                                      # 7 端通用一键安装器源码（Antigravity/Claude/Codex/Gemini/Cursor/OpenCode/DeepSeek）
├── plugins/desktop-context/                        # Antigravity 256k 预算封顶、4-Tab 总控台、子代理监控与自动换窗驻留插件
├── dist/                                           # 通用离线发行包 ZIP 与自动同步镜像 dist/README.md
└── tools/
    ├── sync_and_pack.py                            # 母仓与 ~/.gemini/config 双向同步、确定性打包、三源镜像与 7 端校验器
    ├── context_guard_hook.py                       # 256k 硬件油量表、PreToolUse(run_command) 防卡死/180s 看门狗、开窗简报与 Stop 接力钩子
    ├── memory_dashboard.py                         # 4-Tab 可视化治理总控台 RPC 引擎与独立本地 Web 服务器
    ├── memory_seal.py                              # 单卡一键原子结单分账引擎（四档同步、42KB 自动分卷、双门禁回滚与双脑重刷）
    ├── memory_audit.py                             # 滑动窗口容量、45KB 字节硬墙、记忆漂移与 SSoT 跨文件版本对齐门禁
    ├── neuron_audit.py                             # 词法/缩进/文档章节作用域解析器、code_guards 与 artifact_guards 视觉/指标门禁
    ├── neural_indexer.py                           # SQLite FTS5 左脑海马体编译器（多格式代码/配置符号行段 + 冷归档 byte_offset）
    ├── neural_router.py                            # 丘脑侧抑制 + 胼胝体双脑混合路由 CLI（内置离线双语同义词桥接）
    ├── right_brain.py                              # 仿生右脑双皮层引擎（文稿章节树、情景/语义网络、hub_broadcast 与本地/云端向量）
    ├── neural_mcp_server.py                        # 零依赖 Stdio JSON-RPC MCP 服务端（7 工具：左脑 3 工具 + 右脑 3 工具 + memory_seal）
    └── githooks/pre-commit                         # 纯 LF 跨平台 Git pre-commit 物理双门禁钩子
```

## ✨ `v3.1.0 ~ v3.1.5` 四大核心新特性与操作速查

### ① 五大跨行业通用支柱（`v3.1.0`）
1. **左脑全品类文档/配置符号解析与章节作用域守卫**：除主流编程语言外，原生支持 `Markdown / JSON / YAML / TOML / SQL / Shell` 章节与键值级精确行号索引，并支持在 `PROJECT_NEURONS.json` 中使用 `code_guards.scope` 对文档和配置区块实施物理防退化守卫。
2. **右脑过程检查点自动折叠与离线双语/图谱同义词桥接**：支持在阶段结单时将跨窗接力过程检查点一键折叠归并（`--collapse-relays`），并在纯离线检索时通过内置双语词典与神经元图谱自动桥接零字面重叠的同义词：
   ```bash
   # 沉淀阶段定版结论并自动折叠在途跨窗接力检查点
   python tools/right_brain.py memorize --title "阶段方案定版" --summary "核心架构结论摘要" --collapse-relays
   ```
3. **声明式产出物与视觉基线门禁（`artifact_guards`）**：直接在 `PROJECT_NEURONS.json` 中声明交付文件存在性/字节体积范围、JSON 指标断言，以及零第三方依赖的 PNG/JPEG/BMP 宽高尺寸与 ROI 视觉像素基线校验：
   ```bash
   python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts
   ```
4. **单卡一键原子结单分账引擎（`memory_seal.py` / `seal_memory.py` + 第 7 个 MCP 工具 `memory_seal`）**：提交一张结构化 JSON 结单卡，即可原子完成热记忆/冷归档/避坑雷达/变更日志四档同步、超 `42 KB` 自动半纪元切卷、五维物理门禁联检（任一失败自动触发事务快照全量回滚）与左右脑同步重刷：
   ```bash
   python tools/memory_seal.py --card .memory_cache/seal_card.json --auto-split --pretty
   ```
5. **星型联邦全局置顶状态槽单向广播（`hub_broadcast`）**：支持 `hub` 总控节点向所有 `spoke` 子部门单向发布按槽位幂等覆写的全局置顶红线公告，同时受 SQL 物理硬墙保护，严防分舱越权发送或草稿反向串味：
   ```bash
   python tools/right_brain.py memorize --title "全局发布冻结公告" --summary "当前阶段统一接口与发版红线约定" --broadcast --slot "global_notice"
   python tools/right_brain.py broadcasts --root .
   ```

### ② 万级全库向量毫秒级直扫（`v3.1.1`）
- 将右脑全库向量直扫基线提升至 **`20,000`** 条记录（`12,000` 词法槽 + `8,000` 锚点槽）；
- 引入 **NumPy 连续矩阵批量点积加速（`_batch_dot_blobs_with_query`）**，在安装有 NumPy 的环境中将万级余弦相似度打分压缩至亚毫秒/毫秒级（未安装 NumPy 的环境自动无感回退至纯 Python 标准库实现）；
- 将云端向量 API 跨洋冷握手超时加固至 **`4.5s`**，彻底避免网络抖动拖慢主窗口或子代理唤醒链路。

### ③ 推荐主力方案：本地 GPU 零成本离线向量引擎与面板实时验活（`v3.1.2 ~ v3.1.4`）
相比受网络波动与调用配额限制的云端 API，**强烈推荐配备独立显卡或统一内存的工作站采用本机 `Ollama` + `qwen3-embedding:4b`（`2560` 维）主权向量方案**：零云端费用、100% 断网可用、高语义区分度、代码与记忆隐私完全不出本机。
- **闲置显存自动释放（`--keep-alive 3m`）**：每次请求显式透传 `keep_alive="3m"`，闲置 3 分钟后自动从显存卸载模型，绝不与大型 CAD、三维建模或渲染软件争抢显存。
- **服务未启动 `<0.35s` 极速短路降级**：发起 HTTP 调用前先执行轻量双栈本机回环 TCP 预探针（`_probe_local_tcp_reachable`），Ollama 未启动时 `<0.35s` 静默无感退回 `local_idf`，全程零卡顿。
- **分层显存冷加载超时宽限（`15s / 120s`）**：单条在线检索给予 `15s` 冷拉起宽限，批量补算（`backfill-embeddings`）给予 `120s` 宽限，防止首次从磁盘加载权重进显存时误判超时。
- **开箱免配 `NO_PROXY` 本机回环直通（`ProxyHandler({})`）**：自 `v3.1.3` 起针对 `127.0.0.1 / localhost / ::1` 自动构造无代理直连通道，即使系统开启全局代理或 TUN 模式也无需手动配置 `NO_PROXY`，彻底根治回环请求误走代理导致的 `502/503` 或连接超时。
- **图形面板 Tab 4 实时表单免保存 Ping 验活、一键预设与跨驱动源防串味（`v3.1.4`）**：`⚙️ 向量与设置` 标签页新增「**🚀 本地显卡 Ollama 2560d**」一键预设按钮；点击 **Ping** 按钮可直接按当前表单实时参数执行**免保存即点即测验活**（API Key 留空时自动复用磁盘已存密钥，并通过 `0600` 权限临时请求文件安全隔离传递），精准返回生效驱动源 / 模型 / 接口地址 / 维度 / 耗时，或在异常时展示经脱敏的具体 HTTP 状态码 / 服务未启动 / 超时诊断；前后端同步执行跨驱动源切换防串味清洗（自动清理异源残留模型名与接口地址，并全面兼容 `AQ.*` 官方 Google Key）。

```bash
# 1) 拉取本地 2560 维高精度嵌入向量模型
ollama pull qwen3-embedding:4b

# 2) 一键写入本机全局配置（~/.gemini/config/right_brain_config.json，0600 权限，本机所有项目永久共享）
python tools/right_brain.py config --provider ollama --base-url "http://127.0.0.1:11434" --model "qwen3-embedding:4b" --keep-alive 3m

# 3) 发起真实连通性验活（预期返回：live_ping: OK ... dim=2560）
python tools/right_brain.py status --root . --ping

# 4) 从 local_idf 或旧维度模型切换后，一键执行全库历史记录向量换芯重算
python tools/right_brain.py backfill-embeddings --root . --limit 2000
```

| 常见现象 | 根因说明 | 推荐处置方式 |
| :--- | :--- | :--- |
| `status --ping` 提示回退至 `local_idf` | 本机 Ollama 后台服务尚未启动 | 启动 Ollama 后重新执行 `status --root . --ping`（未启动期间 `<0.35s` 自动无感降级，不影响日常工作流） |
| 首次 `--ping` 耗时数秒至十余秒 | 模型权重首次从磁盘冷加载进入显存 | 属于正常冷启动现象（已放宽在线 `15s` / 批量 `120s` 宽限），后续热调用均为毫秒级返回 |
| 开启系统全局代理后本机回环请求异常 | 早期客户端将 `127.0.0.1` 流量误送往系统代理 | 升级至 `v3.1.3` 及以上版本已自动启用 `ProxyHandler({})` 本机回环直通，开箱免配 `NO_PROXY` |
| 切换至 `qwen3-embedding:4b` 后旧记录未命中新向量 | 历史条目仍保留旧 `768/1024` 维向量或空向量 | 运行 `python tools/right_brain.py backfill-embeddings --root . --limit 2000` 完成全库换芯补算 |
| 需要立刻腾出显存给重型图形渲染软件 | 模型尚处于 3 分钟空闲保活窗口期内 | 默认闲置 3 分钟自动卸载释放；如需每次调用后即刻卸载，可改设 `--keep-alive 0` |

### ④ 覆盖升级精准热重启、WebView 零缓存与物理三源镜像（`v3.1.5` / `Rule 31`）
彻底根治存量用户覆盖升级后常见的三大顽疾——旧版驻留 Sidecar 进程滞留内存、WebView 旧页面缓存不刷新以及安装器载荷文件缺失：
- **覆盖升级自动精准热重启旧版驻留 Sidecar**：`installer/install.py`（`restart_resident_desktop_context_sidecar`）与 `tools/sync_and_pack.py --push-live` 在写完新版文件后，优先经 `127.0.0.1` 回环直连调用 `POST /shutdown-for-upgrade`（携带 `X-Relay-Token` 鉴权触发 `handleSuperseded('installer_upgrade_restart')` 优雅退场）；若存量旧版 Sidecar 尚未提供该接口，则联合 `sidecar_endpoint.json` 与 `sidecar.log` 双源严格限定当前 `home_dir` 反查监听 PID，核验单进程命令行包含 `main.mjs` 指纹后仅精准终止该单 PID（严禁 `/T` 进程树连坐或全局盲杀 `node`），由宿主在数秒内自动拉起新版进程。
- **WebView 与独立总控台统一零缓存响应头及版本号徽标**：`plugins/desktop-context/sidecars/context/main.mjs`（`app.page('/')`）与双端 `memory_dashboard.py`（`_send_html`）统一输出 `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`、`Pragma: no-cache`、`Expires: 0` 与 `X-TTM-UI-Version` 四项零缓存响应头，并在面板顶部实时渲染当前版本号徽标（`id="ttm-ui-version"`），纳入 `11` 文件 `ssot_version_files` 单源版本门禁自动对齐。
- **`installer/payload/plugins/desktop-context/` 物理三源镜像与写后原子校验**：`sync_and_pack.py --pack` 强制将 `plugins/desktop-context/`、安装器物理镜像 `installer/payload/plugins/desktop-context/` 以及通用发行包 ZIP 内的 10 个核心运行文件规范化为 100% 纯 LF 且三源 SHA-256 比特级全等；安装器遇到任何载荷缺失立即 Fail-Closed 阻断，并执行逐文件原子复制 + 写后 SHA-256 校验（`_atomic_copy_file_with_verify`）及 `index.html` 关键 UI 锚点（`value="ollama"`、`data-emb-preset="ollama"`）回读断言。

## 💬 日常零命令行使用方式与极简口令速查

完成首次安装后，**日常业务开发完全无需手敲任何终端命令行**。NeuroDuo 会通过生命周期钩子与 7 工具本地 MCP 服务在后台全自动运转——你只需在对话框中正常使用自然语言交流：

### 1. 日常开发全自动无感运行（99% 时间你只需正常聊业务需求，无需敲任何命令）
- **开新窗自动注入三明治简报（`SessionStart`）**：打开任意新对话窗口时，系统自动注入 `< 1,500` 字高浓缩三明治简报（置顶战略广播红线 `hub_broadcast` + 项目北极星目标 + Git 未提交变更上游敏化提醒 + 最近 3 轮对话余温），无需手工复制粘贴项目背景。
- **改码前自动神经唤醒与行号预算分包（`L0` 常驻路由）**：直接用日常中文提功能需求或修缺陷即可。动刀读写文件前，智能体自动经 MCP 调用 `neural_wakeup` / `locate_symbols` 加载精准源码起止行号（`StartLine..EndLine`）与 `< 6 KB`（`< 4.5k` Tokens）铁律/突触微胶囊，并按严格算术行号预算自动分包给子代理隔离施工。
- **快满窗压缩前无损自动换窗接力保模型（`Stop` + `desktop-context` 侧边栏）**：当上下文触及水位线（默认 `72%`，支持 `45%~85%` 自由调节）时，系统自动刷盘增量情景感悟、写出 `<= 4 KB` 薄交接单（`.memory_cache/SESSION_RELAY.md`），并自动拉起严格锁定当前工作区目标模型的全新 `256k` 窗口（`🔗 [Auto-Relay #N]`）无缝接力。
- **日常调试中途免封版不乱升版本号**：多轮中间调试与编译试错期间无需手动封版，系统绝不在中途擅自乱升版本号；仅在单个功能闭环或阶段里程碑收尾时结单归档即可。

### 2. 5 句日常高频极简自然语言口令表

| 使用场景 | 直接在对话框发送的极简口令 | 系统后台自动完成的原子动作 |
| :--- | :--- | :--- |
| **功能开发完 / 阶段结单归档（最高频必用口令！）** | **`同步记忆系统`**（或 **`封版归档`** / **`同步记忆系统并提交 git`**） | 触发五步原子闭环（`memory_seal`）：① 同步热/冷记忆文档（超 `42 KB` 自动切分纪元卷）；② 主动评估增补神经元锚点、作用域守卫与有向突触边；③ 跑绿双门禁审计（失败 100% 自动回滚）；④ 刷新左脑海马体索引、沉淀右脑结晶并自动折叠过程接力碎片；⑤ 汇报同步明细（若指定提交 Git 则连带完成版本提交）。 |
| **手动新开窗口断点续跑（纯 CLI 环境或关闭自动接力时）** | 点击 `+` 新开窗口直接输入 **`继续`** | 自动消费薄交接单 `.memory_cache/SESSION_RELAY.md`（重命名为 `.consumed.md` 防重复）、按当棒靶标执行神经唤醒并无缝接续未完步骤。 |
| **半途老项目首次零命令行接入** | **`请为当前项目建立三级记忆系统并绑定本地 MCP，扫描现有核心模块完成首次记忆与神经元图谱盘点归档`** | 自动创建全套记忆脚手架、挂载 7 工具 MCP、分片扫描存量代码并建立左右双脑初始索引。 |
| **跨模块大重构前恢复全局全貌** | **`请读取 PROJECT_HANDOVER.md 恢复工程上下文，并汇报当前基线状态与执行方案`** | 恢复 Tier-1 全局北极星热中枢全貌（恒定 `<= 340` 行）并输出架构评估方案。 |
| **秒查数月前的历史决策与踩坑根因** | **`回查之前关于 [某功能/模块] 的历史设计方案与避坑铁律`** | 自动调用右脑万级向量联想召回（自动屏蔽已废止旧案）与冷库铁律字节级切片。 |

## 🛠️ 进阶命令行参考（可选 · 日常由智能体通过 MCP 自动调用）

```bash
# 重新打包 dist/three-tier-memory-v3.0-universal-bundle.zip + 同步镜像 dist/README.md 并运行 7 端隔离全量校验
python tools/sync_and_pack.py --pack --verify

# 在本工程母仓与本机生效配置目录 ~/.gemini/config/ 之间双向同步
python tools/sync_and_pack.py --push-live
python tools/sync_and_pack.py --pull-live

# 运行五维物理双门禁（含声明式产出物与视觉基线门禁）并强制重刷左脑海马体 FTS5 索引
python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts
python tools/memory_audit.py
python tools/neural_indexer.py --force

# 运行全量自动化单元测试套件（197/197 全绿通过：136 项核心引擎测试 + 61 项 Sidecar/接力/面板测试）
python -m unittest discover -s tools/tests -p "test_*.py"
python -m unittest discover -s plugins/desktop-context/tests -p "test_*.py"

# 命令行直调丘脑神经路由器（返回 < 6 KB 高信噪比外科手术级上下文微胶囊）
python tools/neural_router.py wakeup -i "升级全局路由规则并校验防退化门禁" -t "installer/install.py"
```

## 🎛️ 四合一可视化治理总控台（零命令行配置）

无需死记任何终端命令行参数，即可全图形化管理跨部门星型联邦、左右脑记忆条目、向量引擎实时 Ping 验活与跨会话自动换窗接力：

- **原生中英双语界面一键切换（`🌐 EN | 中文`）**：基于 `navigator.language` 自动识别系统语言环境，支持四标签侧边栏、独立 Web 控制台、7 大 MCP 工具 Schema 与 `--lang {auto,en,zh}` 安装器一键零刷新无缝切换。

1. **Google Antigravity 2.0 桌面端（原生深度内嵌适配）**：一键安装器默认已将 `desktop-context` 10 文件纯净运行时自动部署到位（`v3.1.5` 起覆盖升级自动精准热重启旧版驻留 Sidecar，并强制输出 WebView 零缓存响应头与 `X-TTM-UI-Version` 顶部版本号徽标）。直接展开右侧 `Context Usage` 侧边栏，切换顶部四大标签（`📊 水位监控` · `🌐 跨部门联邦` · `🧠 左右脑中枢` · `⚙️ 向量与设置`），即可全可视化配置星型联邦角色（`spoke | hub | mesh` 三档下拉、智能预选与 `👑/📡/🔗` 角色徽章）、点选「**🚀 本地显卡 Ollama 2560d**」等一键预设并执行**实时表单免保存即点即测 Ping 验活**（API Key 留空自动复用磁盘已存密钥，精准显示生效驱动源/模型/接口地址/维度/耗时或脱敏后的具体 HTTP 状态码/未启动/超时原因，前后端自动执行跨驱动源防串味清洗并全面兼容 `AQ.*` 官方 Google Key）、一键触发 `50×` 批量向量补算或开启后台 `15s` 防抖静默睡眠整理（`auto_backfill`）、可视化增删改查左右脑记忆，以及自由调节换窗水位滑块（`45%~85%`，`>=450k` 大窗口模型自适应 `<=62%` 提前换窗）与最大自动连跳上限（`1~100` 跳）。
2. **其他终端与 IDE 智能体客户端（Claude Code / Codex / Gemini CLI / Cursor / OpenCode / DeepSeek —— 本地浏览器独立 Web 总控台）**：IDE 内嵌 Sidecar 与自动拉起新对话窗口目前为 Antigravity 专属深度适配能力，但其余所有受支持客户端只需执行一行命令，即可在本地浏览器打开完全同源的四标签可视化治理总控台（`📊 水位监控` · `🌐 跨部门联邦` · `🧠 左右脑中枢` · `⚙️ 向量与设置`）管理双脑记忆与向量配置：
   ```bash
   python tools/memory_dashboard.py serve --open
   # 尚未在当前业务仓库初始化项目记忆时，也可直接启动全局安装副本：
   # python ~/.gemini/config/skills/three-tier-memory/scripts/memory_dashboard.py serve --open
   ```

## 🟣 右脑云端向量备选方案与跨部门星型联邦绑定

在不配置任何外部向量引擎时，NeuroDuo 默认开箱即用运行本地 `local_idf`（字符/词元混合 TF-IDF + SQLite FTS5 分舱物理防串味检索）。若设备未配备本地独立显卡或统一内存 GPU，也可选配以下免费云端向量服务；密钥凭证以 `0600` 严格权限独立保存在代码仓库外的 `~/.gemini/config/right_brain_config.json` 中（绝不进入 Git 版本库，优先级高于系统同名旧环境变量，**本机一次配置，所有项目永久共享**）：

- **云端备选方案 A：Google Gemini 官方免费原生向量 Key（`768` 维 `gemini-embedding-001`，需本机网络或系统代理可访问 Google API）**
  1. 访问 `https://aistudio.google.com/app/api-keys` ➔ 点击 **`Create API key`** 复制官方原生密钥（切勿使用不含向量接口权限的第三方纯聊天中转令牌）。
  2. 一行命令写入全局配置：
     ```bash
     python tools/right_brain.py config --provider gemini --model gemini-embedding-001 --api-key "YOUR_OFFICIAL_GEMINI_KEY"
     ```
- **云端备选方案 B：国内免代理直连 OpenAI 兼容免费源（如硅基流动 `BAAI/bge-m3` `1024` 维向量）**
  ```bash
  python tools/right_brain.py config --provider openai --base-url "https://api.siliconflow.cn/v1" --model "BAAI/bge-m3" --api-key "YOUR_API_KEY"
  ```
- **真实连通性自检验活与跨工作区星型联邦绑定**：
  ```bash
  # 发起真实向量连通性自检（预期返回：live_ping: OK ... dim=2560/1024/768）
  python tools/right_brain.py status --root . --ping

  # 将同项目多部门独立工作区绑定至星型联邦共享右脑库
  # （spoke：职能分舱 SQL 物理硬墙防横向串味与倒灌 / hub：总控中心全域只读 + filter_dept 钻取 / mesh：显式授权小组双向共享）
  python tools/right_brain.py bind --project "your-project" --dept "core-team" --role spoke
  ```

> 🧠 **全景双脑架构白皮书（中文独立版）**：[`docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md`](docs/ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md)  
> 🏛️ **五步多工作区联邦实战与通用技术 CEO 任命书手册（中文版）**：[`docs/QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md`](docs/QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md)  
> 📦 **离线发行包说明与 7 端通用安装指南**：[`dist/README.md`](dist/README.md) · [`installer/README.md`](installer/README.md)
