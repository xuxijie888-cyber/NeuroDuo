# 🧠 NeuroDuo (`v3.1.5`) — Biomimetic Dual-Brain Pre-Retrieval & Lossless Three-Tier Context Governance Architecture
# NeuroDuo (`v3.1.5`) — 仿生双脑前置检索与无损三级上下文治理全景架构白皮书

> **Open-Source Repository**: [`https://github.com/xuxijie888-cyber/NeuroDuo`](https://github.com/xuxijie888-cyber/NeuroDuo) (`Apache-2.0` · Python 3.8+ Standard Library · Zero Mandatory 3rd-Party Dependencies)  
> **[🔍 Live Interactive Pan & Zoom Architecture Viewer (`https://xuxijie888-cyber.github.io/NeuroDuo/`)](https://xuxijie888-cyber.github.io/NeuroDuo/)** (`50%–500%` Cursor-Centered Pure-Vector SVG Zoom · Drag-to-Pan · Instant `EN / 中文` Toggle · `3×` Retina 4K PNGs)  
> **Document Scope / 文档定位**: Canonical bilingual technical whitepaper and **1:1 Full-Granularity Three-Page Panoramic Architecture Suite (`6` Mermaid Diagrams: `3` English + `3` Chinese)** for **NeuroDuo `v3.1.5`**, prepared for **Google DeepMind / Google Research** engineering review and the global open-source community.
>
> ---
>
> ### 🏆 Production Battle-Tested Proof · 工业级极限实战背书 (`300,000+ LoC` Pure Gemini)
> - **English**: Prior to open-sourcing, NeuroDuo was battle-tested in continuous real-world production for **5 months**, serving as the cognitive memory and multi-agent governance backbone for a **300,000+ LoC commercial Computational Geometry / CAD Engine & Cloud Commercialization system written 100% by Google Gemini inside Google Antigravity 2.0**. Across **400+ consecutive fresh conversation windows** and **205 formal engineering work orders**, the architecture crystallized **397 domain invariants** enforced by **1,700+ physical anti-regression guards with zero architectural drift**, while autonomously coordinating **7 independent department workspaces (`1 CEO Hub + 6 Specialized Spokes`)** in parallel with **zero cross-department context contamination** via the Star-Federation SQL Physical Hard-Wall, `hub_broadcast` pinned slots, and the Cross-Workspace War-Room IM Collaboration Bus.
> - **中文**：在正式开源前，NeuroDuo 已在真实商业级生产环境中历经 **5 个月**高强度极限实战检验——独立支撑了一套 **300,000+ 行代码 100% 纯由 Google Gemini 在 Google Antigravity 2.0 中编写的商业级计算几何/CAD 引擎与云端商业化系统**。在连续跨越 **400+ 个全新对话窗口**、闭环交付 **205 张正式研发派工单**的长周期演进中，累计沉淀 **397 条领域铁律**与 **1,700+ 道机检物理防退化守卫（保持零架构漂移与零历史退化）**，并通过「星型联邦 SQL 物理硬墙 + `hub_broadcast` 全局置顶状态槽 + 跨工作区作战室 IM 协同总线」自动协调 **7 大独立部门工作区（`1 个 CEO 总控中枢 + 6 大专业研发/安全/云增长/商业化/记忆自举/IM协同分舱`）** 高并发零串味并行运转。
>
> ---
>
> ### ⚠️ Google Antigravity 2.0 Exclusive Visual Adaptation Notice · 客户端原生适配范围声明
> - **English**: Due to solo-developer bandwidth constraints, all interactive visual governance panels and deep runtime IDE integrations—specifically the **4-Tab Dual-Brain Control Panel & Cross-Session Auto-Relay Sidecar (`desktop-context`)** and the companion **Cross-Workspace War-Room IM Collaboration Bus**—are **deeply and natively adapted exclusively for Google Antigravity 2.0**. Other agent clients (Claude Code, Codex, Gemini CLI, Cursor, OpenCode, DeepSeek) are provided with the underlying headless Python CLI scripts, prompt-rule templates, and 7-tool Stdio MCP engine only; porting visual control panels and resident UI sidecars to other clients has not yet been done and awaits community/self-adaptation.
> - **中文**：由于作者个人精力原因，目前整套生态中的所有可视化交互面板与深度宿主运行时组件——包括**双脑四合一可视化控制面板与自动跨窗接力驻留插件（`desktop-context` Sidecar）**以及配套的**跨工作区作战室 IM 协同工具（War-Room IM）**——均**仅针对 Google Antigravity 2.0（谷歌反重力 2.0）完成了深度原生适配**。其他客户端（Claude Code / Codex / Gemini CLI / Cursor / OpenCode / DeepSeek）目前仅提供底层通用无头命令行（CLI）脚本、规则模板与 7 工具 Stdio MCP 核心引擎，可视化控制面板与驻留 UI 组件尚未移植，需开发者与开源社区自行适配。
>
> ---
>
> ### 🌐 Historical Visual Concept Portal (`v3.0.12` Archive) · 官网历史对照归档声明
> - **English**: The online visual concept portal [`https://ssso.top`](https://ssso.top) and [`https://ssso.top/blueprint.html`](https://ssso.top/blueprint.html) are **intentionally preserved un-updated at the earlier `v3.0.12` milestone** as a historical design archive for evolutionary comparison. For the latest canonical `v3.1.5` architecture, Sovereign Local GPU `2560d` engine, 5 Cross-Domain Pillars, and live hot-reload implementation, always refer to this repository's source code and this `v3.1.5` whitepaper.
> - **中文**：在线视觉概念官网 [`https://ssso.top`](https://ssso.top) 与 [`https://ssso.top/blueprint.html`](https://ssso.top/blueprint.html) **刻意保留在早期的 `v3.0.12` 版本未作更新**，仅作为历史演进对照归档；最新 `v3.1.5` 完整双脑架构、五大跨行业通用支柱、本地显卡 `2560d` 离线向量引擎及驻留热升级实现，请一律以本仓库源码与本白皮书为准。

---

## Architecture Thesis · 核心架构命题

Long-horizon autonomous coding and multi-agent research fail primarily because existing agent harnesses rely on *reactive post-hoc context compaction* (lossy auto-summarization near 80%–90% window occupancy) and *unbounded flat RAG scanning*. **NeuroDuo (`v3.1.5`)** replaces reactive compression with a **pre-retrieval biomimetic dual-hemisphere architecture**:

1. **Deterministic Left Hemisphere (`hippocampus.db` + `PROJECT_NEURONS.json`)**: Polyglot code AST/indentation + full-spectrum structured document/config (`Markdown / JSON / YAML / TOML / SQL / Shell`) line-span indexing, `O(1)` `byte_offset` cold-rule slicing, and machine-enforced lexical-scope / artifact / behavioral anti-regression gates.
2. **Associative Right Hemisphere (`right_brain.db`)**: Dual-cortex episodic & semantic associative network with **`20,000`-scale NumPy BLAS contiguous batch vector direct scan**, **sovereign local GPU `2560d` embedding (`Ollama + qwen3-embedding:4b`, `keep_alive="3m"`, `< 0.35s` TCP pre-probe, zero-`NO_PROXY` `ProxyHandler({})` loopback bypass)**, `supersedes` belief-evolution chains, `--collapse-relays` checkpoint folding, and **Star-Topology (`spoke | hub | mesh`) SQL Physical Hard-Wall** with `hub_broadcast` (`≤ 600 B`) pinned governance slots.
3. **Thalamus & Corpus Callosum Router + `O(1)` Four-State Co-Source Cross-Window Relay**: Synthesizes `< 6 KB` (`< 4.5k` tokens) surgical wakeup capsules prior to action and executes lossless `1..100`-hop baton passes across fresh full-budget windows via `≤ 3,800 B` thin relay tickets.

### 🧬 Why "Biomimetic" Memory? — Associative Synaptic Networks, Reciprocal Feedback & Retrograde Sensitization · 为什么叫“仿生记忆”？（联想突触网络、双向反馈与逆行致敏唤醒）

The name **NeuroDuo ("Biomimetic Dual-Hemisphere Memory" / 仿生双脑记忆)** is not a marketing metaphor—it mirrors the biological human brain's **neuron–synapse association and memory consolidation** mechanics at the data-structure and routing level:

- **⚡ Associative Synaptic Networks, Reciprocal Feedback & Retrograde Sensitization / 联想突触网络、双向反馈回路与“逆行致敏”唤醒**:
  - **English**: Neither a literal keyword index (BM25) nor a flat, topology-blind vector RAG table, biological memory is encoded across an associative network of **neurons (nodes) and synapses (directed connections)**—where activating a local cue triggers forward spreading activation alongside **reciprocal feedback loops and retrograde chemical sensitization** to complete the relevant memory engram (pattern completion). NeuroDuo wires code modules, configuration sections, historical bug episodes, and domain invariants together as **neurons linked by directed synaptic edges (`synaptic_edges` & cross-cortex synapses)**. Activating a target neuron propagates excitation **1-hop forward to downstream dependents and traces incoming edges via retrograde upstream sensitization (`Dirty_Upstream ➔ Active`)**—automatically surfacing coupled upstream uncommitted risks, downstream side-effect zones, and months-old anti-regression invariants that the user's prompt never mentioned by name.
  - **中文**：人类大脑回忆经验绝非像传统全文检索那样“按字面关键词查字典”，也不像传统向量 RAG 那样仅在“孤立扁平、缺乏因果拓扑的语义碎片”中匹配相似段落，而是由**神经元（节点）与神经突触（有向连接）**交织成活的联想神经网络——一旦某个局部神经元被线索唤醒，信号不仅沿顺向通路扩散，还会通过大脑皮层与海马体的**双向反馈回路及逆行致敏机制（Reciprocal Feedback & Retrograde Sensitization）**协同完成关联记忆印迹的模式补全（Pattern Completion）。NeuroDuo 将代码模块、配置章节、历史踩坑情景与领域铁律建模为**神经元**，并用有向**神经突触（`synaptic_edges` 与跨皮层突触链）**显式连接因果与耦合关系：当智能体准备修改局部功能、激活目标神经元时，路由不仅顺向受控 1 跳传导预警下游，更会逆向追溯入边触发**在途上游逆行致敏预警（`Dirty_Upstream ➔ Active`）**——自动唤醒直接相连的上游未封版改动隐患、隐式跨模块耦合点及历史防退化铁律，哪怕提问中只字未提关联模块名称，关键耦合记忆也会精准连带唤醒，从根源杜绝“改东坏西”。
- **🛡️ Thalamic Lateral Inhibition (Preventing Context Seizures) / 丘脑侧抑制门控（防止全脑信息过载）**:
  - **English**: Unchecked synaptic excitation in the human brain would trigger an epileptic storm; **thalamic gating and lateral inhibition** suppress peripheral noise so only the decisive circuit enters conscious working memory. Analogously, NeuroDuo's thalamic router prunes low-salience branches after bidirectional synaptic spreading, distilling the activated circuit into a high-signal surgical working-memory capsule (`< 4.5k` tokens / `≤ 6 KB`).
  - **中文**：人脑依靠**丘脑（Thalamus）侧抑制机制**屏蔽边缘扩散噪声，防止全脑信息过载。同样，NeuroDuo 在突触反向与顺向激活相连神经元后，通过丘脑侧抑制剪除低相关分支，仅将最核心的激活神经回路浓缩为一颗高信噪比“记忆微胶囊”（恒定 `< 4.5k Tokens` / `≤ 6 KB`）注入工作记忆，既不漏关键隐患，又绝不撑爆窗口。
- **🧠 Left/Right Hemisphere Specialization & Sleep Consolidation / 左右脑半球分工与“睡眠记忆整理”**:
  - **English**: A rational **Left Hemisphere (`hippocampus.db`)** enforces deterministic structural coordinates and physical guardrails while an associative **Right Hemisphere (`right_brain.db`)** preserves cross-session warmth and belief-updating reconsolidation chains (`superseded_by`), unified by a **Corpus Callosum** router and background **Sleep Consolidation** (`--collapse-relays` & batch vector crystallization) across 400+ continuous windows.
  - **中文**：模仿人脑左右半球协同——**左脑（理性结构海马体）**负责精确坐标定位与硬性逻辑防线，**右脑（感性情景与语义联想皮层）**负责跨会话对话余温与“新认知修正旧错觉”的认知演化链（`superseded_by`），由**胼胝体**统一路由，并模仿人类**睡眠记忆巩固（Sleep Consolidation）**在后台将数百轮短期碎片接力自动折叠归档为长期结晶记忆。

---

## Authoritative Engineering Baseline Scorecard · 权威工程基线实测卡片 (`NeuroDuo v3.1.5`)

| Dimension / 评估维度 | Verified Baseline (`NeuroDuo v3.1.5`) / 实测基线 | Architectural Significance / 工程意义 |
| :--- | :--- | :--- |
| **Production Battle Proof**<br>生产极限实战规模 | **`300,000+ LoC`** (`100%` Google Gemini in Antigravity 2.0) · **`5` months** · **`400+` consecutive fresh sessions** · **`205` work orders** · **`397` rules / `1,700+` guards** · **`7` isolated department compartments**<br>**`300,000+ LoC`** (`100%` Google Gemini in Antigravity 2.0) · **`5` 个月** · **`400+` 连续新窗口** · **`205` 工单** · **`397` 铁律 / `1,700+` 守卫** · **`7` 大独立部门分舱** | Proven zero amnesia, zero regression, and zero cross-compartment bleed over long-horizon production on commercial computational-geometry/CAD & cloud platforms<br>在真实超大规模商业计算几何/CAD 与云平台上完成长周期零失忆、零退化、零串味实证 |
| **Self-Hosting Rule Coverage**<br>自举母仓铁律直守率 | `NeuroDuo v3.1.5` · **`Rule 1 ~ Rule 31`** (`31/31 = 100.0%` physical direct enforcement · `0` orphans · `0` anti-pattern gaps)<br>`NeuroDuo v3.1.5` · **`Rule 1 ~ Rule 31`** (`31/31 = 100.0%` 物理直守 · `0` 孤儿 · `0` 反模式缺口) | Encodes every historical failure root cause into a machine-verifiable physical hard gate, permanently ending "verbal guideline regression"<br>每条历史故障根因均编码为可机检的物理硬门禁，彻底终结“口头规范回归失效” |
| **Guard Matrix**<br>静态与产出物守卫 | **`182`** `code_guards.scope` (bidirectional `103` / anti-bypass `88` / negative ratio `56.6%`) + **`3`** declarative `artifact_guards` (`3/3 STRICT PASS`)<br>**`182`** 道 `code_guards.scope`（双向 `103` / 防旁路 `88` / 负向占比 `56.6%`）+ **`3`** 道声明式 `artifact_guards` (`3/3 STRICT PASS`) | Simultaneously enforces lexical code scopes, anti-bypass/anti-short-circuit invariants, and non-code deliverables (JSON metrics / file size / image dimensions & ROI)<br>同时覆盖代码词法作用域、防绕过/防前置短路与非代码产出物（JSON 指标 / 体积 / 图像尺寸与 ROI） |
| **Neural Topology**<br>神经突触拓扑 | **`5`** core hub neurons + **`11`** cross-hub directed synaptic edges (`docs/PROJECT_NEURONS.json`)<br>**`5`** 大核心中枢神经元 + **`11`** 条跨中枢有向突触边 (`docs/PROJECT_NEURONS.json`) | Lateral inhibition truncates context noise while uncommitted upstream edits trigger reverse firing (`Dirty_Upstream ➔ Active`)<br>侧抑制截断噪声，同时在途未封版上游改动反向点火 (`Dirty_Upstream ➔ Active`) |
| **SSoT Integrity**<br>单源版本防漂移 | **`11`** `ssot_version_files` (`17/17` version anchors aligned to `v3.1.5` · `7/7` rule anchors aligned to `Rule 31` · `0` drift)<br>**`11`** 个 `ssot_version_files`（`17/17` 版本锚点对齐 `v3.1.5` · `7/7` 铁律锚点对齐 `Rule 31` · `0` 漂移） | `--strict-drift` physically locks engine, installer, release docs, Sidecar, and Web UI versions in zero-drift lockstep<br>`--strict-drift` 物理锁死引擎、安装器、发行手册、Sidecar 与 Web UI 版本零脱节 |
| **Test Suite**<br>全量自动化回归 | **`197/197 PASS`** (`136` core engine unit tests + `61` Sidecar / Relay / UI unit tests)<br>**`197/197 PASS`**（`136` 项核心引擎单测 + `61` 项 Sidecar / Relay / UI 单测） | Supports dynamic change-targeted regression via `--preflight --run-tests` and `pre-commit --auto-tests`<br>支持 `--preflight --run-tests` 与 `pre-commit --auto-tests` 改哪测哪动态回归 |
| **Universal Bundle**<br>7 端通用离线分发 | **`407.3 KB`** (`417,038 B`) / **`41`** files (including `10`-file `desktop-context` physical three-source SHA-256 mirror)<br>**`407.3 KB`** (`417,038 B`) / **`41`** 文件（内含 `10` 文件 `desktop-context` 物理三源 SHA-256 镜像） | Zero third-party dependencies (pure standard library), idempotent across 7 major AI Agent clients, pure-LF deterministic build<br>零第三方依赖纯标准库，幂等覆盖 7 大主流 AI Agent 客户端，纯 LF 确定性构建 |
| **Left-Brain Speedup**<br>左脑审计加速 | `FileAnalysisCache` + two-stage O(1) symbol lookup ➔ **`21.5×` speedup** (`31.60s ➔ 1.47s`, 4.03 MB / 1,348-guard stress benchmark, bit-identical SHA-256)<br>`FileAnalysisCache` + 两阶段 O(1) 符号检索 ➔ **`21.5×` 提速**（`31.60s ➔ 1.47s`，4.03 MB / 1,348 守卫压测，SHA-256 比特级一致） | Makes second-level full pre-commit gate audits routine even on massive monolithic codebases<br>巨石单体工程毫秒级提交前全量门禁成为常态 |
| **Right-Brain P2**<br>右脑 P2 检索加速 | `episodic_archived` zero-migration cold archive + dual covering indexes skipping 12 KB BLOB overflow pages ➔ **`13.8×` speedup** (10k×3072d `123.4 MB` DB median **`88.6 ms`**)<br>`episodic_archived` 零迁移冷归档 + 双覆盖索引跳过 12 KB BLOB overflow 页 ➔ **`13.8×` 提速**（10k×3072d `123.4 MB` 库中位 **`88.6 ms`**） | Zero active-set bloat with non-destructive full audit trails across long-horizon megabyte-scale multi-agent memory stores<br>长周期百万字节级多智能体记忆库零膨胀、无删审计轨迹 |
| **Vector Direct Scan**<br>万级全库向量直扫 | **`20,000`** full-DB direct scan (`12k` lexical + `8k` anchor slots) + `_batch_dot_blobs_with_query` NumPy matrix dot-product (**`~1.13 ms`** / 1k×768d, `< 5 ms` hard ceiling)<br>**`20,000`** 全库直扫（`12k` 词法 + `8k` 锚点槽）+ `_batch_dot_blobs_with_query` NumPy 矩阵点积（**`~1.13 ms`** / 1k×768d，`< 5 ms` 红线） | Permanently eliminates false negatives where zero-lexical-overlap colloquial cross-department queries were prematurely filtered out<br>彻底根治跨部门零字面重叠口语查询被词法预筛误杀 |
| **Sovereign GPU**<br>主权本地 GPU 向量 | **`Ollama + qwen3-embedding:4b`** (`2560d`) + `keep_alive="3m"` + `< 0.35s` dual-stack TCP pre-probe + `15s/120s` tiered cold-load timeout + `ProxyHandler({})` proxy-free loopback<br>**`Ollama + qwen3-embedding:4b`** (`2560d`) + `keep_alive="3m"` + `< 0.35s` 双栈 TCP 预探针 + `15s/120s` 分层冷加载 + `ProxyHandler({})` 免代理直通 | 100% local privacy at zero cloud cost, automatic VRAM reclamation, and complete immunity against system global proxies hijacking localhost<br>100% 本地隐私零云费，自动释放显存，彻底免疫系统全局代理劫持本机回环 |

---

## Part I — 【English Edition for Google DeepMind / Google Research】1:1 Full-Granularity Three-Diagram Architectural Suite (`NeuroDuo v3.1.5`)

> **Note to Reviewers**: The three panoramic diagrams below (`Diagram 1`, `Diagram 2`, `Diagram 3`) are 1:1 full-granularity equivalents of the Chinese architectural suite in Part II, using standardized systems and ML-engineering terminology with all proprietary commercial product identifiers cleanly anonymized.

### Diagram 1: Five-Layer Biomimetic Dual-Brain Pre-Retrieval, Five Cross-Domain Pillars, Sovereign 2560d Local GPU Engine, Resident Hot-Reload & Trinity + Artifact + Atomic Seal Closed-Loop Architecture (`NeuroDuo v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.svg">
    <img src="diagrams/diagram1_en.svg" alt="NeuroDuo v3.1.5 Diagram 1 (English)" width="100%" />
  </a>
</p>

> 🔍 **Zoom & Explore:** [Interactive 50%–500% Pan & Zoom Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.svg) · [3× Retina 4K PNG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.png) · [高清纯矢量原图 (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.svg)

<details>
<summary>📐 Click to expand editable Mermaid source (Portrait-Optimized)</summary>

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

    subgraph EN_L1["Layer 1: 7-Runtime Offline Bundle · L0 Brainstem Orchestration · SessionStart Sandwich"]
        EN_L1_Pkg["Universal 7-Runtime Offline Bundle (407.3 KB / 41 files · Pure LF)<br/>Antigravity · Claude Code · Codex · Gemini CLI · Cursor · OpenCode · DeepSeek<br/>Embeds 10-file desktop-context Three-Source SHA-256 Mirror (Rule 4, 16, 31)"]
        EN_L1_Brain["L0 Brainstem Invariant Rules (always_on · Compaction-Immune)<br/>L1 ➔ L2 (invoke_subagent) ➔ L3-A (run_workflow) ➔ L3-B (auto-swarm)<br/>Parent cap ≤4 reads / 600 lines · Subagent arithmetic line budget<br/>PARTIAL_HANDOVER segmented relay (Rule 6, 9, 23)"]
        EN_L1_Sand["SessionStart Sandwich Briefing (≤1,500 chars · Zero Network)<br/>① hub_broadcast Pinned Global Slot (≤600B · 0-cost standalone exit)<br/>② North-Star Skeleton + Unsealed Git Sensitization<br/>+ Role-Isolated 3-Turn Warmth (Rule 14, 15, 26)"]
        EN_L1_Pkg --> EN_L1_Brain
        EN_L1_Pkg --> EN_L1_Sand
    end

    subgraph EN_Gear["Sideband Governance: Anti-Hang · Watermark · 4-Tab Zero-Cache Console · Hot-Reload"]
        EN_GB_Hang["PreToolUse(run_command) Zero-DB Anti-Hang Dual Gate (Rule 18)<br/>Quote-aware pipeline parser blocks non-TTY stdin deadlocks<br/>(rg / grep / findstr / pause / more / interactive git commit)<br/>Auto-overwrites 180s watchdog (100% Parent & Subagents)"]
        EN_GB_UI["4-Tab Zero-Cache Console (Sidecar /api/hub & Web serve --open · v3.1.5)<br/>4 Zero-Cache headers (Cache-Control: no-store...) + X-TTM-UI-Version<br/>Tab 4 Live Unsaved Ping (in-memory temp_cfg reuses disk key · adapter.ping)<br/>'Local GPU Ollama 2560d' preset · #emb-provider scrub (AQ.*)<br/>Mode 0o600 --request-file isolation (Rule 14, 30, 31)"]
        EN_GB_Hook["context_guard_hook.py Watermark Sensor & 7-Gate Fallback (Rule 10, 25)<br/>Native trajectory_metadata_blob subagent check · file:// cleanup · 256KB log<br/>Elastic slider 45–85% · Large-window cascade 62% ➔ 70% ➔ 78%<br/>7-Gate auto-synthesized ≤3,800B conservative STANDBY_READY thin relay card<br/>Stop lifecycle four-state co-source dual-brain sync"]
        EN_GB_Upgrade["install.py / sync_and_pack.py Hot-Reload & 3-Source Mirror (Rule 29, 31)<br/>Fail-Closed 10-file guard · _atomic_copy_file_with_verify SHA-256 + HTML<br/>home_dir-scoped hot-reload: ProxyHandler({}) POST /shutdown-for-upgrade<br/>Fallback Source-A (sidecar_endpoint.json) + Source-B (sidecar.log)<br/>Verifies main.mjs cmdline ➔ single-PID kill only"]
        EN_GB_Sidecar["desktop-context Sidecar Dual Daemons (relay_engine.mjs + main.mjs)<br/>isCurrentEndpointOwner zombie fence & reconnect · resolveRelaySpawnModel pinning<br/>agentapi 1–100 hop full-budget relay · emitRelaySpawnedExtensions decoupled hooks<br/>startAutoBackfillDaemon (15s debounce / 120s) · Token-auth POST /shutdown-for-upgrade"]
        EN_GB_Hang -->|"Lifecycle PreInvocation & Stop"| EN_GB_Hook
        EN_GB_UI -->|"Zero-Cache Policy & Live Ping"| EN_GB_Hook
        EN_GB_Hang ~~~ EN_GB_Upgrade
        EN_GB_Hook -->|"Stop 4-State Co-Source: Refresh Hippo +<br/>Episodic + 0.35s /poke-backfill & /poke-relay"| EN_GB_Sidecar
        EN_GB_Upgrade -.->|"Auth Drain / Single-PID main.mjs<br/>Restart + 3-Source SHA-256"| EN_GB_Sidecar
    end

    subgraph EN_L2["Layer 2: Thalamus & Corpus Callosum Router (neural_mcp_server.py · 7-Tool Stdio MCP)"]
        EN_L2_MCP["7-Tool Zero-Dependency Stdio MCP Bus (Rule 3, 13, 21, 26)<br/>🔵 Left-Brain 3 Tools: neural_wakeup · locate_symbols · slice_rules<br/>🟣 Right-Brain 3 Tools: right_brain_recall · right_brain_memorize · right_brain_status<br/>🧾 7th Tool: memory_seal (Atomic Single-Card Ledger Seal & Transactional Rollback)"]
        EN_L2_Thal["Lateral Inhibition + Targeted Full Expansion + Bidirectional Synaptic Resonance<br/>--target exact hit pinned uncollapsed via target_matched · Surgical capsule ≤ 6 KB<br/>Dirty_Upstream ➔ Active reverse sensitization across Corpus Callosum<br/>expand_offline_synonyms zero-network bilingual bridge"]
        EN_L2_MCP --> EN_L2_Thal
    end

    subgraph EN_L3["Layer 3 (Pre-Retrieval Dam): Dual-Brain Navigation · 20k NumPy Scan · Local 2560d GPU"]
        subgraph EN_LeftNav["🔵 Left Brain: Code & Config Hippocampus"]
            EN_L3_Hippo["🗄️ hippocampus.db (SQLite FTS5 + byte_offset)<br/>Polyglot AST/Indent + Fence-Aware MD / JSON / YAML / TOML / SQL / Shell<br/>Rule 1–31 O(1) byte_offset slicing · 5 Core Neurons / 11 Directed Edges<br/>FileAnalysisCache 2-stage O(1) (21.5× speedup) · Excludes chat_archive & cold shards"]
        end
        subgraph EN_RightNav["🟣 Right Brain: Dual-Cortex & 20k Direct Scan"]
            EN_L3_Right["🗄️ right_brain.db (Cortex-A Doc Tree + Cortex-B Episodic Web)<br/>20,000-Scale Vector Direct Scan (12k lexical + 8k anchor · >20k prioritizes is_semantic)<br/>_batch_dot_blobs_with_query Contiguous NumPy BLAS Dot (≈1.13ms/1k · Pure-Python fallback)<br/>Dual Covering Indexes skip 12KB overflow (13.8× · 88.6ms) + Zero-DELETE episodic_archived<br/>--collapse-relays Folding · spoke / hub / mesh SQL Hard Wall & hub_broadcast Pass-Through"]
        end
        subgraph EN_LocalGPU["⚡ Sovereign Local GPU 2560d & Zero-Proxy Multi-Provider Layer"]
            EN_L3_GPU["Local GPU: Ollama + qwen3-embedding:4b (2560d) · DEFAULT_OLLAMA_KEEP_ALIVE='3m' · 15s/120s Cold-Load<br/>≤0.35s Dual-Stack _probe_local_tcp_reachable ➔ ≤0.5s Zero-urlopen Fail-Open to local_idf<br/>_LOOPBACK_NO_PROXY_OPENER (ProxyHandler({})) Loopback Bypass · Cloud Gemini 50× / OpenAI 32× (4.5s)<br/>_resolve_active_backend Anti-Leak Scrubbing Across Providers (Rule 17, 27–30)"]
        end
        EN_L3_Hippo ~~~ EN_L3_GPU
        EN_L3_Right <-->|"Single / 50× Batch Embed · 15s Debounced Backfill · Anti-Leak Scrub"| EN_L3_GPU
    end

    subgraph EN_L4["Layer 4 (Post-Retrieval Cold/Hot Vaults): 0 Baseline Tokens · O(1) Surgical Slicing"]
        subgraph EN_LeftStore["📦 Left Vault: Tiered Memory & Codebase"]
            EN_L4_Tier["Lossless Three-Tier Sliding Memory (45KB UTF-8 Byte-Wall)<br/>Tier-1: PROJECT_HANDOVER.md (≤340 lines & ≤44KB)<br/>Tier-1.5: RULES_RADAR_INDEX.md (31-Rule Single-Line Radar)<br/>Tier-2/3: CRITICAL_RULES_ARCHIVE.md (≤45KB) + docs/rules/ Half-Epoch Shards"]
            EN_L4_Code["Polyglot Source Code · MD/JSON/YAML/TOML/SQL/Shell Configs<br/>Automated Regression Suite (197/197 PASS: 136 Engine + 61 Sidecar)"]
            EN_L4_Tier ~~~ EN_L4_Code
        end
        subgraph EN_RightStore["🗂️ Right Vault: Corpus & Episodic Stream"]
            EN_L4_Docs["Structured & Unstructured Design/PRD Section Trees<br/>(chat_archive permanently excluded from active indexes)"]
            EN_L4_Epis["Stop Incremental Episodic Stream (episodic_archived preserves lineage)<br/>SHA1-Deduped 3-Hop Relay Chain + 7-Gate Thin Card (≤3,800B STANDBY_READY)"]
            EN_L4_Docs ~~~ EN_L4_Epis
        end
    end

    subgraph EN_L5["Layer 5: Five-Dimensional Anti-Regression Gates & Atomic Single-Card Seal (v3.1.5)"]
        EN_L5_Static["1️⃣ Static Lexical Scope & SSoT Drift Gates (neuron_audit + memory_audit)<br/>182 code_guards.scope (103 bidirectional / 88 anti-bypass / anti_short_circuit)<br/>asset_hygiene_guards (read_file_snapshot honors git rm --cached)<br/>--strict-drift: 11 ssot_version_files (17/17 version · 7/7 rule anchors · 0 drift)"]
        EN_L5_DebtArt["2️⃣ Guard-Debt Hygiene & Declarative Artifact / Visual ROI Gates (Rule 19, 26)<br/>--guard-debt --strict-antipattern: 31/31 = 100.0% Direct Coverage · 0 Orphans · 0 Gaps<br/>3 Declarative artifact_guards (3/3 STRICT PASS): json_metric / file_check / image_check ROI"]
        EN_L5_Behav["3️⃣ Topology-Targeted Behavioral Regression (--preflight --run-tests / pre-commit)<br/>Deduplicated execution of test suites mapped to modified neurons/edges (197/197 PASS)<br/>Strict stdin=DEVNULL + timeout subprocess deadlock protection"]
        EN_L5_Seal["4️⃣ memory_seal 7th MCP Tool Atomic Single-Card Ledger Engine (Rule 26)<br/>Single JSON Card ➔ 4-File Sync + 42KB --auto-split Half-Epoch Shard + --collapse-relays<br/>Transactional Gate Chain: Any Gate Failure Triggers Full rolled_back Snapshot Restore"]
        EN_L5_Static -->|"Gate 1 ➔ 3"| EN_L5_Behav
        EN_L5_DebtArt -->|"Gate 2 ➔ 3"| EN_L5_Behav
        EN_L5_DebtArt -->|"All 5D Gates ➔ Atomic Seal"| EN_L5_Seal
    end

    EN_L1_Brain -->|"[1] Shell commands pass Zero-DB<br/>Anti-Hang & 180s Watchdog"| EN_GB_Hang
    EN_L1_Sand ~~~ EN_GB_UI

    EN_GB_Sidecar -->|"[2] Mandatory Pre-Retrieval Wakeup<br/>before Coding/Debug (L1 ➔ L2 MCP)"| EN_L2_MCP
    EN_GB_Sidecar -.->|"Stop Hook: Refresh Hippo Offsets &<br/>Sidecar 15s Batch embed_backfill_all"| EN_L3_GPU

    EN_L2_Thal -->|"Exact Symbols/Rules +<br/>Offline Synonyms"| EN_L3_Hippo
    EN_L2_Thal -->|"Semantic Context +<br/>coupled_neurons"| EN_L3_Right

    EN_L3_GPU ~~~ EN_L4_Tier
    EN_L3_GPU ~~~ EN_L4_Docs
    EN_L3_Hippo -->|"[3A] O(1) byte_offset Rule &<br/>[3B] Start..End Code Slicing"| EN_L4_Tier
    EN_L3_Right -->|"[3C] Doc Ranges · [3D] Consensus/Broadcasts<br/>+ Stop Incremental Episodic & Thin Relay"| EN_L4_Docs

    EN_L4_Code -.->|"Pre-Commit / Pre-Seal: 45KB Wall,<br/>182 Scoped Guards & SSoT Drift"| EN_L5_Static
    EN_L4_Epis -.->|"7th MCP Tool memory_seal Commit,<br/>3/3 Artifact ROI & Relay Folding"| EN_L5_DebtArt
    EN_L3_Hippo -.-|"↑ On Seal PASS: Rebuild Hippo<br/>+ Seal Consensus"| EN_L5_Behav
    EN_L3_Right -.-|"↑ On Seal PASS: Crystallize<br/>& Fold Relays"| EN_L5_Seal

    class EN_L1_Pkg,EN_L1_Brain,EN_L1_Sand l1
    class EN_GB_Hang,EN_GB_Hook,EN_GB_UI,EN_GB_Sidecar guard
    class EN_GB_Upgrade upgrade
    class EN_L2_MCP,EN_L2_Thal thalamus
    class EN_L3_Hippo leftBrain
    class EN_L3_Right rightBrain
    class EN_L3_GPU gpuNode
    class EN_L4_Tier,EN_L4_Code,EN_L4_Docs,EN_L4_Epis store
    class EN_L5_Static,EN_L5_DebtArt,EN_L5_Behav,EN_L5_Seal gate

    style EN_L1 fill:#f0f9ff,stroke:#0284c7,stroke-width:1.5px,color:#0c4a6e
    style EN_Gear fill:#fffbeb,stroke:#d97706,stroke-width:1.5px,color:#78350f
    style EN_L2 fill:#f5f3ff,stroke:#7c3aed,stroke-width:1.5px,color:#3b0764
    style EN_L3 fill:#faf5ff,stroke:#6d28d9,stroke-width:1.5px,color:#4c1d95
    style EN_LeftNav fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a
    style EN_RightNav fill:#fdf4ff,stroke:#9333ea,stroke-width:1.5px,color:#581c87
    style EN_LocalGPU fill:#f0fdfa,stroke:#0d9488,stroke-width:1.5px,color:#134e4a
    style EN_L4 fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a
    style EN_LeftStore fill:#f1f5f9,stroke:#475569,stroke-width:1px,color:#0f172a
    style EN_RightStore fill:#f8fafc,stroke:#64748b,stroke-width:1px,color:#0f172a
    style EN_L5 fill:#f0fdf4,stroke:#16a34a,stroke-width:1.5px,color:#14532d
```

</details>

---

### Diagram 2: `O(1)` Four-State Co-Source Cross-Window Relay, Workspace Model Pinning, Anti-Hang Watchdog, Atomic Single-Card Seal (`memory_seal`) & Scoped Single-PID Hot-Reload Sequence (`NeuroDuo v3.1.5` · 39 Steps)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.svg">
    <img src="diagrams/diagram2_en.svg" alt="NeuroDuo v3.1.5 Diagram 2 (English)" width="100%" />
  </a>
</p>

> 🔍 **Zoom & Explore:** [Interactive 50%–500% Pan & Zoom Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.svg) · [3× Retina 4K PNG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.png) · [高清纯矢量原图 (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.svg)

<details>
<summary>📐 Click to expand editable Mermaid source (Portrait-Optimized)</summary>

```mermaid
sequenceDiagram
    autonumber
    participant User as 👤 Human<br/>Engineer
    participant W1 as Active Win<br/>(Parent/Sub)
    participant Hook as context_guard<br/>_hook.py
    participant Console as 4-Tab Console<br/>(UI + Dash)
    participant Brain as Dual-Brain<br/>(Hippo+RB+GPU)
    participant SealGate as 5D Gates &<br/>memory_seal
    participant Sidecar as desktop-context<br/>Sidecar
    participant Installer as install.py /<br/>sync_and_pack
    participant W2 as Fresh Win<br/>(0 Token)

    rect rgba(224, 242, 254, 0.42)
        Note over User,Brain: Phase 1 — SessionStart Sandwich Wakeup (hub_broadcast 600B Slot & In-Flight Sensitization)
        User->>W1: Issue complex multi-stage objective
        W1->>Hook: Trigger SessionStart (file:// URI cleanup + native trajectory_metadata_blob check)
        Hook-->>W1: Inject ≤1,500-char Sandwich (hub_broadcast 600B slot + North-Star + Unsealed Git Sensitization + 3-Turn Warmth)
        W1->>Brain: Invoke neural_wakeup (with --target uncollapsed expansion + offline bilingual synonym bridge)
        Brain-->>W1: Return <6KB Surgical Capsule (zero-drift Start..End + Dirty_Upstream reverse synapse + coupled consensus)
    end

    rect rgba(254, 243, 199, 0.42)
        Note over W1,Sidecar: Phase 2 — Zero-DB Anti-Hang, Loopback No-Proxy Local GPU 2560d Recall & Tab 4 Live Unsaved Ping
        W1->>Hook: Invoke run_command ➔ PreToolUse (Zero-DB quote-aware fast path)
        alt Non-TTY block
            Hook-->>W1: Sub-ms decision='deny' (unpiped rg/pause/interactive commit) + safe rewrite (Select-String / locate-symbols)
        else Normal cmd
            Hook-->>W1: Valid non-daemon omitted timeout ➔ decision='allow' + overwrite NotificationTimeoutSeconds=180 (3-min watchdog)
        end
        W1->>Brain: Invoke right_brain_recall (20,000-scale direct vector scan + NumPy BLAS matrix dot)
        alt Loopback Ollama reachable (<0.35s dual-stack TCP probe)
            Brain-->>W1: Route 127.0.0.1/localhost/::1 via ProxyHandler({}) to Ollama 2560d (keep_alive='3m' · 15s/120s) ➔ Top-K hits
        else Local Ollama offline (<0.5s zero-urlopen short-circuit)
            Brain-->>W1: Mark embed_pending=1 & fail open to local_idf + expand_offline_synonyms with zero stall
        end
        User->>Console: Click 'Local GPU Ollama 2560d' preset or edit Tab 4 form & click Live Ping
        Console->>Sidecar: Scrub cross-provider residue & post live form (api_key written via mode 0o600 --request-file by main.mjs)
        Sidecar->>Console: memory_dashboard.py builds in-memory temp_cfg (reusing disk key if blank) ➔ adapter.ping() & unlinks in finally
        Console-->>User: Display sanitized diagnostics (effective_provider · dim · latency_ms · error_kind · http_status · zero disk write)
    end

    rect rgba(220, 252, 231, 0.42)
        Note over W1,SealGate: Phase 3 — Atomic Single-Card Ledger Seal (memory_seal 7th MCP Tool) & Transactional Rollback
        W1->>SealGate: Submit structured JSON seal card to memory_seal (with --auto-split & --collapse-relays)
        SealGate->>SealGate: Pre-check 42KB byte-wall (auto half-epoch shard) + atomically update 4 tiers & 11 SSoT anchors
        SealGate->>SealGate: Run full 5D gates: neuron_audit (182 guards + 3/3 artifact_guards + 31/31 debt) + memory_audit (--strict-drift) + 197/197 tests
        alt All 5D gates pass (0 errors · 0 warnings)
            SealGate->>Brain: Refresh hippocampus.db + commit Right-Brain semantic crystallization & fold transient relay checkpoints
            SealGate-->>W1: Return SEAL_COMMITTED atomic receipt (version · rule index · telemetry summary)
        else Any 5D gate fails
            SealGate-->>W1: Static/artifact/SSoT/test failure ➔ immediate rolled_back snapshot restore (zero partial state on disk)
        end
    end

    rect rgba(243, 232, 255, 0.42)
        Note over W1,W2: Phase 4 — Adaptive Watermark Cutoffs, 7-Gate Fallback Relay & Sidecar Zombie Fence + Model Pinning
        W1->>Hook: Trigger PreInvocation watermark audit (large window cascades eff_warn=62% ➔ eff_soft=70% ➔ eff_hard=78%)
        Hook-->>W1: Emit strict wrap-up directive (exemptions removed) to write ≤4KB thin SESSION_RELAY.md (AUTO_RELAY READY)
        W1->>Hook: Turn ends ➔ Stop lifecycle hook (100% co-source across auto and manual modes)
        Hook->>Brain: Incrementally refresh Left-Brain line offsets + SHA1-deduped 3-hop checkpoint & episodic card (embed_pending=1)
        Hook--)Sidecar: 0.35s Fail-Open poke to POST /poke-backfill (15s debounce triggers embed_backfill_all 50× batch backfill)
        alt 7-Gate PASS
            Hook->>Hook: Exceeds eff_soft & verified non-subagent · no OFF · anti-loop · ≤max_hops ➔ auto-synthesize ≤3,800B STANDBY_READY thin card
        else Manual/skip
            Hook->>Hook: Manual relay card or <eff_soft ➔ deduplicate enqueue fingerprint idempotently (human input resets hop counter to 0)
        end
        Hook->>Sidecar: Atomically enqueue relay_state.json + POST /poke-relay (authenticated via x-relay-token)
        Sidecar->>Sidecar: isCurrentEndpointOwner zombie fence + resolveRelaySpawnModel workspace pinning (pinned > inherit > system)
        Sidecar->>W2: Spawn full-budget W2 via agentapi new-conversation preserving ANTIGRAVITY_PROJECT_ID
        Sidecar--)Sidecar: emitRelaySpawnedExtensions appends last_relay_event.json / relay_events.jsonl & invokes on_relay_spawned hooks
        W2->>Hook: Trigger SessionStart ➔ Sandwich Briefing ➔ Read thin relay card & rename .consumed.md ➔ Resume at ≈3k Tokens
    end

    rect rgba(255, 237, 213, 0.48)
        Note over User,Installer: Phase 5 — In-Place Upgrade Three-Source Verify, Scoped Single-PID main.mjs Hot-Reload & Zero-Cache Refresh (Rule 31)
        User->>Installer: Execute install.py in-place upgrade or sync_and_pack.py --push-live
        Installer->>Installer: Fail-Closed 10-file payload check + _atomic_copy_file_with_verify SHA-256 + HTML marker assertion
        Installer->>Sidecar: Target home_dir loopback via ProxyHandler({}) ➔ POST /shutdown-for-upgrade (with x-relay-token)
        alt Token verified
            Sidecar-->>Installer: Return 200 shutting_down=true ➔ invoke handleSuperseded('installer_upgrade_restart') graceful exit
        else Legacy fallback
            Installer->>Installer: Timeout/legacy ➔ lookup PID via Source-A (sidecar_endpoint.json) + Source-B (sidecar.log) ➔ assert main.mjs ➔ single-PID kill
        end
        Installer-->>Console: Launch fresh v3.1.5 Sidecar ➔ app.page('/') & _send_html emit 4 no-store headers + X-TTM-UI-Version v3.1.5
    end
```

</details>

---

### Diagram 3: 7-Department Star-Topology Federation (`1 CEO Hub + 6 Specialized Spokes` · `spoke | hub | mesh`) SQL Physical Hard Wall, `hub_broadcast` 600B Pinned State Slot & War-Room IM Zero-Contamination Multi-Agent Topology (`NeuroDuo v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.svg">
    <img src="diagrams/diagram3_en.svg" alt="NeuroDuo v3.1.5 Diagram 3 (English)" width="100%" />
  </a>
</p>

> 🔍 **Zoom & Explore:** [Interactive 50%–500% Pan & Zoom Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.svg) · [3× Retina 4K PNG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.png) · [高清纯矢量原图 (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.svg)

<details>
<summary>📐 Click to expand editable Mermaid source (Portrait-Optimized)</summary>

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

    subgraph EN_TopTier["🏛️ Tier 1: Executive Hub & Explicit Control Plane (1 Hub + Cross-Workspace Task/Contract Bus)"]
        EN_Coord["👑 Coordinator / CEO Hub (role: hub)<br/>Global read-only aggregation across all spokes · targeted filter_dept drill-down<br/>Sole authority for slot-keyed hub_broadcast · zero lateral private draft leakage<br/>Dispatches cross-spoke task orders & large contracts via Explicit Control Plane"]
        EN_Bus["🏛️ Explicit Control Plane / Task Bus (Decoupled Orchestration)<br/>Task Orders + 80+ Line Anti-Overflow Shared Contract Vault + Release Milestones<br/>Integrates externally via decoupled last_relay_event.json & on_relay_spawned hooks"]
    end

    subgraph EN_FedDB["🗄️ Tier 2: Shared Federated Right-Brain (~/.gemini/memory_federation/{project}/right_brain.db)"]
        EN_Broadcast["📢 hub_broadcast Idempotent Pinned Slot Engine (Rule 26)<br/>Slot-keyed top-down governance directives<br/>Prior slot entry auto-marked superseded_by<br/>SessionStart _extract_hub_broadcast_layer ≤600B<br/>(0-cost early exit in standalone workspaces)"]
        EN_VecCore["⚡ 20k Direct Scan + 2560d Local GPU + P2 Covering Index<br/>NumPy BLAS dot (≈1.13ms/1k) · Ollama keep_alive='3m'<br/>ProxyHandler({}) loopback bypass · expand_offline_synonyms<br/>Zero-DELETE episodic_archived (13.8×) · 15s debounced<br/>db_path-deduped embed_backfill_all (Rule 17, 24, 27–29)"]
        EN_SQLWall["🧱 SQL Physical Isolation Wall & Access Arbiter (Rule 16, 26)<br/>① spoke recall / corpus_df / 1-hop doc_synapses & memory_edges / 3-hop checkpoints / SessionStart warmth<br/>strictly locked to own dept_id & workspace_key (never backfills <3 warmth items across spokes)<br/>② Unauthorized spoke attempt to emit hub_broadcast ➔ hard PermissionError rejection<br/>③ Selectively passes through active hub_broadcast global pinned slots & global hub read-only queries"]
        EN_Broadcast <-->|"Read-Only Active Slot Pass-Through"| EN_SQLWall
        EN_VecCore <-->|"Vector Recall & 15s Sleep Backfill"| EN_SQLWall
    end

    subgraph EN_Spokes["📡 Tier 3: Domain Execution Workspaces (role: spoke · 6 Specialized R&D Spokes · SQL Hard-Wall Isolated)"]
        EN_SpokeBus["🔌 6-Spoke Federated R/W & Control Gateway Bus (Unified NeuroDuo v3.1.5 Pillars)<br/>↑ Unidirectional Bottom-Up Sedimentation (--collapse-relays)  ·  ↓ Receive ≤600B Pinned hub_broadcast & Explicit Task/Contract Orders"]
        EN_S1["📡 S1: Core Geometry & CAD Engine<br/>[300k+ LoC Production Mainline]<br/>spoke isolation · 397 domain rules<br/>1,700+ physical guards active"]
        EN_S2["📡 S2: Security & Cryptography<br/>[Release & Hardening Spoke]<br/>spoke isolation · binary hardening<br/>license auth & release security audit"]
        EN_S3["📡 S3: Cloud Web & SEO/GEO<br/>[Global Distribution Spoke]<br/>spoke isolation · dual-origin APIs<br/>global search & generative SEO/GEO"]
        EN_S4["📡 S4: Commercialization & Growth<br/>[Monetization & Pricing Spoke]<br/>spoke isolation · multi-tier pricing<br/>entitlement & growth ops execution"]
        EN_S5["📡 S5: Neuro-Memory Core [v3.1.5]<br/>[Self-Hosting Architecture Spoke]<br/>spoke isolation · 31/31 rules · 185 guards<br/>197/197 tests · 407.3 KB 7-runtime bundle"]
        EN_S6["📡 S6: War-Room IM & Collab Bus<br/>[Cross-Workspace Bus Spoke]<br/>spoke isolation · sub-second wakeup<br/>205 orders & 80+ line Contract Vault"]

        EN_SpokeBus --> EN_S1 & EN_S2 & EN_S3
        EN_S1 --- EN_S4
        EN_S2 --- EN_S5
        EN_S3 --- EN_S6
    end

    subgraph EN_Mesh["🔗 Tier 4: Optional Peer Mesh Zone (role: mesh · Explicitly Authorized Squads Only)"]
        EN_M1["🔗 Mesh Squad A ↔ Mesh Squad B (Explicit Opt-In Symmetric Recall)<br/>Shared episodic/semantic crystallization within authorized squad · retains chat_archive exclusion & 20k direct scan"]
    end

    EN_Coord -->|"Top-Down Slot-Keyed Idempotent hub_broadcast"| EN_Broadcast
    EN_Bus ~~~ EN_VecCore
    EN_Coord <-->|"Global Read-Only Aggregation (filter_dept)"| EN_SQLWall

    EN_SQLWall <-->|"↑ Unidirectional Spoke Sedimentation (--collapse-relays)<br/>🧱 Strict dept_id & workspace_key SQL Hard Wall"| EN_SpokeBus
    EN_Broadcast -.->|"↓ SessionStart ≤600B Pinned Slot Injection"| EN_SpokeBus
    EN_Bus -.->|"↓ Explicit Cross-Spoke Task Orders & 80+ Line Contracts"| EN_SpokeBus

    EN_S5 ~~~ EN_M1
    EN_SQLWall <-->|"Explicit Opt-In role: mesh Symmetric Channel"| EN_M1

    class EN_SpokeBus spokeBus
    class EN_S1,EN_S2,EN_S3,EN_S4,EN_S5,EN_S6 spoke
    class EN_M1 meshNode
    class EN_SQLWall wall
    class EN_Broadcast broadcast
    class EN_VecCore fedEngine
    class EN_Coord hub
    class EN_Bus bus

    style EN_TopTier fill:#fefce8,stroke:#ca8a04,stroke-width:1.5px,color:#713f12
    style EN_FedDB fill:#faf5ff,stroke:#7c3aed,stroke-width:1.5px,color:#4c1d95
    style EN_Spokes fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a
    style EN_Mesh fill:#f0fdfa,stroke:#0d9488,stroke-width:1.5px,color:#134e4a
```

</details>

---

## Part II — 【中文原版 1:1 全颗粒度对照】NeuroDuo v3.1.5 三幅高密度全景 Mermaid 架构图

### 图一：五层双脑前置检索、五大通用支柱、本地 2560d GPU 向量、驻留热升级与三位一体+产出物+单卡结单闭环全景架构图 (`v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.svg">
    <img src="diagrams/diagram1_zh.svg" alt="NeuroDuo v3.1.5 图一（中文原版全景架构图）" width="100%" />
  </a>
</p>

> 🔍 **无极缩放与高清原图：** [在线 50%–500% 交互无极缩放看图台](https://xuxijie888-cyber.github.io/NeuroDuo/) · [高清纯矢量原图 SVG (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.svg) · [3× Retina 4K 超清 PNG (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_zh.png) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.svg)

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

---

### 图二：`O(1)` 自动/手动四态同源跨窗接力、按工作区模型锁定、防卡死看门狗、单卡原子结单 `memory_seal` 与覆盖升级精准热重启完整闭环时序图 (`v3.1.5` · 39 步)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.svg">
    <img src="diagrams/diagram2_zh.svg" alt="NeuroDuo v3.1.5 图二（中文原版全景架构图）" width="100%" />
  </a>
</p>

> 🔍 **无极缩放与高清原图：** [在线 50%–500% 交互无极缩放看图台](https://xuxijie888-cyber.github.io/NeuroDuo/) · [高清纯矢量原图 SVG (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.svg) · [3× Retina 4K 超清 PNG (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_zh.png) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.svg)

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

---

### 图三：7 大独立部门星型联邦（`1 CEO Hub + 6 专业分舱` · `spoke | hub | mesh`）SQL 物理硬墙、`hub_broadcast` 600B 全局置顶状态槽与作战室 IM 总线零串味协同拓扑图 (`v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.svg">
    <img src="diagrams/diagram3_zh.svg" alt="NeuroDuo v3.1.5 图三（中文原版全景架构图）" width="100%" />
  </a>
</p>

> 🔍 **无极缩放与高清原图：** [在线 50%–500% 交互无极缩放看图台](https://xuxijie888-cyber.github.io/NeuroDuo/) · [高清纯矢量原图 SVG (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.svg) · [3× Retina 4K 超清 PNG (中文)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_zh.png) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.svg)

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

---

## Part III — Ten Core Industrial Moats · 十大工业级护城河全集（中英双语逐条对照）

1. **Zero-Inflation Three-Tier Sliding Memory & 45 KB UTF-8 Byte-Wall Auto-Sharding · 零损耗三级滑动记忆与 45 KB 字节墙半纪元自动切卷 (`Rule 1, 7, 26`)**
   - **English**: Enforces a bounded Tier-1 hot hub (`PROJECT_HANDOVER.md` capped at `<= 340` lines & `<= 44 KB` FIFO sliding window), a lossless Tier-1.5 single-line radar index (`docs/RULES_RADAR_INDEX.md` covering `Rule 1 ~ 31`), and Tier-2/3 cold archives strictly capped below the `45.0 KB` (`46,080 B`) single-read UTF-8 truncation wall. Approaching `42 KB` triggers automated half-epoch sharding (`memory_seal --auto-split` into `docs/rules/RULES_EPOCH_*.md`) paired with `O(1)` SQLite `byte_offset` slicing, keeping per-wakeup token payloads invariant at `< 6 KB` across unbounded 400+ window lifecycles.
   - **中文**：采用 Tier-1 热中枢滑动窗口（`PROJECT_HANDOVER.md` 恒定 `<= 340 行` & `<= 44 KB`，进一退一永不膨胀）、Tier-1.5 全量单行避坑雷达（`docs/RULES_RADAR_INDEX.md` 收录 `Rule 1 ~ 31` 零丢失）与 Tier-2/3 活跃冷主档（严控 `<= 45.0 KB = 46,080 B` 单次 `read_file` 字节硬墙）。当冷主档逼近 `42 KB` 预警线时，`memory_seal --auto-split` 自动按半纪元切卷至 `docs/rules/RULES_EPOCH_*.md`，配合海马体 `byte_offset` O(1) 毫秒直切，跨百轮长程演进的单次唤醒载荷恒定收敛于 `< 6 KB`。

2. **Left-Brain Polyglot Code + Full-Spectrum Doc/Config Index & `21.5x` `FileAnalysisCache` · 左脑多语言 + 全品类文档/配置符号索引与 `21.5×` 分析缓存 (`Rule 2, 3, 21, 24, 26`)**
   - **English**: The Left-Brain Hippocampus (`hippocampus.db`) parses both multi-language AST/indentation scopes (`StartLine..EndLine`) and fence-aware structured artifacts (`Markdown` heading stacks, `JSON/YAML` key paths, `TOML`, `SQL`, and `Shell` functions), permanently excluding cold shards and raw `chat_archive` logs. Shared `FileAnalysisCache` and two-stage `O(1)` identifier lookup (explicitly protecting `.html` `<script>` stripping by forbidding `prestripped_active` reuse on HTML) accelerate monolithic static verification (`4.03 MB`, `1,348` guards) by **`21.5x`** (`31.60s ➔ 1.47s`) with bit-identical SHA-256 output.
   - **中文**：左脑海马体（`hippocampus.db`）不仅基于真实词法/缩进作用域精确解析多语言代码符号（`StartLine..EndLine`），还在 `v3.1.0+` 原生扩展代码围栏感知的 Markdown 标题章节栈、JSON/YAML 键路径、TOML、SQL 定义与 Shell 函数解析（永久排除冷归档与 `chat_archive` 原始流水账）。`neuron_audit.py` 共享 `FileAnalysisCache` 与两阶段 O(1) 标识符检索（`.html` 严禁复用 `prestripped_active` 防跳 `<script>` 剥离），在 4.03 MB 单体巨石基准（1,348 守卫）下实现 **`21.5×`** 提速（`31.60s ➔ 1.47s`，SHA-256 比特级一致）。

3. **Right-Brain Dual-Cortex Engine, `20,000`-Scale NumPy Direct Scan & `13.8x` P2 Covering Index · 右脑双皮层联想网络、`20,000` 全库 NumPy 矩阵直扫与 `13.8×` P2 覆盖索引 (`Rule 13, 17, 23, 24, 27`)**
   - **English**: The decoupled Right Brain (`right_brain.db`) separates Cortex-A (document section trees + rare-anchor synapses) from Cortex-B (`last_byte_offset` incremental episodic cards + `superseded_by` obsolescence suppression), permanently excluding `chat_archive`. Three performance breakthroughs co-operate: (i) zero-migration `episodic_archived` cold compaction (reclaiming `12 KB`/row BLOBs without destructive `DELETE`, preserving strong edges and audit lineage); (ii) dual covering indexes (`idx_memory_nodes_meta_cover` / `idx_doc_sections_meta_cover`) bypassing SQLite `12 KB` BLOB overflow page chains (**`13.8x`** faster, `88.6 ms` median at `10k × 3072d` `123.4 MB` DB); and (iii) **`20,000`-scale full vector direct scan** (`VECTOR_PREFILTER_THRESHOLD = 20000`, `12k` lexical + `8k` anchor slots, `is_semantic` priority beyond `20k`) accelerated by contiguous NumPy BLAS matrix-vector products (`_batch_dot_blobs_with_query`, `~1.13 ms` per 1k×768d vectors) with seamless pure-stdlib fallback and hardened `4.5s` cloud cold-handshake timeouts.
   - **中文**：右脑（`right_brain.db`）采用皮层 A（文稿章节树与稀有锚点突触）与皮层 B（`last_byte_offset` 增量情景网 + `superseded_by` 废案压制）双皮层隔离设计，永久排除 `chat_archive`。性能层融合三项突破：① 零迁移 `episodic_archived` 冷归档（按龄/按容清空 `12 KB` 向量且严禁物理 `DELETE`，永久保留强边与审计轨迹）；② 双覆盖索引跳过 SQLite `12 KB` BLOB overflow 页链遍历，10k×3072d（`123.4 MB`）库中位召回 **`88.6 ms`**（**`13.8×`** 提速）；③ 万级全库直扫基线（`20,000` 条、`12k/8k` 槽、超 20k 优先 `is_semantic`）叠加 `_batch_dot_blobs_with_query` 连续字节块 NumPy BLAS 矩阵点积（**`1.13 ms`** / 1k×768d，无缝纯 Python 回退）与 `4.5s` 云端跨洋冷握手超时加固。

4. **Sovereign Local GPU `2560d` Embedding, Zero-Proxy Loopback Bypass & Sub-350ms Pre-Probe · 本地 GPU `2560d` 主权向量底座、免 `NO_PROXY` 回环直通与 `< 0.35s` 极速探针 (`Rule 28, 29`)**
   - **English**: Native sovereign local GPU embedding (`Ollama + qwen3-embedding:4b`, `2560d`) eliminates cloud API costs and external privacy exposure while enforcing three systems-level invariants: (i) `DEFAULT_OLLAMA_KEEP_ALIVE = "3m"` automatic VRAM reclamation so heavy 3D/CAD/rendering workloads are never starved (forbidding `-1`/`forever`); (ii) tiered cold-load budgets (`15.0s` online single / `120.0s` batch backfill) gated by an IPv4-first dual-stack `< 0.35s` TCP pre-probe (`_probe_local_tcp_reachable`) that fails open to `local_idf` in `< 0.5s` without touching `urlopen`; and (iii) scoped `_LOOPBACK_NO_PROXY_OPENER = ProxyHandler({})` selected via `_is_loopback_http_url` (`127.0.0.1` / `localhost` / `::1`), bypassing global VPN/TUN HTTP proxies with zero `NO_PROXY` setup while preserving normal proxy routing for remote cloud providers.
   - **中文**：原生支持本机 GPU 推理底座（`Ollama + qwen3-embedding:4b`, `2560d`），彻底消除云端向量费用与隐私外泄风险。锁定三大系统级防护：① `DEFAULT_OLLAMA_KEEP_ALIVE = "3m"` 自动释放空闲显存（负向严禁永驻 `-1`/`forever`）；② 分层冷加载超时（单条 `15.0s` / 批量 `120.0s`）前置 `< 0.35s` IPv4-first 双栈 `_probe_local_tcp_reachable` 探针，服务离线 `< 0.5s` 零 `urlopen` 无感降级至 `local_idf`；③ 模块级 `_LOOPBACK_NO_PROXY_OPENER = ProxyHandler({})` 按 `_is_loopback_http_url` 精确分流 `127.0.0.1`/`localhost`/`::1`，无需配置 `NO_PROXY` 即可 100% 免疫系统全局代理劫持，同时保留远端云端 `urlopen` 正常代理通道。

5. **Trinity Anti-Regression Gates: `182` Scoped Code Guards + `3` Declarative Artifact & Visual ROI Guards · 三位一体防退化门禁：`182` 道双向/防旁路代码守卫 + `3` 道声明式产出物与视觉 ROI 门禁 (`Rule 19, 20, 21, 26`)**
   - **English**: Combines four orthogonal verification layers prior to commit/seal: (i) `182` lexically scoped code guards (`103` bidirectional, `88` anti-bypass via `forbidden_patterns` + `max_matches` + `must_be_guarded_by`, plus `anti_short_circuit` ordering checks); (ii) `--guard-debt --strict-antipattern` proving `31/31 = 100.0%` direct rule coverage with `0` orphan rules and `0` anti-pattern gaps; (iii) `3` declarative `artifact_guards` (`3/3 STRICT PASS`) auditing JSON schema metrics (`json_metric`), bundle byte bounds (`file_check`), and pure-stdlib PNG/JPEG/BMP dimensions / optional Pillow ROI pixel baselines (`image_check`); and (iv) topology-targeted behavioral testing (`--preflight --run-tests` & `pre-commit --auto-tests`, `197/197 PASS`, strictly enforcing `stdin=DEVNULL` + subprocess timeouts).
   - **中文**：构建「静态全域作用域守卫（`182` 道：双向 `103` / 防旁路 `88` / 防前置短路 `anti_short_circuit`）+ 守卫债务与反模式准入（`--guard-debt --strict-antipattern` 实现 `31/31 = 100.0%` 直守、`0` 孤儿、`0` 缺口）+ 声明式产出物与视觉基线门禁（`3/3` `artifact_guards` 统一验证 `json_metric`、`file_check` 与纯标准库 `image_check` 尺寸/可选 Pillow ROI 像素检测）+ 改哪测哪动态行为回归（`--preflight --run-tests` & `pre-commit --auto-tests`，`197/197 PASS`，全子进程强制 `stdin=DEVNULL` + `timeout`）」的完整防退化闭环。

6. **Four-Tier Orchestration, Global Anti-Hang Gate & `O(1)` Four-State Co-Source Cross-Window Relay · 四级无冲突编排、全局防卡死双闸门与 `O(1)` 四态同源跨窗接力 (`Rule 6, 8~12, 15, 18, 22, 23, 25`)**
   - **English**: Implements conflict-free `L1 ➔ L2 (invoke_subagent) ➔ L3-A (run_workflow) ➔ L3-B (swarm)` scheduling with strict arithmetic line budgets; a zero-DB quote-aware `PreToolUse(run_command)` fast path blocking non-TTY stdin deadlocks and auto-injecting `180s` watchdogs across both parent and subagents; native `trajectory_metadata_blob` subagent detection, `file://` URI sanitization, adaptive large-window cutoffs (`62% ➔ 70% ➔ 78%`), and a **7-Gate Fallback** synthesizing conservative `STANDBY_READY` `<= 3,800 B` thin relay cards; plus Antigravity `desktop-context` Sidecar governance featuring the `isCurrentEndpointOwner` zombie fence, per-workspace `resolveRelaySpawnModel` model-lock inheritance (`pinned > inherit > system`), and decoupled `emitRelaySpawnedExtensions` hooks across `1~100` `agentapi` hops.
   - **中文**：建立 `L1 ➔ L2 (invoke_subagent) ➔ L3-A (run_workflow) ➔ L3-B (swarm)` 四级编排调度与算术行号硬预算；`PreToolUse(run_command)` 走零 DB 引号感知快路径，对主窗与所有子代理 100% 毫秒拦截 non-TTY stdin 死锁命令并自动 `overwrite` 注入 `180s` 看门狗；`context_guard_hook.py` 凭原生 `trajectory_metadata_blob` 精准判别子代理、清洗 `file://` URI、执行大窗分段联动熔断（`62% ➔ 70% ➔ 78%`）与 **方案 A 7 重门禁** 自动兜底 `<= 3,800 B` 保守 `STANDBY_READY` 薄交接单；`desktop-context` Sidecar 经 `isCurrentEndpointOwner` 僵尸栅栏、`resolveRelaySpawnModel` 按工作区模型锁定继承（`pinned > inherit > system`）与零耦合 `emitRelaySpawnedExtensions` 扩展钩子驱动 `agentapi` 1~100 跳满血换窗。

7. **Lossless Relay Checkpoint Folding, In-Flight Upstream Sensitization & Zero-Network Synonym Bridging · 过程检查点无损折叠、在途上游突触致敏与零网络同义词桥接 (`Rule 15, 26`)**
   - **English**: Transient `relay_checkpoint` nodes automatically mark `superseded_by` and reset `embed_pending=0` upon sliding past the 3-hop window, then fold losslessly on ledger seal (`--collapse-relays`) so procedural breadcrumbs never dilute long-term semantic recall. Uncommitted upstream Git edits trigger reverse synaptic ignition (`Dirty_Upstream ➔ Active`) across the Corpus Callosum, while zero-network `expand_offline_synonyms` (damped via `OFFLINE_SYNONYM_DAMPING`) bridges bilingual roots, neuron lexicons, and optional `MEMORY_SYNONYMS.json` locally without external HTTP calls.
   - **中文**：高频换窗沉淀的在途 `relay_checkpoint` 在滑出 3 跳窗口时自动置 `superseded_by` 并清零 `embed_pending`，结单时经 `--collapse-relays` 无损折叠归档，杜绝过程碎片稀释长期语义；对尚未封版的 Git 改动，丘脑自动激活 `Dirty_Upstream ➔ Active` 反向突触点火并透传胼胝体；离线检索层通过 `expand_offline_synonyms`（应用 `OFFLINE_SYNONYM_DAMPING` 阻尼）纯本地加载双语词根、神经元语料与可选 `MEMORY_SYNONYMS.json`（零外部 HTTP 请求），显著跨越词法鸿沟。

8. **Star-Topology Federation (`spoke | hub | mesh`) SQL Hard Wall & `hub_broadcast` `600 B` Pinned State Slot · 星型联邦 SQL 物理硬墙与 `hub_broadcast` `600 B` 置顶状态槽 (`Rule 16, 26`)**
   - **English**: Enforces a SQL-level `spoke | hub | mesh` isolation wall across primary recall, `corpus_df`, 1-hop synaptic expansion, 3-hop checkpoints, and `SessionStart` warmth across multi-department repositories (proven across **1 CEO Hub + 6 Specialized Spokes**). Spokes remain hermetically isolated from sibling private memories and receive a hard `PermissionError` on unauthorized broadcast attempts, while the Hub enjoys read-only global visibility (`filter_dept` drill-down) and exclusive idempotent `slot`-keyed `hub_broadcast` publishing surfaced in a `<= 600 B` pinned startup layer (zero-overhead early exit for standalone repos).
   - **中文**：跨智能体/跨部门共享联邦库在主查询、`corpus_df`、1 跳突触扩展、3 跳接力链与 `SessionStart` 余温全链路施加 `spoke | hub | mesh` SQL 物理硬墙（已在 **1 个 CEO 中枢 + 6 大专业分舱** 真实生产环境长期验证）：`spoke` 绝对绝缘横向私密记忆、尝试越权广播直接抛出 `PermissionError` 硬拒；`hub` 享有全域只读透视（支持 `filter_dept` 点名钻取）并独占按 `slot` 幂等覆写的 `hub_broadcast` 自上而下置顶广播权（同槽旧广播自动标 `superseded_by`），开窗由 `_extract_hub_broadcast_layer` 注入严格 `<= 600 B` 置顶层（非联邦仓库 0 开销早退）。

9. **4-Tab Control Console Live Unsaved Ping, Cross-Provider Sanitization & `0o600` Secret Isolation · 四合一总控台实时表单免保存 Ping、跨驱动源防串味与 `0o600` 密钥隔离 (`Rule 14, 30`)**
   - **English**: Dual-homed Antigravity Sidecar (`/api/hub`) and standalone web console (`memory_dashboard.py serve --open`) share the unified `CONSOLE_TABS` 4-Tab UI. Tab 4 provides a one-click local GPU `Ollama 2560d` preset, dual frontend (`sanitizeEmbeddingFormForProvider`) and backend (`_resolve_active_backend`) cross-provider residual scrubbing (fully compatible with official Google `AQ.*` and `AIza*` keys), and live unsaved-form `adapter.ping()` diagnostics over an in-memory `temp_cfg` (reusing stored secrets when blank, returning sanitized `effective_provider`/`dim`/`latency_ms`/`error_kind`/`http_status` without mutating disk). Any payload carrying a non-empty `api_key` is marshaled via an ephemeral `mode: 0o600` `--request-file` and unlinked in `finally` to prevent OS process-table leakage.
   - **中文**：Antigravity Sidecar `/api/hub` 与独立本地 Web 服务 `memory_dashboard.py serve --open` 双端同源复用 `CONSOLE_TABS` 四标签面板。Tab 4 实装 `🚀 本地显卡 Ollama 2560d` 一键预设、`#emb-provider` 下拉联动前端与后端 `_resolve_active_backend` 双重跨驱动源残留清洗（兼容 `AQ.*` 与 `AIza*`，严禁硬编码 `AIza`）；点击 Ping 实时透传当前未保存表单，后端基于内存拷贝 `temp_cfg`（留空自动复用磁盘密钥）直调 `adapter.ping()` 返回结构化脱敏诊断而绝不篡改磁盘；含非空 `api_key` 请求在 `main.mjs` 经 `mode: 0o600` 临时文件 `--request-file` 中转并于 `finally` 即时销毁，杜绝进程表泄露。

10. **Zero-Cache WebView Headers, Scoped Single-PID `main.mjs` Hot-Reload & Three-Source SHA-256 Bundle · WebView `no-store` 零缓存四头、单 PID `main.mjs` 精准热重启与三源 SHA-256 镜像离线包 (`Rule 4, 5, 16, 29, 31`)**
    - **English**: Eliminates stale resident Sidecars and cached WebViews across in-place upgrades: (i) `main.mjs` and `memory_dashboard.py` enforce four zero-cache HTTP headers (`Cache-Control: no-store, no-cache, must-revalidate, max-age=0`, `Pragma: no-cache`, `Expires: 0`, `X-TTM-UI-Version`) plus a visible `id="ttm-ui-version"` badge; (ii) `relay_engine.mjs` exposes token-authenticated `POST /shutdown-for-upgrade` (`403` on mismatch) for graceful drain; (iii) `install.py` and `--push-live` execute `home_dir`-scoped `restart_resident_desktop_context_sidecar` over loopback `ProxyHandler({})`, falling back to dual-source (`sidecar_endpoint.json` + `sidecar.log`) PID lookup verified against `_get_process_cmdline` containing `main.mjs` before single-PID termination (strictly forbidding `/T`, `/IM`, `pkill`, or `killall`); and (iv) enforces Fail-Closed atomic copy (`_atomic_copy_file_with_verify`) with post-write SHA-256 & HTML marker assertions alongside three-source SHA-256 equivalence across repo source, physical `installer/payload/plugins/desktop-context/` mirror, and the `407.3 KB` 7-runtime zip bundle.
    - **中文**：彻底根治覆盖升级后旧驻留 Sidecar 滞留与 WebView 旧页缓存顽疾：① `main.mjs` 与双端 `memory_dashboard.py` 强制输出 `Cache-Control: no-store...` 四响应头并渲染 `id="ttm-ui-version"` 版本徽标；② `relay_engine.mjs` 提供鉴权 `POST /shutdown-for-upgrade`（`x-relay-token` 不匹配返回 `403`）优雅退场；③ `install.py` 与 `--push-live` 严格限定目标 `home_dir`，经 `ProxyHandler({})` 优先热退场，旧版/超时则从 `sidecar_endpoint.json`（源 A）与 `sidecar.log`（源 B）双源反查 PID 并核验 `_get_process_cmdline` 含 `main.mjs` 后单 PID 精准终止（严禁 `/T`、`/IM`、`pkill`/`killall`）；④ `installer/payload/plugins/desktop-context/` 10 文件物理三源镜像经 `sync_and_pack.py` 强制校验母仓源码 / 物理镜像 / ZIP 三源 SHA-256 100% 全等，写入时 Fail-Closed + `_atomic_copy_file_with_verify` 写后哈希与 UI 锚点回读断言。

---

## Part IV — Full-Dimension 16-Axis Evolution Matrix (`v3.0.6 ➔ v3.0.12 ➔ v3.1.0 ➔ v3.1.5`) · 全维度四代工程演进总表

| Evolution Axis | `v3.0.6` Dual-Brain Genesis | `v3.0.12` Trinity Anti-Regression (`ssso.top` Archive) | `v3.1.0` Five Cross-Industry Pillars | **`v3.1.5` Sovereign GPU & Hot-Reload Release** |
| :--- | :--- | :--- | :--- | :--- |
| **1. Core Rules & Direct Enforcement** | `Rule 1 ~ 13` (partially reliant on manual review) | `Rule 1 ~ 19` (`19/19`; introduced `--guard-debt` quantification) | `Rule 1 ~ 26` (`26/26 = 100%` physical direct enforcement, `0` orphans) | **`Rule 1 ~ 31` (`31/31 = 100.0%` physical direct enforcement · `0` orphans · `0` anti-pattern gaps)** |
| **2. Static Code & Anti-Bypass Guards** | `38` basic positive lexical-scope guards | `61` guards + `--strict-antipattern` negative admission gate | `142` guards (introduced anti-bypass `forbidden_patterns`/`max_matches`/`must_be_guarded_by` & `anti_short_circuit`) | **`182` full-domain scope guards (bidirectional `103` / anti-bypass `88` / negative ratio `56.6%`)** |
| **3. Deliverable & Visual Baseline Gates** | None (source text verification only) | None (relied on manual external inspection) | Pioneered `artifact_guards` (`json_metric` / `file_check` / zero-dep stdlib `image_check` + optional Pillow ROI) | **`3` declarative `artifact_guards` (`3/3 STRICT PASS` · supports `--verify-artifacts` / `--strict-artifacts`)** |
| **4. Left-Brain Scope & Audit Speed** | Traditional programming languages only; no file-level cache | Traditional programming languages only; tens of seconds per audit on large repos | Extended to `MD/JSON/YAML/TOML/SQL/Shell` section/key-path parsing + `FileAnalysisCache` `21.5×` speedup | **Polyglot code + full-spectrum doc/config indexing + `FileAnalysisCache` two-stage O(1) lookup (`21.5×` speedup, `1.47s` across 4.03 MB monolith)** |
| **5. Right-Brain Vector Scale & P2 Speed** | Serial per-item HTTP; no cold archive; full wide-table scan | `50×` batch backfill + 15s sleep consolidation; `300/200` thresholds | P2 `episodic_archived` cold archive + dual covering indexes **`13.8×`** (10k median `88.6ms`); excludes `chat_archive` | **`20,000` full-DB direct vector scan (`12k/8k` slots) + NumPy BLAS matrix dot-product (`1.13ms`/1k) + `4.5s` cloud handshake + `13.8×` P2 covering index** |
| **6. Local GPU Backbone & Proxy Resilience** | Basic Ollama adapter only; no VRAM lifecycle control; vulnerable to system proxy hijacking | Same as `v3.0.6`; short timeouts with no offline pre-probe | Local config supported, but cold model loads risked false timeout fallbacks | **`Ollama + qwen3-embedding:4b` (`2560d`) + `keep_alive="3m"` + `<0.35s` dual-stack pre-probe + `15s/120s` timeouts + `ProxyHandler({})` proxy-free loopback** |
| **7. MCP Tool Surface & Atomic Seal** | 6 tools (3 Left + 3 Right); error-prone manual 4-doc updates | 6 tools; manual 5-step sealing SOP | **7th MCP tool `memory_seal`** single-card atomic sealing (4-doc sync + `42KB` `--auto-split` + dual-gate failure `rolled_back`) | **7-tool zero-dependency Stdio MCP + self-hosted `memory_seal` + `--collapse-relays` transactional coordination** |
| **8. Offline Synonyms & Checkpoint Folding** | No synonym bridging; relay checkpoints lingered indefinitely | 3-hop rolling checkpoints; no offline synonyms | `expand_offline_synonyms` (zero-network + damped decay) + >3-hop / seal auto-folding via `superseded_by` | **Dual-brain offline bilingual/graph synonym bridging + lossless `relay_checkpoint` full-lifecycle folding** |
| **9. Star Federation & Top-Down Broadcast** | Flat peer sharing (prone to cross-department bleed) | `spoke \| hub \| mesh` SQL hard wall (bottom-up one-way aggregation only) | Added `hub_broadcast` idempotent slot broadcast, `spoke` `PermissionError` guard, and `600B` session-start pinned layer | **Bidirectional asymmetric secure federation (validated across 7 production departments): zero `spoke` leak + read-only `hub` + zero-overhead `600B` pinned redline slot** |
| **10. Multi-Agent Orchestration & Telemetry** | L1/L2 subagent monitoring (`discover_subagents` + peak retention) | Same + arithmetic line-budget caps & `PARTIAL_HANDOVER` | Upgraded to **L1/L2/L3-A(`run_workflow`)/L3-B(`auto-swarm`)** 4-tier conflict-free orchestration + full telemetry | **4-tier orchestration + native `trajectory_metadata_blob` subagent detection (eliminating system-only main-window false kills)** |
| **11. Physical Terminal Anti-Hang Gate** | Prompt-only soft instructions | `PreToolUse(run_command)` zero-DB stdin deadlock interception + `180s` watchdog + `DEVNULL` | Extended end-to-end across `memory_seal` and `--auto-tests` child processes | **100% zero-DB physical anti-hang across main/subagents + quote-aware pipeline parser + end-to-end `DEVNULL` & timeout circuit breakers** |
| **12. Cross-Window Relay & Sidecar Governance** | Fixed `72%/84%/90%`; basic 5-hop `agentapi` | Elastic slider `45~85%` + `1~100` hops + 4-state parity + in-flight sensitization | Large-window `62%➔70%➔78%` curve + 7-gate `STANDBY_READY` fallback + zombie fence + per-workspace model lock + zero-coupling hook | **Automatic/manual 4-state unified relay (400+ consecutive windows verified) + `file://` URI sanitization + 256KB rolling logs + zero-hardcode extension event stream** |
| **13. Visual Governance Console & Secret Safety** | No GUI console (CLI only) | 4-Tab console (Sidecar/Web parity) + secret masking; Ping read stale saved config | Same + dual-end `set_model_policy` & unified model catalog | **Tab 4 save-free live-form Ping (blank key reuses stored secret) + 1-click `Ollama 2560d` preset + cross-provider sanitization (`AQ.*` compatible) + `0o600` `--request-file`** |
| **14. In-Place Upgrade Hot-Reload & Zero-Cache** | Manual client restart required; WebView prone to stale cached UI | Same; dynamic Sidecar assembly inside archive | Same as `v3.0.12` | **Authenticated `POST /shutdown-for-upgrade` + dual-source single-PID `main.mjs` surgical hot-restart + 4 `no-store` headers + `X-TTM-UI-Version` badge** |
| **15. SSoT Anti-Drift & Three-Source Mirror** | No automated SSoT hard check | `7/7` basic version reconciliation | Introduced `check_unsynced_memory_drift` (`--strict-drift`) | **`11` `ssot_version_files` (`17/17` version & `7/7` rule zero-drift) + pure-LF `dist/README.md` mirror + 10-file physical three-source SHA-256 equality + atomic post-write readback** |
| **16. Test Suite Scale & 7-Agent Bundle** | `36` unit tests · `~210 KB` | `82/82 PASS` · `274.4 KB` (`39` files) | `157/157 PASS` · `~368 KB` (`41` files) | **`197/197 PASS` (`136` Core Engine + `61` Sidecar) · `407.3 KB` (`417,038 B`) / `41`-file 7-agent universal offline bundle** |

<details>
<summary><b>🇨🇳 点击展开中文完整对照表 · Click to Expand Full Chinese 16-Axis Evolution Matrix</b></summary>

| 演进维度 / Dimension | `v3.0.6` 双脑创世基线 (Dual-Brain Genesis) | `v3.0.12` 三位一体防退化 (`ssso.top` Archive) | `v3.1.0` 跨行业五大支柱 (Five Generic Pillars) | **`v3.1.5` 主权 GPU 与热升级开源完全体 (Sovereign GPU & Hot-Reload Release)** |
| :--- | :--- | :--- | :--- | :--- |
| **1. 核心铁律与物理直守率 / Rules & Direct Coverage** | `Rule 1 ~ 13`（部分依赖人工评审） | `Rule 1 ~ 19`（`19/19` 首次引入 `--guard-debt` 量化） | `Rule 1 ~ 26`（`26/26 = 100%` 物理直守，0 孤儿） | **`Rule 1 ~ 31`（`31/31 = 100.0%` 物理直守 · `0` 孤儿 · `0` 反模式缺口）** |
| **2. 静态代码守卫与防旁路 / Code & Anti-Bypass Guards** | `38` 道基础作用域正向守卫 | `61` 道守卫 + `--strict-antipattern` 反模式负向准入 | `142` 道（引入防旁路 `forbidden_patterns`/`max_matches`/`must_be_guarded_by` 与防短路 `anti_short_circuit`） | **`182` 道全域作用域守卫（双向 `103` / 防旁路 `88` / 负向占比 `56.6%`）** |
| **3. 产出物与视觉基线门禁 / Artifact & Visual Guards** | 无（仅能校验源码文本） | 无（依赖外部手工巡检） | 首创 `artifact_guards`（`json_metric` / `file_check` / 纯标准库 `image_check` + 可选 Pillow ROI） | **`3` 道声明式 `artifact_guards` (`3/3 STRICT PASS` · 支持 `--verify-artifacts` / `--strict-artifacts`)** |
| **4. 左脑覆盖域与审计性能 / Left-Brain Scope & Speed** | 仅传统编程语言源码；无文件级缓存 | 仅传统编程语言源码；大工程单次审计耗时数十秒 | 扩展全品类 `MD/JSON/YAML/TOML/SQL/Shell` 章节/键路径解析 + `FileAnalysisCache` `21.5×` 提速 | **多语言+全品类文档/配置索引 + `FileAnalysisCache` 两阶段 O(1) 检索（`21.5×` 提速，`1.47s` 过 4.03 MB 巨石）** |
| **5. 右脑向量规模与 P2 加速 / Vector Scale & P2 Speed** | 逐条串行 HTTP；无冷归档；全宽表扫描 | `50×` 批量补算 + 15s 睡眠整理；阈值 `300/200` | P2 `episodic_archived` 冷归档 + 双覆盖索引 **`13.8×`**（10k 中位 `88.6ms`）；排 `chat_archive` | **`20,000` 全库向量直扫（`12k/8k` 槽）+ NumPy BLAS 矩阵点积（`1.13ms`/1k）+ `4.5s` 云端握手 + `13.8×` P2 覆盖索引** |
| **6. 本地 GPU 底座与代理韧性 / Local GPU & Proxy Resilience** | 仅基础 Ollama 适配，无显存管理，易被系统代理劫持 | 同左，沿用短超时且无离线预探针 | 支持本地配置但冷加载易误超时回退 | **`Ollama + qwen3-embedding:4b` (`2560d`) + `keep_alive="3m"` + `<0.35s` 双栈预探针 + `15s/120s` 超时 + `ProxyHandler({})` 免代理回环直通** |
| **7. MCP 工具面与原子封版 / MCP Surface & Atomic Seal** | 6 工具（左 3 + 右 3）；手工依次修改四档文档易错 | 6 工具；依赖手工五步 SOP | **第 7 MCP 工具 `memory_seal`** 单卡原子结单（四档同步+`42KB` `--auto-split`+双门禁失败 `rolled_back`） | **7 工具全链路零依赖 Stdio MCP + `memory_seal` 自举封版 + `--collapse-relays` 事务协同** |
| **8. 离线同义词与检查点折叠 / Offline Synonyms & Folding** | 无同义词桥接；接力检查点长期滞留 | 3 跳滚动检查点；无离线同义词 | `expand_offline_synonyms`（零网络+阻尼衰减）+ 滑出 3 跳 / 结单自动折叠 `superseded_by` | **左右脑双路联动离线双语/图谱同义词桥接 + `relay_checkpoint` 全生命周期无损折叠** |
| **9. 星型联邦与自上而下广播 / Star Federation & Broadcast** | 平级双向共享（易跨部串味） | `spoke \| hub \| mesh` SQL 硬墙（仅自下而上单向汇聚） | 新增 `hub_broadcast` 幂等槽位广播、`spoke` 越权抛 `PermissionError`、开窗 `600B` 置顶层 | **双向不对称安全联邦（7 大部门生产验证）：`spoke` 隐私零泄露 + `hub` 全域只读 + `600B` 置顶红线槽零开销穿透** |
| **10. 多智能体编排与遥测 / Orchestration & Telemetry** | L1/L2 子代理监控（`discover_subagents` + 峰值留存） | 同左 + 算术行号硬预算与 `PARTIAL_HANDOVER` | 升级 **L1/L2/L3-A(`run_workflow`)/L3-B(`auto-swarm`)** 四级无冲突编排 + 全量遥测 | **四级编排 + `trajectory_metadata_blob` 原生子代理精准识别（消除纯系统主窗误杀）** |
| **11. 终端物理防卡死 / Anti-Hang Gate** | 仅 Prompt 软约束 | `PreToolUse(run_command)` 零 DB 拦截 stdin 死锁 + `180s` 看门狗 + `DEVNULL` | 全链路延续并接入 `memory_seal` 与 `--auto-tests` 子进程防挂死 | **主窗/子代理 100% 零 DB 物理防卡死 + 引号感知管道解析 + 全流程 `DEVNULL` & 超时熔断** |
| **12. 跨窗接力与 Sidecar 治理 / Cross-Window Relay & Sidecar** | 固定 `72%/84%/90%`；基础 `agentapi` 5 跳 | 弹性滑块 `45~85%` + `1~100` 跳 + 四态同源 + 在途致敏 | 大窗联动 `62%➔70%➔78%` + 7 重门禁 `STANDBY_READY` 兜底 + 僵尸栅栏 + 按工作区模型锁 + 零耦合钩子 | **全场景自动/手动四态同源接力（400+ 窗口连续验证）+ `file://` URI 清洗 + 256KB 滚动日志 + 零硬编码扩展事件流** |
| **13. 可视化总控台与密钥安全 / Control Console & Secrets** | 无图形总控台（纯 CLI） | 4-Tab 总控台（Sidecar/Web 同源）+ 密钥脱敏；Ping 盲读旧配置 | 同左 + 双端 `set_model_policy` 与模型目录同源 | **Tab 4 实时表单免保存 Ping（留空复用磁盘密钥）+ `Ollama 2560d` 一键预设 + 跨驱动源防串味（兼容 `AQ.*`）+ `0o600` `--request-file`** |
| **14. 覆盖升级热重启与零缓存 / Hot-Reload & Zero-Cache** | 需手工重启客户端，WebView 易残留旧页缓存 | 同左；压缩包内动态拼装 Sidecar | 同左 | **`POST /shutdown-for-upgrade` 鉴权退场 + 双源单 PID `main.mjs` 精准热重启 + `no-store` 四头 + `X-TTM-UI-Version` 徽标** |
| **15. 单源防漂移与三源镜像 / SSoT & Three-Source Mirror** | 无自动 SSoT 强校验 | `7/7` 基础版本对账 | 引入 `check_unsynced_memory_drift` (`--strict-drift`) | **`11` 项 `ssot_version_files` (`17/17` 版本 & `7/7` 铁律零漂移) + `dist/README.md` 纯 LF 镜像 + 10 文件物理三源 SHA-256 全等 + 写后原子回读** |
| **16. 单测规模与 7 端离线包 / Test Suite & Offline Bundle** | `36` 项单测 · `~210 KB` | `82/82 PASS` · `274.4 KB` (`39` 文件) | `157/157 PASS` · `~368 KB` (`41` 文件) | **`197/197 PASS` (`136` 引擎 + `61` Sidecar) · `407.3 KB` (`417,038 B`) / `41` 文件 7 端离线包** |

</details>

---

## Part V — Research Outlook & Quick Reproducibility Guide (For Reviewers)

### 1. Research Outlook: From Memory Hygiene (`autoDream`) to Affective Default-Mode Reflection
Current background consolidation mechanisms in coding agents act primarily as **cognitive defragmenters**—pruning stale transcript notes to save tokens. NeuroDuo's dual-hemisphere topology provides the deterministic + associative substrate for long-horizon human-AI symbiosis:
- **Autobiographical Selfhood**: Because the Right Hemisphere preserves temporal `supersedes` chains alongside episodic dialogue warmth while the Left Hemisphere crystallizes non-negotiable shared invariants (`code_guards` + `artifact_guards`), an agent running across hundreds of windows diverges from a generic base model into a domain-hardened, non-regressing engineering partner.
- **Default-Mode Subconscious Pulse (Future Cloud/Local Extension)**: Coupling a low-frequency idle heartbeat to NeuroDuo's dual SQLite engines enables offline rumination—re-traversing recent episodic nodes not merely to delete duplicates, but to detect latent cross-spoke architectural tension, pre-compute synaptic bridges, and evolve salience weights between sessions.

### 2. Zero-Dependency Reproducibility & Self-Verification (`< 15 Seconds`)
NeuroDuo requires **only Python 3.8+ standard library** (Node.js 18+ optional only if running Antigravity Sidecar JS integration tests; NumPy/Ollama optional for local GPU vector acceleration).

```bash
# 1. Clone the clean-room repository
git clone https://github.com/xuxijie888-cyber/NeuroDuo.git
cd NeuroDuo

# 2. Run Left-Brain Neuron Graph, 182 Scoped Code Guards, 31/31 Guard-Debt & 3 Artifact Guards
python tools/neuron_audit.py --validate
python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts
python tools/neuron_audit.py --guard-debt --strict-antipattern

# 3. Run 3-Tier Memory 45KB Byte-Wall & 11-File SSoT Version Drift Audit
python tools/memory_audit.py

# 4. Run the full 197-test automated verification suite (136 Engine + 61 Sidecar tests)
python -m unittest discover -s tools/tests -p "test_*.py"
python -m unittest discover -s plugins/desktop-context/tests -p "test_*.py"
```

---

*Baseline Provenance: `NeuroDuo v3.1.5` (`Apache-2.0` Open-Source Release) · Battle-Tested on `300,000+ LoC` Pure Gemini Production Codebase (`5` Months · `400+` Windows · `205` Work Orders · `397` Rules · `1,700+` Guards · `7` Independent Department Workspaces) · Self-Hosting Mother Hub: `31/31` Rules Enforced (`100.0%`) · `182` Scoped Code Guards + `3/3` Declarative Artifact Guards · `11` SSoT Anchors (`0` Drift) · `197/197` Automated Tests Passing · `407.3 KB` / `41`-File 7-Runtime Offline Bundle.*
