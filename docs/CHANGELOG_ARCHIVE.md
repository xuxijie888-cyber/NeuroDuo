# Lossless 3-Tier Memory & Context Governance Hub - 历史版本演进与攻坚归档库 (v3.0.9 ~ v3.1.5)

> **归档与字节水位红线 (v3.1.5)**：本文件为母仓近代活跃版本的详细演进日志与排错备忘主档。
> - 严格执行 **行数 (`<= 1,200 行`) + UTF-8 字节 (`<= 44.0 KB` / 硬上限 `45.0 KB = 46,080 B`)** 双控守护；
> - 当主档逼近 `42 KB` 时，将早期稳定阶段移入 `docs/changelogs/CHANGELOG_EPOCH_*.md` 固化封存，主档按倒序仅保留近代活跃版本。

---

## 历史分卷索引

- **早期奠基与成型分卷 (`v3.0.0 ~ v3.0.8`)**：详见 [CHANGELOG_EPOCH_3_0_0_8.md](changelogs/CHANGELOG_EPOCH_3_0_0_8.md)
- **当前活跃演进主档 (`v3.0.9 ~ v3.1.5`)**：详见下文倒序记录

---

## 近代版本详细演进记录

### [v3.1.5] - 2026-12-11
#### 覆盖升级 Sidecar 精准热重启、WebView 零缓存四响应头、物理三源镜像与 11 项 SSoT 单源版本对齐封版 (Rule 31)
- **核心架构与工程交付**：
  1. **WebView / 独立总控台零缓存与版本徽标（`plugins/desktop-context/sidecars/context/{main.mjs,index.html}` + `{tools,installer/.../scripts}/memory_dashboard.py`）**：
     - `main.mjs`（`app.page('/')`）与双端 `memory_dashboard.py`（`_send_html`）统一注入 `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`、`Pragma: no-cache`、`Expires: 0` 与 `X-TTM-UI-Version` 四项响应头，根治覆盖升级后 WebView 滞留旧页面缓存的问题；
     - `index.html` 新增面板右上角版本号徽标（`id="ttm-ui-version"`），并将 `plugin.json`、`package.json`、`main.mjs`、`index.html`、`tools/memory_dashboard.py` 纳入 `ssot_version_files` 实现 **11 项 SSoT 单源版本统一校验**；
  2. **Sidecar 鉴权优雅热退场与安装器双源单 PID 精准热重启（`relay_engine.mjs` + `installer/install.py`）**：
     - `relay_engine.mjs`（`startRelayDaemon`）新增 `POST /shutdown-for-upgrade` 端点，经 `x-relay-token` 403 严格鉴权后触发 `handleSuperseded('installer_upgrade_restart')` 优雅退场；
     - `installer/install.py` 新增 `restart_resident_desktop_context_sidecar(home_dir)`，按当前 `home_dir` 优先回环直连优雅退场，兜底由 `sidecar_endpoint.json` 与 `sidecar.log` 双源反查 PID 并执行 `main.mjs` 命令行指纹单进程核验后精准终止（零误杀、严禁 `/T` 与 `/IM`）；
     - `install_context_monitor_plugin` 强化缺载荷 Fail-Closed、`_atomic_copy_file_with_verify` 原子写后 SHA-256 核验与 `_verify_dashboard_html_markers`（`value="ollama"`、`data-emb-preset="ollama"`）回读断言；
  3. **物理三源镜像全等守护与热推联动（`tools/sync_and_pack.py` + `installer/payload/plugins/desktop-context/`）**：
     - 新增 `_sync_payload_desktop_context` 与 `_verify_desktop_context_three_source_sync`，固化 `installer/payload/plugins/desktop-context/` 10 个纯 LF 运行时物理镜像文件，并在 `--pack --verify` 强制验证母仓源码、物理镜像与发行 ZIP 三源 SHA-256 100% 全等且无重名条目；
     - `push_hub_to_live` 推送至本机全局目录后自动联动 `restart_resident_desktop_context_sidecar` 精准热重启旧版驻留 Sidecar；
  4. **说明书升级、10 道双向正/负守卫与 `184/184` 全量单测验收**：
     - 更新 `README.md`、`installer/README.md`、`SKILL.md` 及镜像 `dist/README.md` 补充 `v3.1.5` 覆盖升级热重启、零缓存响应头与三源镜像说明；
     - 新增 Rule 31 10 道双向正/负 `code_guards`（总计 182 道守卫，`--guard-debt --strict-antipattern` 达成 **`31/31 = 100.0%`**，0 孤儿、0 反模式缺口），全仓单测达 **`184/184 PASS`**（`tools/tests` 126 + `desktop-context/tests` 58）。

### [v3.1.4] - 2026-12-11
#### 图形面板 Tab 4 实时表单免保存 Ping 验活、本地 Ollama 2560d 一键预设、前后端跨驱动源防串味清洗与密钥 0600 安全转发封版 (Rule 30)
- **核心架构与工程交付**：
  1. **仿生右脑跨驱动源残留清洗与结构化 Ping 诊断（`{tools,installer/.../scripts}/right_brain.py`）**：
     - 新增 `_strip_url_query`、`_is_ollama_default_base_url`、`_is_known_foreign_cloud_url`、`_is_foreign_model_for_provider` 与 `_sanitize_error_text`，在 `EmbeddingAdapter._resolve_active_backend` 中自动清除异源残留模型名与接口地址，且 `auto` 模式仅排除 `sk-` 前缀全面兼容 `AQ.*` 官方 Google Key；
     - 新增 `EmbeddingAdapter.ping()` 实时诊断入口，结合 `_probe_local_tcp_reachable` 预探针与全量密钥脱敏，精确返回 `effective_provider`/`model`/`base_url`/`dim`/`latency_ms`/`http_status` 与 `error_kind`（`service_unreachable`/`auth_error`/`timeout`/`model_not_found`/`rate_limited`/`http_error`）；
  2. **治理总控台免保存实时验活引擎（`{tools,installer/.../scripts}/memory_dashboard.py`）**：
     - 升级 `dispatch_hub_action` 的 `embed_ping` 分支，基于内存临时配置副本 `temp_cfg = dict(existing)` 合并当前表单参数（留空 API Key 自动复用磁盘已存密钥）构造 `EmbeddingAdapter(config=temp_cfg)` 调用 `.ping()`，零磁盘写副作用且全链路脱敏防密钥泄露；
  3. **侧边栏 Tab 4 一键预设、防串味联动与 `0600` 密钥中转（`plugins/desktop-context/sidecars/context/{index.html,main.mjs}`）**：
     - `index.html` 新增「🚀 本地显卡 Ollama 2560d」一键预设按钮（`data-emb-preset="ollama"`）、`#emb-provider` 下拉切换自动调用 `sanitizeEmbeddingFormForProvider` 清除异源残留字段、`buildEmbedPingBannerState` 诊断横幅与 `doHub('embed_ping', { provider, model, base_url, api_key, keep_alive })` 实时表单发包；
     - `main.mjs` 新增 `buildHubCliRequest`，对含 `api_key` 载荷强制走 `mode: 0o600` 临时文件 `--request-file` 安全转发并在 `finally` 即刻清理，同时放宽 `embed_ping` 超时至 `35s` 兼容冷加载；
  4. **说明书升级、9 道双向正/负守卫、42KB 自动分卷与全仓 `177/177` 单测验收**：
     - 更新 `README.md`、`installer/README.md`、`SKILL.md` 及镜像 `dist/README.md` 补充 `v3.1.4` 面板实时验活、一键预设与跨驱动源防串味说明，6 项 SSoT 版本锚点 100% 对齐 `v3.1.4`；
     - 新增 Rule 30 9 道双向正/负 `code_guards`（总计 172 道守卫，`30/30 = 100%` 物理直守），触发 `--auto-split` 自动半纪元分卷守护 45KB 字节墙，全仓单测达 **`177/177 PASS`**（`tools/tests` 125 + `desktop-context/tests` 52）。

### [v3.1.3] - 2026-12-11
#### 仿生右脑本机回环 HTTP 零代理直连、全量手册与 6 项 SSoT 版本对齐、发行手册纯 LF 自动镜像校验及母仓 2560 维向量换芯封版 (Rule 29)
- **核心架构与工程交付**：
  1. **本机回环 HTTP 零代理直连修复（`{tools,installer/.../scripts}/right_brain.py`）**：
     - 提炼模块级 `_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})` 统一供给 `_is_loopback_http_url` 与 `_probe_local_tcp_reachable`，并构建零代理直连器 `_LOOPBACK_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))`；
     - `EmbeddingAdapter._http_post_json` 按 `_is_loopback_http_url(url)` 双路分流：本机回环请求直走 `_LOOPBACK_NO_PROXY_OPENER.open(req, timeout=timeout)` 彻底免疫系统代理与 `HTTP_PROXY`/`HTTPS_PROXY` 劫持，非回环远端请求保留标准 `urllib.request.urlopen(req, timeout=timeout)` 且零全局副作用；
  2. **全量说明书/手册同步升级与 `dist/README.md` 自动镜像防漂移（`README.md` / `installer/README.md` / `dist/README.md` / `SKILL.md` / `installer/install.py` / `tools/sync_and_pack.py`）**：
     - 同步升级全套项目手册、通用安装器文档与技能手册至 `v3.1.3`，完整覆盖本地 GPU 高维嵌入底座、`keep_alive="3m"`、冷加载超时宽限、`<0.35s` 预探针与回环零代理直连指南；
     - `tools/sync_and_pack.py` 新增 `_sync_dist_readme`（`--pack` 自动纯 LF 同步 `installer/README.md -> dist/README.md`）与 `_verify_dist_readme_mirror`（`--verify` 强校验纯 LF 与双端字节一致）；
  3. **6 项 SSoT 单源版本锁、10 道双向物理守卫、单测扩展与母仓 2560 维换芯（`docs/PROJECT_NEURONS.json` + `tools/tests/test_right_brain.py`）**：
     - `ssot_version_files` 扩展至全部 6 项核心版本文件，校准 Rule 28 两道 `_probe_local_tcp_reachable` 守卫并新增 Rule 29 10 道双向正/负守卫，维持 `--guard-debt --strict-antipattern` `29/29 = 100%` 满覆盖；
     - 新增 `TestLoopbackNoProxyBypass` 3 项回归单测，全仓单测达 **`164/164 PASS`**，同步完成母仓右脑 2560 维全库重嵌换芯与通用发行包重打包验收。

### [v3.1.2] - 2026-12-11
#### 仿生右脑本地 GPU 向量底座 Ollama 显存自动释放 (`keep_alive="3m"`)、冷加载超时宽限 (`15s/120s`) 与 `<0.35s` 本机回环预探针极速短路降级 (Rule 28)
- **核心架构与工程交付**：
  1. **Ollama 显存自动释放与冷加载分层超时基线（`{tools,installer/.../scripts}/right_brain.py`）**：
     - 新增模块级常量 `DEFAULT_OLLAMA_KEEP_ALIVE = "3m"`、`OLLAMA_EMBED_TIMEOUT_SEC = 15.0`、`OLLAMA_EMBED_BATCH_TIMEOUT_SEC = 120.0` 与 `OLLAMA_CONNECT_PROBE_TIMEOUT_SEC = 0.35`，平衡本地嵌入模型冷装载容忍度与空闲显存自动回收；
     - 扩展 `load_right_brain_config`、`save_right_brain_config`、`EmbeddingAdapter`（含 `describe()`）、CLI `config --keep-alive` 与 `status` 输出，支持按需覆盖 `keep_alive` 并回显生效策略；
  2. **本机回环 TCP 极速预探针与 Windows 双栈防翻倍（`_probe_local_tcp_reachable`）**：
     - 基于纯标准库 `urllib.parse.urlparse` 与 `socket.create_connection` 实现 `<= 0.35s` 回环预探针：非回环主机直通返回 `True`，`localhost` 实行 IPv4 优先 + 剩余墙钟预算内 IPv6 回退，杜绝 Windows 双栈解析超时翻倍且全程 Fail-Open 绝不抛异常；
  3. **单条/批量/回填全链路探针短路与超时透传（`embed_text` / `embed_texts_batch` / `backfill_embeddings`）**：
     - Ollama 分支在发起 HTTP 请求前先执行 `_probe_local_tcp_reachable`，服务离线时 `< 500ms` 零 `urlopen` 极速退化至 `local_idf` 并置 `embed_pending = 1`；可达时 payload 透传 `"keep_alive"` 并分别启用 `15.0s` / `120.0s` 冷加载超时；
  4. **跨模型高维重嵌单测与双向物理守卫闭环（`tools/tests/test_right_brain.py` + `docs/PROJECT_NEURONS.json`）**：
     - 新增 `TestOllamaKeepAliveProbeAnd2560DimReembed` 3 项回归单测，覆盖 `keep_alive` 默认与覆盖、离线 `<500ms` 零 `urlopen` 短路以及 768 维向 2560 维跨模型平滑重嵌召回，并补齐母仓与 payload 镜像 8 道正/负双向守卫，全仓回归单测跃升至 **`161/161 PASS`**。

### [v3.1.1] - 2026-12-11
#### 仿生右脑万级全库向量直扫基线升级、NumPy 连续缓冲区矩阵批量点积加速与 4.5s 跨洋超时加固 (Rule 27)
- **核心架构与工程交付**：
  1. **万级全库向量直扫基线与超大规模语义优先（`{tools,installer/.../scripts}/right_brain.py`）**：
     - 升级全库向量直扫常量至 `VECTOR_PREFILTER_THRESHOLD = 20000`、`VECTOR_RERANK_TOP_K = 20000`、`VECTOR_RERANK_LEX_SLOTS = 12000`、`VECTOR_RERANK_ANCHOR_SLOTS = 8000`，确保两万条以内活跃库 100% 跳过词法截断、全量直扫语义向量；
     - 调整超 `20,000` 兜底保底槽排序键为 `(x[6], x[5], x[7])`（即 `is_semantic` 优先于 `is_doc` 与时间），防止高价值长期语义结晶被海量碎片情景卡挤出；
  2. **NumPy 连续缓冲区矩阵批量点积加速（`_batch_dot_blobs_with_query`）**：
     - 新增 `_batch_dot_blobs_with_query` 并在 `recall_right_brain` 文稿与情景双批次精排中全面接入，通过连续缓冲区 `frombuffer(..., dtype="<f4").reshape` + `mat @ q_arr` 实现批量矩阵运算（1,000×768 维实测中位 `1.13 ms` `< 5 ms`）；异常长度 BLOB 或无 NumPy 环境自动无缝回退 `_dot_blob_with_query`；
  3. **跨洋冷握手超时加固（`HTTP_EMBED_TIMEOUT_SEC = 4.5`）**：
     - 将云端单次嵌入请求超时由 `2.5s` 提升至 `4.5s`，减少跨洋 TLS 冷握手临界超时导致的非预期 `local_idf` 降级；
  4. **跨部门零重字口语直扫单测与全仓门禁闭环（`tools/tests/test_right_brain.py` + `docs/PROJECT_NEURONS.json`）**：
     - 新增 800 条跨部门零重字口语查询全库直扫及 NumPy 批量点积/回退等价性单测，补齐母仓与镜像双端正/负向防退化守卫，全仓单测跃升至 **`158/158 PASS`**。

### [v3.1.0] - 2026-12-11
#### v3.1.0 跨行业通用五大支柱全面落地：全品类左脑文档/配置解析、右脑检查点折叠与零依赖同义词桥接、通用产出物门禁 `artifact_guards`、单卡一键原子结单引擎 `memory_seal` 与星型联邦置顶广播 (Rule 26)
- **核心架构与工程交付**：
  1. **支柱一·跨行业全品类左脑文档/配置解析（`{tools,installer/.../scripts}/{neuron_audit,neural_indexer}.py`）**：
     - `neuron_audit.py` 新增围栏感知 `_parse_markdown_heading_spans` 并扩展 `parse_code_symbols`，原生解析 `.md`/`.json`/`.yaml`/`.yml`/`.sql`/`.sh` 的章节树、键路径与脚本函数符号，使纯非代码文档/配置仓同样具备精确行号定位与章节 `scope` 正负双向守卫；
     - `neural_indexer.py` 引入 `INDEXABLE_STRUCTURED_DOC_EXTS` 全品类扩展并经 `EXCLUDED_DOC_REL_PREFIXES` 永久排除冷归档与 `chat_archive` 流水账，确保海马体精准零污染；
  2. **支柱二·右脑过程检查点折叠与零依赖双语/图谱同义词桥接（`{tools,installer/.../scripts}/{right_brain,neural_router}.py`）**：
     - `right_brain.py` 在 `record_relay_checkpoint` 滑出 3 跳时即时设置 `superseded_by` + `embed_pending = 0`，新增 `_collapse_dept_relays_in_conn` 在结单封存时自动折叠在途检查点，杜绝废卡滞留；
     - 新增纯标准库 `expand_offline_synonyms`（含 `OFFLINE_SYNONYM_DAMPING` 阻尼系数），自适应提取 `PROJECT_NEURONS.json` 语料与可选 `MEMORY_SYNONYMS.json` 实现零外部网络依赖、零行业专名硬编码的跨语/同义词召回；`neural_router.py` 通过 `_expand_offline_synonyms_safe` 联动增强左脑检索；
  3. **支柱三·通用产出物指标与视觉基线门禁（`{tools,installer/.../scripts}/neuron_audit.py`）**：
     - 图谱新增根级与神经元级声明式 `artifact_guards`，由 `evaluate_artifact_guards` 统一核验 `json_metric`、`file_check` 与 `image_check`（纯标准库 `_probe_image_dimensions` 读图尺寸，无 Pillow 环境 ROI 检测安全返回 `pillow_unavailable_skipped` 降级），CLI 暴露 `--verify-artifacts` 与 `--strict-artifacts`；
  4. **支柱四·单卡一键原子结单分账引擎与第 7 MCP 工具（`tools/memory_seal.py`、`installer/.../scripts/seal_memory.py`、`neural_mcp_server.py`、`sync_and_pack.py`）**：
     - 实装 `seal_memory_card` 原子事务引擎：单张结单卡自动更新热记忆滑动窗口、雷达表、冷规则主档、冷日志主档、图谱版本与单源版本锚点，内置 `42 KB` `BYTE_WALL_EXCEEDED` 预检与 `--auto-split` 自动分卷，校验双门禁（全子进程强传 `stdin=subprocess.DEVNULL` 与超时，失败全量 `rolled_back`），成功后自动刷新海马体并同步右脑共识与折叠检查点；
     - `neural_mcp_server.py` 扩展至 7 工具新增 `memory_seal`，`sync_and_pack.py` 建立 `"seal_memory.py": "memory_seal.py"` 同源同步映射；本次母仓 `v3.1.0` / `Rule 26` 由 `tools/memory_seal.py` 亲自自举封存；
  5. **支柱五·星型联邦置顶单向广播与全品类三原型端到端单测（`right_brain.py`、`context_guard_hook.py`、`tools/tests/test_v310_universal_five_pillars.py`）**：
     - `memorize_node` 新增 `hub_broadcast` 槽位覆盖与 `spoke` 越权 `PermissionError` 物理硬拒，`recall_right_brain` / `list_active_hub_broadcasts` 穿透 `spoke` 隔离墙精准放行广播且维持 `spoke` 间私有记忆 0 泄露；`context_guard_hook.py` `_extract_hub_broadcast_layer` 非联邦 0 开销早退并将开窗置顶广播硬裁至 `600` 字节；
     - 新增 `test_v310_universal_five_pillars.py` 在隔离临时沙箱覆盖非代码文档仓、视觉/指标混合仓、星型联邦 vs 独立单仓三大跨行业原型，全仓单测基线跃升至 **`157/157 PASS`**。

### [v3.0.16] - 2026-12-09
#### 全场景自动跨窗接力根治：原生 `trajectory_metadata_blob` 子代理识别、大窗联动熔断、全链路 URI 清洗、方案 A 7 重门禁自动兜底薄交接单与零耦合通用换窗扩展点落地 (Rule 25)
- **核心架构与工程交付**：
  1. **原生 `trajectory_metadata_blob` 子代理精准识别（`{tools,installer/.../scripts}/context_guard_hook.py`、`plugins/desktop-context/sidecars/context/context_report.py`）**：
     - `inspect_db` / `compute_context_state` 与 `_read_trajectory_metadata` / `load_trajectory` / `is_subagent_trajectory` 优先解码 `.db` 原生表 `trajectory_metadata_blob`（field 5 `parentConversationId`、field 8 `subagentSpec`、field 17 `nestingDepth`），彻底根除纯系统消息或无人工 `USER_INPUT` 自动化主窗被误判为子代理而短路豁免的顽疾；
     - 无表/空表旧库安全回退 `user_steps == 0` 启发式，且 `context_report.py` 完整保留 `load()` 2-tuple 签名向后兼容；
  2. **大窗自适应软/硬熔断联动、全链路 `file://` URI 清洗与 Fail-Open 滚动日志（`{tools,installer/.../scripts}/context_guard_hook.py`）**：
     - `resolve_effective_thresholds` 在 `eff_warn < WARN_RATIO`（如 `>= 450k` 大窗默认 `0.62` 或用户拉低滑块）时采用分段联动 `eff_soft = min(0.84, round(eff_warn + 0.08, 2))`、`eff_hard = min(0.90, round(eff_soft + 0.08, 2))`（512k/1M 默认 `62% → 70% → 78%`），彻底消灭 `62% → 84%` 之间 22% 无硬约束真空带，同时 `256k` 默认 `72% → 84% → 90%` 保持零回归；
     - 新增 `_clean_ws_path`（兼容 `file:///D:/`、`%20` 编码、`file://localhost/` 与 UNC 路径）贯通 `SessionStart` / `PreInvocation` / `PreToolUse` / `Stop` / `main` 全链路；新增 `_log_hook_error` 写入 `context_relay/relay_hook.log`（超过 `256 KB` 按行对齐截留尾 `64 KB`），告别静默排障黑盒；
  3. **方案 A 两档强提示与超软红线 `Stop` 7 重门禁自动兜底合成薄交接单（`context_guard_hook.py`、`plugins/desktop-context/sidecars/context/relay_engine.mjs`）**：
     - `handle_pre_invocation` 在 `[eff_warn, eff_soft)` 档彻底废除「若跨阶段任务无法单轮收尾」豁免语，`>= eff_soft` 升级软熔断自动兜底预告；
     - `handle_stop` 经 7 重门禁（非子代理、无 `AUTO_RELAY: OFF` 显式阻断、超 `eff_soft`、`enabled=True`、有效 `cid/ws`、同 `cid` 防循环锁 `auto_synthesized_cids` 留 `40` 条 + `jobs` 去重、`next_hop <= max_hops`）原子合成 `<= 3,800 B` 薄交接单并自动入队换窗；保守默认 `AUTO_SYNTHESIZED: STANDBY_READY`（配合 `SessionStart` 与 `buildAutoRelayPrompt` 严禁新窗重复执行已完成操作），仅在 `MAX_TOKEN_BUDGET_EXCEEDED` / `MAX_INVOCATIONS` 或 `PARTIAL_HANDOVER` / 未勾选清单时标 `IN_PROGRESS`；
  4. **零耦合通用换窗扩展点、45KB 分卷治理与 146/146 单测全绿验收（`relay_engine.mjs`、`docs/changelogs/CHANGELOG_EPOCH_3_0_0_8.md`、`plugins/desktop-context/tests/`、`tools/tests/`）**：
     - `relay_engine.mjs` 新增 `emitRelaySpawnedExtensions`，换窗成功后在独立 `try/catch` Fail-Open 中原子写 `last_relay_event.json` + 滚动写 `relay_events.jsonl`（`<= 200 行` / `128 KB`），并按序去重非阻塞派发 `AGY_RELAY_ON_SPAWN_HOOK` / `state.on_relay_spawned_hook` / `hooks/on_relay_spawned.{py,mjs,js}`（传 `stdin` 事件 JSON 与 `AGY_RELAY_*` 环境变量），严守零耦合红线（绝不硬编码任何外部业务插件名或特定盘符）；
     - 触发 45KB 字节墙治理，将早期 `v3.0.0 ~ v3.0.8` 详案无损切分封存至 `docs/changelogs/CHANGELOG_EPOCH_3_0_0_8.md`，确保全部文档稳守 `< 42.0 KB` 零警告；实测全量 **`146/146`** 单测 100% 全绿验收。

### [v3.0.15] - 2026-12-08
#### P1 + P2 双引擎极致性能优化：左脑 `FileAnalysisCache` 21.5× 提速与右脑零迁移情景冷归档 + 零 overflow 覆盖索引 Top-K 精排 13.8× 提速 (Rule 24)
- **核心架构与工程交付**：
  1. **P1 左脑 `neuron_audit.py` 单次分析缓存与两阶段 O(1) 符号检索（`{tools,installer/.../scripts}/neuron_audit.py`）**：
     - 实证定位 `test2`（`1,348` 道守卫 / `4.03 MB` `exportdxf.rb`）`31.60s` 五大瓶颈：`anchor_symbols` 负向后行断言禁用 Boyer-Moore 预筛（占 `87%`）、双重注释剥离、`732` 次整文件 `splitlines()`、逐字符遮罩与 512 槽 `re._cache` 逐出；
     - 实装 `FileAnalysisCache` 在 `validate_graph` 与 `cmd_preflight` 间共享（`/` 路径归一、惰性符号解析、预编译正则池、O(1) `span_index`、状态机快路径），`anchor_symbols` 改用两阶段 O(1) 等价检索（Pass 1 token 集零假阳性 + Pass 2 C 级 `str.find` 精确左右边界零假阴性）；强守红线：`.html`/`.htm`（`is_html=True`）严禁复用 `prestripped_active`（防跳过 `<script>` 剥离），且 `validate_graph` 函数体保留 `_mask_string_literals_preserve_lines` 显式引用满足 Rule 21 守卫；
     - 实测 `test2` 校验耗时 `31.60s ➔ 1.47s`（**21.5× 提速**，输出 SHA-256 比特级一致），`memory` 母仓 `728.7ms ➔ 264.2ms`（**2.76×**）；
  2. **P2 右脑零迁移情景冷归档与零 overflow 覆盖索引 Top-200 延迟精排（`{tools,installer/.../scripts}/right_brain.py`）**：
     - 新增 `compact_episodic_nodes` / `_compact_episodic_in_conn` 与 CLI `compact-episodic`，利用 `node_kind='episodic_archived'` + 清空 `embed_vec`（释放 `12 KB/行` 且不再重算）按龄（默认 `>30d`）与按容量（默认 `>200/部门`）双条件无删表折叠；永久保护 `semantic`、最近 `80` 条、`pinned`/`protected`/`relay_checkpoint` 及 `memory_edges(weight >= 0.85)` 强边，严禁物理 `DELETE`；`ingest_transcript_incremental` 超 `220` 条自动触发，`backfill_embeddings` 与 `recall_right_brain`（含 1-hop）排除已归档卡；CEO 线上联邦库实测清理 `68` 条超容旧情景卡释放 `204 KB`；
     - `_ensure_schema` 幂等创建双覆盖索引 `idx_memory_nodes_meta_cover` / `idx_doc_sections_meta_cover`，`recall_right_brain` 拆分为覆盖索引元查询 + 延迟回查 `embed_vec` BLOB 彻底跳过 SQLite `12 KB` overflow pages 链，`_fast_json_list` 短路空 `"[]"`；小库（`<=300`）全量直通保零重叠同义词，大库（`>300`）采用词法/耦合池（`150` 席）∪ 零重叠语义/近期保底池（`50` 席）= Top-200 分批延迟回查 BLOB 精排（全程复用 Rule 16 `spoke` 部门 SQL 硬墙），配可选 `numpy` 零拷贝点积与 `map(operator.mul)` 纯 Python 回退；实测 `10,000` 节点 × `3072` 维（`123.4 MB`）大库中位召回 **`88.6 ms`**（**13.8× 提速**，5 次压测均 `< 100 ms`）；
  3. **打包目录隔离对齐、半纪元冷归档分卷与 98 项单测护航（`tools/sync_and_pack.py`、`docs/rules/RULES_EPOCH_10_16.md`、`tools/tests/`）**：
     - `tools/sync_and_pack.py` 的 `IGNORE_DIR_NAMES` 同步纳入 `"chat_archive"` 与 `.gitignore` / Rule 23 对齐；执行 `Rule 10 ~ Rule 16` 半纪元分卷归档至 `docs/rules/RULES_EPOCH_10_16.md` 严守 45KB UTF-8 字节墙；新增 `tools/tests/test_neuron_audit_perf_cache.py`（6 项）并扩充 `tools/tests/test_right_brain.py`（+4 项），回归单测总数扩充至 **`98` 项**全绿验收。

### [v3.0.14] - 2026-12-08
#### 防前置短路守卫、定点唤醒全量展开、记忆漂移门禁、Sidecar 僵尸栅栏/模型锁定、四级无冲突编排与右脑净源隔离 (Rule 21 ~ Rule 23)
- **核心架构与工程交付（涵盖 7 笔核心提交：`41603d1`, `a1cab12`, `106f896`, `0690d23`, `6ae7786`, `e380cc2`, `22b1afc`）**：
  1. **防前置短路守卫、定点唤醒全量展开与记忆漂移门禁 (`Rule 21`, `41603d1` 工单 #144 + `a1cab12` 工单 #149)**：
     - `{tools,installer/.../scripts}/neuron_audit.py` 新增跨语言零依赖 `anti_short_circuit` 守卫原语（兼容 `reason` 别名、`_mask_string_literals_preserve_lines` 去字符串保行号防注释/字面量误报、`allowed_jump_patterns` 行重叠上下文白名单防相邻行泄露、`max_jumps_before` 上限，并由 `_guard_is_anti_bypass` 纳入反旁路债务统计）；
     - `{tools,installer/.../scripts}/neural_router.py` 升级定点 `--target` 唤醒逻辑，对精确命中目标符号/作用域的 `synaptic_links` 与 `domain_archetypes` 标记 `target_matched` 并置顶全量展开，取消单核 Top-1/Top-2 折叠截断与 `code_guards[:1]` 截断（仅受 `--max-tokens` 兜底；无 `--target` 纯意图保持原有节流）；
     - `{tools,installer/.../scripts}/{memory_audit,verify_memory_health}.py` 新增 `check_unsynced_memory_drift`（全部 `git` 子进程强制 `stdin=subprocess.DEVNULL, timeout=10` 防挂死），连续 `> 3` 个 Commit 修改 `PROJECT_NEURONS.json` 未归档新铁律时输出 `⚠️ [记忆漂移预警]`，并支持 `--check-unsynced-drift` 与 `--strict-drift` 拦截；
  2. **Sidecar 僵尸栅栏、断连自动重探测与按工作区模型锁定/继承 (`Rule 22`, `106f896` + `0690d23` + `6ae7786`)**：
     - `plugins/desktop-context/sidecars/context/{relay_engine.mjs,main.mjs}` 实装 `isCurrentEndpointOwner` 僵尸进程栅栏与断连 (`ECONNREFUSED`) 自动重探测活 LS 端点（`discoverLiveLsEndpoint` / `execAgentApiWithReconnect`），恢复新派发成功后按时间戳自动清除过期 `last_failed_job`，提取 `newCid` 时严格排除 `sourceConversationId` 与 `projectId` 回声；
     - 实装 `resolveRelaySpawnModel`（`pinned > inherit > system`）模型决策链：默认 `inherit` 从前序 `transcript.jsonl` 尾部 `detectConversationModel` 继承精确模型 ID，按工作区独立持久化 `relay_model_mode` / `relay_model` 至同源 `relay_state.json` 并经 `sanitizeRelayModelId` 防 CLI 注入；`main.mjs` 与 `memory_dashboard.py`（含 payload 镜像）双端同源提供 `set_model_policy` 与 `model-catalog.json` 清单，共用 `index.html` `#relay-model-form` 控制面板；
  3. **四级无冲突编排架构与仿生右脑排除 `chat_archive` 原始流水账 (`Rule 23`, `e380cc2` + `22b1afc`)**：
     - 全局调度路由升级为 **L1 / L2 / L3-A (`run_workflow`) / L3-B (`auto-swarm`)** 四级无冲突架构（`installer/payload/rules/context-routing.md`、`installer/payload/skills/auto-swarm/SKILL.md`、`installer/install.py` 与 `tools/sync_and_pack.py` 伴生技能同步分发），`context_report.py` 扩展识别 `run_workflow` 与 `swarm` 遥测；
     - `{tools,installer/.../scripts}/right_brain.py` 在 `EXCLUDED_DIR_NAMES` 与 `EXCLUDED_REL_PREFIXES` 中永久排除 `chat_archive` 与 `docs/chat_archive/` 原始聊天冷流水账，防止原始聊天归档污染业务文稿、引爆跨稿突触与耗尽云端向量配额。

### [v3.0.13] - 2026-11-29
#### P0 工单 #114 Wave A：声明式资产防污染门禁 (`asset_hygiene_guards`)、防旁路绕过守卫增强与 `pre-commit` 动态回归联动落地 (Rule 20)
- **核心架构与工程交付**：
  1. **声明式资产防污染门禁与暂存区一致快照 (`{tools,installer/.../scripts}/{memory_audit,verify_memory_health}.py`)**：在 `PROJECT_NEURONS.json` 顶层开放 `asset_hygiene_guards`，由 `audit_asset_hygiene_guards` + `_parse_forbidden_patterns` 按 `format`（`json_array`/`json_object`/`text`）、`required`、`max_bytes`、`max_items`、`unique_key`、`forbidden_value_patterns` 校验结构化与文本资产；全部读取强制经由 `read_file_snapshot(..., staged=staged)`，精确识别 `git rm --cached` 暂存删除态，杜绝“暂存区删/改但磁盘残留”导致的漏检；
  2. **防旁路绕过三类物理守卫增强与组合式 CLI (`{tools,installer/.../scripts}/neuron_audit.py`)**：在 `validate_graph` 与 `_guard_is_anti_bypass` 新增 `forbidden_patterns`（多负向模式数组）、`max_matches`（匹配计数封顶，含 `0` 禁用模式）与 `must_be_guarded_by`（`target_pattern` + `guard_pattern` + `window_lines`/`before_lines`/`after_lines` 上下文成对防旁路窗口守卫），同步纳入 `--guard-debt --strict-antipattern` 反旁路统计与负向准入；重构 `main()` 支持 `--validate --guard-debt --strict-antipattern` 等多动作组合无早退执行；
  3. **`pre-commit` 动态回归联动与应急逃生阀 (`tools/githooks/pre-commit`、`installer/.../templates/pre-commit.template`)**：支持顶层 `precommit_run_tests` 及 `test_registry`/`test_commands` 条目级 `run_on_precommit: true`，`pre-commit` 默认调用 `neuron_audit.py --preflight --staged --auto-tests` 仅对命中神经元运行关联回归测试，保留 `MEMORY_SKIP_PRECOMMIT_TESTS=1` 带醒目告警的应急跳过通道（仍执行静态守卫）；新增 `tools/tests/test_v3013_anti_bypass_asset_hygiene.py` 并在 `docs/PROJECT_NEURONS.json` 完成 `test_registry` 与 5 道防旁路自举狗粮守卫闭环，保持 `v3.0.x` 100% 向后兼容。

### [v3.0.12] - 2026-11-26
#### P0 工单 #72 Wave A：防铁律退化底座升级 —— `--guard-debt` 守卫债务审计、反模式负向准入与 `--preflight --run-tests` 动态行为门禁落地 (Rule 19)
- **核心架构与工程交付**：
  1. **物理守卫债务审计与反模式负向准入 (`{tools,installer/.../scripts}/neuron_audit.py`)**：实装 `analyze_guard_debt` 与 `cmd_guard_debt`（`--guard-debt` / `--strict-antipattern`），自动盘点全量非保留规则直守覆盖、裸奔无域守卫与负向守卫缺口，强制要求反模式铁律具备非空 `scope` + `forbidden_pattern`（或显式 `guard_exemption`）；
  2. **安全动态行为门禁与测试注册表 (`run_collected_tests` / `cmd_run_tests`)**：支持在神经元与突触链路配置 `test_commands` 与 `test_registry`，在 `--preflight --run-tests` / `--run-tests` 下强制以 `stdin=subprocess.DEVNULL` + `timeout` 执行关联单测，并保持 `v3.0.x` 100% 向后兼容；
  3. **半纪元冷归档切分与全套门禁验证 (`docs/rules/RULES_EPOCH_1_9.md`、`docs/PROJECT_NEURONS.json`、`tools/tests/test_anti_regression_guards.py`)**：将 `Rule 1 ~ Rule 9` 切分封存至半纪元分卷，升级 `PROJECT_NEURONS.json` 至 `v3.0.12` 补齐 `Rule 1` / `Rule 4` / `Rule 19` 双向守卫与测试挂钩，跑通全量单测、双核门禁与 7 端打包冒烟。

### [v3.0.11] - 2026-11-25
#### P0 工单 #56：全局 `PreToolUse(run_command)` 物理防卡死双层门禁与 `180s` 默认超时看门狗落地 (Rule 18)
- **核心架构与工程交付**：
  1. **引号感知 Windows non-TTY stdin 死锁物理拦截与 `180s` 看门狗注入 (`{tools,installer/.../scripts}/context_guard_hook.py`)**：实装 `inspect_run_command_for_hang_risk` 与 `handle_run_command_pre_tool_use`（`DEFAULT_RUN_COMMAND_TIMEOUT_SECONDS = 180`），对无管道且缺 `< NUL` 的缺路径 `rg`/`rg.exe`、裸 `grep`/`findstr` 及 `pause`/`Read-Host`/无管道 `more`/`cmd /k`/交互式 `git commit` 返回 `decision: "deny"` 与改写指引（合法管道、显式 `< NUL` 与引号内字符串零误杀）；非 `IsDaemon: true` 且缺省或非正 `NotificationTimeoutSeconds` 自动通过 `overwrite` 注入 `180s` 看门狗；`main()` 走零 DB 快速通道，主窗与全部子代理 100% 同等受保护且严格 Fail-Open；
  2. **双端同源 `hooks.json` 挂载与沙箱实测 (`installer/install.py`、`tools/sync_and_pack.py`)**：双端同源向 `hooks.json` 的 `PreToolUse` 追加 `matcher: "run_command"`，并在 `--pack --verify` 沙箱实测验证拦截、放行与 `180s` 注入闭环；
  3. **全套单测与回归验收 (`tools/tests/test_run_command_guard.py`)**：新增专职防卡死单测套件覆盖死锁拦截、引号/管道零误杀、`overwrite` `180s` 注入与 Fail-Open 边界，累计跑通 **71/71** 全绿单测验收。

### [v3.0.10] - 2026-11-25
#### 右脑批量云端向量 50× 极速补算引擎 (`embed_texts_batch`)、每批即时落盘与 Sidecar 15s 防抖后台静默睡眠整理守护落地 (Rule 17)
- **核心架构与工程交付**：
  1. **多源云端批量向量 50× 加速与按批即时提交防回滚 (`{tools,installer/.../scripts}/right_brain.py`)**：在 `EmbeddingAdapter` 实装 `embed_texts_batch` 接入 Gemini `batchEmbedContents`（单批上限 `50`）、OpenAI 兼容批量数组（单批上限 `32`，按响应 `index` 排序对齐）与 Ollama `/api/embed` 批量端点，远端批量异常时自动无感降级逐条 `embed_text`；`backfill_embeddings` 默认 `limit=500` 按批即时 `conn.commit()` 杜绝长耗时强杀整事务回滚，并返回 `remaining_pending`；`memory` 工作区 `55` 条积压情景卡实测 **`10.76s`** 全量清零；
  2. **全局按库去重零开销巡检与 `auto_backfill` 开关治理 (`{tools,installer/.../scripts}/memory_dashboard.py`、`plugins/desktop-context/sidecars/context/index.html`)**：新增 `embed_backfill_all` 按规范化 `db_path` 去重巡检联邦与全部单机库，先以 `< 2ms` 纯本地 SQLite 计数预检（`0` 待补或纯本地模式 `0` 网络秒退），并将 `auto_backfill` 持久化于仓库外全局 `right_brain_config.json`；
  3. **Sidecar 120s 长耗时超时分流、`POST /poke-backfill` 鉴权轻推与 15s 防抖后台睡眠整理引擎 (`plugins/desktop-context/sidecars/context/{relay_engine.mjs,main.mjs}`、`{tools,installer/.../scripts}/context_guard_hook.py`)**：`relay_engine.mjs` 在 `startRelayDaemon` 暴露带 `x-relay-token` 鉴权的 `POST /poke-backfill` 并于 `close()` 调用 `closeAllConnections?.()` 杜绝 Node 24 HTTP/1.1 keep-alive 挂死；`context_guard_hook.py` `handle_stop` 新增 `0.35s` Fail-Open `_poke_sidecar_backfill` 停机轻推；`main.mjs` 为 `embed_backfill`/`embed_backfill_all`/`doc_reindex`/`left_reindex`/`left_audit` 放宽 `120s` 超时并透传真实 `stderr`，内置 `startAutoBackfillDaemon` 单飞互斥 + 失败指数退避（`5m➔15m➔30m➔60m`）+ 开机 `15s` / 停机 `15s` 防抖 / 每 `5m` 兜底三重 `.unref()` 触发；
  4. **全套单测与回归验收 (`tools/tests/{test_right_brain,test_memory_dashboard}.py`、`plugins/desktop-context/tests/test_auto_relay.py`)**：补齐批量向量补算/降级回退、`embed_backfill_all` 去重与零网络秒退、`/poke-backfill` 鉴权与 `startAutoBackfillDaemon` 防抖/退避单测，跑通 **61/61** 全绿单测验收。

### [v3.0.9] - 2026-11-25
#### 仿生右脑星型单向汇报联邦（`spoke | hub | mesh`）SQL 物理硬墙、开窗余温防串味与 `desktop-context` 一体化打包一键安装落地 (Rule 16)
- **核心架构与工程交付**：
  1. **仿生右脑星型单向汇报联邦与防串味 SQL 物理硬墙 (`{tools,installer/.../scripts}/{right_brain,context_guard_hook,memory_dashboard}.py`、`plugins/desktop-context/sidecars/context/index.html`)**：在 `right_brain.py` 引入 `FEDERATION_ROLES = ("spoke", "hub", "mesh")`（旧配置缺省向后兼容 `"mesh"`），`spoke` 在 `recall_right_brain` 主检索、`corpus_df` 统计及 1 跳 `doc_synapses`/`memory_edges` 突触扩散全链路加装不可绕过的 SQL `dept_id` / `workspace_key` 物理硬墙，彻底隔离部门间串味与上层战略倒灌；`hub` 全域只读汇聚下属部门记忆并支持 `filter_dept` 定点调阅；时序演进边与 3 跳 `relay_checkpoint` 滚动窗口严格锁定同 `workspace_key + dept_id`；`context_guard_hook.py` `_extract_dialogue_warmth_layer` 对 `spoke`/`hub` 严禁跨部门兜底补齐开窗余温；总控台 `🌐 跨部门联邦` 实装三档角色下拉、智能角色预选、`👑/📡/🔗` 星型徽章并持久化 `dept_roles`；
  2. **`desktop-context` 10 文件单源打包与 7 端一体化一键全自动安装 (`tools/sync_and_pack.py`、`installer/install.py`、`{installer,dist}/README.md`)**：`sync_and_pack.py` 按 `DESKTOP_CONTEXT_RUNTIME_FILES` 单源白名单将 `plugins/desktop-context/` 10 个零依赖运行时文件打入通用离线 zip；`installer/install.py` 默认一键全自动安装 `antigravity` 插件并恢复被禁用状态，同时为非 Antigravity 6 端同步落盘 `index.html` 命中独立总控台第 4 查找顺位，支持 `--no-context-monitor` 跳过开关与 `--uninstall` 无损清理；
  3. **全套单测与回归验收 (`tools/tests/{test_right_brain,test_memory_dashboard}.py`、`plugins/desktop-context/tests/test_auto_relay.py`)**：补齐星型联邦 SQL 硬隔离、跨部门突触拦截、开窗余温防串味与一体化打包安装用例，跑通 **55 项单测** 100% 全绿验收。
