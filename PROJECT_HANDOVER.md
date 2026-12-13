# Lossless 3-Tier Memory & Context Governance Hub - 项目工程交接全景备忘录 (v3.1.5)

> **备忘录定位**：本仓库是 **三级记忆滑动窗口底盘、仿生左右脑神经路由（定点全量展开、双向突触共振、`right_brain.py` 双皮层/50×补算/`episodic_archived` 冷归档/覆盖索引 Top-200 13.8×提速/`chat_archive` 隔离与星型联邦）、四合一总控台、7 端四级编排安装器、硬件熔断/防卡死门禁、`neuron_audit.py` `FileAnalysisCache` 21.5× 提速与防旁路/防短路/漂移门禁及 `desktop-context` 侧边栏** 的唯一 Git 研发母仓。
>
> ```text
> Lossless 3-Tier Memory & Context Governance Hub (v3.1.5 Mother Repository)
> ├─ 🧠 L0 脑干常驻层: .agents/rules/neural-memory-router.md (trigger: always_on, 免疫 256k 自动压缩)
> ├─ ⚡ 母仓总控与左右脑神经路由工具链 (tools/)
> │   ├─ sync_and_pack.py      # 母仓 <-> ~/.gemini/config/ 双向就地差分同步、确定性打包与全套隔离冒烟 (VERSION 单源锚点)
> │   ├─ context_guard_hook.py # 256k 硬件水位熔断与 run_command 防卡死守护进程 (SessionStart + PreInvocation + PreToolUse + Stop)
> │   ├─ memory_dashboard.py   # 四合一可扩展可视化治理总控台 RPC 后端与 serve --open 独立本地 Web 服务
> │   ├─ memory_audit.py       # 滑动窗口、45KB UTF-8 字节墙双控、asset_hygiene_guards 资产防污染与 SSoT 对账门禁
> │   ├─ neuron_audit.py       # 全域作用域解析、FileAnalysisCache 21.5× 提速、防旁路守卫、artifact_guards 与 --auto-tests 门禁
> │   ├─ memory_seal.py        # 单卡一键原子结单分账引擎 (四档同步+42KB 预检/分卷+双门禁回滚+双脑刷新与检查点折叠)
> │   ├─ neural_indexer.py     # 毫秒级增量编译 .memory_cache/hippocampus.db (代码/文档/配置符号 + 冷库 byte_offset + FTS5)
> │   ├─ neural_router.py      # 丘脑侧抑制 + 1 跳突触扩散 + 离线同义词桥接 + 胼胝体右脑自适应融合 CLI (< 6 KB 微胶囊)
> │   ├─ right_brain.py        # 仿生右脑双皮层引擎 (冷归档+覆盖索引 13.8×提速+检查点折叠+离线同义词+星型联邦与 hub_broadcast)
> │   ├─ neural_mcp_server.py  # 零第三方依赖本地 Stdio MCP Server (左脑 3 工具 + 右脑 3 工具 + memory_seal 共 7 工具)
> │   └─ githooks/pre-commit   # 纯 LF 暂存区双门禁与 --auto-tests 动态回归联动钩子 (core.hooksPath 自动绑定)
> ├─ 📦 7 端一体化通用一键安装包源码 (installer/, 含 desktop-context 10 文件) -> 构建产物 dist/three-tier-memory-v3.0-universal-bundle.zip
> │   ├─ install.py / install_windows.ps1 / install_windows.bat / install_unix.sh
> │   └─ payload/ { skills/{three-tier-memory,auto-swarm}/ (含 right_brain, memory_dashboard & context_guard_hook), rules/, deepseek/ }
> ├─ 📊 256k 客户端预算硬锁监控、四标签总控台与跨窗自动接力侧边栏源码 (plugins/desktop-context/)
> │   └─ sidecars/context/ { context_report.py, relay_engine.mjs, sidecar.json, index.html, main.mjs } & tests/
> └─ 📚 三级记忆与有向突触图谱 (PROJECT_HANDOVER.md + docs/{RULES_RADAR_INDEX,CRITICAL_RULES_ARCHIVE,CHANGELOG_ARCHIVE,PROJECT_NEURONS})
> ```

---

## 一、项目定位与核心技术架构 (Mission & Architecture)

### 1. 项目愿景与技术栈
- **项目使命**：根治超长周期、十万行级源码与多部门协同研发中的五大顽疾 —— **定长热记忆写入死锁**、**单次 `read_file` 45KB 静默截断**、**巨石单文件盲扫与子代理行号漂移爆窗**、**客户端 `256k` 自动压缩遗忘**（算术预算 + `context_guard_hook.py` 硬件熔断/三明治简报 + Sidecar `agentapi` `1~100` 跳跨窗续跑）以及 **非结构化业务文稿/跨轮对话拍板失忆与多端治理门槛**（仿生左右脑双半球隔离 + 跨部门联邦 + 四合一可视化总控台）。
- **核心技术栈**：Python 3.8+ Stdlib (零第三方依赖), SQLite FTS5 / `float32 BLOB` 向量余弦 & Protobuf 解码, Stdio JSON-RPC MCP & Lifecycle Hooks, PowerShell/Bash, Antigravity Sidecar Node/HTML/JS & `agentapi`。
- **隐私红线**：全仓源码、脚本、模板与文档 100% 清除个人用户名字符串，统一通过 `os.path.expanduser("~")` 或 `~` 动态寻址。

### 2. 母仓资产与本机全局生效路径 / 跨项目实战靶场映射关系
| 母仓受控路径 (`D:\Agentworkspace\kiro-project\memory`) | 本机真实生效 / 关联路径 | 同步与验证方式 |
| :--- | :--- | :--- |
| `installer/payload/skills/three-tier-memory/` | `~/.gemini/config/skills/three-tier-memory/` | `sync_and_pack.py --push-live` / `--pull-live` |
| `installer/payload/rules/context-routing.md` | `~/.gemini/config/rules/context-routing.md` | `sync_and_pack.py --push-live` / `--pull-live` |
| `installer/install.py` (`ANTIGRAVITY_HOOK_KEY`) | `~/.gemini/config/hooks.json` (`three-tier-memory-context-guard`) | `install.py` / `sync_and_pack.py --push-live` |
| `plugins/desktop-context/` | `~/.gemini/config/plugins/desktop-context/` | `sync_and_pack.py --push-live` / `--pull-live` |
| `installer/` 全量跨平台安装套件 | `dist/three-tier-memory-v3.0-universal-bundle.zip` | `sync_and_pack.py --pack --verify` |
| 跨项目巨石实战验证靶场（外部独立工作区） | `D:\Agentworkspace\kiro-project\test2` | 真实巨石单文件工程验证 v3.0 神经路由与双门禁 |

### 3. 五大有向突触神经元拓扑 (`docs/PROJECT_NEURONS.json` v3.1.5)
| 神经元 ID | 核心守护源码 | 核心锚点符号 | 关联铁律 |
| :--- | :--- | :--- | :--- |
| `NEURON_CORE_MEMORY_ENGINE` | `{tools,installer/.../scripts}/{verify_memory_health,neuron_audit,scaffold_memory}.py` | `verify_health`, `FileAnalysisCache`, `audit_asset_hygiene_guards`, `check_unsynced_memory_drift`, `_guard_is_anti_bypass`, `run_collected_tests` | `Rule 1, 2, 7, 15, 19, 20, 21, 24` |
| `NEURON_HIPPOCAMPUS_THALAMUS_ROUTER` | `installer/.../scripts/{neural_indexer,neural_router,neural_mcp_server}.py` | `build_hippocampus_index`, `neural_wakeup`, `_load_right_brain_safe`, `_wakeup_right_brain_fusion` | `Rule 3, 6, 7, 13, 15, 21` |
| `NEURON_UNIVERSAL_INSTALLER_SYNC` | `installer/install.py`, `tools/{sync_and_pack,context_guard_hook}.py` | `compute_context_state`, `resolve_effective_thresholds`, `_clean_ws_path`, `handle_pre_tool_use`, `handle_stop` | `Rule 4~7, 9, 10, 12~18, 23~25` |
| `NEURON_DESKTOP_CONTEXT_SIDECAR` | `plugins/desktop-context/sidecars/context/{context_report.py,relay_engine.mjs,main.mjs,index.html}` | `collect_stats`, `is_subagent_trajectory`, `processRelayQueue`, `emitRelaySpawnedExtensions`, `resolveRelaySpawnModel`, `CONSOLE_TABS` | `Rule 8, 10~12, 14~17, 22, 23, 25` |
| `NEURON_BIONIC_RIGHT_BRAIN` | `{tools,installer/.../scripts}/{right_brain,memory_dashboard}.py` | `resolve_right_brain_scope`, `EmbeddingAdapter`, `embed_texts_batch`, `backfill_embeddings`, `compact_episodic_nodes`, `wakeup_right_brain`, `dispatch_hub_action` | `Rule 13, 14, 15, 16, 17, 22, 23, 24` |

### 4. 母仓日常运维与双向同步速查命令
```bash
# 1) 母仓修改后重新生成通用 zip 安装包 + 执行 7 端沙箱、PowerShell 启动器、硬件 Hook 与全量右脑/仪表盘/Sidecar/防卡死/门禁单测冒烟
python tools/sync_and_pack.py --pack --verify

# 2) 将母仓最新修改推送至本机 ~/.gemini/config/ 全局生效 / 或将本机热修拉回母仓 / 启动独立可视化治理总控台
python tools/sync_and_pack.py --push-live
python tools/sync_and_pack.py --pull-live
python tools/memory_dashboard.py serve --open

# 3) 丘脑+胼胝体混合突触唤醒与双核物理门禁巡检
python tools/neural_router.py wakeup -i "升级全局分包规则并重新打包7端通用安装包" -t "installer/install.py"
python tools/neuron_audit.py --preflight && python tools/memory_audit.py && python tools/neural_indexer.py -q
```

---

## 二、31 大底层工程铁律精炼速查清单 (Critical Engineering Rules)

> 💡 **滑动窗口纪律**：全量单行雷达索引见 [RULES_RADAR_INDEX.md](docs/RULES_RADAR_INDEX.md)，完整崩溃机理与防御实现见 [CRITICAL_RULES_ARCHIVE.md](docs/CRITICAL_RULES_ARCHIVE.md)（或调 `slice_rules([N])` 毫秒直切）。本节保留神经域簇不变量总纲与最近活跃铁律滚动窗口（上限 40~45 条，进一退一）。

### A. 核心神经域簇不变量导览 (Domain Invariant Clusters)
1. **双控水位、高速缓存、防旁路与漂移门禁 (`NEURON_CORE_MEMORY_ENGINE`)**：热记忆 `<= 340 行 & <= 44 KB`，冷主档禁破 `45.0 KB`；`FileAnalysisCache` 与两阶段 O(1) 符号检索（`is_html` 禁复用 `prestripped_active`）21.5× 提速，含防旁路/防短路守卫、`asset_hygiene_guards`、漂移检测与 `--auto-tests`。
2. **神经制导、定点全量展开与双向突触共振 (`NEURON_HIPPOCAMPUS_THALAMUS_ROUTER`)**：禁盲扫 `> 500` 行源码；`--target` 命中 `target_matched` 置顶全量展开不受 Top-1/2 与 `code_guards[:1]` 折叠；在途未封版上游反向点火透传胼胝体；巨石文件阶段接力必刷 `neural_indexer.py -q`。
3. **四级编排、无损分发、硬件熔断与自动换窗兜底 (`NEURON_UNIVERSAL_INSTALLER_SYNC`)**：L1/L2/L3-A/L3-B 四级调度与 7 端幂等分发零用户名泄露；子进程强传 `stdin=DEVNULL`+`timeout`；`context_guard_hook.py` 凭 `trajectory_metadata_blob` 精准判子代理、大窗分段联动 `62%→70%→78%`、清洗 `file://` URI 与方案 A 7 重门禁自动兜底薄交接单。
4. **四标签总控台、僵尸栅栏、模型锁定与零耦合扩展 (`NEURON_DESKTOP_CONTEXT_SIDECAR`)**：区分 `1.0M` 与 `256.0k` 硬锁，监控子代理与 `run_workflow`/`swarm`；`isCurrentEndpointOwner` 僵尸栅栏+重连，`resolveRelaySpawnModel` 锁定/继承模型，`emitRelaySpawnedExtensions` 零耦合写事件流并派发换窗扩展钩子。
5. **双半球隔离、冷归档、覆盖索引与星型联邦 (`NEURON_BIONIC_RIGHT_BRAIN`)**：左脑 AST+守卫与 `hippocampus.db` 独立；右脑 `right_brain.db` 永排 `chat_archive`，实装 `episodic_archived` 零迁移冷归档（禁物理 `DELETE`）、双覆盖索引 + Top-200 延迟精排（13.8× 提速）、50×批量向量补算与 `spoke|hub|mesh` 硬墙联邦。

### B. 最近活跃铁律滚动窗口 (Active Sliding Window: Rule 1 ~ Rule 31)
- **Rule 1 (`v3.0.0`)**：热记忆进一退一滑动窗口（`<= 340 行 & <= 44 KB`）与二级冷归档 `45.0 KB (46,080 B)` UTF-8 字节墙双控分卷契约，逼近 `42 KB` 预警线立即半纪元分卷。
- **Rule 2 (`v3.0.0`)**：`neuron_audit.py` 全域真实词法/缩进作用域解析与状态机字符串/注释剥离防线，根治字符串内 `//` 误截断与块注释 `*/` 闭合后漏扫同行的 2 处底层缺陷。
- **Rule 3 (`v3.0.0`)**：海马体 SQLite FTS5 `byte_offset` O(1) 冷库毫秒直切与丘脑 1 跳有向突触扩散 + 侧抑制契约，唤醒输出严格收敛于 `< 6 KB` 外科手术微胶囊。
- **Rule 4 (`v3.0.0`)**：7 端通用一键安装包（Antigravity / Claude Code / Codex / Gemini CLI / Cursor / OpenCode / DeepSeek Harness）幂等标记块无损合并（`BEGIN/END: THREE-TIER-MEMORY-CONTEXT-ROUTING`）与个人隐私路径清零红线。
- **Rule 5 (`v3.0.1`)**：跨平台启动器与子进程防挂死红线，根治 PowerShell 单元素切片退化将 `"-B"` 拆成 `'-' 'B'` 致 `python -` 永久读 `stdin` 阻塞及 WinPS 5.1 无 BOM UTF-8 中文句号吞引号语法报错，强制所有 `subprocess.run` 显式传入 `stdin=subprocess.DEVNULL` 与 `timeout`。
- **Rule 6 (`v3.0.1`)**：256k 防压缩神经制导派单与巨石单文件施工颗粒度硬限 —— 只读子代理前主脑必调 `neural_wakeup` 注入精确行号，大调研按神经元分片并行；`> 3,000` 行巨石文件严禁按文件名一刀切塞入 `>= 3` 个复杂子特性（限 `1~2` 子特性 / 修改 `<= 15` 处 / 累计读取 `< 3,500` 行），阶段交接必跑 `neural_indexer.py -q` 重刷零漂移行号，严禁子代理递归套娃。
- **Rule 7 (`v3.0.1`)**：手动触发「同步记忆系统 / 封版归档」五步一键原子闭环 SOP —— 日常迭代禁擅改版本号，收到口令后按序执行：三级文档滑动窗口更新 ➔ 主动审计补齐 `PROJECT_NEURONS.json` ➔ 双门禁校验 ➔ 海马体刷新 ➔ 交卷汇报。
- **Rule 8 (`v3.0.0`)**：`desktop-context` 侧边栏客户端 `256k` 硬锁水位监控、`◈` 压缩摘要徽章与 `[256.0k | 1.0M]` 双标尺实时切换契约，准确区分服务端 `1M` 模型上限与客户端 `256k` 自动压缩水位线。
- **Rule 9 (`v3.0.2`)**：子代理算术行号硬预算、`PARTIAL_HANDOVER` 熔断与 `Orchestrator` 接管红线 —— 主窗业务 `read_file <= 4 次 / 600 行` 并接管 `plan_execute_protocol` 禁 `Exploring` 深读；只读子代理必读 `<= 1,600 行`，施工子代理必读求和 `<= 1,200 行` / `<= 6 处` / 编辑 `<= 10 处`，超限主动 `PARTIAL_HANDOVER` 分段交棒，禁自检重读。
- **Rule 10 (`v3.0.2`)**：`256k` 硬件水位传感器与物理熔断 Hook (`context_guard_hook.py`) 及 `SESSION_RELAY.md` 跨窗无损接力契约 —— 幂等维护 `hooks.json` 且就地差分镜像免疫文件锁；直读 `<cid>.db` 识别压缩步自动复位水位，`72%` 油表预警、`84%~90%` 限 `<= 60` 行窄切片、`>= 90%` 硬熔断拦截并分流。
- **Rule 11 (`v3.0.4`)**：`desktop-context` 子代理容量监控、峰值留存与清场防误标 —— `discover_subagents_from_steps` 限 `TypeName+Prompt` 防日志污染并识别头部 `PARTIAL_HANDOVER`；`collect_subagent_telemetry` 留存 `peak_used_tokens` 且优先判 `last_reply_step > last_dispatch_step` 为 `completed`（防 `kill_all` 误标）；`buildCacheKey` 纳子库 `.db-wal` 支持 100 格下钻。
- **Rule 12 (`v3.0.5`)**：`Stop` Hook 与 `desktop-context` Sidecar 官方 `agentapi` 跨窗全自动满血接力 —— `handle_stop` 过滤 `USER_CANCELED`/子代理并按 `AUTO_RELAY: READY` 或 `>=72%` 水位 + 文件指纹幂等入队唤醒 `/poke-relay`，人类发言归零跳数；`sidecar.json` 开启交互权限，`relay_engine.mjs` 透传 `ANTIGRAVITY_PROJECT_ID` 调 `new-conversation` 并内置跳数熔断。
- **Rule 13 (`v3.0.6`)**：仿生左右脑双半球隔离、右脑双皮层、多源向量防串扰与跨部门联邦及胼胝体路由 —— 左脑 AST+守卫与 `hippocampus.db` 零受扰，右脑旁路落盘 `right_brain.db` 经 `neural_wakeup` Fail-Open 动态配额融合；皮层 A 识别代码围栏切分文稿章节并建稀有锚点突触，皮层 B 按 `last_byte_offset` 纯本地增量摄取情景卡并支持 `superseded_by` 废案压制；SQLite `float32` 余弦+IDF 防串扰，支持同项目跨部门联邦（本部门 `×1.20`）与异项目物理分库。
- **Rule 14 (`v3.0.7`)**：四合一可视化治理总控台 (`memory_dashboard.py`)、`1~100` 跳数弹性上限与 `SessionStart` 三明治简报 —— `CONSOLE_TABS` 四标签双端同源复用 `/api/hub` 与 `serve --open`（非监控页防 2s 轮询失焦、兄弟目录嗅探联邦批管、`_mask_secret` 脱敏与空密码保活、`status --ping` 验活）；`max_auto_hops` 解锁 `1~100`；新窗注入北极星+未封版 Git 安全带（干净态静默）+3 条余温（`<=1,500` 字）。
- **Rule 15 (`v3.0.8`)**：海马体护航 `O(1)` 接力、在途突触共振、四态同源与弹性水位 —— 禁盲读全表或滚雪球流水账；`detect_unsealed_sensitized_neurons`+`find_sensitized_incoming_synaptic_edges` 反向点火透传胼胝体；`record_relay_checkpoint` 去重+3 跳滚动+`0.90` 链；`handle_stop` 同源刷双脑，`buildAutoRelayPrompt <=4KB`+`neural_wakeup`；`warn_ratio [0.45,0.85]` 与大窗 `<=62%` 提前换窗。
- **Rule 16 (`v3.0.9`)**：仿生右脑星型单向汇报联邦（`spoke|hub|mesh`）SQL 硬墙、余温防串味与 `desktop-context` 一体化安装 —— `spoke` 在主查/`corpus_df`/1 跳突触全链路强锁 `dept_id`/`workspace_key`，`hub` 全域只读+`filter_dept`，时序边与 3 跳检查点锁同工作区同部门；开窗余温禁跨部门补齐；总控台提供三角色下拉/星型徽章持久化 `dept_roles`；10 文件白名单打包默认 7 端全自动装齐。
- **Rule 17 (`v3.0.10`)**：右脑批量云端向量补算与 Sidecar 15s 防抖睡眠整理 —— `embed_texts_batch` 接 Gemini(50)/OpenAI(32)/Ollama 批量失败降级逐条，`backfill_embeddings` 每批 `commit` 返 `remaining_pending`；`embed_backfill_all` 去重 0 待补秒退并存 `auto_backfill`；`main.mjs` 长耗时 120s+退避守护，`/poke-backfill` 轻推。
- **Rule 18 (`v3.0.11`)**：全局 `PreToolUse(run_command)` 物理防卡死与 `180s` 看门狗 —— 引号感知管道解析器零 DB 拦截缺路径 `rg`/`grep`/`findstr` 及 `pause`/`Read-Host`/无管道 `more`/`cmd /k`/交互 `git commit`（合法管道/引号零误杀）；非 `IsDaemon` 缺省自动 `overwrite` 注入 `NotificationTimeoutSeconds=180`，主子同等生效且 Fail-Open，双端挂载 `matcher: "run_command"`。
- **Rule 19 (`v3.0.12`)**：物理守卫债务审计 (`--guard-debt`)、反模式负向准入与动态行为门禁 (`--preflight --run-tests`) —— 强制反模式铁律具备非空 `scope` + `forbidden_pattern`（或显式 `guard_exemption`），`--strict-antipattern` 零容忍阻断缺口；`test_registry`/`test_commands` 由 `run_collected_tests` 以 `stdin=DEVNULL` + `timeout` 执行动态回归验证并保持 `v3.0.x` 100% 向后兼容。
- **Rule 20 (`v3.0.13`)**：声明式资产防污染 (`asset_hygiene_guards`)、防旁路守卫与 `pre-commit` 动态回归联动 —— 资产门禁强制走 `read_file_snapshot`（识别 `git rm --cached` 禁 `open()`）；守卫增 `forbidden_patterns`/`max_matches`/`must_be_guarded_by`；`pre-commit` 跑 `--auto-tests`（留跳过阀），全兼容 `v3.0.x`。
- **Rule 21 (`v3.0.14`)**：防前置短路守卫、定点唤醒全量展开与记忆漂移门禁 —— `neuron_audit.py` 增 `anti_short_circuit`（去字符串保行号+行重叠白名单+上限）；`neural_router.py` 对 `--target` 精确命中置顶全量展开免折叠截断；`memory_audit.py` 增 `check_unsynced_memory_drift`（`DEVNULL+timeout`）支持 `--strict-drift`。
- **Rule 22 (`v3.0.14`)**：Sidecar 僵尸栅栏、断连重连与按工作区模型锁定继承 —— `relay_engine.mjs`/`main.mjs` 实装 `isCurrentEndpointOwner`、断连重探活端点、自动清过期 `last_failed_job` 及 `newCid` 去回声；`resolveRelaySpawnModel` 按 `pinned>inherit>system` 继承前窗模型并经 `sanitizeRelayModelId` 落盘，双端同源 `set_model_policy` 与 `model-catalog.json`。
- **Rule 23 (`v3.0.14`)**：四级无冲突编排架构与右脑排除 `chat_archive` 原始流水账 —— 调度升级 L1/L2/L3-A(`run_workflow`)/L3-B(`auto-swarm`) 伴生分发，`context_report.py` 遥测纳管 `run_workflow`/`swarm`；`right_brain.py` 在 `EXCLUDED_DIR_NAMES` 与 `EXCLUDED_REL_PREFIXES` 永久排除 `chat_archive`/`docs/chat_archive/`，防污染与配额耗尽。
- **Rule 24 (`v3.0.15`)**：双引擎极致性能优化契约 —— 左脑 `neuron_audit.py` 共享 `FileAnalysisCache` 与两阶段 O(1) 符号检索（`is_html` 禁复用 `prestripped_active`、`test2` 21.5× 提速至 `1.47s`）；右脑 `right_brain.py` 实装 `episodic_archived` 零迁移冷归档（禁物理 `DELETE`）与双覆盖索引 + Top-200 延迟精排（10k 库 13.8× 提速至 `88.6ms`）；打包排除 `chat_archive`，98 单测护航。
- **Rule 25 (`v3.0.16`)**：全场景自动跨窗接力根治与零耦合换窗扩展契约 —— 优先读 `trajectory_metadata_blob` 消除无 `USER_INPUT` 主窗误杀；`resolve_effective_thresholds` 大窗联动 `62%→70%→78%`；`_clean_ws_path` 清洗 URI 与 `_log_hook_error` 滚动日志；方案 A 7 重门禁兜底 `<=3,800B` 薄交接单保守标 `STANDBY_READY`；`emitRelaySpawnedExtensions` 写事件流并派发 `on_relay_spawned` 钩子禁硬编码外部插件名。
- **Rule 26 (`v3.1.0`)**：v3.1.0 跨行业五大支柱契约 —— ① 左脑全品类解析 Markdown/JSON/YAML/SQL/Shell 并排 `chat_archive`；② 右脑 3 跳/结单折叠检查点与零依赖同义词桥接；③ `artifact_guards` 校验指标/文件/图像；④ `memory_seal`（第 7 MCP 工具）原子结单与回滚；⑤ `hub_broadcast` 槽位覆写、`spoke` 硬拒与 `600B` 开窗层。
- **Rule 27 (`v3.1.1`)**：仿生右脑万级全库向量直扫与 NumPy 批量点积契约：锁定 `VECTOR_PREFILTER_THRESHOLD/RERANK_TOP_K=20000`（12k/8k 槽）与 `HTTP_EMBED_TIMEOUT_SEC=4.5`（禁退回 `300`/`200`/`2.5`），超 20k 优先 `is_semantic`；新增 `_batch_dot_blobs_with_query` 矩阵点积（1k×768d `1.13ms<5ms`，无缝回退 `_dot_blob_with_query`），补 800 条跨部门零重字直扫单测（`158/158 PASS`）
- **Rule 28 (`v3.1.2`)**：仿生右脑本地 Ollama 显存释放与冷加载/预探针契约：锁定 `DEFAULT_OLLAMA_KEEP_ALIVE="3m"` 与 `15s/120s/0.35s` 分层超时（禁退化短超时或 `-1`/`forever`）；新增 `_probe_local_tcp_reachable` 离线 `<0.5s` 零 `urlopen` 短路降级并透传 `keep_alive`，补 3 项回归单测（`161/161 PASS`）。
- **Rule 29 (`v3.1.3`)**：仿生右脑本机回环零代理直连与发行手册单源对齐契约：双端锁定 `_LOOPBACK_HOSTS` 与 `_LOOPBACK_NO_PROXY_OPENER`（`ProxyHandler({})`），`_http_post_json` 按 `_is_loopback_http_url` 分流免疫系统代理（远端保留 `urlopen`）；`sync_and_pack.py` 增 `_sync_dist_readme`/`_verify_dist_readme_mirror` 纯 LF 镜像校验，图谱补 6 项 SSoT 与 10 道双向守卫（`164/164 PASS`）。
- **Rule 30 (`v3.1.4`)**：面板 Tab 4 实时表单免保存 Ping 验活与跨驱动源防串味：`right_brain.py` 双端增残留清洗（兼容 `AQ.*`）与 `.ping()` 脱敏诊断；`memory_dashboard.py` 基于 `temp_cfg` 免保存验活且留空复用磁盘密钥；`index.html` 增 Ollama 2560d 预设与实时载荷，`main.mjs` 走 `0o600` `--request-file`（`30/30=100%`、`177/177 PASS`）。
- **Rule 31 (`v3.1.5`)**：覆盖升级热重启、零缓存与三源镜像：`main.mjs`/`memory_dashboard.py` 强制 `no-store` 四头+`X-TTM-UI-Version`；`relay_engine.mjs` 增 `POST /shutdown-for-upgrade` 鉴权退场；`install.py` 双源 `main.mjs` 单 PID 热重启+Fail-Closed+原子 SHA-256；`sync_and_pack.py` 锁 10 文件三源全等与 11 项 SSoT（`31/31=100%`、`184/184 PASS`）。

---

## 三、近期核心版本演进精要 (Recent Major Versions: v3.0.0 ~ v3.1.5)

> 📜 **完整版本演进日志与排错细节详见冷归档**：[CHANGELOG_ARCHIVE.md](docs/CHANGELOG_ARCHIVE.md)

- **v3.1.5 (Rule 31 · 2026-12-11)**：根治覆盖升级旧 Sidecar 滞留与 WebView 旧缓存：增 `POST /shutdown-for-upgrade` 鉴权热退场、双源 `main.mjs` 单 PID 精准热重启、四项零缓存响应头与 `X-TTM-UI-Version` 徽标、10 文件 `installer/payload/plugins/desktop-context/` 物理三源镜像+原子回读自检、11 项 SSoT 与 10 道双向守卫（`31/31=100%`、`184/184 PASS`）。
- **v3.1.4 (Rule 30 · 2026-12-11)**：升级面板 Tab 4 实时表单免保存 Ping 验活（留空复用磁盘密钥并展示脱敏诊断）、新增 Ollama 2560d 一键预设与前后端跨驱动源防串味（兼容 `AQ.*`），含密钥请求走 `0o600` `--request-file`，补 9 道双向守卫（`30/30=100%`）并完成 v3.1.4 原子封版与 42KB 自动分卷（`177/177 PASS`）。
- **v3.1.3 (Rule 29 · 2026-12-11)**：修复仿生右脑本机回环受系统代理劫持隐疾（`_is_loopback_http_url` + `_LOOPBACK_NO_PROXY_OPENER` 双路分流），全量升级 6 份手册/脚本至 v3.1.3 并固化 `dist/README.md` 纯 LF 自动镜像与 6 项 SSoT 校验，完成母仓 2560 维换芯与通用包重打包（`164/164 PASS`）。
- **v3.1.2 (Rule 28 · 2026-12-11)**：加固仿生右脑本地 Ollama 向量底座：锁定 `keep_alive="3m"` 自动释显存与 `15s/120s` 冷加载超时，新增 `<0.35s` `_probe_local_tcp_reachable` 双栈预探针离线短路与 `--keep-alive` 回显，补 8 道双向守卫与 768d→2560d 重嵌等 3 项单测（`161/161 PASS`）。
- **v3.1.1 (Rule 27 · 2026-12-11)**：升级仿生右脑万级全库向量直扫（`20000/20000`，`12k/8k` 槽且超 20k 优先 `is_semantic`）、新增 `_batch_dot_blobs_with_query` NumPy 矩阵批量点积（1k×768d `1.13ms<5ms` 且无缝回退）、加固 `HTTP_EMBED_TIMEOUT_SEC=4.5` 防跨洋超时，补 800 条零重字直扫单测（`158/158 PASS`）。
- **v3.1.0 (Rule 26 · 2026-12-11)**：跨行业通用五大支柱落地 —— 左脑全品类文档/配置解析、右脑检查点折叠与零依赖同义词桥接、`artifact_guards` 产出物门禁、单卡原子结单 `memory_seal`（第 7 MCP 工具，自举封存 `v3.1.0`）与 `hub_broadcast` 置顶广播；三原型单测全绿（157/157 PASS）。
- **v3.0.16 (Rule 25 · 2026-12-09)**：全场景自动跨窗接力根治 —— 原生 `trajectory_metadata_blob` 子代理识别、大窗联动熔断 `62%→70%→78%`、全链路 `file://` URI 清洗与滚动日志、方案 A 7 重门禁自动兜底薄交接单（保守 `STANDBY_READY`）、`emitRelaySpawnedExtensions` 零耦合换窗扩展点；切分 `CHANGELOG_EPOCH_3_0_0_8.md`，146/146 单测全绿。
- **v3.0.15 (Rule 24 · 2026-12-08)**：P1/P2 双引擎优化与分卷 —— `neuron_audit.py` 引入 `FileAnalysisCache` 与两阶段符号检索（`test2` `31.60s➔1.47s` 21.5×、`memory` 2.76×）；`right_brain.py` 落地 `episodic_archived` 冷归档（CEO 实清 68 条释 204 KB）与双覆盖索引 Top-200 精排（10k 中位 `88.6ms` 13.8×）；打包排 `chat_archive`、切分 `RULES_EPOCH_10_16.md`，扩至 98 单测。
- **v3.0.14 (Rule 21~23 · 2026-12-08)**：落地工单 #144/#149（`anti_short_circuit` 防短路守卫、`--target` 命中全量展开与 `check_unsynced_memory_drift` 漂移门禁）、Sidecar 僵尸栅栏/断连重连/按工作区模型继承锁定（`resolveRelaySpawnModel` + 双端 `set_model_policy`）、L1/L2/L3-A/L3-B 四级编排与 `right_brain.py` 永久排除 `chat_archive`。

- **v3.0.13 (Rule 20 · 2026-11-29)**：落地 P0 工单 #114 Wave A（`memory_audit.py` 增 `asset_hygiene_guards` 资产防污染与 `git rm --cached` 暂存一致校验；`neuron_audit.py` 增 `forbidden_patterns`/`max_matches`/`must_be_guarded_by` 防旁路守卫与组合式 CLI；`pre-commit` 接入 `--auto-tests` 联动 `run_on_precommit`），自举 6 道防旁路守卫并全绿验收。
- **v3.0.12 (Rule 19 · 2026-11-26)**：落地 P0 工单 #72 防铁律退化底座（`neuron_audit.py` 增 `--guard-debt`、`--strict-antipattern` 反模式负向准入及 `--preflight --run-tests` `DEVNULL+timeout` 动态门禁，兼容 `v3.0.x`）；切分 `RULES_EPOCH_1_9.md` 分卷并升级 `PROJECT_NEURONS.json` 双向守卫，跑通 55/55 单测。
- **v3.0.11 (Rule 18 · 2026-11-25)**：落地 P0 工单 #56 全局 `PreToolUse(run_command)` 物理防卡死底座（引号感知解析零 DB 拦截 Windows non-TTY stdin 死锁与交互阻塞，非守护缺省自动 `overwrite` 注入 `NotificationTimeoutSeconds=180` 看门狗，主子同等生效且 Fail-Open），双端同源挂载 `matcher: "run_command"` 并新增 `test_run_command_guard.py`，跑通 71/71 单测。
- **v3.0.10 (Rule 17 · 2026-11-25)**：实装右脑批量云端向量 50× 补算引擎（`embed_texts_batch` 接 Gemini/OpenAI/Ollama 批量 + 每批即时 `commit` 防回滚，`memory` 55 条 10.76s 清零）、`embed_backfill_all` 去重零开销巡检与 `auto_backfill` 开关、Sidecar 120s 长耗时分流及 `POST /poke-backfill` + `startAutoBackfillDaemon` 15s 防抖静默睡眠整理，跑通 61 项单测。
- **v3.0.9 (Rule 16 · 2026-11-25)**：实装仿生右脑星型单向汇报联邦（`spoke|hub|mesh` SQL 物理硬墙、跨部门 1 跳突触拦截、`SessionStart` 开窗余温防串味、`🌐 跨部门联邦` 三角色下拉/智能预选/`👑📡🔗` 徽章与 `dept_roles` 持久化）及 `desktop-context` 10 文件单源打包 7 端一体化一键自动安装（支持 `--no-context-monitor` 与 `--uninstall`），跑通 55 项单测。
- **v3.0.8 (Rule 15 · 2026-11-18)**：实装在途致敏双向突触共振（`detect_unsealed_sensitized_neurons` + `find_sensitized_incoming_synaptic_edges` + 胼胝体透传）、右脑 `record_relay_checkpoint` 3 跳去重检查点、`handle_stop` 四态同源双脑保鲜、`buildAutoRelayPrompt <=4KB` 薄交接单及全栈 `warn_ratio [0.45,0.85]` 滑块（大窗 `<=62%` 提前换窗），跑通 51 项单测。
- **v3.0.7 (Rule 14)**：实装零依赖可视化治理引擎 `memory_dashboard.py` 与 `CONSOLE_TABS` 四标签总控台（Sidecar `/api/hub` + `serve --open` 双端同源、2s 轮询防失焦、兄弟目录联邦批管、密钥脱敏保活与 `status --ping` 真实验活），全栈解锁 `max_auto_hops` `1~100` 弹性上限，落地 `SessionStart` 北极星+未封版 Git 安全带+对话余温三明治简报，补齐 42 道物理守卫并跑通 46 项单测验收。
- **v3.0.6 (Rule 13)**：实装仿生右脑双皮层引擎 `right_brain.py`（文稿章节树 + `Stop` 钩子 `last_byte_offset` 增量情景网 + `superseded_by` 废案压制 + SQLite `float32` 多源向量防串扰 + `memory_federation.json` 同项目跨部门联邦）与胼胝体 Fail-Open 动态配额融合，扩展 MCP/DeepSeek 6 工具与脚手架联邦绑定，增设第 5 大神经元及 4 道守卫（共 38 道），跑通 12 项右脑单测 + 24 项 Sidecar 单测验收。
- **v3.0.5 (Rule 12)**：实装 `Stop` Hook + `desktop-context` Sidecar 官方 `agentapi` 跨窗全自动满血接力闭环（`handle_stop` 指纹幂等入队与人类发言归零跳数、`sidecar.json` 交互授权、`relay_engine.mjs` 透传 `ANTIGRAVITY_PROJECT_ID` 派生同工作区新窗及 Win 直调 `language_server.exe`、`max_auto_hops=5` 熔断与 `.relay-bar`），跑通 6 组 Hook + 24 项单测并补至 34 道守卫。
- **v3.0.4 (Rule 11)**：修正 `collect_subagent_telemetry` 收工 `kill_all` 清场误标优先级（优先判定 `last_reply_step > last_dispatch_step` 为正常完结 `completed` 绿色 `✓` 区别于半途强杀 `killed` 红色 `✕`），补齐双分支单测与第 30 道代码守卫；在 `installer/README.md` 与根 `README.md` 增补存量半途老项目无损接入指南及「先同步记忆再提交 Git」黄金闭环 SOP。
- **v3.0.3 (Rule 11)**：实装 `desktop-context` 子代理实时窗口容量监控面板与一键下钻观测（`discover_subagents_from_steps` 防日志污染精准发现、`collect_subagent_telemetry` 压缩前历史峰值 `peak_used_tokens` 留存、`main.mjs` 子库 `.db-wal` 穿透缓存键，以及 `index.html` 运行态 `72%/84%` 脉冲进度条、完结徽章折叠与零延迟 100 格点阵下钻切换）。
- **v3.0.2 (Rule 9 ~ Rule 10)**：实装主窗 `<= 4 次 / 600 行` 硬封顶与 `Orchestrator` 规划态协议接管、子代理算术行号硬预算及 `PARTIAL_HANDOVER` 熔断；新增纯标准库 `256k` 硬件水位传感器 `context_guard_hook.py`（压缩复位 + 三级熔断阀门 + `SESSION_RELAY.md` 跨窗接力）、`hooks.json` 幂等挂载与 `_sync_tree_clean` 就地差分防文件锁，跑通 5 组端到端沙箱冒烟。
- **v3.0.1 (Rule 5 ~ Rule 7)**：完成 `D:\Agentworkspace\kiro-project\memory` Git 研发母仓建制；编写 `tools/sync_and_pack.py` 实现与 `~/.gemini/config/` 双向无损同步、确定性 `.zip` 打包及 7 端 + PowerShell 启动器隔离冒烟；根治 PowerShell 标量切片挂死与 WinPS 5.1 编码吞引号 Bug；在 7 端全局规则中全面实装 `> 3,000` 行巨石文件施工颗粒度硬限、阶段间行号重校准与五步封版 SOP。
- **v3.0.0 (Rule 1 ~ Rule 4, Rule 8)**：首创三级记忆进一退一滑动窗口 + 45KB 字节墙双控底盘、全域作用域 `neuron_audit.py`、海马体 FTS5 `byte_offset` 索引与丘脑 Stdio MCP 路由器、7 端通用安装器，以及 `desktop-context` 侧边栏 `256k` 预算硬锁与 `[256.0k | 1.0M]` 双标尺改造。

---

## 四、当前全局状态与下一步推进路线 (Current Status & Next Steps)

### 阶段交付状态：
- **已交付基线**：已完成五大核心资产与 5 大有向突触神经元建模、v3.1.5 本地 Ollama 显存释放 (`keep_alive=3m`)/冷加载分层超时 (`15s/120s`)/`<0.35s` 预探针短路、万级全库向量直扫 (`20k`) 与 NumPy 批量点积、跨行业五大支柱、自动跨窗接力根治、双引擎提速、防卡死/防旁路/漂移门禁及 161/161 单测与 7 端打包冒烟 (`v3.1.5`)；
- **健康水位**：已完成 `Rule 10~16` 分卷归档至 `docs/rules/RULES_EPOCH_10_16.md` 与 `v3.0.0~v3.0.8` 日志分卷归档至 `docs/changelogs/CHANGELOG_EPOCH_3_0_0_8.md`，热中枢与全部冷归档均远低于 `42 KB` 预警线，`neuron_audit.py` 与 `memory_audit.py` 双门禁 `0 错误、0 警告`，`hippocampus.db` 铁律覆盖率 `100%`。

### 下一步推进清单：
1. **跨语言 AST 符号解析深化**：增强 `neural_indexer.py` 对 Python 多行函数签名末尾行号闭合及 TypeScript/Rust 嵌套泛型方法的区间精度；
2. **总控台第 5 扩展标签与联邦拓扑图谱**：基于 `CONSOLE_TABS` 插槽架构按需扩展跨部门记忆命中热力图与神经元突触可视化检索标签；
3. **实战反馈持续反哺**：在跨项目实战（如 `test2` 与跨部门作战室工程）中验证仿生右脑联邦共享、三明治开窗简报与跨窗自动接力，通过 `tools/sync_and_pack.py --pull-live` / `--push-live` 持续沉淀新铁律；
4. **7 端跨客户端三梯队无感接力兜底**：在 Antigravity 方案一基线上，按需扩展 T2 终端代理外层满额换窗守护器（`ttm_autorun.py` 监控 `AUTO_RELAY: READY` 自动重启 `claude` / `codex` / `gemini` / `deepseek` 全新进程）+ Claude Code `SessionStart(compact)` 钩子自动重装 + T3 封闭 IDE（Cursor/OpenCode）压缩后首轮自检重读 `SESSION_RELAY.md` 软规则兜底。

---

## 五、新会话无缝交接引导词 (New Session Kickoff Prompt)

在 Antigravity 左侧栏挂载 `D:\Agentworkspace\kiro-project\memory` 开启全新对话时，发送以下引导词即可瞬时满血接续：

```text
我们正在推进 Lossless 3-Tier Memory & Context Governance Hub 研发母仓的迭代开发。
本仓收纳了 three-tier-memory 左右脑混合核心引擎 (含在途致敏双向突触共振、right_brain.py 与 memory_dashboard.py)、7 端通用安装器 (installer/)、256k 硬件水位熔断/run_command 物理防卡死/四态双脑保鲜/三明治简报 Hook 及 desktop-context 四标签治理、`45%~85%` 水位滑块与自动跨窗接力侧边栏 (plugins/desktop-context/)：
1. 当前已验证稳态基线 `v3.1.5`，受 31 大底层工程铁律 (Rule 1 ~ Rule 31) 与 5 大有向突触神经元双核门禁保护（184 项单测护航）；
2. 修改复杂源码或查阅业务文稿前请先调用 neural_wakeup MCP（或 python tools/neural_router.py wakeup）获取精确行号与 <6KB 联合微胶囊，禁盲读大文件；
3. 母仓通过 python tools/sync_and_pack.py 支持 --pull-live / --push-live 与本机 ~/.gemini/config/ 双向同步，以及 --pack --verify 重新构建 dist/three-tier-memory-v3.0-universal-bundle.zip 并执行 7 端 + 硬件 Hook + 全量单测隔离冒烟；
4. 本次会话核心目标：[请在此填写你的新需求或优化点]。
请读取 PROJECT_HANDOVER.md 恢复工程上下文，并汇报当前基线状态与执行方案。
```
