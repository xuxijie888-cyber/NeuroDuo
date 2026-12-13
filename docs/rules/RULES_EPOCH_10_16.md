# Lossless 3-Tier Memory & Context Governance Hub - 底层工程血泪规则历史归档分卷 (Rule 10 ~ Rule 16)

> **纪元归档定位 (3.0.2 ~ v3.0.9)**：本分卷封存母仓第 10 ~ 16 条底层工程血泪规则的完整详案（因半纪元归档切分自 docs/CRITICAL_RULES_ARCHIVE.md）。
> - **当前活跃纪元详案 (Rule 17 ~ Rule 24)**：详见 [CRITICAL_RULES_ARCHIVE.md](../CRITICAL_RULES_ARCHIVE.md)
> - **全量单行雷达总表 (Rule 1 ~ Rule 24)**：详见 [RULES_RADAR_INDEX.md](../RULES_RADAR_INDEX.md)

---

### Rule 10: `256k` 硬件级水位传感器与物理熔断 Hook (`context_guard_hook.py`) 及 `SESSION_RELAY.md` 跨会话无损接力契约 (CRITICAL·v3.0.2)
- **踩坑血泪**：
  1. **纯软规则缺乏物理油表致无感越界**：仅靠提示词软约束时，Agent 在多轮工具返回膨胀后无法自知真实 Token 水位已逼近 `256k` 压缩悬崖；
  2. **自动压缩后旧累计值误锁死与 Windows 运行态目录锁**：若直接拿历史总步数或静态 `api_input` 判断水位，会话发生 `STEP_CHECKPOINT` 自动压缩后仍会被误判为 `>90%` 而永久锁死；同时在 Windows 下若对运行中的 `desktop-context` sidecar 目录执行整树 `shutil.rmtree`，会因进程占用工作目录句柄抛出 `[WinError 5]` / `[WinError 32]` 中断同步。
- **底层防线与工业级规范**：
  1. **全局 `hooks.json` 幂等挂载与就地差分镜像**：`installer/install.py`（`upsert_antigravity_hooks` / `remove_antigravity_hooks`）与 `tools/sync_and_pack.py`（`_upsert_live_antigravity_hooks`）通过唯一命名空间键 `"three-tier-memory-context-guard"` 幂等维护 `~/.gemini/config/hooks.json`（纯相对路径 `skills/three-tier-memory/scripts/context_guard_hook.py`、100% 保留用户自定义 Hook、卸载零残留、零个人用户名硬编码）；`_sync_tree_clean` 采用就地差分镜像保留顶层目录与 `.git` 句柄，彻底免疫 Windows 文件锁；
  2. **SQLite Protobuf 实时传感与压缩步自动复位 (`context_guard_hook.py`)**：100% Python 标准库 Fail-Open 守护进程直读 `<cid>.db` 的 `gen_metadata` 与 `steps`，通过 `USER_INPUT_STEP_TYPE = 14` 精准区分顶层主窗口与子代理沙箱，并通过 `checkpoint_newer_than_generation` 检测新于最后一次模型生成的 `STEP_CHECKPOINT` 压缩步，自动清零旧步水位并仅计入 `checkpoint_summary_tokens` 与基线底噪，根除压缩后永久误锁死；
  3. **三级硬件水位物理阀门与 `SESSION_RELAY.md` 跨窗接力**：
     - **`SessionStart`**：自动扫描工作区 `< 48h` 的 `.memory_cache/SESSION_RELAY.md` 注入接力指令，消费恢复后重命名为 `.memory_cache/SESSION_RELAY.consumed.md` 防重复触发；
     - **`PreInvocation`**：当活跃水位 `>= 72%` (`184.3k`) 时向模型注入实时硬件油表预警；
     - **`PreToolUse` (`read_file` / `view_file`)**：对 `PROJECT_HANDOVER.md`、`SESSION_RELAY.md`、`RULES_RADAR_INDEX.md` 永久豁免（`is_exempt_read_path`）；在 `84%~90%` (`215k~230.4k`) 缓冲带仅放行显式指定 `StartLine..EndLine` 且跨度 `<= 60 行` 的极窄收尾切片；达 `>= 90%` (`>= 230.4k`) 硬熔断红线时返回 `{"decision": "deny"}` 物理阻断扩读，引导子代理以 `PARTIAL_HANDOVER` 交卷、主窗口委派 `invoke_subagent` 或落盘 `.memory_cache/SESSION_RELAY.md` 换新窗无损接力。

### Rule 11: `desktop-context` 子代理实时窗口容量监控、历史峰值/压缩留存、完工清场防误标与一键下钻观测契约 (CRITICAL·v3.0.4)
- **踩坑血泪**：
  1. **父窗等待期黑盒与历史日志污染误匹配**：父窗口派发子代理后进入挂起等待态，缺乏对子沙箱实时 `256k` 预算水位与读写频次的透明观测；且若用宽泛字符串匹配父 `<cid>.db` 的工具步骤输出，当 `run_command` / `read_file` 输出内含旧会话日志片段时会产生“幽灵子代理”误报，子代理汇报正文顺带提及 `PARTIAL_HANDOVER` 字样也会误触发交棒徽章；
  2. **自动压缩后历史峰值湮灭、收工 `kill_all` 清场误标与父库 WAL 缓存盲区**：子代理发生 `STEP_CHECKPOINT` 压缩后当前 `used_tokens` 大幅回落，若仅读取末态水位会掩盖其曾逼近爆窗的真实峰值；主脑在子代理正常交卷后调用 `manage_subagents(Action="kill_all")` 回收句柄时，若状态机优先检查 `killed_step > last_dispatch_step` 会将已完结子代理误标为异常强杀 `killed`（红色 `✕`）；同时子代理运行期仅高频刷新各自独立的 `<subagent_cid>.db-wal` 而父 `<cid>.db` 文件戳保持静止，仅以父库文件戳作为缓存键会导致侧边栏在子代理执行全程冻结。
- **底层防线与工业级规范**：
  1. **父库防污染精准发现 (`discover_subagents_from_steps`)**：穿透扫描父 `<cid>.db` 的 `steps`（兼容 `STEP_CHECKPOINT` `rehydrate` 打包步），严格限定 `invoke_subagent` 判据为 `("TypeName" in kv and "Prompt" in kv) or (not kv and out_txt.lstrip().startswith("Created the following subagent:"))` 以杜绝 `run_command` / `read_file` 输出含历史日志导致的幽灵误匹配；`PARTIAL_HANDOVER` 徽章仅在子代理回传正文头部或状态字段显式声明时点亮，免疫正文叙述提及误报；
  2. **压缩前历史最高水位留存与完工清场/半途强杀精准区分 (`collect_subagent_telemetry`)**：只读解析同级 `<subagent_cid>.db`（并对子代理自身轨迹通过 `is_subagent_trajectory` 短路防递归），通过 `_generation_used_tokens` 遍历全量 `gen_metadata` 快照锁定压缩前真实历史峰值 `peak_used_tokens`（不受后续 `STEP_CHECKPOINT` 的 `has_newer` 归零屏蔽），同步采集 `read_calls`、`edit_calls`、`step_count` 与 `72%/84%` `guard_zone` 状态；在终态判定中，**必须优先判定 `last_reply_step > last_dispatch_step` 为正常完结（`completed` 绿色 `✓`）**，仅在未交卷即被中断（`last_reply_step < last_dispatch_step` 且 `killed_step > last_dispatch_step`）时才标为 `killed`（红色 `✕`），防止主脑收工调用 `manage_subagents(Action="kill_all")` 清场将已成功交卷的子代理误标为异常强杀；
  3. **Sidecar 子库 WAL 穿透缓存与零延迟下钻 (`main.mjs` & `index.html`)**：`main.mjs` 的 `buildCacheKey` 将所有已知子代理 `.db` / `.db-wal` 文件戳纳入缓存键并配合运行态短 TTL 轮询，消除父窗口休眠等待期的缓存盲区；`index.html` 置顶渲染运行中脉冲进度条（带 `72%` / `84%` 刻度线）、折叠留存完结子代理 `Peak` 与 `◈ Compacted ×K` / `⚡ Handover` 徽章，并支持点击卡片零延迟切换完整 100 格点阵与分类表下钻视图。

### Rule 12: Stop Hook 与 desktop-context Sidecar 官方 agentapi 跨窗全自动满血接力及跳数熔断契约 (CRITICAL·v3.0.5)
- **踩坑血泪**：
  1. **人工换窗断点阻断无人值守长链路**：主窗口逼近 `256k` 水位将精确进度落盘至 `.memory_cache/SESSION_RELAY.md` 后，若仅停机等待人工点击 `+` 新开对话窗口并手敲“继续”，会导致隔夜批处理、跨模块长 SOP 等无人值守长链路任务彻底停摆；
  2. **异常取消误触发、Windows `agentapi.bat` 多行转义污染与无限派生跑飞风险**：若不区分停机原因（如用户主动点击停止 `USER_CANCELED`）或子代理沙箱停机即盲目派生新窗，会造成严重干扰；Windows 下若经 `cmd.exe /c agentapi.bat` 传递含换行/引号的长接力 Prompt 会被批处理转义截断污染；且缺乏跳数上限与单次失败熔断易引发死循环建窗风暴。
- **底层防线与工业级规范**：
  1. **`Stop` 零冲突停机入队与人类发言跳数归零 (`context_guard_hook.py` & `installer/install.py`)**：`build_antigravity_hook_entry` 在 `hooks.json` 幂等挂载 `"Stop"` 生命周期事件；`handle_stop` 严格执行子代理豁免（`is_subagent` 短路）、`terminationReason` 白名单（仅放行 `NO_TOOL_CALL` / `MAX_TOKEN_BUDGET_EXCEEDED` / `MAX_INVOCATIONS`，拦截 `USER_CANCELED`）、`fullyIdle` 校验、15 分钟文件新鲜度、`<!-- AUTO_RELAY: READY -->` 显式标记或活跃水位 `>= 72%` 双判据，以及 `workspaceKey|mtime_ns|size` 文件指纹幂等去重，原子写入 `~/.gemini/antigravity/.memory_relay/relay_state.json` 并携带鉴权令牌回调 `127.0.0.1:{port}/poke-relay`；`handle_pre_invocation` 检测到非 `AUTO_RELAY_PROMPT_PREFIX` 的真实人类发言时自动将该工作区 `current_hops` 归零并解除熔断锁；
  2. **Sidecar 同工作区 `projectId` 无损派生与防跑飞护栏 (`relay_engine.mjs` / `sidecar.json` / `index.html`)**：`sidecar.json` 显式声明 `"allows_user_interactions": true` 授予跨窗派生交互权限；`startRelayDaemon` 监听随机回环端口唤醒并辅以状态文件轮询兜底，`processRelayQueue` / `processSingleJob` 以单实例锁消费队列——先调用 `agentapi get-conversation-metadata` 动态提取源会话 `projectId`，再注入 `ANTIGRAVITY_PROJECT_ID` 环境变量调用 `agentapi new-conversation --title=...` 在同一工作区拉起 `0 Token` 纯净新窗（Windows 自动解析 `agentapi.bat` 直调底层 `language_server.exe` 绕过 `cmd.exe` 多行转义污染，显式关闭 `stdin` 并设 `timeout`）；内置默认 `max_auto_hops = 5` 连续跳数熔断、单次异常直接标记 `failed` 严禁死循环重试，并在侧边栏 `.relay-bar` 提供实时开关、跳数重置与来源/派生会话双态提示卡。

### Rule 13: 仿生左右脑双半球隔离、右脑双皮层（文稿章节树+对话情景网）、多源云端向量防串扰与跨部门联邦及胼胝体路由契约 (CRITICAL·v3.0.6)
- **踩坑血泪**：
  1. **纯左脑符号路由对非结构化业务文稿与跨轮对话决策失明**：左脑海马体（AST + `code_guards` + 冷铁律 `byte_offset`）精于守护确定性代码与铁律，但面对散落在 PRD/方案文档中的章节条款（若盲按 `#` 切分还会误切代码块内 `#` 注释）及历史对话中的业务拍板演变（旧废案与新决策混杂）缺乏细粒度联想召回；若将模糊语义网络直接塞入 `hippocampus.db` 或阻塞 `Stop` 钩子发起远程网络请求，又会污染左脑确定性契约并拖慢停机响应；
  2. **多源 Embedding 换模型向量串扰与跨部门多项目串库风险**：用户在 Gemini / OpenAI / Ollama / 离线环境间切换模型时，若把不同模型或不同维度的向量盲做点积会产生严重语义幻觉；多部门协同若共用单一全局库又会导致不同大项目商业机密跨项目串味。
- **底层防线与工业级规范**：
  1. **左右脑物理分立与 Fail-Open 胼胝体融合 (`right_brain.py` + `neural_router.py`)**：左脑（编程语言 AST + 38 道硬守卫 + `hippocampus.db`）100% 独立零破坏；右脑旁路独立落盘 `right_brain.db`，`neural_router.py` 通过 `_load_right_brain_safe` 与 `_wakeup_right_brain_fusion` 按代码主导/文稿主导自适应分配 `< 6 KB` 联合微胶囊配额，右脑未就绪、无命中或异常时自动静默回退原左脑输出；
  2. **双皮层覆盖与废案演进链 (`index_documents` / `ingest_transcript_incremental` / `memorize_node`)**：皮层 A 增量扫描业务 `.md/.txt`（识别代码围栏防误切 `#`、显式排除左脑记忆主档）生成精确章节 `[start_line..end_line]` 并经全库 IDF 抑制建立稀有锚点跨稿耦合突触；皮层 B 于 `Stop` 钩子按 `last_byte_offset` 文件流游标毫秒级纯本地（`< 60 ms`，`allow_remote_embed=False`）增量提取「用户诉求+核心结论」完整情景微卡片（剥离工具输出与水词），并通过 `right_brain_memorize`（`memorize_node`）支持 `superseded_by` 新决策压制历史旧废案及单行历史演进备注；
  3. **多源云端向量防串扰与同项目跨部门联邦共享 (`EmbeddingAdapter` / `resolve_right_brain_scope`)**：零第三方依赖 SQLite `float32 BLOB` 余弦相似度 + 全库 IDF 高频词指数抑制（自适应支持 `gemini-embedding-001` / OpenAI 兼容 / Ollama / 零配置 `local_idf` 保底，`~/.gemini/antigravity/.memory_RightBrain_config.json` `0600` 权限隔离，且严格限制仅同 `embed_model` 同 `embed_dim` 计算余弦防跨模型串扰）；默认单仓本地 `.memory_cache/right_brain.db` 隔离，显式配置 `.agents/memory_federation.json` 时支持同 `federation_project_id` 跨部门共享（本部门 `×1.20` 亲和加权）与不同大项目物理分库绝缘。

### Rule 14: 四合一可扩展可视化治理总控台 (`memory_dashboard.py`)、`1~100` 接力跳数弹性上限与 `SessionStart` 三明治全貌简报契约 (CRITICAL·v3.0.7)
- **踩坑血泪**：
  1. **多终端缺乏统一图形治理面板、轮询重绘致输入失焦与密钥回显/误清空风险**：联邦工作区绑定、右脑节点管理与云端向量验活若全靠手工拼写 CLI 参数门槛极高；若在 UI 2 秒定时轮询中无差别重绘配置表单会打断用户正在输入的文本框焦点，且返回明文 API Key 或将空密码框直接落盘会引发密钥泄露或误擦除既有配置；
  2. **固定 5 跳上限受限与未封版直接开新窗时的“全局失焦+近期改动盲区”**：固定 `max_auto_hops=5` 难以满足超长批处理流水线弹性诉求；同时若开发者尚未执行「同步记忆系统」便直接新开会话窗口，仅靠 L0 路由规则缺乏工程北极星全景，而仅靠近期 3 条对话余温又会漏掉上一窗口已落盘但尚未封版归档的 Git 实时源码改动。
- **底层防线与工业级规范**：
  1. **`CONSOLE_TABS` 可插拔四标签总控台与 `memory_dashboard.py` 双端同源架构 (`memory_dashboard.py` / `main.mjs` / `index.html`)**：顶栏由 `CONSOLE_TABS` 声明式数组驱动（`📊 水位监控` · `🌐 跨部门联邦` · `🧠 左右脑中枢` · `⚙️ 向量与设置`），通过 Antigravity Sidecar `/api/hub` 桥接与 `memory_dashboard.py serve --open` 本地独立 Web 服务双端同源复用 `dispatch_hub_action`；切入非监控标签时自动隔离 2s 背景轮询重绘防表单失焦，`discover_managed_workspaces` 自动嗅探同级兄弟工作区实现零手输批量联邦治理，API Key 全程经 `_mask_secret` 脱敏返回且 `embed_save` 在空密码输入时自动保留已存原密钥（仅 `clear_key` 显式清空），并支持 `status --ping` 真实远程向量握手验活；
  2. **自动跨窗接力 `max_auto_hops` 全栈统一解锁至 `1 ~ 100` 弹性区间 (`relay_engine.mjs` / `memory_dashboard.py` / `index.html`)**：`applyRelayConfigAction`（`set_max_hops`）与治理总控台后端统一将 `max_auto_hops` 夹逼范围提升至 `1 ~ 100`，调高上限后对 `current_hops < nextMax` 的工作区自动解除 `paused_hop_limit` 熔断锁；
  3. **`SessionStart` 三明治无损开窗简报 (`context_guard_hook.py`)**：`_build_north_star_and_warmth_brief` 在非接力新会话启动时纯本地零网络组装三层简报 —— ① `_extract_north_star_layer` 提炼 `PROJECT_HANDOVER.md` 标题与神经域簇不变量北极星全貌硬锚点、② `_extract_unsealed_git_delta_layer` 扫描自上次封版后的未提交脏文件与未封版 Git 提交作为防断片安全带（封版干净态输出 `0` 字符静默隐身）、③ `_extract_dialogue_warmth_layer` 召回右脑最新 3 条跨窗对话余温，总长硬锁 `<= 1,500` 字且无关普通目录静默返回 `{}`。

### Rule 15: 海马体护航式 `O(1)` 跨窗接力、在途致敏双向突触共振、自动/手动四态同源与弹性水位红线契约 (CRITICAL·v3.0.8)
- **踩坑血泪**：
  1. **多跳全量重读与滚雪球拼接流水账架空海马体**：连续多跳跨窗交接时，若新窗口启动全量通读 `PROJECT_HANDOVER.md` 或将历次 `SESSION_RELAY.md` 滚雪球式拼接历史流水账，会导致每跳新窗开机即背负数十千 Token 包袱，严重挤压动态施工预算并彻底架空海马体 `O(1)` 精准检索；
  2. **丘脑单向出边扫描与侧抑制静默未封版上游耦合模块**：丘脑侧抑制截断主核且原本仅扫描单向出边 `Active ➔ Downstream`，在跨窗分阶段施工中，上一窗口已修改但尚未封版归档的上游耦合模块（`Dirty_Upstream ➔ Active`）会被静默丢弃，引发跨窗突触断联与隐性契约漏检；
  3. **手动裸开新窗/CLI 换窗双脑失步与固定水位阈值僵化**：手动点击 `+` 裸开新窗或纯 CLI 换窗若未与自动接力同源刷新左右脑，会导致新窗继承旧符号行号漂移且手动/自动双轨割裂；同时单一固定 `72%` 水位难以适配精细化任务节拍及 `>= 450k` 大窗口模型中后段注意力衰减需提前换窗的场景。
- **底层防线与工业级规范**：
  1. **在途致敏入边反向点火与胼胝体耦合透传 (`neuron_audit.py` + `neural_router.py`)**：实装 `detect_unsealed_sensitized_neurons` 扫描自上次封版后的未封版改动映射在途致敏神经元，配合 `find_sensitized_incoming_synaptic_edges` 执行 `Dirty_Upstream ➔ Active` 入边反向突触点火共振，并通过胼胝体 `coupled_neurons` 透传融合至 `< 6 KB` 唤醒微胶囊；
  2. **右脑接力检查点 SHA1 去重与 3 跳活跃滚动治理 (`right_brain.py`)**：新增 `record_relay_checkpoint` 对跨窗交接单执行 SHA1 指纹去重、维持最近 `3` 跳活跃接力节点滚动窗口（历史旧跳自动降权归档）并以 `weight=0.90` 有向接力链串联跨窗因果演进；
  3. **停机/开机自动与手动四态同源双脑保鲜及海马体护航薄交接单 (`context_guard_hook.py` + `relay_engine.mjs`)**：`handle_stop` 停机侧自动/手动同源增量重刷 `hippocampus.db` 并沉淀右脑接力检查点；`SessionStart`（`_extract_sensitized_synapse_line`）注入在途致敏神经元与突触联动简报，且 `buildAutoRelayPrompt` 强制走 `<= 4 KB` 薄交接单 + 首轮必调 `neural_wakeup` 按需唤醒，严禁开机盲读全表或滚雪球拼接；
  4. **双端同源 `45%~85%` 换窗水位滑块与大窗口 `<=62%` 智能提前换窗 (`relay_state.json` / `memory_dashboard.py` / `context_guard_hook.py` / `relay_engine.mjs` / `index.html`)**：全栈同源校验并持久化 `warn_ratio` `[0.45, 0.85]` 弹性滑块（`_normalize_warn_ratio` / `normalizeWarnRatio` / `normalizeUiWarnRatio`），并在 `>= 450k` 大窗口模型标尺下自适应收敛至 `<= 62%` 智能提前换窗。

### Rule 16: 仿生右脑星型单向汇报联邦（`spoke | hub | mesh`）SQL 物理硬墙、开窗余温防串味与 `desktop-context` 一体化打包安装契约 (CRITICAL·v3.0.9)
- **踩坑血泪**：
  1. **平级双向联邦无 SQL 硬隔离致部门记忆串味与 CEO 战略倒灌**：既有同项目跨部门联邦仅依赖本部门 `×1.20` 软加权，缺乏 SQL 物理硬墙，且 1 跳 `doc_synapses`/`memory_edges` 突触扩散与 `SessionStart` 开窗余温不足 3 条时的兜底补齐均不校验 `dept_id`，多部门长周期协同后极易引发职能部门间上下文串味污染及 CEO 战略信息倒灌子部门；
  2. **离线通用压缩包未内嵌 `desktop-context` 监视器导致新机二次手动部署**：此前 `dist/three-tier-memory-v3.0-universal-bundle.zip` 未打包 `plugins/desktop-context/`，新环境装完记忆引擎后仍需额外手工安装监视器插件，且非 Antigravity 6 端缺乏开箱即用的独立 Web 总控台静态页。
- **底层防线与工业级规范**：
  1. **仿生右脑星型三角色联邦与不可绕过 SQL 物理硬墙 (`right_brain.py`)**：引入 `FEDERATION_ROLES = ("spoke", "hub", "mesh")`（旧联邦配置缺省向后兼容 `"mesh"` 平级双向模式）；`spoke` 在 `recall_right_brain` 主查询、`corpus_df` 统计及 1 跳 `doc_synapses`/`memory_edges` 突触扩散全链路施加不可绕过的 SQL `dept_id` / `workspace_key` 物理硬墙，彻底阻断横向串味与上层战略倒灌；`hub` 全域只读汇聚下属部门记忆并支持 `filter_dept` 定点调阅；时序边与 3 跳 `relay_checkpoint` 滚动窗口严格锁定同 `workspace_key + dept_id`；
  2. **`SessionStart` 开窗余温防串味硬隔离 (`context_guard_hook.py`)**：`_extract_dialogue_warmth_layer` 感知当前联邦角色，对 `spoke` 与 `hub` 严禁在余温不足 3 条时跨部门兜底补齐，保障各工作区开窗余温零混染；
  3. **四合一总控台 `🌐 跨部门联邦` 可视化星型角色治理 (`memory_dashboard.py` + `index.html`)**：在 `🌐 跨部门联邦` 标签页提供 `spoke | hub | mesh` 三档角色下拉、智能角色预选与 `👑/📡/🔗` 星型徽章，并将各工作区角色持久化至 `dept_roles` 实现一键切换与双端同步；
  4. **`desktop-context` 10 文件单源白名单打包与 7 端一体化全自动安装 (`sync_and_pack.py` + `installer/install.py`)**：`sync_and_pack.py` 按单源白名单将 `plugins/desktop-context/` 10 个零依赖运行时文件打入通用 zip；`installer/install.py` 默认一键全自动安装 `antigravity` 插件并自动恢复禁用态，同时为非 Antigravity 6 端同步落盘 `index.html` 精准命中独立总控台第 4 查找顺位，提供可选 `--no-context-monitor` 跳过开关与 `--uninstall` 完整无损清理。
