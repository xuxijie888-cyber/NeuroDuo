# Three-Tier Memory v3.1.5 + 全局防压缩路由 + `desktop-context` 总控台 · 跨平台一键通用安装包

零第三方依赖（100% Python 3.8+ 标准库，零 npm 依赖），一键将 **工业级三级记忆滑动窗口底盘与仿生左右脑神经路由体系 (`three-tier-memory` v3.1.4，涵盖 Rule 1 ~ Rule 30：新增图形面板 Tab 4「实时表单免保存即点即测 Ping 验活」——留空 API Key 自动复用磁盘已存密钥并精准展示驱动源/模型/接口地址/维度/耗时或脱敏后的 HTTP 状态码/未启动/超时原因、「🚀 本地显卡 Ollama 2560d」一键预设按钮及前后端跨驱动源切换防串味纠偏，全面兼容 `AQ.*` 官方 Google Key；加固仿生右脑本地 GPU 向量底座 Ollama + `qwen3-embedding:4b` 2560 维显存自动释放 `keep_alive="3m"`、冷加载分层超时 `15s/120s`、`<0.35s` 本机回环预探针 `_probe_local_tcp_reachable` 极速短路降级及本机回环 `ProxyHandler({})` 开箱免配 `NO_PROXY` 直通；升级万级全库向量直扫基线 20,000 + NumPy 连续矩阵批量点积加速 `_batch_dot_blobs_with_query` + `4.5s` 云端跨洋冷握手超时加固；并内置跨行业通用五大支柱——全品类左脑 `Markdown / JSON / YAML / TOML / SQL / Shell` 章节级符号索引与 `code_guards.scope` 守卫、右脑 `--collapse-relays` 过程检查点折叠与零依赖双语/图谱同义词桥接、通用产出物指标与零依赖图像宽高/ROI 视觉基线门禁 `artifact_guards`、单卡一键原子结单分账引擎 `memory_seal` / `seal_memory.py`（第 7 MCP 工具）与星型联邦 `hub_broadcast` 置顶单向广播；同时涵盖全场景自动跨窗接力根治、左脑 `FileAnalysisCache` 21.5× 与右脑冷归档/双覆盖索引 13.8× 提速、`anti_short_circuit` / `asset_hygiene_guards` / `check_unsynced_memory_drift` 物理门禁、全局 `PreToolUse(run_command)` 物理防卡死底座与 `NotificationTimeoutSeconds=180` 看门狗、50× 批量向量补算 `embed_texts_batch`、星型单向汇报 `spoke | hub | mesh` SQL 物理硬墙、四态同源双脑保鲜、`<=4KB` 薄交接单与 `installer/README.md` ➔ `dist/README.md` 字节级镜像闭环)**、**全局 L1/L2/L3-A(`run_workflow`)/L3-B(`auto-swarm`) 四级无冲突编排与长上下文防压缩准则 (`context-routing` + 伴生 `auto-swarm` 技能)** 及 **内嵌单源打包的 `desktop-context` 上下文监视器与四合一可视化治理总控台（含 `emitRelaySpawnedExtensions` 通用换窗扩展点、`isCurrentEndpointOwner` 僵尸栅栏、按工作区模型锁定/继承、`run_workflow`/`swarm` 遥测识别、120s 长耗时分流、`POST /poke-backfill` 15 秒防抖后台静默睡眠整理守护、`45%~85%` 弹性水位滑块与 `👑/📡/🔗` 星型徽章）** 无损部署至主流 AI 编程智能体与自定义 DeepSeek API Harness。

---

## 一、快速一键安装（Windows / macOS / Linux）

运行以下任一入口即可**一键全自动装齐**（包含核心技能、全局防压缩规则、`256k` 硬件与 `PreToolUse(run_command)` 防卡死钩子、Antigravity `desktop-context` 侧边栏监视器插件以及其他 6 端独立 Web 总控台静态页；如需跳过监视器/总控台安装，可附加可选参数 `--no-context-monitor`）：

### 1. 交互式菜单安装（零参数启动）
自动扫描本机已安装的 AI 编程工具并弹出编号选择菜单（支持选 `D` 自动探测、`A` 全量安装或指定如 `1,2,7`）：

- **Windows（双击或命令行）**：
  ```powershell
  # 双击 install_windows.bat，或在 PowerShell 中运行：
  .\install_windows.ps1
  ```
- **macOS / Linux / WSL / Git Bash**：
  ```bash
  chmod +x install_unix.sh
  ./install_unix.sh
  ```

### 2. 零提示全自动静默安装（CI / 脚本一键闭环）
```bash
# 自动检测本机已安装的智能体并静默全量装齐（含 desktop-context 上下文监视器与总控台）
python install.py --yes

# 一次性为全部 7 大智能体目标全量部署（100% 幂等，重复运行不产生重复规则块）
python install.py --agents all --yes

# 按需指定部分智能体（逗号分隔）
python install.py --agents claude,codex,opencode,deepseek --yes

# 如仅需安装记忆技能与规则、跳过上下文监视器插件与 Web 总控台静态页（可选）
python install.py --agents all --no-context-monitor --yes
```

---

## 二、7 大智能体目标精确落盘映射表

安装器在复制 `SKILL.md` 时会自动将 `<SKILL_DIR>` 替换为对应智能体的**真实规范化路径**，对共享型全局指令文档（`CLAUDE.md` / `AGENTS.md` / `GEMINI.md`）采用幂等标记块 `<!-- BEGIN: THREE-TIER-MEMORY-CONTEXT-ROUTING --> ... <!-- END: THREE-TIER-MEMORY-CONTEXT-ROUTING -->` 无损合并（**100% 保留用户原有自定义规则**）；同时默认为 `antigravity` 自动部署 `~/.gemini/config/plugins/desktop-context/` 插件（并保留 `.git`/`.data`/`.env`/`node_modules`、自动恢复被禁用的启用态），为其余 6 端自动配齐 `<SKILL_DIR>/plugins/desktop-context/sidecars/context/index.html` 独立 Web 总控台静态页。

| 标识 (`--agents`) | 适用客户端 / 运行形态 | 技能目录 (`three-tier-memory` v3.1.4) | 全局防压缩、子代理调度与可视化总控台落盘位置 | 原生工具链适配要点 |
| :--- | :--- | :--- | :--- | :--- |
| `antigravity` | Google Antigravity IDE / CLI | `~/.gemini/config/skills/three-tier-memory/` | `~/.gemini/config/rules/context-routing.md` (`trigger: always_on`) + `~/.gemini/config/hooks.json` (`256k` 硬件水位熔断、`PreToolUse(run_command)` 防卡死与跨窗接力 Hook) + `~/.gemini/config/plugins/desktop-context/` (`Context Usage` 四合一可视化总控台插件) | `invoke_subagent` (`research` / `self`)、`StartLine..EndLine`、`edit_file`、`SESSION_RELAY.md`、重启/重载即可启用侧边栏 |
| `claude` | Claude Code（含 `ANTHROPIC_BASE_URL` 挂载 DeepSeek） | `~/.claude/skills/three-tier-memory/` | `~/.claude/CLAUDE.md`（幂等标记块合并）+ 独立 Web 总控台静态页 (`<SKILL_DIR>/plugins/desktop-context/sidecars/context/index.html`) | `Task` (`Explore` / `general-purpose`)、`Read(offset,limit)`、`Edit` |
| `codex` | OpenAI Codex CLI | `~/.codex/skills/three-tier-memory/` | `~/.codex/AGENTS.md`（幂等标记块合并）+ 独立 Web 总控台静态页 | 子代理隔离、行号切片直读、`apply_patch` 局部补丁 |
| `gemini` | Google Gemini CLI | `~/.gemini/skills/three-tier-memory/` | `~/.gemini/GEMINI.md`（幂等标记块合并）+ 独立 Web 总控台静态页 | `read_file(offset,limit)`、`replace` 增量替换、静默 Shell |
| `cursor` | Cursor IDE | `~/.cursor/skills/three-tier-memory/` | `~/.cursor/rules/context-routing.mdc` (`alwaysApply: true`) + 独立 Web 总控台静态页 | Cursor Subagent/Task、精确行区间直读、局部增量编辑 |
| `opencode` | OpenCode CLI（DeepSeek / 本地 / 多模型终端） | `~/.config/opencode/skills/three-tier-memory/` | `~/.config/opencode/AGENTS.md`（幂等标记块合并）+ 独立 Web 总控台静态页 | `task` (`explore` / `general`)、`read(offset,limit)`、`edit`/`patch` |
| `deepseek` | 自研 / DIY Python DeepSeek Harness (`api.deepseek.com`) | `~/.deepseek-harness/skills/three-tier-memory/`（支持 `--deepseek-dir` 自定义） | `~/.deepseek-harness/SYSTEM_PROMPT_ADDON.md` + `AGENTS.md` + 函数 Schema 与适配器 + 独立 Web 总控台静态页 | 针对 `64k/128k` 窗口与 `8k` 输出上限强化防截断与进程内零延迟路由 |

---

## 三、DeepSeek 生态双路径接入指南

### 路径 A：现成终端 Agent（Claude Code / OpenCode）直连 DeepSeek API
1. 运行一键安装：
   ```bash
   python install.py --agents claude,opencode --yes
   ```
2. 配置 DeepSeek Anthropic/OpenAI 兼容端点（例如 Claude Code 设置 `ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic` 与 `ANTHROPIC_MODEL=deepseek-chat`），即可直接获得 `three-tier-memory` 技能与 `64k/128k` 防爆窗全局调度保护。

### 路径 B：自研 Python DeepSeek Agent Harness（3 行代码免 MCP 直连）
将套件直接投放到你的自研 Agent 仓库目录（或默认 `~/.deepseek-harness`）：
```bash
python install.py --agents deepseek --deepseek-dir "/path/to/your_harness" --yes
```
在你的 Python `api.deepseek.com` 循环中仅需 **3 行代码**即可挂载丘脑唤醒、符号定位与冷库规则直切工具：
```python
from pathlib import Path
from openai import OpenAI
from deepseek_harness_adapter import get_deepseek_tools, dispatch_memory_tool

client = OpenAI(api_key="YOUR_DEEPSEEK_KEY", base_url="https://api.deepseek.com")
system_addon = Path("SYSTEM_PROMPT_ADDON.md").read_text(encoding="utf-8")

# 1) 注入防爆窗系统提示词与 3 个神经记忆工具 Schema
resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "system", "content": base_prompt + "\n\n" + system_addon}, *user_msgs],
    tools=get_deepseek_tools(),
)

# 2) 进程内毫秒级分发 neural_wakeup / locate_symbols / slice_rules（无需启动 MCP 子进程）
for call in (resp.choices[0].message.tool_calls or []):
    tool_output = dispatch_memory_tool(call.function.name, call.function.arguments, project_root="/path/to/repo")
```

---

## 四、项目接入指南（全新项目 / 半途存量老项目）、日常口令与无损卸载

### 1. 场景 A：全新项目首次一键建库 + 挂载全端 MCP
```bash
python install.py --agents all --yes \
    --init-project "/path/to/your_project" \
    --bind-mcp "/path/to/your_project"
```
- `--init-project <DIR>`：自动调用 `scaffold_memory.py --target-dir <DIR> --ide all`，生成热记忆滑动窗口 (`PROJECT_HANDOVER.md`)、Tier-1.5 雷达索引、45KB 受控冷归档、`PROJECT_NEURONS.json` v3.0、`tools/` 神经路由 + 右脑 (`right_brain.py`) 与双门禁引擎、纯 LF `pre-commit` 钩子，并预编译 `.memory_cache/hippocampus.db`。
- `--bind-mcp <DIR>`：在不破坏任何已有 MCP 服务的前提下，将项目级 `neural-memory-router` 写入目标客户端配置（`~/.gemini/config/mcp_config.json`、`<DIR>/.mcp.json`、`~/.codex/config.toml`、`~/.gemini/settings.json`、`~/.cursor/mcp.json`）。

### 2. 场景 B：已开发到一半的「存量老项目」半途无损接入（换新电脑 / 半途引入必读）
对已经写了一半甚至数万行代码的半途项目 **100% 适用且零破坏**（绝不覆盖业务源码或手写规则）。
> ⚠️ **关键提醒**：半途项目里原本还没有 `tools/` 路由脚本与 `PROJECT_HANDOVER.md` 等底盘文件，因此**第一次接入时不能只说“同步记忆系统”**（该口令用于已有底盘后的增量归档），须先做一次 **「初始化建库 + 存量代码盘点」**（仅首次需要，以下两种方式任选其一）：

- **方式一：纯自然语言对话一键建库盘点（零命令行，最推荐）**
  在本机运行完第一节全局安装器后，直接打开该半途项目，向 AI 发送以下首轮指令：
  > **“请调用 `three-tier-memory` 技能为当前项目建立三级记忆系统（并绑定本地 MCP），然后按分片规则扫描现有代码架构、核心模块与关键函数，完成首次记忆与神经元图谱盘点归档。”**
  - **执行效果**：AI 会先自动铺设全套 v3.1.4 记忆目录、`tools/` 脚本与 `pre-commit` 双门禁，随后分片梳理你前一半已写好的模块架构、历史设计约束、核心函数锚点（`anchor_symbols`）与代码守卫（`code_guards`），编译生成首版海马体索引 `.memory_cache/hippocampus.db`。完成后提交一次 Git 即告接入完毕。

- **方式二：命令行 1 秒铺底盘 + 对话盘点填肉**
  1. 先在终端运行命令铺好骨架并注册 MCP（重启一次客户端使 MCP 生效）：
     ```bash
     python install.py --init-project "/path/to/halfway_project" --bind-mcp "/path/to/halfway_project" --yes
     ```
  2. 打开项目对话发送：**“请扫描盘点当前存量代码架构、核心模块与关键函数，补齐 `PROJECT_NEURONS.json` 与初始铁律，并同步记忆系统。”**

### 3. 日常研发与跨会话接力黄金工作流（首次建库后通用）
无论全新项目还是半途接入项目，完成首次建库后日常迭代完全一致：
1. **标准封版顺序（先同步记忆 ➔ 再提交 Git ➔ 最后开新会话）**：
   - 平时小步编码调试无需频繁改版本号；每当一个完整功能验收通过、准备归档或换新窗口前，直接发送口令：
     > **“同步记忆系统并提交 git”**
   - 将“业务代码 + 新增 Rule + `PROJECT_NEURONS.json` 代码守卫”打包进**同一个原子 Git Commit**，确保工作区 `clean` 且任意历史版本回滚时代码与记忆始终 100% 自洽对齐。
2. **`256k` 弹性水位预警与跨会话海马体护航式零损接力（Antigravity `Stop` 钩子 + `desktop-context` 四态同源联动）**：
   - 在 Antigravity 桌面端启用 `desktop-context` 侧边栏后，支持在 `45%~85%` 弹性调节换窗水位（默认 `72%`，`>=450k` 大窗口模型自适应 `<=62%` 提前换窗，`/ >=84%` 扩读限流）；停机瞬间 `Stop` 钩子自动/手动四态同源增量刷新 `hippocampus.db` 并沉淀右脑 3 跳去重接力检查点，联动 Sidecar 拉起同工作区 `0 Token` 新窗口，由 `SessionStart` 注入在途致敏双向突触共振简报并挂载 `<=4KB` 薄交接单 + `neural_wakeup` 无缝续跑（纯 CLI 环境或关闭自动接力开关时，手动点击 **`+` 新开会话**输入 **`继续`** 同样享受双脑同源保鲜）。

### 4. ✨ `v3.1.0 ~ v3.1.4` 五大跨行业通用支柱与万级向量直扫速查
1. **左脑全品类文档/配置符号解析与章节作用域守卫**：原生解析 `Markdown / JSON / YAML / TOML / SQL / Shell` 章节与键值区间，配合 `PROJECT_NEURONS.json` 的 `code_guards.scope` 实现非代码资产的物理防漂移守卫。
2. **右脑检查点折叠与零依赖双语/图谱同义词桥接**：支持在里程碑结晶时自动折叠所有在途接力检查点，并内置离线双语词表 + 神经元图谱同义词桥接提升召回命中率：
   ```bash
   python tools/right_brain.py memorize --title "里程碑定版" --summary "关键架构决策与接口约定" --collapse-relays
   ```
3. **声明式产出物与零依赖图像/ROI 视觉基线门禁 (`artifact_guards`)**：支持文件体量、JSON 指标断言与 PNG/JPEG/BMP 宽高及 ROI 视觉基线校验：
   ```bash
   python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts
   ```
4. **单卡一键原子结单分账引擎 (`memory_seal.py` / `seal_memory.py` + 第 7 MCP 工具 `memory_seal`)**：
   ```bash
   # 通过单张 JSON 结单卡原子完成四档同步、>42KB 自动半纪元分卷、双门禁联检（失败自动回滚）与左右脑全量刷新
   python tools/memory_seal.py --card .memory_cache/seal_card.json --auto-split --pretty
   # 或调用全局技能副本：python "<SKILL_DIR>/scripts/seal_memory.py" --card .memory_cache/seal_card.json --auto-split --pretty
   ```
5. **星型联邦全局置顶状态槽单向广播 (`hub_broadcast`)**：`hub` 节点单向广播全局置顶策略至所有 `spoke` 子部门，按 `--slot` 幂等覆写：
   ```bash
   python tools/right_brain.py memorize --title "阶段发布公告" --summary "当前阶段统一约束与冻结窗口" --broadcast --slot "release_policy"
   python tools/right_brain.py broadcasts --root .
   ```
6. **万级全库向量毫秒级直扫 (`v3.1.1`)**：全库直扫基线扩展至 **`20,000`** 条；若环境安装了 NumPy 自动启用连续矩阵批量点积 **`_batch_dot_blobs_with_query`** 毫秒级完成全库打分（零强制依赖，无 NumPy 自动回退纯标准库）；云端跨洋冷握手超时统一加固至 **`4.5s`**。

### 5. 🟣 右脑本地 GPU 离线向量引擎（推荐主力）、云端备选与跨部门联邦配置
- **免配置默认模式（开箱即用）**：零 API Key 默认启用本地字符/词元混合 TF-IDF + SQLite FTS5（`local_idf` 防串味模式），自动解析正式业务 `.md/.txt` 章节树 `[LStart..LEnd]` 与跨文稿锚点耦合，并在每次 `Stop` 钩子自动增量捕获对话情景卡片；`neural_wakeup` 通过胼胝体按需融合右脑脉络（纯技术查询零噪声静默）。
- **安全配置存储**：向量配置与密钥以 `0600` 权限独立保存在仓库外 `~/.gemini/config/right_brain_config.json`（绝不进 Git，读取优先级高于系统同名旧环境变量，**配置一次本机所有新老项目永久通用**）。

#### ⚡ 组合 B（推荐主力）：本地 GPU 零成本离线向量引擎（`Ollama` + `qwen3-embedding:4b`，2560 维）
配备独立显卡或 Apple Silicon 统一内存的本机，强烈推荐切换至本机离线高维向量引擎：零费用、断网可用、2560 维语义精度高、数据 100% 不出本机。
- **显存防抢占 (`--keep-alive 3m`)**：自动透传 `keep_alive="3m"`，闲置 3 分钟自动释放显存，避免长期占用影响重型图形、三维建模或渲染软件。
- **未启动 `<0.35s` 极速短路降级**：请求前自动执行本机 TCP 预探针（`_probe_local_tcp_reachable`），未启动 Ollama 时 `<0.35s` 静默无感退回 `local_idf`。
- **冷加载超时宽限 (`15s / 120s`)**：单次在线查询提供 `15s` 冷拉起宽限，批量重算提供 `120s` 宽限，确保首次加载权重不误报失败。
- **开箱免配 `NO_PROXY` 本机回环直通 (`ProxyHandler({})`)**：针对 `127.0.0.1 / localhost / ::1` 自动绕过系统 HTTP/HTTPS 代理，即使开启全局代理/TUN 工具也无需手动折腾 `NO_PROXY`。
- **图形面板一键填入与免保存实时 Ping 验活 (`v3.1.4`)**：在总控台 Tab 4（`⚙️ 向量与设置`）可直接点击「**🚀 本地显卡 Ollama 2560d**」一键预设按钮填入模型/端点/保活参数，并点击「📡 真实联网 Ping 验活」基于当前表单实时参数免保存发包测活（无需先写入磁盘配置）。

```bash
# 1) 安装并拉取 2560 维高精模型
ollama pull qwen3-embedding:4b

# 2) 一键写入全局向量配置（含闲置 3 分钟自动卸载显存）
python tools/right_brain.py config --provider ollama --base-url "http://127.0.0.1:11434" --model "qwen3-embedding:4b" --keep-alive 3m

# 3) 发起真实连通性验活（预期末尾输出 live_ping: OK ... dim=2560）
python tools/right_brain.py status --root . --ping

# 4) 从 local_idf 或旧云端 768/1024 维切换后，一键执行跨模型全库换芯重算
python tools/right_brain.py backfill-embeddings --root . --limit 2000
```

| 常见故障现象 | 根因与机制 | 处置方法 |
| :--- | :--- | :--- |
| `status --root . --ping` 显示退回 `local_idf` | 本机 Ollama 服务未运行或端口非默认 `11434` | 启动 Ollama 后复测；未启动期间 `<0.35s` 自动无感短路降级，不阻塞任何工作流 |
| 首次 `--ping` 等待 5~12 秒 | 模型首次从磁盘冷加载进显存 | 属正常冷启动（已内置 `15s` 在线 / `120s` 批量超时宽限），热态调用为毫秒级 |
| 本机开了全局代理后担心 `127.0.0.1` 报 `502/503` | 常规 `urllib` 默认继承系统代理变量 | `v3.1.3` 已内置回环地址 `ProxyHandler({})` 直连旁路，开箱免配 `NO_PROXY` |
| 升级到 2560 维后旧记忆未能按新向量召回 | 历史节点缓存的仍是旧模型维度或空向量 | 执行 `python tools/right_brain.py backfill-embeddings --root . --limit 2000` 全库换芯 |
| 与重型图形/渲染软件同时运行时需立刻释放显存 | 模型尚在 `3m` 驻留保活窗口内 | 等待 3 分钟自动卸载，或改用 `--keep-alive 0` 实现每次请求完即刻释放 |

#### ☁️ 云端备选方案（无本机 GPU 时适用）
- **云端方案 A：谷歌官方免费原生 Key（768 维 `gemini-embedding-001`，需本机网络/系统代理可访问谷歌）**
  1. 浏览器访问 `https://aistudio.google.com/app/api-keys` ➔ 点击右上角 **`Create API key`** 复制生成的官方原生密钥（`AQ.` 或 `AIza` 开头，享官方 Free Tier 免费额度）；
  2. ⚠️ **避坑提示**：请勿直接填写仅勾选了聊天模型权限的第三方 NewAPI / OneAPI 中转站 `sk-...` 令牌（会因无向量模型权限报 `403` 自动退回本地模式）；
  3. 运行一键配置：
     ```bash
     python tools/right_brain.py config --provider gemini --model gemini-embedding-001 --api-key "粘贴你的官方Key"
     ```
- **云端方案 B：国内免代理直连免费源（硅基流动 `BAAI/bge-m3` 1024 维 / OpenAI 兼容接口）**
  1. 在硅基流动（`https://cloud.siliconflow.cn`，`BAAI/bge-m3` 官方长期免费）或已开通向量渠道的兼容平台获取 API Key；
  2. 运行一键配置：
     ```bash
     python tools/right_brain.py config --provider openai --base-url "https://api.siliconflow.cn/v1" --model "BAAI/bge-m3" --api-key "粘贴你的Key"
     ```
- **一键真实联网/本机验活（确认非静态假象）**：
  运行带 `--ping` 的状态自检命令（未建项目时也可直接跑 `~/.gemini/config/skills/three-tier-memory/scripts/right_brain.py status --root . --ping`）：
  ```bash
  python tools/right_brain.py status --root . --ping
  ```
  看到末尾输出 `live_ping: OK (verified cloud/model vector, dim=2560, ...)`（或云端 `dim=768` / `dim=1024`）即代表真向量已 100% 跑通！

- **1 行绑定跨部门同项目星型单向汇报联邦**（支持 `spoke | hub | mesh` 三档角色：`spoke` 职能子部门全链路 SQL 物理硬墙防横向串味与战略倒灌、`hub` 指挥中心全域只读汇聚并支持 `filter_dept` 定点调阅与 `hub_broadcast` 广播、`mesh` 兼容平级双向，异构项目严格物理分库）：
  ```bash
  python tools/right_brain.py bind --project "your-project" --dept "core-team" --role spoke
  # 查看状态 / 解绑回退独立私有库：python tools/right_brain.py status --root . --ping | python tools/right_brain.py unbind
  ```
- **MCP 7 工具直调（+ DeepSeek 6 工具）**：除左脑三大工具外，自动暴露右脑 `right_brain_memorize`（含 `supersedes_ids` 推翻旧方案自动降权、`--collapse-relays` 检查点折叠与 `hub` 广播槽位）、`right_brain_recall`、`right_brain_federation` 及第 7 工具 `memory_seal`（单卡一键原子结单分账，对应 CLI `tools/memory_seal.py` / `scripts/seal_memory.py`）。

### 🎛️ 可视化治理总控台（免命令行配置 · 安装包已内嵌自动装齐）
- **Antigravity 桌面端**：运行一键安装器后重启/重载 Antigravity，直接展开右侧 `Context Usage` 侧边栏，点击顶部四标签（`📊 水位监控` · `🌐 跨部门联邦` · `🧠 左右脑中枢` · `⚙️ 向量与设置`），即可全可视化点选配置星型单向汇报联邦角色（三角色下拉、智能预选与 `👑/📡/🔗` 徽章，持久化 `dept_roles`）、配置本地 Ollama 或云端向量并一键全库换芯补算、管理左右脑记忆，以及调节换窗水位滑块（`45%~85%`，大窗口自适应 `<=62%`）与自动换窗上限（`1~100`）。
- **`v3.1.4` Tab 4 实时表单 Ping 验活与跨驱动源防串味增强**：
  1. **「🚀 本地显卡 Ollama 2560d」一键预设按钮**：自动填入 `ollama` / `qwen3-embedding:4b` / `http://127.0.0.1:11434` / `3m`，并与 Google AI Studio 768d、硅基流动 1024d、纯本地 IDF 并列一键切换；
  2. **实时表单免保存即点即测 Ping 验活**：直接按当前表单所填参数发包测活（留空 API Key 时自动复用磁盘已存密钥；含密钥载荷自动经 `0600` 临时文件安全中转防命令行泄露），成功时精准展示**驱动源 / 模型 / 接口地址 / 维度 / 耗时**，失败时精准展示经脱敏的**具体 HTTP 状态码 / 服务未启动 / 超时原因**；
  3. **前后端跨驱动源切换防串味纠偏**：切换驱动源下拉框或后端解析配置时自动清除异源残留模型名与接口地址，杜绝跨源错配，并全面兼容 `AQ.*` 官方 Google Key。
- **`v3.1.5` 覆盖升级精准热重启、WebView 零缓存与三源镜像防错装 (`Rule 31`)**：
  1. **覆盖升级自动精准热重启旧版驻留 Sidecar**：覆盖安装完成后，安装器优先经回环直连发送带 `X-Relay-Token` 鉴权的 `POST /shutdown-for-upgrade` 令旧版 Sidecar 优雅退场；对尚未内置该接口的历史版本，按当前用户目录的 `sidecar_endpoint.json` 与 `sidecar.log` 双源反查监听 PID，经单进程命令行 `main.mjs` 指纹校验后精准终止（零误杀、严禁 `/T` 进程树连坐），由宿主自动拉起新版进程；
  2. **WebView / 独立总控台零缓存响应头与版本徽标**：侧边栏与独立 Web 总控台统一返回 `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`、`Pragma: no-cache`、`Expires: 0` 与 `X-TTM-UI-Version` 四项响应头，面板直观显示当前版本号徽标，彻底消除升级后前端仍停留在旧缓存的假象；
  3. **物理三源镜像、缺载荷 Fail-Closed 与原子写后回读自检**：`payload/plugins/desktop-context/` 10 个纯净运行文件与母仓源码及发行压缩包保持 100% 纯 LF 且 SHA-256 三源全等；安装器缺失载荷即 Fail-Closed 阻断，逐文件原子写后校验 SHA-256 并回读断言 `index.html` 关键 UI 锚点（`value="ollama"`、`data-emb-preset="ollama"`）存在后方可验收通过。
- **其他终端客户端（Claude Code / Codex / Cursor / Gemini CLI / OpenCode / DeepSeek）**：安装器已同步配齐独立 Web 总控台静态页，运行一行 `python <SKILL_DIR>/scripts/memory_dashboard.py serve --open`（或在已初始化项目中运行 `python tools/memory_dashboard.py serve --open`）即可在本地浏览器打开完全相同的四合一可视化配置总控台！

### 6. 干净无损卸载（`--uninstall`）
```bash
# 仅移除 three-tier-memory 技能目录、desktop-context 插件目录、硬件 Hook 键与规则标记块，100% 保留用户原有自定义配置
python install.py --agents all --uninstall --yes

# 如需一并从对应 MCP 配置中移除 neural-memory-router 条目：
python install.py --agents all --bind-mcp "/path/to/your_project" --uninstall --yes
```

---

## 五、安装包目录结构

```text
three-tier-memory-v3-installer/
├─ install.py                                   # 零依赖跨平台通用安装器主程序 (Python 3.8+ 标准库，默认全自动装齐插件与总控台)
├─ install_windows.bat                          # Windows 双击/CMD 一键启动器 (UTF-8 + 双击末尾悬停)
├─ install_windows.ps1                          # Windows PowerShell 包装脚本
├─ install_unix.sh                              # macOS / Linux 纯 LF 一键安装脚本 (自动探测 python3/python)
├─ README.md                                    # 使用与集成说明文档（含存量半途项目接入与日常口令 SOP）
└─ payload/
   ├─ skills/three-tier-memory/                 # 完整 v3.1.5 核心技能包 (SKILL.md + seal_memory.py / memory_dashboard.py / right_brain.py / context_guard_hook.py 等 scripts + templates + docs)
   ├─ plugins/desktop-context/                  # 内嵌上下文监视器与四合一可视化治理总控台 (10 个纯净运行文件，零 npm 依赖: plugin.json + LICENSE + README.md + assets/logo.svg + sidecars/context/{sidecar.json,package.json,main.mjs,relay_engine.mjs,context_report.py,index.html})
   ├─ rules/context-routing.md                  # 全局 256k 上下文防自动压缩与子智能体分级路由基准规则
   └─ deepseek/                                 # DeepSeek API 自研 Harness 专属适配套件
      ├─ SYSTEM_PROMPT_ADDON.md                 # DeepSeek-V3/R1 (64k/128k) 系统提示词增强块
      ├─ deepseek_function_tools.json           # Chat Completions Function Calling JSON Schema (左/右脑 6 工具)
      └─ deepseek_harness_adapter.py            # 零依赖 Python 进程内左/右脑 6 工具路由器
```
