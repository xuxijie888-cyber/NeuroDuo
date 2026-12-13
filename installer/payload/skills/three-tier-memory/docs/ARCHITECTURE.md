# 工业级三级记忆中枢与仿生神经路由架构白皮书 (v3.0)

> **核心使命**：为十万行级代码库与数百至上千条工程铁律的超长周期 AI 协同研发，提供一套 **写侧永不死锁、读侧外科手术级低噪（`< 6 KB`）、抗 `256k` 长会话压缩、零第三方依赖** 的记忆底盘与神经路由引擎。

---

## 一、为什么传统定长记忆与朴素图谱在大规模工程后期会失效？

当项目演进突破 **10 万行源码 + 250 条工程铁律** 时，早期方案会暴露出四大物理瓶颈：

1. **写入侧熵增死锁**：若要求 `PROJECT_HANDOVER.md` 全量罗列 `1 ~ N` 条铁律并锁死行数/字节上限（如 `460 行 / 64 KB`），随着 `N` 增长必然逼近物理死线，陷入“加新铁律即爆表”的死锁。
2. **单次文件读取 `46,080 Bytes` 截断墙**：Agent 文件读取工具单次上限为 `800 行` 或 `46,080 Bytes (45.0 KB)`。高密度中文与代码块往往在 `320 行` 即膨胀至 `76 KB`，仅控行数会导致单次读取丢失后半卷铁律。
3. **巨石文件盲扫与全脑误爆**：当单文件达数万行且跨多个神经元共享时，固定行数窗口（如 `3500 行`）无法解析大类作用域，裸子串符号匹配会瞬间点亮全部神经元，倾泻 `35+ KB` 无关噪音造成严重的注意力稀释（Attention Dilution）。
4. **长会话自动压缩失忆**：当对话累积达 `256k Tokens` 触发自动摘要压缩时，开局读入的函数行号与局部铁律极易在压缩中蒸发。

---

## 二、v3.0 全栈仿生双层拓扑架构

```mermaid
flowchart TB
    subgraph Brainstem["L0 脑干常驻层 (.agents/rules/neural-memory-router.md · 免疫256k压缩)"]
        L0["先调丘脑唤醒 · 长SOP子沙箱分包 · 禁大文件盲读/全量重吐 · 终端静默截流"]
    end

    subgraph Router["外挂式仿生神经路由层 (tools/ · 100% Python 标准库)"]
        TH["丘脑突触扩散路由器 (neural_router.py / neural_mcp_server.py)<br/>靶心定位 -> 1跳有向电位扩散 -> 侧抑制静默无关核 -> Token预算裁剪"]
        HP[("海马体编译缓存 (.memory_cache/hippocampus.db)<br/>code_symbols 精确行号区间 + rules_catalog 字节偏移 + 中英代码 FTS5")]
        CAP["外科手术记忆微胶囊 (< 6 KB)<br/>靶标函数 StartLine..EndLine + 主核守卫 + 1跳契约预警 + 冷库规则直切"]
        TH <--> HP
        TH --> CAP
    end

    subgraph Substrate["三级无损记忆底盘 v3.0 (滑动窗口 + 45KB 字节墙双控)"]
        T1["Tier-1 热记忆滑动中枢 (PROJECT_HANDOVER.md <= 340行 & <= 44KB)<br/>神经域簇不变量导览 + 最近活跃铁律滚动窗口 (30~45条，进一退一)"]
        T15["Tier-1.5 全量单行雷达表 (docs/RULES_RADAR_INDEX.md)<br/>100% 覆盖 Rule 1 ~ 最新编号，支撑 Rule 1000+ 零丢失"]
        T2["Tier-2 冷归档分卷库 (活跃主档 <= 44~45KB + docs/rules/ 半纪元分卷)"]
        T3["Tier-3 有向突触图谱 (PROJECT_NEURONS.json v3.0) + Git pre-commit 双门禁"]
    end

    L0 --> TH
    HP -. "增量毫秒级编译索引" .-> Substrate
    CAP -->|"read_file(StartLine, EndLine) 直达"| CODE["十万行级核心业务源码"]
```

---

## 三、五大核心算法与工程机制

### 1. 海马体全量编译索引 (`tools/neural_indexer.py` -> `hippocampus.db`)
- **全文件真实词法/缩进符号区间 (`code_symbols`)**：不设任何行数截断，完整扫描 Ruby / Python / TS / JS / Go / Rust / Java / C++ / HTML 源码，精准记录每个模块、类、方法的 `(file, qualified_name, start_line, end_line, signature)`。
- **二进制精确偏移切片 (`rules_catalog`)**：以二进制模式扫描 `docs/CRITICAL_RULES_ARCHIVE.md` 与 `docs/rules/*.md`，记录每条 `Rule` 的 `(archive_file, start_line, end_line, byte_offset, byte_len)`，`slice_rules` 通过 `seek(byte_offset)` 实现 `O(1)` 零解析开销直切。
- **孤儿规则自动突触织网**：自动提取规则文本中的源码文件名、反引号/蛇形/驼峰符号及神经元动态词表，将未手工写入 `PROJECT_NEURONS.json` 的历史规则自动挂接至对应源码与神经元。
- **中英+代码混合 FTS5 分词**：内置零依赖 CJK 虚词切分双字（Bigram）与驼峰/蛇形词根拆分器，解决 SQLite `unicode61` 对连续中文无空格长句无法召回的痛点。

### 2. 丘脑有向突触扩散与侧抑制 (`tools/neural_router.py`)
- **靶心定位**：输入 `file:line`、符号名或自然语言 `intent`，优先匹配内层可调用方法（`method/function`）与 `anchor_symbols`。
- **侧抑制 (Lateral Inhibition)**：在跨多神经元共享的巨石文件中，抑制未被锚点命中的共享文件神经元，将激活主核严格收敛至 `1 ~ 2` 个（典型实测：从 `37.6 KB / 9核全亮` 降至 `< 5.1 KB / 1主核`）。
- **有向突触 1 跳扩散 (Spreading Activation)**：沿 `PROJECT_NEURONS.json` 顶层 `synaptic_edges`（含 `from`, `to`, `weight`, `shared_contract`, `trigger_symbols`）向外扩散 1 跳，精准预警下游耦合契约而绝不全图传染。

### 3. 热记忆滑动窗口 + Tier-1.5 全量单行雷达表
- `PROJECT_HANDOVER.md` 专注承载架构全景、神经域不变量导览与最近 `30~45` 条活跃铁律，体积恒定低水位；
- `docs/RULES_RADAR_INDEX.md` 承载 `Rule 1 ~ Max` 的 100% 单行雷达总表，与海马体 FTS5 配合实现零遗漏检索。

### 4. 状态机注释剥离与全域作用域物理守卫 (`tools/neuron_audit.py` v3.0)
- 在保持 1-based 行号严格不变的前提下，剥离 `#`、`//`、`=begin..=end`、`/*..*/`、`<!--..-->` 注释，同时完整保留字符串字面量与 Ruby `"#{expr}"` 插值表达式，确保 `code_guards` 只命中真实有效代码。

### 5. 单源事实 (SSoT) 与悬空规则交叉门禁 (`tools/memory_audit.py` v3.0)
- 每次提交前自动核验热中枢、雷达表、冷主档与源码入口的版本号及最大 `Rule` 编号 100% 一致，并交叉扫描 `PROJECT_NEURONS.json` 拦截任何越界或历史漏档的悬空 `Rule` 引用。

### 6. L0 脑干「256k 防压缩与子沙箱隔离」主动免疫机制 (`.agents/rules/neural-memory-router.md`)
- **总控与执行上下文物理隔离**：针对涉及 `>= 3` 个步骤/模块或需多轮调试的长链路 SOP，主对话仅作“总控拆解与阶段验收”，通过 `invoke_subagent`（`research` 负责只读勘探，`self` 负责独立改码与门禁自测）将高消耗 Tool 轨迹隔离在独立的 `256k` 子沙箱中销毁，仅向主窗口回传 `<= 1k Tokens` 精炼摘要；
- **读写与标准输出节流**：严禁盲扫 `> 500` 行源码或冷卷，严禁用 `write_file` 全量重吐既有源码（强制局部 `edit_file`），并对测试/构建/审计命令执行静默截流，从源头阻断主窗口频繁触发 `256k` Auto-compaction。
