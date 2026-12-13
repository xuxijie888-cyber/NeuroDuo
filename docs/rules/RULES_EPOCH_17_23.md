# Lossless 3-Tier Memory & Context Governance Hub - 底层工程血泪规则历史纪元分卷 (Rule 17 ~ Rule 23)

> **历史固化分卷**：本文件收纳已封存的历史工程铁律详案 (`Rule 17 ~ Rule 23`)，严格控制在 `< 42.0 KB` 单次读取窗口内。
> - 返回全量雷达总表：[RULES_RADAR_INDEX.md](../RULES_RADAR_INDEX.md)
> - 返回当前活跃主档：[CRITICAL_RULES_ARCHIVE.md](../CRITICAL_RULES_ARCHIVE.md)

---

### Rule 17: 右脑批量云端向量补算（`embed_texts_batch`）、每批即时落盘与 Sidecar 15s 防抖后台静默睡眠整理契约 (CRITICAL·v3.0.10)
- **踩坑血泪**：
  1. **逐条串行补算撞 25s 强杀 + 单事务整包回滚全失败**：旧版 `backfill_embeddings` 逐条串行调用远端 Embedding API（60~235 条耗时 2~10 分钟）且整包绑定单一 SQLite 事务，在 `main.mjs` 固定 `25s` 子进程超时强杀下整事务回滚，导致总控台一键补算全失败零落盘；
  2. **`Stop` 离线落盘缺乏后台静默整理致历史情景卡滞留词法态**：`Stop` 钩子为保证 `0` 阻塞仅离线落盘并标记 `embed_pending=1`，若缺乏后台静默补算守护，未手动触发补算的历史情景卡将长期仅靠本地词法检索、无法享受云端语义向量召回；
  3. **HTTP/1.1 Keep-Alive 拖住 Sidecar 守护关闭**：Node 24 默认 HTTP/1.1 keep-alive 若未在关闭时主动断连，容易拖住 Sidecar 守护进程退出。
- **底层防线与工业级规范**：
  1. **多源批量向量 50× 极速补算与每批即时落盘 (`right_brain.py`)**：`EmbeddingAdapter.embed_texts_batch` 接入 Gemini `batchEmbedContents`（单批上限 `50`）、OpenAI 兼容数组（单批上限 `32`，严格按响应 `index` 排序对齐）与 Ollama `/api/embed` 批量接口，批量请求失败自动无感降级逐条 `embed_text` 兜底；`backfill_embeddings` 默认 `limit=500` 按批即时 `conn.commit()` 防中断整包回滚，并返回 `remaining_pending`；
  2. **全局按库去重零开销巡检与 `auto_backfill` 全局持久化 (`memory_dashboard.py`)**：新增 `embed_backfill_all` 按规范化 `db_path` 去重巡检联邦库与全部单机库，先以 `< 2ms` 纯本地 SQLite 计数预检——`0` 待补或纯本地模式 `0` 网络秒退；`auto_backfill` 开关持久化于仓库外全局 `right_brain_config.json`；
  3. **`POST /poke-backfill` 鉴权轻推与连接优雅释放 (`relay_engine.mjs` + `context_guard_hook.py`)**：`relay_engine.mjs` 在 `startRelayDaemon` 暴露带 `x-relay-token` 鉴权的 `POST /poke-backfill` 路由并在 `close()` 中调用 `closeAllConnections?.()` 杜绝 keep-alive 挂死；`context_guard_hook.py` `handle_stop` 通过 `0.35s` Fail-Open `_poke_sidecar_backfill` 停机轻推唤醒后台整理；
  4. **Sidecar 120s 长耗时分流与 `startAutoBackfillDaemon` 三重防抖守护 (`main.mjs`)**：为 `embed_backfill` / `embed_backfill_all` / `doc_reindex` / `left_reindex` / `left_audit` 放宽 `120s` 子进程超时并透传真实 `stderr`；内置 `startAutoBackfillDaemon` 单飞互斥锁 + 失败指数退避（`5m ➔ 15m ➔ 30m ➔ 60m`）+ 开机 `15s` / 停机 `15s` 防抖 / 每 `5m` 兜底三重 `.unref()` 静默触发。

### Rule 18: 全局 `PreToolUse(run_command)` 物理拦截 Windows non-TTY stdin 死锁与 `180s` 默认超时看门狗契约 (CRITICAL·v3.0.11)
- **踩坑血泪**：
  1. **Windows non-TTY 管道下无声永久死锁**：在 Windows non-TTY 终端中执行漏传目标路径的 `rg -n -g *.rb "..."` / 裸 `grep` / 裸 `findstr`，以及 `pause` / `Read-Host` / 无管道 `more` / `cmd /k` / 交互式 `git commit` 等命令时，进程进入死等 `stdin` EOF 状态，导致子代理 CPU 0% 无声卡死十余分钟；
  2. **纯 Prompt 禁令易被模型肌肉记忆击穿且缺省无看门狗**：仅靠口头提示约束无法 100% 阻止模型下意识发出裸搜索或交互命令，且非守护 `run_command` 缺省不传 `NotificationTimeoutSeconds` 时缺乏自动超时保护。
- **底层防线与工业级规范**：
  1. **引号感知管道解析器与精准物理阻断 (`context_guard_hook.py`)**：实装 `inspect_run_command_for_hang_risk` 与 `handle_run_command_pre_tool_use`（`DEFAULT_RUN_COMMAND_TIMEOUT_SECONDS = 180`），对无管道且缺 `< NUL` 的缺路径 `rg`/`rg.exe`、裸 `grep`/`findstr` 及 `pause`/`Read-Host`/无管道 `more`/`cmd /k`/交互式 `git commit` 直接返回 `decision: "deny"` 并附改写指引；引号感知解析保证合法上游管道输入、`< NUL` 及引号内字面量零误杀；
  2. **`180s` 默认超时看门狗自动注入 (`overwrite`)**：对非 `IsDaemon: true` 且缺省或非正 `NotificationTimeoutSeconds` 的合法 `run_command`，通过官方 Hook `overwrite` 自动注入 `NotificationTimeoutSeconds: 180`；
  3. **零 DB 快速通道、主子代理同等生效与显式 `allow` 严格 Fail-Open**：`main()` 对 `PreToolUse(run_command)` 走零 DB 快速通道——不读 `<cid>.db`（毫秒级开销）、不豁免子代理（主窗与全部 Subagent 100% 同等生效）；遵循 Antigravity `PreToolUse` 必填 `decision` 契约，所有放行/`IsDaemon`/已设超时/异常 Fail-Open 分支均显式返回 `{"decision": "allow"}`（严禁返回空 `{}` 触发空理由硬拦截）；
  4. **双端同源挂载与隔离沙箱实测 (`install.py` + `sync_and_pack.py`)**：`install.py` 与 `sync_and_pack.py` 同源向 `hooks.json` 的 `PreToolUse` 追加 `matcher: "run_command"`，并在 `--pack --verify` 隔离沙箱实测校验拦截、放行与 `180s` 注入闭环。

### Rule 19: 物理守卫债务审计 (`--guard-debt`)、反模式负向准入与动态行为门禁 (`--preflight --run-tests`) 契约 (CRITICAL·v3.0.12)
- **踩坑血泪**：
  1. **“只增规则不加守卫”与正向正则纸面合规盲区**：历史迭代中仅靠 `pattern` 正向匹配无法发现只写文档不加物理守卫的“守卫债务”，也无法阻止已废除的反模式（如 PowerShell `@PrefixArgs` 切片退化、`stdin=None` 阻塞、个人绝对路径硬编码或绕过字节墙常量）以变体形式回流；同时无 `scope` 约束的全文件正向正则在巨石源码中极易在无关注释或无关函数处发生假阳性放行；
  2. **静态守卫与动态行为验证割裂**：静态 AST/正则守卫无法单独证实多分支状态机与边界异常处理是否真正跑通；若图谱内缺少安全可控的测试命令挂钩，或执行测试子进程时漏传 `stdin=subprocess.DEVNULL` 与 `timeout`，则极易触发 Windows non-TTY 死锁或测试阻塞。
- **底层防线与工业级规范**：
  1. **物理守卫债务审计 (`--guard-debt` / `analyze_guard_debt` / `cmd_guard_debt`)**：对 `docs/RULES_RADAR_INDEX.md` 全部非保留规则自动核算直守覆盖率、裸奔无域守卫 (`missing scope`) 与孤儿规则；确立**反模式负向准入红线**——任意规则关联突触必须配备至少一道同时具备非空 `scope` 与 `forbidden_pattern` 的负向守卫（或显式标注 `guard_exemption` 说明豁免原因），启用 `--strict-antipattern` 时零容忍阻断缺口；
  2. **安全动态行为门禁 (`test_registry` / `test_commands` & `run_collected_tests` / `cmd_run_tests`)**：支持在神经元或突触链路声明 `test_commands`（及顶层 `test_registry` 注册表），在 `--preflight --run-tests` 或 `--run-tests` 下自动汇总命中突触关联回归套件，强制以 `stdin=subprocess.DEVNULL` 与 `timeout` 防挂死执行；
  3. **100% `v3.0.x` 向后兼容**：未传 `--strict-antipattern` 与 `--run-tests` 时，既有 `--validate` 与 `--preflight` 行为保持完全兼容，存量图谱与老项目零破坏平滑升级。

### Rule 20: 声明式资产防污染门禁 (`asset_hygiene_guards`)、防旁路绕过守卫增强与 `pre-commit` 动态回归联动契约 (CRITICAL·v3.0.13)
- **踩坑血泪**：
  1. **结构化资产“静默污染”与暂存区/磁盘错位漏检**：项目中的 JSON 词典、配置表或文档资产易在批量生成时混入重复主键、超长体积、占位符或违禁值，而传统门禁仅守护记忆文档与代码符号；若校验直接 `open()` 读磁盘，则对 `git rm --cached` 暂存删档或“暂存坏版本 + 工作区已改好”的场景产生假放行；
  2. **单一正向/单负向正则难以阻断同文件旁路绕过**：仅检查“作用域内存在 `stdin=DEVNULL`”时，在同函数新增第二处未加 `DEVNULL` 的 `subprocess.run()` 仍能蒙混过关；缺乏计数上限（`max_matches`）、多负向列表（`forbidden_patterns`）与邻域成对约束（`must_be_guarded_by`）导致防旁路能力不足；
  3. **提交期静态守卫与回归单测脱节及 CLI 早退**：`pre-commit` 仅跑静态校验时，触碰核心引擎却漏跑关联单测仍可带病入库；同时旧版 `neuron_audit.py` CLI 分支互斥早退，无法在一条命令内组合运行 `--validate --guard-debt --strict-antipattern`。
- **底层防线与工业级规范**：
  1. **声明式资产防污染门禁与暂存区一致快照 (`memory_audit.py` / `verify_memory_health.py`)**：支持在 `PROJECT_NEURONS.json` 顶层声明 `asset_hygiene_guards`，由 `audit_asset_hygiene_guards` 与 `_parse_forbidden_patterns` 按 `format`（`json_array`/`json_object`/`text`）、`required`、`max_bytes`、`max_items`、`unique_key` 与 `forbidden_value_patterns` 校验目标资产；**严禁绕过 `read_file_snapshot(..., staged=staged)` 直接读盘**，且 `read_file_snapshot` 在 `--staged` 模式下通过 `git diff --cached --no-renames --name-status` 精确识别 `git rm --cached` 暂存删除态（返回 `None`），实现暂存区与工作区 100% 一致校验；
  2. **防旁路绕过三类守卫原语与债务统计闭环 (`neuron_audit.py`)**：在 `validate_graph` 实装 `forbidden_patterns`（多负向模式数组）、`max_matches`（匹配数封顶，`0` 即禁用回归）与 `must_be_guarded_by`（`target_pattern` + `guard_pattern` + `window_lines` / `before_lines` / `after_lines` 逐命中行窗口成对校验），由 `_guard_is_anti_bypass` 统一计入 `--guard-debt` 反旁路守卫与负向准入统计；
  3. **`pre-commit` 动态回归联动、应急逃生阀与组合式 CLI (`pre-commit` + `neuron_audit.py`)**：支持顶层 `precommit_run_tests` 及 `test_registry`/`test_commands` 级 `run_on_precommit: true`，`tools/githooks/pre-commit` 与 `pre-commit.template` 默认调用 `--preflight --staged --auto-tests` 按命中神经元自动触发关联回归单测，并保留 `MEMORY_SKIP_PRECOMMIT_TESTS=1` 醒目告警应急跳过阀（静态预检永不跳过）；`main()` 支持 `--validate --guard-debt --strict-antipattern` 等多动作组合一次执行并返回统一非零退出码；未声明新字段时对全部 `v3.0.x` 存量图谱保持 100% 向后兼容。

### Rule 21: 防前置短路物理守卫 (`anti_short_circuit`)、定点 `--target` 唤醒全量展开与记忆漂移门禁 (`check_unsynced_memory_drift`) 契约 (CRITICAL·v3.0.14)
- **踩坑血泪**：
  1. **前置早退短路绕过下游必经检查点**：即使函数后半段保留了合规校验，上游新增的一行未受控 `return`/`continue`/`break` 短路分支即可直接跳过核心检查点，传统静态正则与邻域窗口守卫难以约束“检查点之前不得插入未豁免早退跳转”，且粗暴按正则扫描易被注释与字符串字面量（如 `"return false"`）误伤或让白名单模式泄露到相邻行；
  2. **定点唤醒折叠截断导致改码盲区**：当调用方通过 `--target` 精准锁定目标符号或文件作用域时，若沿用纯意图模式下的单核 Top-1/Top-2 折叠与 `code_guards[:1]` 截断，同一作用域下多条核心铁律与守卫会被静默折叠隐藏，造成施工前漏看关键硬红线；
  3. **高频修改图谱却久不归档铁律的隐性漂移**：连续多次迭代改动 `PROJECT_NEURONS.json` 却长期不执行封版归档，容易造成铁律冷归档与图谱演化脱节；若引入 `git` 历史扫描却忘记关闭子进程 `stdin` 或未设 `timeout`，在 Windows non-TTY 环境下又会埋下挂死隐患。
- **底层防线与工业级规范**：
  1. **跨语言零依赖防前置短路原语 (`neuron_audit.py` 及 payload 镜像)**：新增 `anti_short_circuit` 守卫原语（兼容 `reason` 别名并经 `_guard_is_anti_bypass` 纳入反旁路债务统计），内置 `_mask_string_literals_preserve_lines` 在严格保持原始行号不变的前提下剥离注释与字符串字面量防误报；通过 `allowed_jump_patterns` 行重叠上下文白名单精准放行合法早退（严防白名单跨行泄露至相邻非白名单跳转）并支持 `max_jumps_before` 前置跳转上限；
  2. **定点 `--target` 精确命中全量置顶展开 (`neural_router.py` 及 payload 镜像)**：定点 `--target` 唤醒必须对所有精确命中目标符号/作用域的 `synaptic_links` 与 `domain_archetypes` 标记 `target_matched` 并置顶全量展开，取消单核 Top-1/Top-2 折叠截断与 `code_guards[:1]` 截断（仅受 `--max-tokens` 总预算兜底）；未传 `--target` 的纯意图探索继续保持原有侧抑制节流，兼顾上下文精炼与定点施工零遗漏；
  3. **未归档记忆漂移门禁 (`memory_audit.py` / `verify_memory_health.py`)**：新增 `check_unsynced_memory_drift`（全部 `git` 子进程调用强制显式传入 `stdin=subprocess.DEVNULL, timeout=10` 防挂死），统计自上次记忆归档同步以来连续修改 `PROJECT_NEURONS.json` 的提交数；超过 `3` 个 Commit 未归档新铁律时输出 `⚠️ [记忆漂移预警]`，并开放 `--check-unsynced-drift` 与 `--strict-drift` 门禁参数供强约束拦截。

### Rule 22: `desktop-context` Sidecar 僵尸进程栅栏、断连自动重探测与按工作区模型锁定/继承契约 (CRITICAL·v3.0.14)
- **踩坑血泪**：
  1. **多 Sidecar 并发僵尸残留、LS 重启断连与回声 ID 误判**：宿主编辑器或 Language Server 重启后，旧 Sidecar 进程可能持过期端口变成僵尸仍抢占接力队列，或在调用 `agentapi` 遭遇 `ECONNREFUSED` 后直接永久失败；历史 `last_failed_job` 若未在后续派发成功后自动清理会持续误报红警，而 `newCid` 提取若未剔除响应中回显的 `sourceConversationId` 与 `projectId` 则会把新会话指回旧窗或项目 ID；
  2. **自动跨窗接力丢失当前对话模型或被非预期默认模型覆盖**：长任务自动换窗若直接回落系统默认模型，不仅破坏多工作区独立选型（如核心架构仓固定高端模型、轻量仓用高速模型），也无法无缝继承前序窗口已手动切换的精确模型；若直接拼接不可信模型字符串进 CLI 参数更会引入命令注入风险。
- **底层防线与工业级规范**：
  1. **僵尸栅栏、活端点自动重探、过期故障清理与去回声 (`relay_engine.mjs` / `main.mjs`)**：派发与守护前必须校验 `isCurrentEndpointOwner` 确立单活归属权；遭遇 `ECONNREFUSED` 等连接失效时经 `discoverLiveLsEndpoint` 与 `execAgentApiWithReconnect` 自动重探测活跃 LS 端点重试；新任务成功派发后按时间戳自动清除过期 `last_failed_job`；解析 `newCid` 时严格排除 `sourceConversationId` 与 `projectId` 回声干扰；
  2. **三级模型决策链与安全持久化 (`resolveRelaySpawnModel` / `detectConversationModel` / `sanitizeRelayModelId`)**：自动接力拉起新窗前必须经 `resolveRelaySpawnModel` 按 `pinned > inherit > system` 优先级解析目标模型——默认 `inherit` 从前序 `transcript.jsonl` 尾部 `detectConversationModel` 自动继承精确模型 ID，支持按工作区独立将 `relay_model_mode` / `relay_model` 持久化至同源 `relay_state.json`，并经 `sanitizeRelayModelId` 白名单清洗严防 CLI 注入；
  3. **双端同源模型策略与目录联动 (`main.mjs` + `memory_dashboard.py` + `index.html`)**：`main.mjs` 与 `memory_dashboard.py`（含 payload 镜像）双端同源暴露 `set_model_policy` 动作与 `model-catalog.json` 模型目录清单，并共用 `index.html` `#relay-model-form` 控制面板实现侧边栏与独立 Web 总控台一致调控。

### Rule 23: 四级无冲突编排架构（L1/L2/L3-A/L3-B）与仿生右脑永久排除 `chat_archive` 原始流水账契约 (CRITICAL·v3.0.14)
- **踩坑血泪**：
  1. **原生 `run_workflow` 与 `swarm` 缺乏分级边界易与 `invoke_subagent` 写手冲突**：面对多阶段顺序接力、高扇出并行审校或单仓 `>= 3` 独立写手协作场景，若未在全局路由规则中明确 L1/L2/L3-A/L3-B 分流边界与同工作区写手互斥铁律，容易混用并发写手踩脏代码，且监控侧边栏 `context_report.py` 无法观测 `run_workflow` 与 `swarm` 编排遥测；
  2. **原始聊天冷归档目录 (`chat_archive` / `docs/chat_archive/`) 污染右脑文稿皮层**：当工作区存在原始聊天记录归档目录时，若仿生右脑文档扫描器将其当作正式业务文稿切片建索引，会产生海量低信噪比碎片、引爆无意义跨稿突触连边，并在云端向量补算时迅速耗尽 API 配额。
- **底层防线与工业级规范**：
  1. **L1 / L2 / L3-A / L3-B 四级无冲突编排与伴生技能分发 (`context-routing.md` + `auto-swarm/SKILL.md` + `install.py` + `sync_and_pack.py`)**：将全局调度路由正式升级为四级无冲突架构——L1 轻任务直办、L2 `invoke_subagent` 默认主力、L3-A `run_workflow` 确定性流水线/高扇出聚合、L3-B `auto-swarm` 授权的单仓多写手/多角色协作（严禁同工作区混用并发写手）；`install.py` 与 `sync_and_pack.py` 同步伴生分发 `auto-swarm/SKILL.md`，`context_report.py` 扩展遥测识别 `run_workflow` 与 `swarm` 调用轨迹；
  2. **仿生右脑净源排除物理红线 (`right_brain.py` 及 payload 镜像)**：文稿扫描器必须在 `EXCLUDED_DIR_NAMES` 与 `EXCLUDED_REL_PREFIXES` 中永久排除 `chat_archive` 与 `docs/chat_archive/` 原始聊天冷流水账，彻底杜绝原始对话转录污染业务文稿检索、跨稿突触爆炸与云端 Embedding 配额浪费。
