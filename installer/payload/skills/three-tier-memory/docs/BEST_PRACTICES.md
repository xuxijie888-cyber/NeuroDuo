# 工业级三级记忆与仿生神经路由实战指南 (Best Practices v3.0)

本文档总结自 **12.8 万行工业级源码、266+ 条工程铁律与 9 大有向突触神经元** 的跨会话真实压测与演进经验。

---

## 一、日常 AI 协同研发黄金五步流（含 256k 防压缩与子沙箱隔离）

1. **复杂长链路 SOP 主动分包隔离（防 256k 自动压缩）**：
   - 当任务涉及 **`>= 3` 个步骤/模块** 或需要多轮试错排障时，主对话窗口只承担“**总控拆解与阶段验收**”；
   - 主动调用 `invoke_subagent` 将高消耗过程隔离至独立的 `256k` 子沙箱执行：纯源码/文档勘探派发 `research`，独立子阶段改码与门禁自测派发 `self`，要求子智能体仅返回 **`<= 1k Tokens`** 的精炼变更与验收摘要。
2. **开局/接手任务（丘脑前置唤醒）**：
   - 切勿盲目翻阅 `> 500` 行源码或整卷历史规则。先调用 MCP 工具 `neural_wakeup(intent="...", targets=["file:line"])`（或 CLI `python tools/neural_router.py wakeup -i "..." -t "file:line"`）。
   - 从返回的 `< 6 KB` 外科手术胶囊中直接获取靶标函数的 `Lstart..Lend` 精确行号、主核物理守卫、1 跳下游耦合契约与冷库规则切片。
3. **精准区间读写与终端静默截流**：
   - 使用 `read_file(Path, StartLine, EndLine)` 仅读取靶标函数区间；修改既有源码**一律使用局部 `edit_file`，严禁用 `write_file` 重吐全文件**；
   - 运行测试、构建、索引或审计命令时，严禁向 stdout 倾倒长篇正常日志（优先加 `--quiet` / `-q` 或仅截取错误与摘要行），防止 Tool calls 撑爆主窗口预算。
4. **「同步记忆系统 / 封版归档」五步一键原子闭环（平时改码调试勿擅动版本号，收官时全套闭环）**：
   - **三级文档进一退一**：在 `docs/CRITICAL_RULES_ARCHIVE.md` 写入完整详案与 `CHANGELOG_ARCHIVE.md` 记录，`docs/RULES_RADAR_INDEX.md` 追加单行雷达，`PROJECT_HANDOVER.md` 滑动更新活跃窗口（超出 `45` 条滑出最旧条）并同步单源版本号/最高 `Rule` 编号锚点与交接词；
   - **神经拓扑主动评估扩展 (`docs/PROJECT_NEURONS.json`)**：审视本轮新增或改造的核心函数/底层不变量，按需补充 `anchor_symbols`、`code_guards` 正则防线与跨模块 `synaptic_edges` 有向边（若无新契约须在交卷汇报中明示）。
5. **提交前双门禁与海马体刷新**：
   ```bash
   python tools/neuron_audit.py --preflight
   python tools/memory_audit.py
   python tools/neural_indexer.py -q   # 若本轮发生过冷分卷切分，改用 --force 强制重编 byte_offset
   git add -A && git commit -m "feat(scope): summary (Rule N)"
   ```

---

## 二、活跃冷归档“45KB 字节墙”半纪元分卷操作规范

当 `python tools/memory_audit.py` 提示 `docs/CRITICAL_RULES_ARCHIVE.md` 或 `docs/CHANGELOG_ARCHIVE.md` 超过 **42.0 KB 预警线**（硬红线 `45.0 KB = 46,080 B`）时：

1. **切分铁律半纪元分卷**：
   - 将主档中较早的半纪元（如 `Rule 251 ~ Rule 260`）提取至 `docs/rules/RULES_251_260.md`；
   - 在 `docs/CRITICAL_RULES_ARCHIVE.md` 顶部“纪元分卷指引”中登记该新分卷链接，主档仅保留最新活跃规则（将主档体积回落至 `15 ~ 28 KB`）；
   - 更新 `docs/RULES_RADAR_INDEX.md` 对应条目的分卷路径列，并运行 `python tools/neural_indexer.py --force` 重新编译字节偏移坐标。
2. **切分日志阶段分卷**：
   - 将 `docs/CHANGELOG_ARCHIVE.md` 中较早的一批版本移入 `docs/changelogs/CHANGELOG_vX_vY.md`，在主档顶部登记分卷链接。

---

## 三、编写高质量 `PROJECT_NEURONS.json` v3.0 的要点

1. **`anchor_symbols` 填写真实标识符**：填写类名或核心方法名（如 `collect_hierarchy_and_edges`），避免填写过短的通用词（如 `id`、`run`），以发挥精确标识符边界匹配的最大信噪比。
2. **`code_guards` 善用 `scope` 限定宿主函数**：
   ```json
   {
     "file": "src/exporter.rb",
     "scope": "collect_hierarchy_and_edges",
     "pattern": "visible_layer_ok\\?",
     "forbidden_pattern": "legacy_unsafe_bypass",
     "description": "守护嵌套容器可见性递归判定防线 (Rule 42)"
   }
   ```
3. **`synaptic_edges` 显式声明跨模块共享状态契约**：
   - 当模块 A 生产或变换的状态（如全局比例因子、坐标系变换矩阵、IPC 载荷格式）被模块 B 消费时，添加一条 `from: A -> to: B` 的有向边，设置 `weight` (`0.3 ~ 0.95`) 并写清 `shared_contract`。

---

## 四、将存量 v2.0 项目平滑升级至 v3.0 清单

对于已部署旧版 v2.0 三级记忆的存量大型项目，按以下 4 步即可无损升级至 v3.0：
1. **同步引擎脚本**：将本技能 `scripts/` 下的 `neuron_audit.py`、`verify_memory_health.py`（重命名为 `tools/memory_audit.py`）、`neural_indexer.py`、`neural_router.py`、`neural_mcp_server.py` 复制到项目 `tools/`，并在 `.gitignore` 加入 `.memory_cache/`；
2. **建立全量雷达表并滑动瘦身热文档**：提取全部历史 `Rule 1 ~ N` 单行摘要生成 `docs/RULES_RADAR_INDEX.md`，将 `PROJECT_HANDOVER.md` 第二节收敛为“神经域不变量导览 + 最近 40 条活跃滚动窗口”；
3. **治理冷主档 45KB 水位与补齐有向突触**：若活跃冷主档 `> 44 KB` 则切分半纪元分卷，在 `docs/PROJECT_NEURONS.json` 补充 `synaptic_edges`；
4. **部署 L0 规则与编译索引**：创建 `.agents/rules/neural-memory-router.md`（`trigger: always_on`），运行 `python tools/neural_indexer.py --force`，最后跑通 `neuron_audit.py --validate` 与 `memory_audit.py` 确认 `0 错误 0 警告`。
