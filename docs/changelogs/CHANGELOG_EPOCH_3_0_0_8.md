# Lossless 3-Tier Memory & Context Governance Hub - 历史版本演进归档分卷 (v3.0.0 ~ v3.0.8)

> **纪元归档定位 (`v3.0.0 ~ v3.0.8`)**：本分卷封存母仓自 `v3.0.0` 奠基至 `v3.0.8` 阶段的详细版本演进日志（因 45KB UTF-8 字节墙双控治理切分自 `docs/CHANGELOG_ARCHIVE.md`）。
> - **当前活跃版本演进主档 (`v3.0.9 ~ v3.0.16`)**：详见 [CHANGELOG_ARCHIVE.md](../CHANGELOG_ARCHIVE.md)
> - **全量工程铁律单行雷达总表**：详见 [RULES_RADAR_INDEX.md](../RULES_RADAR_INDEX.md)

---

### [v3.0.8] - 2026-11-18
#### 海马体护航式 `O(1)` 跨窗接力、在途致敏双向突触共振、自动/手动四态同源双脑保鲜与 `45%~85%` 弹性水位滑块落地 (Rule 15)
- **核心架构与工程交付（Stage 1A ~ 1C 分阶段闭环）**：
  1. **Stage 1A — 在途致敏双向突触共振与右脑 3 跳去重接力检查点 (`{tools,installer/.../scripts}/{neuron_audit,neural_router,right_brain}.py`)**：在 `neuron_audit.py` 新增 `detect_unsealed_sensitized_neurons` 与 `find_sensitized_incoming_synaptic_edges`，打破丘脑单向出边盲区，对上一窗口已修改但尚未封版归档的上游耦合神经元（`Dirty_Upstream ➔ Active`）执行入边反向点火；`neural_router.py` 融合在途致敏入边并将 `coupled_neurons` 透传胼胝体；`right_brain.py` 实装 `record_relay_checkpoint`（SHA1 指纹去重 + 最近 `3` 跳活跃滚动治理 + `weight=0.90` 有向接力突触链）；
  2. **Stage 1B — 停机/开机自动与手动四态同源双脑保鲜及海马体护航薄交接单 (`{tools,installer/.../scripts}/context_guard_hook.py`、`plugins/desktop-context/sidecars/context/relay_engine.mjs`)**：重构 `handle_stop` 统一自动换窗与手动裸开/CLI 换窗停机侧管线，同源增量重刷 `hippocampus.db` 零漂移行号并沉淀右脑接力检查点；`SessionStart` 新增 `_extract_sensitized_synapse_line` 在三明治简报中注入在途致敏神经元与突触联动提示；`buildAutoRelayPrompt` 收敛为 `<= 4 KB` 薄交接单 + 强制首轮 `neural_wakeup`，根除多跳滚雪球拼接与全量盲读包袱；
  3. **Stage 1C — 双端同源 `45%~85%` 换窗水位滑块、大窗口 `<=62%` 自适应提前换窗与 51 项单测验收 (`{tools,installer/.../scripts}/memory_dashboard.py`、`plugins/desktop-context/sidecars/context/{relay_engine.mjs,index.html}`、`tools/tests/{test_right_brain,test_memory_dashboard}.py`、`plugins/desktop-context/tests/test_auto_relay.py`)**：在 `relay_state.json`、`context_guard_hook.py`（`_normalize_warn_ratio`）、`memory_dashboard.py`、`relay_engine.mjs`（`normalizeWarnRatio`）与 `index.html`（`normalizeUiWarnRatio` 滑块控件）全栈打通 `[0.45, 0.85]` 弹性换窗水位配置，对 `>= 450k` 大窗口模型自适应启用 `<= 62%` 智能提前换窗红线；全套新增在途突触共振、四态同源接力与弹性水位用例，跑通 **51 项单测** 100% 验收通过。

### [v3.0.7] - 2026-11-17
#### 四合一可扩展可视化治理总控台 (`memory_dashboard.py`)、`status --ping` 验活、`1~100` 接力跳数弹性解锁与 `SessionStart` 三明治全貌简报落地 (Rule 14)
- **核心架构与工程交付（Stage 3A ~ 3C 分阶段闭环）**：
  1. **Stage 3A — 零依赖治理后端引擎、`status --ping` 真实验活与双端同源服务 (`tools/memory_dashboard.py`、`right_brain.py`)**：实装 100% Python 标准库可视化治理引擎 `memory_dashboard.py`（同步纳入 `installer/payload/skills/three-tier-memory/scripts/`），统一提供 `dispatch_hub_action` JSON RPC 动作分发与 `serve --open` 本地独立 Web UI 服务；`discover_managed_workspaces` 自动嗅探同级父目录兄弟工作区支持零手输批量联邦绑定/解绑/脚手架初始化；API Key 全程经 `_mask_secret` 脱敏返回、`embed_save` 在空密码输入时自动保留已存原密钥（`clear_key` 显式清除），并扩充 `right_brain.py status --ping` 与 `embed_ping` 真实远程向量握手验活及一键全量向量重嵌；
  2. **Stage 3B — `CONSOLE_TABS` 四标签可插拔 Sidecar 总控台与 `1~100` 接力跳数弹性解锁 (`plugins/desktop-context/sidecars/context/{index.html,main.mjs,relay_engine.mjs}`)**：`main.mjs` 新增 `GET/POST /api/hub` 桥接 `memory_dashboard.py`，`index.html` 以 `CONSOLE_TABS` 声明式注册表重构为四标签治理总控台（`📊 水位监控` · `🌐 跨部门联邦` · `🧠 左右脑中枢` · `⚙️ 向量与设置`），切入非监控标签时严格隔离 2s 轮询重绘防表单输入失焦；同时在 `relay_engine.mjs`（`applyRelayConfigAction` `set_max_hops`）、`memory_dashboard.py` 与前端控件全栈统一将 `max_auto_hops` 解锁至 `1 ~ 100` 弹性区间，调高上限自动解除未达标工作区的 `paused_hop_limit` 熔断锁；
  3. **Stage 3C — `SessionStart` 三明治无损开窗简报、42 道物理守卫建模与 46 项单测冒烟封版 (`tools/context_guard_hook.py`、`tests/test_memory_dashboard.py`、`tests/test_right_brain.py`、`docs/PROJECT_NEURONS.json`)**：在 `context_guard_hook.py` 实装 `_build_north_star_and_warmth_brief` 新会话纯本地三明治简报（`_extract_north_star_layer` 北极星全貌锚点 + `_extract_unsealed_git_delta_layer` 未封版 Git 脏文件/提交防断片安全带[封版干净态 `0` 字符静默] + `_extract_dialogue_warmth_layer` 右脑最新 3 条对话余温，硬锁 `<= 1,500` 字且无关目录静默返回 `{}`）；全仓补齐至 5 大神经元与 42 道物理代码守卫，跑通 22 项右脑/仪表盘单测 + 24 项 Sidecar 自动接力单测（共 46 项单测）及 7 端/6 组 Hook 全套隔离沙箱冒烟。

### [v3.0.6] - 2026-11-16
#### 仿生左右脑双半球隔离、右脑双皮层（文稿章节树+对话情景网）、多源云端向量防串扰与跨部门联邦及胼胝体混合路由落地 (Rule 13)
- **核心架构与工程交付（Stage 2A ~ 2C 分阶段闭环）**：
  1. **Stage 2A — 仿生右脑双皮层引擎、多源向量防串扰与跨部门联邦分库 (`tools/right_brain.py`、`installer/payload/skills/three-tier-memory/scripts/right_brain.py`)**：100% Python 标准库实装 `right_brain.py`，左脑 AST 与 `hippocampus.db` 保持物理独立零受扰；皮层 A（`index_documents`）识别代码围栏切分业务 `.md/.txt` 精确章节区间 `[start_line..end_line]`（排除左脑记忆主档）并经全库 IDF 抑制建立稀有锚点跨稿突触；皮层 B（`ingest_transcript_incremental` / `memorize_node`）按 `last_byte_offset` 增量打包「用户诉求+核心结论」完整情景微卡片，支持 `superseded_by` 新决策压制历史旧废案及单行演进备注；内置 SQLite `float32 BLOB` 余弦相似度 + IDF 高频词指数抑制与 `EmbeddingAdapter`（自适应 `gemini-embedding-001` / OpenAI 兼容 / Ollama / 零配置 `local_idf` 保底，`0600` 全局配置隔离及同维度同模型防串扰），并通过 `resolve_right_brain_scope` 支持默认本地 `.memory_cache/right_brain.db` 与 `.agents/memory_federation.json` 同项目跨部门联邦共享（本部门 `×1.20` 亲和加权）及异项目物理分库；
  2. **Stage 2B — 胼胝体动态配额融合、MCP/DeepSeek 6 工具扩展与 `Stop` 钩子无感摄取 (`neural_router.py`、`neural_mcp_server.py`、`deepseek/`、`context_guard_hook.py`)**：在 `neural_router.py` 新增 `_load_right_brain_safe` 与 `_wakeup_right_brain_fusion` Fail-Open 惰性桥接，按代码主导/文稿主导自适应分配 `< 6 KB` 联合胶囊配额并扩展 `locate_symbols` 文稿章节兜底；`neural_mcp_server.py` 与 `deepseek_tools.json` / `deepseek_harness_adapter.py` 扩展至 6 工具（新增 `right_brain_recall`、`right_brain_memorize`、`right_brain_status`）；`context_guard_hook.py` 于 `handle_stop` 接入纯本地 `< 60 ms` 增量情景摄取；
  3. **Stage 2C — 脚手架联邦绑定、第 5 大神经元与 38 道守卫建模及全量冒烟封版 (`scaffold_memory.py`、`install.py`、`sync_and_pack.py`、`tests/test_right_brain.py`、`docs/PROJECT_NEURONS.json`)**：升级 `scaffold_memory.py` 与 `install.py` 支持 `--federation-project` / `--dept` 联邦配置及云端向量引导，补齐 `NEURON_BIONIC_RIGHT_BRAIN` 与 4 道新增物理守卫（全仓升至 5 大神经元、38 道代码守卫），跑通 12 项右脑单测 + 24 项 Sidecar 单测 + 7 端/6 组 Hook 全套隔离沙箱冒烟并推送全局生效。

### [v3.0.5] - 2026-11-16
#### `Stop` Hook 与 `desktop-context` Sidecar 官方 `agentapi` 跨窗全自动满血接力及跳数熔断落地 (Rule 12)
- **核心架构与工程交付（Stage 1A ~ 1C 分阶段闭环）**：
  1. **Stage 1A — `Stop` 零冲突停机入队、人类跳数归零与规则同步 (`tools/context_guard_hook.py`、`installer/install.py`、`installer/payload/rules/context-routing.md`、`.agents/rules/neural-memory-router.md`)**：在 `hooks.json` 幂等注册 `"Stop"` 生命周期处理器；新增 `handle_stop` 执行子代理豁免、`terminationReason` 白名单（拦截 `USER_CANCELED`）、`fullyIdle` 校验、15 分钟新鲜度、`<!-- AUTO_RELAY: READY -->` 或 `>= 72%` 水位双判据及 `workspaceKey|mtime_ns|size` 指纹幂等入队，原子写入 `relay_state.json` 并回调本地 `/poke-relay`；在 `handle_pre_invocation` 检测到非接力前缀人类发言时自动归零 `current_hops`；升级全局与母仓规则引导写入首行 `<!-- AUTO_RELAY: READY -->` 的 `SESSION_RELAY.md` 无缝接力；
  2. **Stage 1B — Sidecar 同工作区 `projectId` 无损派生引擎与 `.relay-bar` 面板 (`plugins/desktop-context/sidecars/context/{sidecar.json,relay_engine.mjs,main.mjs,index.html}`)**：`sidecar.json` 声明 `"allows_user_interactions": true`；新增 `relay_engine.mjs`（`startRelayDaemon`、`processRelayQueue`、`processSingleJob`、`resolveAgentApiBinary`），在单实例锁内先调 `agentapi get-conversation-metadata` 提取 `projectId` 再注入 `ANTIGRAVITY_PROJECT_ID` 调用 `agentapi new-conversation` 拉起 `0 Token` 纯净新窗（Windows 自动解析 `agentapi.bat` 直调 `language_server.exe` 绕过 `cmd.exe` 多行转义污染），内置默认 `max_auto_hops = 5` 熔断与单次异常标 `failed` 防死循环重试；`main.mjs` 暴露 `POST /relay-config` 与 `relay` 状态快照，`index.html` 新增 `relaySection` 渲染 `.relay-bar` 实时开关、跳数重置及来源/派生提示卡；
  3. **Stage 1C — 6 组 Hook 隔离沙箱冒烟 + 24 项 Sidecar 自动接力单测与神经守卫封版 (`tools/sync_and_pack.py`、`plugins/desktop-context/tests/test_auto_relay.py`、`docs/PROJECT_NEURONS.json`)**：扩充 `verify_universal_bundle` 覆盖第 6 组 `Stop` 入队/指纹幂等/人类发言跳数归零端到端冒烟，新增 `test_auto_relay.py` 跑通 24 项 Node/Python 跨进程联合单测，补入 4 道精确代码守卫（全仓升至 34 道物理代码守卫）并完成确定性重打包与 `--push-live` 同步。

### [v3.0.4] - 2026-11-14
#### 子代理完工后 `kill_all` 清场状态防误标加固与存量老项目无损接入指南补齐 (Rule 11)
- **核心架构与工程交付**：
  1. **完工清场与半途强杀状态机优先级修正 (`plugins/desktop-context/sidecars/context/context_report.py` & `tests/test_context_report.py`)**：在 `collect_subagent_telemetry` 中将终态判据调整为优先判定 `last_reply_step > last_dispatch_step` 为正常完结（`completed` 绿色 `✓`），仅当子代理尚未回传交卷即被强行中断（`last_reply_step < last_dispatch_step` 且 `killed_step > last_dispatch_step`）时才标为 `killed`（红色 `✕`），彻底根治主脑收工调用 `manage_subagents(Action="kill_all")` 清场导致已完结子代理被误标为红色强杀的问题；新增双分支单元测试并在 `docs/PROJECT_NEURONS.json` 补入第 30 道精确作用域代码守卫；
  2. **存量半途老项目无损接入与黄金封版闭环手册 (`installer/README.md` & `README.md`)**：增补「存量半途老项目无损接入指南（Brownfield Onboarding）」与「先同步记忆系统、再提交 Git 黄金原子闭环 SOP」，重新构建确定性发行包 `dist/three-tier-memory-v3.0-universal-bundle.zip` 并跑通全量隔离沙箱冒烟与本机 `--push-live` 推送。

### [v3.0.3] - 2026-11-14
#### `desktop-context` 子代理实时窗口容量监控、历史峰值/压缩留存与一键下钻视图落地 (Rule 11)
- **核心架构与工程交付**：
  1. **父库防污染子代理发现与独立沙箱遥测 (`plugins/desktop-context/sidecars/context/context_report.py`)**：新增 `discover_subagents_from_steps`、`collect_subagent_telemetry`、`_generation_used_tokens`、`render_subagents` 与 `_build_window_detail`；穿透扫描父 `<cid>.db`（兼容 `STEP_CHECKPOINT` `rehydrate` 打包步）并以严格判据 `("TypeName" in kv and "Prompt" in kv)` 杜绝 `run_command` / `read_file` 输出历史日志引发的幽灵误匹配，精准提取回传头部/状态字段显式声明的 `PARTIAL_HANDOVER` 信号；只读遍历同级 `<subagent_cid>.db` 全量 `gen_metadata` 快照留存压缩前真实历史最高水位 `peak_used_tokens`，同步统计 `read_calls`、`edit_calls`、`step_count` 与 `72%/84%` `guard_zone`；
  2. **子库 `.db-wal` 穿透缓存与双态可下钻 UI (`sidecars/context/{main.mjs,index.html}`)**：`main.mjs` 升级 `buildCacheKey` 将全部已知子代理 `.db` 与 `.db-wal` 文件戳纳入缓存键并辅以运行态短 TTL 轮询，消除父窗口挂起等待期缓存盲区；`index.html` 新增 `subagentsSection` 与 `renderSubagentCard`，置顶渲染运行中脉冲进度条（含 `72%` 油表预警与 `84%` 扩读熔断刻度线），折叠留存完结子代理 `Peak`、`◈ Compacted ×K` 与 `⚡ Handover` 徽章，支持点击卡片零延迟切换完整 100 格点阵与分类明细下钻视图及 `← Parent` 一键返回；
  3. **单测全覆盖、重打包冒烟与线上推送**：扩充 `plugins/desktop-context/tests/test_context_report.py` 覆盖父子轨迹发现、日志防污染、压缩峰值留存、`PARTIAL_HANDOVER` 判据与 JSON 下钻结构，跑通 `sync_and_pack.py --pack --verify` 与 `--push-live`。

### [v3.0.2] - 2026-11-14
#### 子代理算术行号硬预算、`Orchestrator` 协议接管与 `256k` 硬件级水位熔断 Hook 落地 (Rule 9 ~ Rule 10)
- **核心架构与工程交付**：
  1. **新增与升级核心文件清单**：新增 `tools/context_guard_hook.py` 与 `installer/payload/skills/three-tier-memory/scripts/context_guard_hook.py`（纯标准库 `256k` 硬件水位传感器与物理熔断守护进程）；联动升级 `installer/install.py`、`tools/sync_and_pack.py`、`installer/payload/rules/context-routing.md`、`.agents/rules/neural-memory-router.md`、`installer/payload/skills/three-tier-memory/{SKILL.md,scripts/scaffold_memory.py,templates/neural-memory-router.rule.template.md}` 与 `installer/payload/deepseek/SYSTEM_PROMPT_ADDON.md`；
  2. **三轮纵深防爆窗体系闭环 (Rule 9 & Rule 10)**：
     - **第一轮（子代理算术行号硬预算与 `PARTIAL_HANDOVER` 熔断）**：针对扣除 `~29k` 底噪与压缩缓冲后仅剩 `~150k Tokens` 的子沙箱净预算，确立只读子代理必读总和 `<= 1,600 行`（累计 `<= 2,500 行 / 12 次`）、施工子代理必读算术求和 `<= 1,200 行` / 不连续区块 `<= 6 处` / 编辑 `<= 10 处`，以及沙箱内逼近 `2,400 行 (16 次)` 或 `12 次` 编辑主动 `PARTIAL_HANDOVER` 分段交棒与禁自检重读纪律；
     - **第二轮（主窗自读硬封顶与 `Orchestrator` 模式接管）**：主窗对业务源码 `read_file` 硬封顶 `<= 4 次 / 600 行`；在 `<user_rules>` 与 L0 脑干规则中显式接管内置 `Orchestrator` 的 `<plan_execute_protocol>` / `exit_plan_mode`，禁止在 `Exploring` 阶段单窗通读数千行源码，强制委派 `research` 子代理探路后立即 `exit_plan_mode` 并按 `Stage 1A ➔ Stage 1B` 派 `self` 子沙箱施工；
     - **第三轮（`256k` 硬件级水位传感器 `context_guard_hook.py` 与 `SESSION_RELAY.md` 无损接力）**：幂等维护 `~/.gemini/config/hooks.json` 的 `three-tier-memory-context-guard` 节点，并将 `sync_and_pack.py` 的 `_sync_tree_clean` 升级为就地差分镜像以免疫 Windows 运行中 sidecar 目录文件锁；实时解析 `<cid>.db` 的 `gen_metadata` 与 `STEP_CHECKPOINT` 压缩后水位复位，实现 `SessionStart`（`<48h` `SESSION_RELAY.md` 自动注入与 `.consumed.md` 归档指引）、`PreInvocation`（`>=72%` 油表预警）与 `PreToolUse`（`84%~90%` 限 `<=60` 行极窄切片、`>=90%` 硬熔断拦截分流）三级物理阀门；
  3. **五组端到端沙箱冒烟全绿验收**：在 `sync_and_pack.py --verify` 中内建并跑通 7 端全量安装 + 5 项硬件 Hook 专项冒烟（`SessionStart` 断点接力注入、`PreInvocation` 72% 预警、`PreToolUse` 84%~90% 窄切片放行与 `>=90%` 物理拦截、`STEP_CHECKPOINT` 压缩后水位自动清零防误锁死、`hooks.json` 幂等挂载与 `--uninstall` 零残留剥离）。

### [v3.0.1] - 2026-11-14
#### 研发母仓建制收拢、跨平台启动器防挂死加固与巨石单文件颗粒度治理 (Rule 5 ~ Rule 7)
- **核心架构与工程交付**：
  1. **Git 研发母仓 (`D:\Agentworkspace\kiro-project\memory`) 正式建制**：将分散在全局配置目录与临时沙箱的四大核心资产统一收拢至版本化母仓 —— `installer/`（7 端通用安装器与 `three-tier-memory` 核心技能载荷）、`plugins/desktop-context/`（256k 客户端预算硬锁监控侧边栏源码）、`dist/three-tier-memory-v3.0-universal-bundle.zip`（确定性构建通用发行包）与母仓自身的三级记忆 + 仿生神经路由底盘；
  2. **双向同步、确定性打包与沙箱冒烟总控 (`tools/sync_and_pack.py`)**：实现 `--pull-live` / `--push-live` 与本机 `~/.gemini/config/{skills,rules,plugins}` 动态双向同步（全程 `os.path.expanduser("~")` 零隐私硬编码）、`--pack` 确定性构建（强制 `.sh` 与 `pre-commit*` 纯 LF 行尾及 `0o100755` 权限位）及 `--verify` 全自动隔离沙箱校验（7 端全量安装 + 项目初始化 + MCP 绑定 + `pwsh`/`powershell` 启动器防挂死 + `desktop-context` 单测）；
  3. **跨平台启动器与子进程防挂死根治 (Rule 5)**：修复 PowerShell 单元素切片退化导致 `@PrefixArgs` 将 `"-B"` 拆成 `'-'` `'B'` 使 `python -` 永久阻塞读 `stdin` 的陷阱，消除 WinPS 5.1 无 BOM UTF-8 中文标点吞双引号语法报错，并在 `installer/install.py` 与 `tools/sync_and_pack.py` 全量实装 `stdin=subprocess.DEVNULL` 与 `timeout=30`；
  4. **巨石单文件施工颗粒度硬限与五步封版 SOP (Rule 6 & Rule 7)**：在全局 `context-routing.md`、7 端安装器规则模板与 L0 脑干规则中同步确立 `> 3,000` 行巨石文件严禁按文件名一刀切塞入 `>= 3` 子特性（限 `1~2` 个紧耦合子特性 / 编辑 `<= 15` 处 / 累计读取 `< 3,500` 行）、阶段间 `python tools/neural_indexer.py -q` 零漂移行号重校准，以及「同步记忆系统 / 封版归档」五步原子闭环规程。

### [v3.0.0] - 2026-11-13
#### 三级记忆滑动窗口底盘、海马体/丘脑仿生神经路由、7 端通用安装器与 256k 监控插件奠基 (Rule 1 ~ Rule 4, Rule 8)
- **核心架构与工程交付**：
  1. **三级记忆滑动窗口与 45KB 字节墙双控引擎 (`verify_memory_health.py`, Rule 1)**：创立 Tier-1 热记忆进一退一滑动窗口（`<= 340 行 & <= 44 KB`）、Tier-1.5 `docs/RULES_RADAR_INDEX.md` 全量单行雷达总表与 Tier-2 冷归档 `45.0 KB (46,080 B)` UTF-8 字节墙双控门禁，彻底终结写侧定长死锁与读侧 `read_file` 截断盲区；
  2. **全域词法作用域与注释状态机守卫 (`neuron_audit.py`, Rule 2)**：实现全文件 Ruby / Python / 花括号语言真实函数区间提取，修复字符串内 `//` 误截断与块注释 `*/` 闭合后漏扫同行代码的 2 处底层缺陷，支持跨中枢 `synaptic_edges` 有向权重图谱校验与 Git 暂存区 `--preflight --staged` 拦截；
  3. **海马体 SQLite FTS5 索引与丘脑突触扩散路由器 (`neural_indexer.py`, `neural_router.py`, `neural_mcp_server.py`, Rule 3)**：实现零依赖符号行号索引与冷库 `byte_offset` O(1) 毫秒级直切，结合侧抑制与 1 跳有向突触扩散输出 `< 6 KB` 外科手术记忆微胶囊，并提供标准 Stdio MCP Server（`neural_wakeup` / `locate_symbols` / `slice_rules`）；
  4. **7 端通用一键安装器 (`installer/install.py`, Rule 4)**：一套载荷无损适配 Antigravity、Claude Code、Codex、Gemini CLI、Cursor、OpenCode 与自定义 DeepSeek Harness，支持幂等标记块合并、MCP 自动注册与零残留卸载；
  5. **`desktop-context` 256k 客户端硬锁水位监控侧边栏 (`plugins/desktop-context/`, Rule 8)**：精准解算 protobuf `cwm.int(4)` 客户端请求预算，新增 `⛝ Client cap locked`、`◈ Compacted summary` 压缩徽章与 `[256.0k | 1.0M]` 双标尺实时切换能力。
