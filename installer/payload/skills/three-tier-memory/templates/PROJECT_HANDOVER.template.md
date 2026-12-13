# [项目名称] - 项目工程交接全景备忘录 (v1.0.0)

> **备忘录定位**：用于新开会话瞬间恢复工程全景上下文，消除多轮对话累积的历史噪音，配合外挂式「海马体索引 + 丘脑突触扩散路由」确保十万行级架构演进 100% 稳健。
>
> ```text
> 三级记忆中枢 + 仿生神经路由体系 (Lossless 3-Tier Memory & Biomimetic Neural Router v3.0)
> ├─ 🧠 L0 脑干常驻层: .agents/rules/neural-memory-router.md (免疫 256k 压缩 + 长 SOP 子沙箱分包隔离)
> │   └─ 丘脑突触扩散路由器: tools/neural_router.py & tools/neural_mcp_server.py (< 6 KB 外科手术胶囊)
> ├─ 🔥 第一级: 热记忆·滑动窗口中枢 (PROJECT_HANDOVER.md，恒定 <= 340 行 & <= 44 KB)
> │   ├─ 1. 项目定位与核心技术架构 (核心模块、数据流拓扑、关键接口规范)
> │   ├─ 2. N 大底层工程铁律精炼速查清单 (神经元域簇不变量导览 + 最近活跃铁律滚动窗口 30~45 条)
> │   ├─ 3. 近期核心版本演进精要 (仅保留最近活跃版本的演进与里程碑)
> │   ├─ 4. 当前全局状态与下一步推进路线 (Roadmap)
> │   └─ 5. 新会话无缝交接引导词 (瞬时满血恢复工程上下文)
> ├─ 📡 第 1.5 级: 全量铁律单行雷达索引 (docs/RULES_RADAR_INDEX.md，100% 覆盖 Rule 1 ~ 最新，0 丢失)
> ├─ ❄️ 第二级: 冷记忆·历史归档 (docs/ 纪元/半纪元分卷，活跃主档 <= 44 KB 完美适配单次 read_file)
> │   ├─ docs/CRITICAL_RULES_ARCHIVE.md # 当前活跃纪元铁律详案 (<= 800 行 & <= 44 KB)
> │   ├─ docs/rules/RULES_XXX_YYY.md    # 历史纪元/半纪元固化分卷 (海马体 byte_offset O(1) 直切)
> │   ├─ docs/CHANGELOG_ARCHIVE.md      # 近代活跃版本演进详案 (<= 1,200 行 & <= 44 KB)
> │   └─ docs/changelogs/               # 早期历史版本归档分卷
> └─ 🪨 第三级: 基底层·版本沉淀与双门禁 (Git Log + docs/PROJECT_NEURONS.json v3.0 + pre-commit)
> ```

---

## 一、项目定位与核心技术架构 (Mission & Architecture)

### 1. 项目愿景与技术栈
- **项目目标**：[请填写项目一句话核心使命与解决痛点]
- **核心技术栈**：[请填写编程语言、运行时环境、核心框架/依赖版本]
- **仿生记忆路由**：`tools/neural_indexer.py` 自动编译 `.memory_cache/hippocampus.db`（全库 AST/词法符号区间 + 冷库 `byte_offset` 切片 + 中英代码混合 FTS5）。

### 2. 核心模块与神经元拓扑规范
| 模块 / 神经元中枢 | 核心源码路径 | 职责定位 | 关键入口符号 |
| :--- | :--- | :--- | :--- |
| `NEURON_CORE_ARCHITECTURE` | `src/...` | 主干业务流水线、跨模块状态契约 | `main` / `Engine` |
| `NEURON_MEMORY_SUBSTRATE` | `docs/...` | 三级记忆单源事实与雷达总表闭环 | `Rule 1` |

### 3. 数据流拓扑与核心生命周期
```text
[外部输入 / 业务事件] ➔ [主干控制器] ➔ [领域处理引擎] ➔ [持久化 / 渲染导出]
                              │
                              ▼
                  [海马体索引 & 双核物理门禁守护]
```

---

## 二、1 大底层工程铁律精炼速查清单 (Critical Engineering Rules)

> 💡 **滑动窗口纪律**：全量单行雷达索引见 `docs/RULES_RADAR_INDEX.md`，完整推导与防御代码见 `docs/CRITICAL_RULES_ARCHIVE.md`（或调 `slice_rules([N])` 直切）。本节仅保留**神经域簇不变量总纲**与**最近活跃铁律滚动窗口（上限 40~45 条，进一退一）**。

### A. 核心神经域簇不变量导览 (Domain Invariant Clusters)
1. **主干架构与跨模块契约 (`NEURON_CORE_ARCHITECTURE`)**：核心公共接口变更必须同步声明于 `synaptic_edges`，禁止跨模块隐式耦合。
2. **记忆底盘与单源对账 (`NEURON_MEMORY_SUBSTRATE`)**：热中枢、雷达总表、冷归档与神经元图谱的版本号及最高 Rule 编号必须 100% 闭合。

### B. 最近活跃铁律滚动窗口 (Active Sliding Window: Rule 1 ~ Rule 1)
- **Rule 1: 基础架构与记忆中枢闭环守护 (CRITICAL·v1.0.0)**：热记忆滑动窗口、全量雷达总表与冷归档分卷必须单源一致；修改核心源码前优先调用 `neural_wakeup` 获取精确行号与铁律微胶囊，提交前必过双门禁。

---

## 三、近期核心版本演进精要 (Recent Major Versions: v1.0.0)

> 📜 **更早版本详尽演进日志与排错过程详见冷记忆归档**：`docs/CHANGELOG_ARCHIVE.md`

- **v1.0.0 (Rule 1)**：初始化项目基础工程骨架，实装三级记忆滑动窗口底盘、海马体全量索引器、丘脑有向突触扩散路由器（CLI + Stdio MCP）及 Git `pre-commit` 双核物理门禁。

---

## 四、当前全局状态与下一步推进路线 (Current Status & Next Steps)

### 阶段交付状态：
- **已交付基线**：已完成三级记忆滑动窗口中枢、神经路由引擎与版本化 Git 双核门禁部署 (`v1.0.0`)；
- **健康水位**：活跃冷主档严格受控于 `<= 44 KB` 单次读取窗口内，双门禁 `0 错误 0 警告`。

### 下一步推进清单：
1. **核心业务模块建模**：将 `src/` 下核心业务文件与关键函数补充挂载至 `docs/PROJECT_NEURONS.json` 并运行 `python tools/neural_indexer.py`；
2. **迭代沉淀铁律**：每次攻克底层疑难缺陷后，同步登记至 `PROJECT_HANDOVER.md` 滑动窗口、`docs/RULES_RADAR_INDEX.md` 与 `docs/CRITICAL_RULES_ARCHIVE.md`。

---

## 五、新会话无缝交接引导词 (New Session Kickoff Prompt)

在新开干净对话窗口时，直接将以下提示词发送给 AI 即可瞬间满血唤醒工程上下文：

```text
我们正在进行 [项目名称] 的工业级迭代开发。
项目严格遵循【三级记忆中枢 + 仿生神经路由体系 v3.0】：
1. 架构总纲与 1 大底层工程铁律滑动窗口详见 PROJECT_HANDOVER.md，全量单行雷达见 docs/RULES_RADAR_INDEX.md；
2. 修改复杂源码前请先调用 neural_wakeup MCP 工具（或 python tools/neural_router.py wakeup）获取靶标函数精确行号与冷库铁律微胶囊；
3. 当前代码版本已演进至最新基线 v1.0.0：
   - 已部署滑动窗口记忆底盘、海马体索引 (.memory_cache/hippocampus.db) 与双核 Git 门禁。
4. 当前阶段核心推进目标：
   - [请填写下一步核心开发目标]。
请读取 PROJECT_HANDOVER.md 恢复工程上下文，并向我汇报当前基线与推进计划。
```
