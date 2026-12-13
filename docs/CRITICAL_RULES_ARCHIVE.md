# Lossless 3-Tier Memory & Context Governance Hub - 底层工程血泪规则全量详案归档 (Rule 24 ~ Rule 31)

> **归档与字节水位红线 (v3.1.5)**：本文件为母仓底层工程铁律的**当前活跃纪元冷归档主档**。
> - 严格执行 **行数 (`<= 800 行`) + UTF-8 字节 (`<= 44.0 KB` / 硬上限 `45.0 KB = 46,080 B`)** 双控守护，确保 100% 适配 AI 单次 `read_file` 窗口零截断；
> - 当活跃主档逼近 `42 KB` 或突破半纪元（每 25~50 条）时，将历史详案切分封存至 `docs/rules/RULES_XXX_YYY.md`，并运行 `python tools/neural_indexer.py --force` 刷新海马体 `byte_offset` 切片坐标。

---

## 铁律全景索引与纪元分卷指引

- **全量单行雷达总表 (Rule 1 ~ Rule 31)**：详见 [RULES_RADAR_INDEX.md](RULES_RADAR_INDEX.md)
- **已归档早期纪元 (Rule 1 ~ Rule 9)**：详见 [RULES_EPOCH_1_9.md](rules/RULES_EPOCH_1_9.md)
- **已归档中早期纪元 (Rule 10 ~ Rule 16)**：详见 [RULES_EPOCH_10_16.md](rules/RULES_EPOCH_10_16.md)
- **已归档历史纪元 (Rule 17 ~ Rule 23)**：详见 [RULES_EPOCH_17_23.md](rules/RULES_EPOCH_17_23.md)
- **当前活跃纪元 (Rule 24 ~ Rule 31)**：详见下文实时记录

---

## 当前活跃纪元详案 (Active Critical Engineering Rules)

### Rule 24: 左脑 `neuron_audit.py` 单次分析缓存/两阶段符号检索（21.5× 提速）与右脑 `right_brain.py` 零迁移情景冷归档/零 overflow 覆盖索引 Top-K 精排（13.8× 提速）性能契约 (CRITICAL·v3.0.15)
- **踩坑血泪**：
  1. **巨石工程下 `neuron_audit.py` 重复扫描与负向后行断言拖垮提交门禁**：在 `test2`（`1,348` 道守卫 / `4.03 MB` 巨石文件 `exportdxf.rb`）实测中，单次校验耗时高达 `31.60s`——主瓶颈集中于 `anchor_symbols` 负向后行断言正则禁用 Python Boyer-Moore 预筛（占耗时 `87%`）、双重注释剥离、对同文件执行 `732` 次整文件 `splitlines()`、逐字符字符串遮罩以及 `re._cache` 512 槽高频逐出；
  2. **右脑 `right_brain.db` 长周期无限膨胀与 SQLite `12 KB` BLOB overflow 页扫描拖慢召回**：多部门长周期运行后，海量陈旧情景卡携 `3072` 维 `float32` 向量（`12 KB/行`）堆积使库体积膨胀至百 MB 级；若 `recall_right_brain` 在主查询直接读取含 `embed_vec` 列的宽表，SQLite 必须遍历整条 `12 KB` BLOB overflow pages 链，导致 `10,000` 节点大库单次召回耗时超过 `1.2s`，而粗暴执行物理 `DELETE` 又会毁坏历史审计轨迹与强关联知识边。
- **底层防线与工业级规范**：
  1. **P1 左脑 `FileAnalysisCache` 与两阶段 O(1) 符号检索（`{tools,installer/.../scripts}/neuron_audit.py`）**：
     - `validate_graph` 与 `cmd_preflight` 共享 `FileAnalysisCache`（统一 `/` 路径归一、惰性符号区间解析、预编译正则池免疫 `re._cache` 512 槽逐出、O(1) `span_index` 查表与状态机快路径）；
     - `anchor_symbols` 走两阶段 O(1) 等价检索：Pass 1 预建全文件标识符 token 集合实现零假阳性快筛 + Pass 2 C 级 `str.find` 校验精确左右词法边界保证零假阴性；
     - **物理红线**：`.html`/`.htm`（`is_html=True`）**严禁复用 `prestripped_active`**（防跳过 `<script>` 标签剥离）；`validate_graph` 函数体**必须保留 `_mask_string_literals_preserve_lines` 显式引用**满足 Rule 21 守卫。实测 `test2` `31.60s ➔ 1.47s`（**21.5× 提速**，输出 SHA-256 比特级一致），`memory` `728.7ms ➔ 264.2ms`（**2.76×**）；
  2. **P2 右脑零迁移情景冷归档（`{tools,installer/.../scripts}/right_brain.py`）**：
     - 实装 `compact_episodic_nodes` / `_compact_episodic_in_conn` 与 CLI `compact-episodic`，以零 schema 迁移的 `node_kind='episodic_archived'` + 清空 `embed_vec`（释放 `12 KB/行` 且永不重算）按龄（默认 `>30d`）与按容量（默认 `>200 条/部门`）双条件无删表折叠；
     - **物理保护红线**：永久保护 `semantic`、最近 `80` 条、`pinned`/`protected`/`relay_checkpoint` 节点及 `memory_edges(weight >= 0.85)` 强边，**严禁物理 `DELETE` 毁坏审计轨迹**；`ingest_transcript_incremental` 超 `220` 条自动触发，`backfill_embeddings` 与 `recall_right_brain`（含 1-hop）统一排除已归档卡；CEO 线上联邦库实测清理 `68` 条超容旧情景卡释放 `204 KB`；
  3. **P2 右脑零 overflow 覆盖索引与双池 Top-200 延迟精排（`{tools,installer/.../scripts}/right_brain.py`）**：
     - `_ensure_schema` 幂等创建双覆盖索引 `idx_memory_nodes_meta_cover` / `idx_doc_sections_meta_cover`；`recall_right_brain` 拆主查询（仅取 `embed_vec` 前元数据列）+ 覆盖索引元查询彻底跳过 SQLite `12 KB` BLOB overflow pages 链遍历，配合 `_fast_json_list` 短路空 `"[]"`；
     - 小库（`<= 300`）全量直通保零重叠同义词召回；大库（`> 300`）采用词法/耦合池（`150` 席）∪ 零重叠语义/近期保底池（`50` 席）= Top-200 分批延迟回查 BLOB 精排（全程复用 Rule 16 `spoke` 部门 SQL 硬墙），配可选 `numpy` 零拷贝点积与 `map(operator.mul)` 纯 Python 回退；实测 `10,000` 节点 × `3072` 维（`123.4 MB`）大库中位 **`88.6 ms`**（**13.8× 提速**，5 次压测均 `< 100 ms`）；
  4. **打包目录隔离对齐与 98 项回归单测护航（`tools/sync_and_pack.py` & `tools/tests/`）**：`sync_and_pack.py` 的 `IGNORE_DIR_NAMES` 纳入 `"chat_archive"` 与 `.gitignore` / Rule 23 对齐；新增 `tools/tests/test_neuron_audit_perf_cache.py`（6 项）并扩充 `tools/tests/test_right_brain.py`（+4 项），母仓回归单测总数扩充至 **`98` 项**。

### Rule 25: 全场景自动跨窗接力根治、原生 `trajectory_metadata_blob` 子代理识别、大窗联动熔断、URI 清洗与零耦合换窗扩展契约 (CRITICAL·v3.0.16)
- **踩坑血泪**：
  1. **纯系统消息主窗被误判为子代理惨遭短路豁免**：旧版仅靠 `user_steps == 0` 启发式区分顶层主窗口与子代理沙箱，导致纯系统消息/无人工 `USER_INPUT` 的自动化顶层主窗（如后台派单或消息总线唤醒会话）在 `context_guard_hook.py` 与 `context_report.py` 中被误杀识别为子代理，直接跳过停机换窗入队与主窗水位护航；
  2. **大窗口 `62% → 84%` 长达 `22%` 真空带与弱豁免措辞致模型拖延不换窗**：当 `>= 450k` 大窗模型生效 `eff_warn = 0.62`（或用户滑块拉低预警水位）时，旧软/硬熔断仍停留在 `0.84` / `0.90`，且 `PreInvocation` 提示带有「若跨阶段任务无法单轮收尾」的豁免语，导致模型持续在 `62%~84%` 真空带硬撑、直至撞墙仍未落盘 `SESSION_RELAY.md`；
  3. **`file://` URI 路径失配、静默吞异常黑盒与业务强耦合风险**：部分宿主事件回调以 `file:///D:/...`、`%20` 编码、`file://localhost/` 或 UNC URI 传递工作区路径，未清洗直接拼路径会导致 `.memory_cache/SESSION_RELAY.md` 与 Git 寻址静默失效；Hook Fail-Open 直接吞异常缺乏滚动日志难以排障；且若将外部业务插件同步逻辑硬编码进通用 `relay_engine.mjs`，会严重破坏通用底层底座的零耦合与多环境可移植性。
- **底层防线与工业级规范**：
  1. **原生 `trajectory_metadata_blob` 子代理识别与向后兼容（`context_guard_hook.py` & `context_report.py`）**：
     - `context_guard_hook.py`（`inspect_db` / `compute_context_state`）与 `context_report.py`（`_read_trajectory_metadata` / `load_trajectory` / `is_subagent_trajectory`）优先读取 `.db` 表 `trajectory_metadata_blob`（field 5 `parentConversationId`、field 8 `subagentSpec`、field 17 `nestingDepth`），彻底消除纯系统消息/无人工 `USER_INPUT` 自动化主窗被误杀短路的问题；
     - 面对无表/空表旧库安全回退 `user_steps == 0` 启发式，且 `context_report.py` 严格保留 `load()` 2-tuple 签名向后兼容；
  2. **大窗自适应软/硬熔断分段联动（`resolve_effective_thresholds`）**：
     - 当 `eff_warn < WARN_RATIO`（如 `>= 450k` 大窗 `0.62` 或用户拉低滑块）时采用分段联动计算：`eff_soft = min(0.84, round(eff_warn + 0.08, 2))`、`eff_hard = min(0.90, round(eff_soft + 0.08, 2))`（512k/1M 默认 `62% → 70% → 78%`），彻底消灭 `62% → 84%` 22% 无硬约束真空带，同时 `256k` 默认 `72% → 84% → 90%` 保持 100% 零回归；
  3. **全链路 `file://` URI 清洗与 Fail-Open 滚动日志（`context_guard_hook.py`）**：
     - 新增 `_clean_ws_path`（兼容 `file:///D:/`、`%20`、`file://localhost/` 与 UNC 路径）并接入 `SessionStart` / `PreInvocation` / `PreToolUse` / `Stop` / `main` 全链路；
     - 新增 `_log_hook_error` 写入 `context_relay/relay_hook.log`（超过 `256 KB` 时按行对齐截留尾部 `64 KB`），严守 Fail-Open 原则同时彻底告别静默排障黑盒；
  4. **方案 A：两档强提示 + 超软红线 `Stop` 7 重门禁自动兜底合成薄交接单（`handle_pre_invocation` / `handle_stop` / `buildAutoRelayPrompt`）**：
     - `handle_pre_invocation` 在 `[eff_warn, eff_soft)` 档彻底废除「若跨阶段任务无法单轮收尾」豁免语，`>= eff_soft` 档升级为软熔断自动兜底预告；
     - `handle_stop` 通过 **7 重门禁**（非子代理、无 `AUTO_RELAY: OFF` 显式阻断、超 `eff_soft`、`enabled=True`、有效 `cid/ws`、同 `cid` 防循环锁 `auto_synthesized_cids` 留 `40` 条 + `jobs` 去重、`next_hop <= max_hops`）原子合成 `<= 3,800 B` 薄交接单自动入队换窗；
     - **防重做安全红线**：自动合成单保守默认标记 `AUTO_SYNTHESIZED: STANDBY_READY`（配合 `SessionStart` 与 `relay_engine.mjs` `buildAutoRelayPrompt` 严禁新窗重复执行已完成操作），仅在 `MAX_TOKEN_BUDGET_EXCEEDED` / `MAX_INVOCATIONS` 异常终止或含 `PARTIAL_HANDOVER` / 未勾选清单时才标注 `IN_PROGRESS` 自动接续；
  5. **零耦合通用换窗扩展点（`relay_engine.mjs` `emitRelaySpawnedExtensions`）**：
     - 换窗派生成功后，于独立 `try/catch` Fail-Open 内原子写入 `last_relay_event.json` + 滚动追加 `relay_events.jsonl`（上限 `<= 200 行` / `128 KB`），并按序去重非阻塞派发 `AGY_RELAY_ON_SPAWN_HOOK` / `state.on_relay_spawned_hook` / `hooks/on_relay_spawned.{py,mjs,js}`（传递 `stdin` 事件 JSON 与 `AGY_RELAY_*` 环境变量）；
     - **物理零耦合红线**：通用接力底座中**严禁硬编码任何外部业务插件名（如 `ceo-war-room`）或特定盘符**，外部业务系统一律通过事件文件或扩展钩子零侵入订阅。

### Rule 26: v3.1.0 跨行业通用五大支柱底座契约：全品类左脑文档/配置解析、右脑过程检查点折叠与离线双语/图谱同义词桥接、通用产出物门禁、单卡原子结单分账引擎与星型联邦置顶单向广播 (CRITICAL·v3.1.0)
- **踩坑血泪**：
  1. **纯非代码/配置型仓库左脑失明**：旧版左脑符号解析器仅面向传统编程语言，面对纯 Markdown/JSON/YAML/SQL/Shell 管理或配置仓库时扫描符号数为 `0`，导致章节级精确行号定位与章节作用域守卫无法生效；
  2. **跨轮过程检查点积灰与离线词汇鸿沟**：高频换窗沉淀的在途 `relay_checkpoint` 若滑出 3 跳窗口或封版后不及时折叠清除待补算标记，会长期占位并稀释召回精度；同时在纯本地离线检索下，中英术语或图谱同义词缺失桥接易造成零重叠漏召；
  3. **多维产出物基线缺统一门禁且多档封版手写易错**：工程迭代常需校验 JSON 指标阈值、发行包体积或渲染图像尺寸/非空白基线，但传统代码正则无法覆盖非代码产物；同时手工依次修改四档记忆、分卷、版本号与刷双脑极易遗漏单源锚点或撞穿 45KB 字节墙；
  4. **星型联邦缺少自上而下置顶指令通道**：此前 `spoke | hub | mesh` 仅打通了子仓向总控的单向汇聚，总控仓无法向子仓下发按槽位幂等覆写的全局战略红线广播，且开窗简报缺少低开销置顶层。
- **底层防线与工业级规范**：
  1. **支柱一·跨行业全品类左脑文档/配置解析 (`neuron_audit.py` + `neural_indexer.py`)**：`neuron_audit.py` 的 `_parse_markdown_heading_spans` 与 `parse_code_symbols` 原生支持代码围栏感知的 Markdown 标题章节栈、JSON/YAML 键路径、SQL 定义与 Shell 函数符号提取，完整赋能 Markdown 章节 `scope` 正负双向守卫；`neural_indexer.py` 定义 `INDEXABLE_STRUCTURED_DOC_EXTS` 扩展全品类索引，并通过 `EXCLUDED_DOC_REL_PREFIXES` 永久排除冷归档分卷与 `chat_archive` 原始流水账；
  2. **支柱二·右脑过程检查点折叠与零依赖双语/图谱同义词桥接 (`right_brain.py` + `neural_router.py`)**：`record_relay_checkpoint` 对滑出 3 跳窗口的旧检查点即时写入 `superseded_by` 并置 `embed_pending = 0`，结单封存时经 `_collapse_dept_relays_in_conn` 自动折叠在途检查点；新增 `expand_offline_synonyms`（应用 `OFFLINE_SYNONYM_DAMPING` 阻尼衰减），纯本地零依赖加载通用双语词根、`PROJECT_NEURONS.json` 神经元语料及可选仓内 `MEMORY_SYNONYMS.json`（严禁发起外部 HTTP 请求或硬编码特定行业/公司专名），并由 `neural_router.py` 经 `_expand_offline_synonyms_safe` 安全联动左脑检索；
  3. **支柱三·通用产出物与视觉基线门禁 (`neuron_audit.py` `artifact_guards`)**：在 `PROJECT_NEURONS.json` 支持根级与神经元级声明式 `artifact_guards`，由 `evaluate_artifact_guards` 统一校验 `json_metric`（点路径指标算子）、`file_check`（字节区间）与 `image_check`（纯标准库 `_probe_image_dimensions` 解析 PNG/JPEG/GIF/BMP/WebP 尺寸，ROI 像素检测在缺少 Pillow 时以 `pillow_unavailable_skipped` 优雅降级），支持 `--verify-artifacts` 与 `--strict-artifacts`（缺失即阻断）；
  4. **支柱四·单卡一键原子结单分账引擎 (`memory_seal.py` / `seal_memory.py` + `neural_mcp_server.py` + `sync_and_pack.py`)**：`seal_memory_card` 接收单张结构化 JSON 结单卡，单命令原子完成四档记忆更新、`BYTE_WALL_EXCEEDED` 42KB 预检与 `--auto-split` 自动半纪元分卷、单源版本号同步、`memory_audit`/`neuron_audit` 双门禁校验（所有子进程强传 `stdin=subprocess.DEVNULL` 与超时，任一失败立即 `rolled_back` 全量回滚）、左脑海马体刷新及右脑共识沉淀与在途检查点折叠；接入 `neural_mcp_server.py` 第 7 工具 `memory_seal`，并由 `sync_and_pack.py` 维护 `"seal_memory.py": "memory_seal.py"` 双端同源分发；
  5. **支柱五·星型联邦置顶单向广播 (`right_brain.py` + `context_guard_hook.py`)**：`memorize_node` 支持 `hub` 角色按 `slot` 签发 `hub_broadcast` 置顶全局广播（同槽旧广播自动标 `superseded_by` 幂等覆盖），`spoke` 角色尝试越权发送广播立即抛出 `PermissionError` 物理硬拒；`recall_right_brain` 与 `list_active_hub_broadcasts` 在严守 `spoke` 间私有记忆 SQL 隔离墙的同时精准穿透放行激活态 `hub_broadcast`；`context_guard_hook.py` 新增 `_extract_hub_broadcast_layer` 接入 `SessionStart` 三明治简报，非联邦仓库 0 开销早退且开窗置顶广播严格截断于 `600` 字节内。

### Rule 27: 仿生右脑万级全库向量直扫基线、NumPy 连续矩阵批量点积加速与 4.5s 跨洋冷握手超时加固契约 (CRITICAL·v3.1.1)
- **踩坑血泪**：
  1. **旧版 300/200 小阈值截断跨部门零重字口语语义召回**：此前 `VECTOR_PREFILTER_THRESHOLD = 300`、`VECTOR_RERANK_TOP_K = 200` 在节点数突破数百条后即提前激活词法预筛；当用户以完全零字面重叠的口语化提问跨部门检索历史语义结晶时，目标节点在词法池得分为 `0` 且易被近期的零散情景卡挤出 `50` 条保底槽，导致高相关向量节点未进入精排即被误杀漏召；
  2. **Python 逐条解包点积在万级直扫下形成算力瓶颈**：放宽全库直扫至万级规模后，逐条调用单向量点积会产生上万次 Python 函数调用与零散缓冲区解析开销；
  3. **`2.5s` 云端嵌入超时在跨洋冷握手场景易临界失败**：单次查询向量化请求若遭遇 TLS 跨洋冷握手波动，`HTTP_EMBED_TIMEOUT_SEC = 2.5` 容易在临界点超时并静默回退至纯词法 `local_idf`，使零重字语义检索退化失灵。
- **底层防线与工业级规范**：
  1. **万级全库向量直扫与超阈值语义结晶优先基线 (`right_brain.py` 双端同源)**：将常量基线永久升级并锁定为 `VECTOR_PREFILTER_THRESHOLD = 20000`、`VECTOR_RERANK_TOP_K = 20000`、`VECTOR_RERANK_LEX_SLOTS = 12000`、`VECTOR_RERANK_ANCHOR_SLOTS = 8000`（母仓 `tools/right_brain.py` 与 `installer/payload/skills/three-tier-memory/scripts/right_brain.py` 双端守卫，负向严禁退回 `300`/`200`）；当超大规模库 `> 20,000` 触发兜底保底槽排序时，强制以 `(is_semantic, is_doc, ts)` 优先保障长期 `is_semantic` 语义结晶不被近期碎片记录挤出；
  2. **NumPy 连续缓冲区矩阵批量点积加速与无缝回退 (`_batch_dot_blobs_with_query`)**：新增 `_batch_dot_blobs_with_query` 将 `recall_right_brain` 召回批次内的合法长度 `float32` BLOB 合并为连续字节块，经 `_np.frombuffer(buf, dtype="<f4").reshape(N, dim)` 与单次 BLAS 矩阵-向量乘法 `(mat @ q_arr).tolist()` 批量计分（1,000×768 维实测中位耗时 `1.13 ms`，远低于 `5 ms` 红线）；面对异常长度 BLOB、NumPy 缺失或矩阵计算异常，自动逐条无缝回退 `_dot_blob_with_query` 维持零依赖纯标准库可用性；
  3. **跨洋冷握手超时加固 (`HTTP_EMBED_TIMEOUT_SEC = 4.5`)**：将单次嵌入请求超时由 `2.5` 提升至 `4.5` 秒（负向严禁退回 `2.5`），显著降低跨洋冷连接误降级至 `local_idf` 的概率，同时保持 Fail-Open 兜底不阻塞主链路；
  4. **800 条跨部门零重字口语直扫回归验收**：在 `tools/tests/test_right_brain.py` 补齐 `test_full_vector_direct_scan_800_cross_dept_zero_lexical_and_numpy_batch`，实测 800 条跨部门库下零词面重叠口语查询直扫 Top-1 精准命中、矩阵批量点积与纯 Python 逐条回退数值对齐，全仓单测基线达 `158/158 PASS`。

### Rule 28: 仿生右脑本地 GPU 向量底座 Ollama 显存自动释放、冷加载超时宽限与本机回环极速预探针降级契约 (CRITICAL·v3.1.2)
- **踩坑血泪**：
  1. **本地向量模型长驻显存引发多任务 GPU 抢占**：旧版 Ollama 请求体未透传 `keep_alive`，默认 5 分钟以上乃至配置为永驻（`-1`/`forever`）时，大模型权重长期霸占本机显存，挤占其余并发本地推理或图形任务资源；
  2. **云端短超时 (`4.5s`/`30s`) 误杀本地大模型冷加载**：首次将多十亿参数本地嵌入模型从磁盘装载至 GPU 显存往往耗时 5~15 秒，批量补算高维向量在冷启与长队列下亦可能超过 30 秒；沿用云端 `HTTP_EMBED_TIMEOUT_SEC = 4.5` / `HTTP_EMBED_BATCH_TIMEOUT_SEC = 30.0` 会频繁在冷加载中途误判超时、静默降级至词法 `local_idf`；
  3. **直接拉高超时导致 Ollama 未启动时主链路长时卡顿**：若仅放宽超时而无前置探测，当本地 Ollama 服务未运行或端口不可达时，Windows 双栈 `localhost` 解析与 HTTP 重试可能阻塞数秒至十余秒，拖慢常规唤醒与后台补算。
- **底层防线与工业级规范**：
  1. **Ollama 显存自动释放与分层超时常量锁死 (`right_brain.py` 双端同源)**：固定模块常量 `DEFAULT_OLLAMA_KEEP_ALIVE = "3m"`、`OLLAMA_EMBED_TIMEOUT_SEC = 15.0`、`OLLAMA_EMBED_BATCH_TIMEOUT_SEC = 120.0`、`OLLAMA_CONNECT_PROBE_TIMEOUT_SEC = 0.35`（母仓 `tools/right_brain.py` 与 `installer/payload/skills/three-tier-memory/scripts/right_brain.py` 双向正/负守卫，严禁退化为短超时或默认永驻 `-1`/`forever`）；配置链路 `load_right_brain_config`/`save_right_brain_config`/`EmbeddingAdapter`/`config --keep-alive` 支持用户显式覆盖并由 `status` 回显；
  2. **本机回环双栈受控预探针 (`_probe_local_tcp_reachable`)**：经 `urllib.parse.urlparse` 判定 `127.0.0.1`/`localhost`/`::1` 回环地址（非回环主机直接返回 `True` 放行），对 `localhost` 采用 IPv4 优先 + 剩余墙钟预算内 IPv6 回退策略，调用 `socket.create_connection` 在 `<= 0.35s` 预算内判定可达性并彻底吞并 `OSError`/`ValueError` 绝不向外 `raise`；
  3. **单条/批量/回填全链路预探针短路与 `keep_alive` 透传**：`EmbeddingAdapter.embed_text`、`EmbeddingAdapter.embed_texts_batch` 与 `backfill_embeddings` 在 Ollama 分支执行网络请求前强制调用 `_probe_local_tcp_reachable` 短路——服务离线时 `< 500ms` 零 `urlopen` 极速标记 `embed_pending = 1` 并无感降级 `local_idf`；可达时 payload 透传 `"keep_alive"` 并分别启用 `OLLAMA_EMBED_TIMEOUT_SEC` (`15.0s`) 与 `OLLAMA_EMBED_BATCH_TIMEOUT_SEC` (`120.0s`) 稳过冷加载；
  4. **高维跨模型重嵌与全仓回归验收 (`test_right_brain.py`)**：补齐 `TestOllamaKeepAliveProbeAnd2560DimReembed` 三项单测（默认/覆盖/超时与 CLI 回显、离线预探针 `<500ms` 零 `urlopen` 短路、768 维至 2560 维跨模型无缝重嵌与召回精度回归），全仓单测达 `161/161 PASS`。

### Rule 29: 仿生右脑本机回环 HTTP 零代理直连、发行手册纯 LF 自动镜像校验与 6 项单源版本对齐契约 (CRITICAL·v3.1.3)
- **踩坑血泪**：
  1. **系统代理与代理环境变量劫持本机回环推理服务**：在开启系统全局代理或配置 `HTTP_PROXY`/`HTTPS_PROXY` 的开发机上，Python 标准库 `urllib.request.urlopen()` 默认会读取系统注册表/环境变量代理并把发往 `127.0.0.1`/`localhost`/`::1` 的本地 Ollama 嵌入请求转发给代理软件，导致本机回环接口报 `502 Bad Gateway`、假超时或静默退化回 `local_idf`，使得本地 2560 维 GPU 向量底座在代理环境下失灵；
  2. **发行手册多副本漏更与 CRLF 漂移**：`dist/README.md` 与 `installer/README.md`、`README.md`、`SKILL.md`、`installer/install.py`、`tools/sync_and_pack.py` 之间缺少完整的 6 项 SSoT 版本锁与打包镜像强制校验，人工同步易遗漏某份手册或带入 CRLF 导致发行包说明与实际功能版本脱节。
- **底层防线与工业级规范**：
  1. **本机回环零代理直连双路分流 (`right_brain.py` 母仓与 payload 镜像双端同源)**：固定模块级 `_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})`（复用于 `_is_loopback_http_url` 与 `_probe_local_tcp_reachable`）及 `_LOOPBACK_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))`；`_is_loopback_http_url` 经 `urllib.parse.urlparse` 严格校验 `http`/`https` 与 `_LOOPBACK_HOSTS`（异常一律返回 `False` 绝不外抛）；`EmbeddingAdapter._http_post_json` 命中本机回环时走 `_LOOPBACK_NO_PROXY_OPENER.open(req, timeout=timeout)` 绕过一切系统/环境代理，非回环远端端点保留 `urllib.request.urlopen(req, timeout=timeout)` 正常代理链路，严禁调用全局 `urllib.request.install_opener` 破坏远端云服务代理；
  2. **发行手册纯 LF 自动镜像与打包验包强校验 (`tools/sync_and_pack.py`)**：新增 `_sync_dist_readme` 并在 `pack_universal_bundle` 末尾自动以纯 LF 镜像 `installer/README.md -> dist/README.md`（严禁 `shutil.copy` 带入 CRLF）；新增 `_verify_dist_readme_mirror` 并在 `verify_universal_bundle` 中强校验双端均无 CRLF 且字节级 100% 一致，漂移即直接阻断发版；
  3. **6 项全量 SSoT 版本单源锚点与 100% 双向正/负物理守卫 (`docs/PROJECT_NEURONS.json`)**：将 `ssot_version_files` 扩展至全量 6 项（`tools/sync_and_pack.py`、`README.md`、`installer/README.md`、`dist/README.md`、`installer/payload/skills/three-tier-memory/SKILL.md`、`installer/install.py`），校准 Rule 28 两道 `_probe_local_tcp_reachable` 守卫并新增 Rule 29 10 道双向正/负 `code_guards`，确保 `--guard-debt --strict-antipattern` 达成 `29/29 = 100%` 物理直守、0 孤儿、0 反模式缺口；
  4. **回环绕代理实测单测与母仓 2560 维换芯验收 (`tools/tests/test_right_brain.py`)**：新增 `TestLoopbackNoProxyBypass` 3 项回归单测（URL 判定、坏代理环境变量 + 真实本机回环 HTTP Server 直连、远端保留 `urlopen`），全仓回归单测达 `164/164 PASS`。

### Rule 30: 图形面板 Tab 4 实时表单免保存 Ping 验活、本地 Ollama 2560d 一键预设与前后端跨驱动源防串味清洗契约 (CRITICAL·v3.1.4)
- **踩坑血泪**：
  1. **面板 Ping 盲读旧配置且静默吞错**：旧版可视化面板 Tab 4 点击 Ping 验活仅发送空载荷 `doHub('embed_ping', {})`，后端只读取磁盘旧配置并调用静默降级的 `embed_text()`，导致用户切换驱动源、填入新模型或测试新密钥前必须先覆盖落盘配置，且一旦出现 401/403/404/429、本地服务未启动或超时时无法呈现真实 HTTP 状态码与失败根因；
  2. **跨驱动源切换残留串味与密钥格式误判**：用户在不同向量驱动源（本地 Ollama、Google AI Studio、OpenAI 兼容接口）间切换时，前端输入框与后端配置残留的异源模型名或接口地址会互相污染，且若硬编码 `AIza` 前缀会误杀官方 `AQ.*` 密钥；同时含明文 `api_key` 的测试请求若经命令行 `--request-json` 透传存在进程表泄露风险。
- **底层防线与工业级规范**：
  1. **后端跨驱动源残留清洗与结构化脱敏验活（`right_brain.py` 母仓与 payload 镜像双端同源）**：新增 `_strip_url_query`、`_is_ollama_default_base_url`、`_is_known_foreign_cloud_url`、`_is_foreign_model_for_provider` 与 `_sanitize_error_text`；`EmbeddingAdapter._resolve_active_backend` 在各驱动源与 `auto` 级联中自动清除异源残留模型/地址，并仅以 `not key.startswith("sk-")` 区分非 `sk-` 密钥（100% 兼容 `AQ.*` 与 `AIza*`，严禁硬编码 `AIza`）；新增 `EmbeddingAdapter.ping()`，前置 `_probe_local_tcp_reachable` 探针并精确返回 `effective_provider`/`model`/`base_url`/`dim`/`latency_ms`/`error_kind`（`service_unreachable`/`auth_error`/`timeout`/`model_not_found`/`rate_limited`/`http_error`）与 `http_status`，全程经 `_sanitize_error_text` 脱敏且严禁向外 `raise` 或退回静默 `embed_text()`；
  2. **面板免保存实时验活与磁盘密钥无缝复用（`memory_dashboard.py` 双端同源）**：`dispatch_hub_action` 的 `embed_ping` 分支基于磁盘配置的内存拷贝 `temp_cfg = dict(existing)` 合并表单实时参数（`api_key` 留空时自动沿用磁盘已存密钥），构造 `EmbeddingAdapter(config=temp_cfg, config_path=cfg_path)` 直接调用 `adapter.ping()`，对响应与异常文本执行全量密钥脱敏，严禁触发 `save_right_brain_config` 篡改磁盘配置；
  3. **前端一键预设、下拉防串味与密钥 `0600` 临时文件中转（`index.html` + `main.mjs`）**：Tab 4 新增 `data-emb-preset="ollama"`（`🚀 本地显卡 Ollama 2560d`）一键预设按钮、`#emb-provider` 下拉联动 `sanitizeEmbeddingFormForProvider` 自动清理异源残留字段、以及 `doHub('embed_ping', { provider, model, base_url, api_key, keep_alive })` 实时表单透传（严禁退回空载荷 `doHub('embed_ping', {})`）；`main.mjs` 的 `buildHubCliRequest` 侦测非空 `api_key` 强制置位 `useRequestFile`，由 `/api/hub` 以 `mode: 0o600` 写入临时文件经 `--request-file` 安全转发并在 `finally` 中立即销毁；
  4. **9 道双向正/负物理守卫与 `177/177` 全量单测加固**：在 `PROJECT_NEURONS.json` 增补 Rule 30 9 道双向正/负守卫（总计 172 道守卫，`--guard-debt --strict-antipattern` 达成 `30/30 = 100%`），同步覆盖后端清洗/脱敏/免保存验活与前端预设/XSS/密钥中转回归单测，全仓达成 `177/177 PASS`（`tools/tests` 125 + `desktop-context/tests` 52）。

### Rule 31: 覆盖升级 Sidecar 精准热重启、WebView 零缓存响应头、物理三源镜像与 11 项 SSoT 单源版本对齐契约 (CRITICAL·v3.1.5)
- **踩坑血泪**：
  1. **覆盖升级后旧版驻留 Sidecar 长期滞留与 WebView 旧界面缓存假象**：用户在已运行桌面客户端的宿主机执行覆盖安装或 `--push-live` 后，驻留内存中的旧版 Sidecar 进程未重启导致继续提供旧版 `index.html`/旧接口逻辑，且 `app.page('/')` 与独立总控台 `_send_html` 未输出 `no-store` 零缓存响应头，导致 WebView/浏览器即便刷新仍停留在旧缓存页，用户看不到新功能且无版本号徽标可核验；
  2. **安装器载荷缺失退化与粗暴查杀误伤风险**：旧版母仓仅在打包压缩包内拼装 `desktop-context`，仓库树下缺少 `installer/payload/plugins/desktop-context/` 物理镜像且缺乏写后哈希与 UI 关键锚点回读校验；同时若覆盖升级时采用 `taskkill /T`、`/IM node.exe` 或 `pkill/killall` 盲杀极易误杀宿主机其他无关 Node 进程或工具链。
- **底层防线与工业级规范**：
  1. **WebView 与独立总控台零缓存四响应头及版本徽标（`main.mjs` + `index.html` + 双端 `memory_dashboard.py`）**：`app.page('/')` 与双端 `_send_html` 统一输出 `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`、`Pragma: no-cache`、`Expires: 0` 与 `X-TTM-UI-Version` 四项响应头（严禁无 `headers` 裸返回 `text/html` 或输出可缓存头）；`index.html` 面板顶部渲染 `id="ttm-ui-version"` 版本徽标，并将 `plugin.json`、`package.json`、`main.mjs`、`index.html`、`tools/memory_dashboard.py` 全部纳入 `ssot_version_files`（总计 11 项 SSoT 单源版本对齐）；
  2. **Sidecar 鉴权优雅热退场端点（`relay_engine.mjs`）**：`startRelayDaemon` 新增 `POST /shutdown-for-upgrade` 端点，严格校验请求头 `x-relay-token`（不匹配返回 `403 invalid_token`），校验通过后返回 `200 { ok: true, shutting_down: true, pid }` 并在响应发毕后调用 `handleSuperseded('installer_upgrade_restart')` 优雅退场（严禁 GET 触发、跳过鉴权或粗暴 `process.exit`）；
  3. **安装器作用域双源精准热重启与原子写回读校验（`installer/install.py`）**：新增 `restart_resident_desktop_context_sidecar(home_dir)`，严格限定目标 `home_dir`，优先经 `urllib.request.ProxyHandler({})` 回环直连调用 `POST /shutdown-for-upgrade`；对历史版本或超时回退场景，从 `sidecar_endpoint.json` 与 `sidecar.log` 双源反查监听 PID，经 `_get_process_cmdline` 二次核验命令行包含 `main.mjs` 后仅终止该单 PID（Windows `taskkill /PID <pid> /F`、Unix `SIGTERM`，严禁 `/T`、`/IM` 或 `pkill/killall/Stop-Process`）；`install_context_monitor_plugin` 对缺失载荷强制 Fail-Closed 阻断，逐文件经 `_atomic_copy_file_with_verify` 写后 SHA-256 核验，经 `_verify_dashboard_html_markers` 断言 `value="ollama"` 与 `data-emb-preset="ollama"` 存在后联动热重启；
  4. **物理三源镜像全等校验、10 道双向守卫与 `184/184` 全量单测（`tools/sync_and_pack.py` + `PROJECT_NEURONS.json`）**：`_sync_payload_desktop_context` 按 10 文件精确白名单纯 LF 镜像至 `installer/payload/plugins/desktop-context/`，`_verify_desktop_context_three_source_sync` 强验母仓源码/物理镜像/ZIP 三源 SHA-256 100% 全等且 ZIP 零重名，`push_hub_to_live` 推送后自动复用 `restart_resident_desktop_context_sidecar` 热重启本机旧 Sidecar；图谱增补 Rule 31 10 道双向正/负守卫（总计 182 道，`31/31=100%` 物理直守），全仓回归单测达 `184/184 PASS`（`tools/tests` 126 + `desktop-context/tests` 58）。
