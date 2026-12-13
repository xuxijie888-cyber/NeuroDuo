> 🌐 **Language**: **English** | [简体中文 (QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md)](QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK_zh-CN.md) · [🏠 Repository Home](../README.md) · [📖 Architecture Whitepaper](ARCHITECTURE_BLUEPRINT_v3.1.5.md)

# NeuroDuo v3.1.5 — 5-Step Multi-Workspace Reproduction Playbook, 4-Tab Governance Console Guide & Universal Technical CEO Charter

> **Scope & Purpose**: This playbook documents the exact **Day-1 organizational setup, 4-Tab visual governance console configuration, and non-coding Technical CEO coordination charter** used in production to build and ship a `300,000+ LoC` pure-Gemini commercial system across `400+` sessions (`~80M–100M+` cumulative tokens) and `7` isolated sibling workspaces in **Google Antigravity 2.0** with zero architectural drift. Every command, directory layout, and charter template below is ready to copy, paste, and run in **Google Antigravity 2.0** or any mainstream MCP-compatible coding agent client.

---

## Table of Contents

1. [Part 1 · 5-Step Hands-On Multi-Workspace Workflow](#part-1--5-step-hands-on-multi-workspace-workflow)
   - [Step 1 · Partition Isolated Physical Workspaces & Run the Global One-Line Installer](#step-1--partition-isolated-physical-workspaces--run-the-global-one-line-installer)
   - [Step 2 · Scaffold 3-Tier Memory & Bind Star-Topology Federation (`spoke` vs. `hub`)](#step-2--scaffold-3-tier-memory--bind-star-topology-federation-spoke-vs-hub)
   - [Step 3 · Lock Departmental Domain Boundaries & Scoped Code/Artifact Guards](#step-3--lock-departmental-domain-boundaries--scoped-codeartifact-guards)
   - [Step 4 · 60-Second Setup Tour of the 4-Tab Governance Console](#step-4--60-second-setup-tour-of-the-4-tab-governance-console)
   - [Step 5 · Appoint a Non-Coding Technical CEO in `ceo-hub` & Cross-Workspace Dispatch](#step-5--appoint-a-non-coding-technical-ceo-in-ceo-hub--cross-workspace-dispatch)
2. [Part 2 · Daily Zero-CLI Workflow & Ultra-Short Natural-Language Commands](#part-2--daily-zero-cli-workflow--ultra-short-natural-language-commands)
   - [2.1 Four Automatic Background Lifecycle Behaviors](#21-four-automatic-background-lifecycle-behaviors)
   - [2.2 Five Ultra-Short Natural-Language Chat Prompts (Departmental Workspaces)](#22-five-ultra-short-natural-language-chat-prompts-departmental-workspaces)
   - [2.3 Natural-Language Executive Governance in `ceo-hub` (Zero-CLI `hub_broadcast` & `filter_dept`)](#23-natural-language-executive-governance-in-ceo-hub-zero-cli-hub_broadcast--filter_dept)
3. [Part 3 · Universal Multi-Workspace CEO Agent Charter (Copy-Paste Template)](#part-3--universal-multi-workspace-ceo-agent-charter-copy-paste-template)

---

## Part 1 · 5-Step Hands-On Multi-Workspace Workflow

### Step 1 · Partition Isolated Physical Workspaces & Run the Global One-Line Installer

1. **Create Isolated Physical Workspaces Before Writing Business Code**: Instead of mixing core algorithms, frontend UI, cloud billing portals, and binary security tooling inside a single monolithic context window, create sibling folders matching your engineering departments (new specialized folders can be added dynamically at any stage of the project):
   ```text
   my-product-org/
   ├── ceo-hub/          # 👑 Coordinator Hub (Technical CEO — architecture, RACI arbitration, dispatch & sign-off; NO business coding)
   ├── core-engine/      # 📡 Spoke 1: Core Backend / Engine / Domain Algorithms
   ├── ui-client/        # 📡 Spoke 2: Client UI / Frontend / Rendering Pipeline
   ├── cloud-web/        # 📡 Spoke 3: Official Web Portal, Cloud Identity & Billing APIs
   ├── security-qa/      # 📡 Spoke 4: Hardening, Anti-Tamper, Cryptographic Licensing & Release Audits
   └── shared_contracts/ # 📜 Lightweight folder for >80-line cross-department API contracts & work orders
   ```
   Open or register each workspace (`ceo-hub`, `core-engine`, `ui-client`, `cloud-web`, `security-qa`) independently in **Google Antigravity 2.0**.
2. **Run the One-Line Global Installer**:
   ```bash
   git clone https://github.com/xuxijie888-cyber/NeuroDuo.git
   cd NeuroDuo
   python installer/install.py --agents antigravity --yes --lang en
   ```
   *(Automatically deploys the `three-tier-memory` & `auto-swarm` skills, L0 `256k` context-throttling & arithmetic subagent line-budget rules, `SessionStart` / `PreToolUse` / `Stop` hooks, and the resident `desktop-context` 4-Tab Visual Governance Sidecar.)*

---

### Step 2 · Scaffold 3-Tier Memory & Bind Star-Topology Federation (`spoke` vs. `hub`)

1. **Scaffold 3-Tier Memory & Bind the 7-Tool Stdio MCP Server in Each Workspace**:
   `scaffold_memory.py` initializes `PROJECT_HANDOVER.md` (hot FIFO sliding window), `docs/PROJECT_NEURONS.json` (neuron & guard graph), and `.memory_cache/hippocampus.db` (symbol index), while `--bind-mcp` registers the zero-dependency 7-tool Stdio MCP server:
   - **macOS / Linux**:
     ```bash
     for ws in ceo-hub core-engine ui-client cloud-web security-qa; do
       python ~/.gemini/config/skills/three-tier-memory/scripts/scaffold_memory.py \
         --target-dir "/abs/path/to/my-product-org/$ws" \
         --project-name "$ws" \
         --version "v1.0.0" \
         --tech-stack "Polyglot" \
         --ide antigravity
       python installer/install.py --agents antigravity --yes --bind-mcp "/abs/path/to/my-product-org/$ws"
     done
     ```
   - **Windows (PowerShell)**:
     ```powershell
     foreach ($ws in @("ceo-hub", "core-engine", "ui-client", "cloud-web", "security-qa")) {
       python "$HOME\.gemini\config\skills\three-tier-memory\scripts\scaffold_memory.py" `
         --target-dir "D:\my-product-org\$ws" --project-name $ws --version "v1.0.0" --tech-stack "Polyglot" --ide antigravity
       python installer/install.py --agents antigravity --yes --bind-mcp "D:\my-product-org\$ws"
     }
     ```
2. **Bind Star-Topology Federation Roles (`👑 Hub` vs. `📡 Spoke`)**:
   Bind visually in Tab 2 (**`🌐 Federation`**, see Step 4) or deterministically via CLI:
   ```bash
   # Bind CEO coordinator workspace as 'hub' (read-only cross-department visibility + exclusive sticky broadcast authority):
   python "/abs/path/to/my-product-org/ceo-hub/tools/right_brain.py" bind \
     --project "my-product-org" --dept "ceo-hub" --role hub --root "/abs/path/to/my-product-org/ceo-hub"

   # Bind every engineering department workspace as 'spoke' (hermetic SQL hard-wall isolation; upward-only reporting):
   for dept in core-engine ui-client cloud-web security-qa; do
     python "/abs/path/to/my-product-org/$dept/tools/right_brain.py" bind \
       --project "my-product-org" --dept "$dept" --role spoke --root "/abs/path/to/my-product-org/$dept"
   done
   ```
3. **Publish Top-Down Pinned Strategic Directives (`hub_broadcast`, `≤ 600 B`) from `ceo-hub`**:
   - **Via MCP Tool (`right_brain_memorize`)**: Pass `{"title": "Architecture Baseline v1", "summary": "Freeze Auth REST contract v1; all client-cloud tokens use Ed25519 JWT.", "broadcast": true, "slot": "arch_baseline"}`.
   - **Via CLI**:
     ```bash
     python "/abs/path/to/my-product-org/ceo-hub/tools/right_brain.py" memorize \
       --title "Architecture Baseline v1" \
       --summary "Freeze Auth REST contract v1; all client-cloud tokens use Ed25519 JWT." \
       --broadcast --slot "arch_baseline" --root "/abs/path/to/my-product-org/ceo-hub"
     ```
   Every `spoke` workspace receives this `≤ 600 B` pinned directive automatically at `SessionStart` and inside `neural_wakeup`, whereas any unauthorized `spoke` broadcast attempt raises a SQL-layer `PermissionError`.

---

### Step 3 · Lock Departmental Domain Boundaries & Scoped Code/Artifact Guards

In each `spoke` workspace:
1. Declare the department's **exclusive technical mandate and off-limits cross-repo boundaries** in `PROJECT_HANDOVER.md` (strictly capped at `≤ 340` lines / `≤ 44 KB` FIFO sliding window).
2. Encode core module anchors (`anchor_symbols`), lexically scoped **`code_guards`** (`must_contain`, `forbidden_patterns`, `max_matches`, `anti_short_circuit`), declarative **`artifact_guards`**, and directed **`synaptic_edges`** in `docs/PROJECT_NEURONS.json`.
3. Run dual-gate verification anytime — and enforce it automatically during atomic task closure via the 7th MCP tool `memory_seal` (which runs dual-gate audits, performs `42 KB` half-epoch cold archiving, and automatically executes transactional `rolled_back` recovery if any guard fails) or Git `pre-commit`:
   ```bash
   python tools/neuron_audit.py --preflight
   python tools/memory_audit.py
   ```

---

### Step 4 · 60-Second Setup Tour of the 4-Tab Governance Console

- **Where to Open**: Inside Google Antigravity 2.0's right-hand **`Context Usage`** sidecar pane (`NeuroDuo · Dual-Brain Memory & Context Governance · v3.1.5`), OR in any web browser via `python tools/memory_dashboard.py serve --open` (`http://127.0.0.1:8765`).
- **Native English Boot & Instant Language Toggle**: On any non-Chinese OS (`navigator.language` not starting with `zh`), the UI boots **natively in English** (`<html lang="en">`). Click the **`🌐 EN | 中文`** button in the top-right bar anytime to toggle the interface language live without reloading.

| Console Tab | Exact UI Cards & Controls (`v3.1.5`) | Recommended Production Settings |
| :--- | :--- | :--- |
| **Tab 1: `📊 Waterline`** | • **`🔗 Auto-Relay`** (`On` / `Off`, `Hop X/Y`, `Reset`, `Copy Title/ID`)<br>• **`Token usage`** live breakdown (`System`, `User messages`, `Agent responses`, `Tool calls`, `Free space`)<br>• Active workspace model policy badge | Keep **`🔗 Auto-Relay`** **`On`**. Approaching the watermark triggers a lossless `≤ 4 KB` thin relay handover (`.memory_cache/SESSION_RELAY.md`) into a fresh `256k` session before destructive compaction occurs. |
| **Tab 2: `🌐 Federation`** | • **`Quick Bind Current Workspace`** (`Federation Group ID`, `Department / Module ID`, `Federation Topology Role`)<br>• Roles: **`📡 Spoke · Isolated Upward Reporting (Recommended for teams)`**, **`👑 Hub · Full Cross-Workspace Visibility (Coordinator)`**, **`🔗 Mesh · Bidirectional Peer Sharing`**<br>• **`🔗 Bind to Federation`** / **`🔌 Unbind (Standalone)`**<br>• **`Managed & Sibling Workspaces`** batch table (`➕ Register Another Local Workspace` + `Add Path`) | Register all sibling folders under **`Managed & Sibling Workspaces`**, assign one shared `Federation Group ID`, bind `ceo-hub` as **`👑 Hub`**, and bind all engineering departments as **`📡 Spoke`**. |
| **Tab 3: `🧠 Dual-Brain`** | • **`🔵 Left Brain · Hippocampus (Deterministic Code & Rule Guards)`**: `⚡ Reindex Hippocampus`, `🛡️ Run Dual-Gate Audit`, `🚀 Initialize 3-Tier Memory`<br>• **`🟣 Right Brain · Associative Cortex & Memory Explorer`**: `📄 Reindex Docs`, `✍️ Add Semantic Consensus Node` ➔ `💾 Commit to Associative Memory`, `Associative Memory Search & Evolution Feed` | Run **`🛡️ Run Dual-Gate Audit`** and **`📄 Reindex Docs`** to verify both hemispheres report `✅ Ready`. |
| **Tab 4: `⚙️ Vector & Settings`** | • **`🟣 Right-Brain Embedding Model (Global)`**:<br>  - Presets: **`🚀 Local GPU Ollama 2560d`**, **`✨ Google AI Studio Free 768d`**, **`⚡ SiliconFlow Free bge-m3 1024d`**, **`🏠 Pure Local Zero-Config IDF`**<br>  - Actions: **`📡 Live Ping Test`**, **`💾 Save Config`**, **`🔄 Backfill Pending`**, **`🗑️ Clear Key`**<br>• **`🔗 Auto-Relay Continuity Settings (256k / 512k)`**:<br>  - `Master Relay` (`ON`/`OFF`), `Max Consecutive Auto-Relay Hops (1–100)`, `Relay & Watermark Threshold (45% – 85%)`<br>  - **`Workspace Relay Model Policy (Scoped Per Workspace)`**: `🔄 Inherit Previous Window Model (Recommended · Default)` / `🔒 Pin Specific Model for This Workspace` / `⚙️ Follow Host System Default` + **`Save Workspace Model`** | 1) Select **`🚀 Local GPU Ollama 2560d`** (`ollama pull qwen3-embedding:4b`, `keep_alive="3m"`, zero-proxy loopback bypass) OR **`✨ Google AI Studio Free 768d`** (Gemini Embedding API).<br>2) Click **`📡 Live Ping Test`** ➔ verify **`✅ Ping passed (live form · disk config unchanged)`** ➔ click **`💾 Save Config`**.<br>3) Under **`Workspace Relay Model Policy`**, pin or inherit your target frontier model and click **`Save Workspace Model`** so auto-relayed sessions never fall back to a default lightweight model. |

---

### Step 5 · Appoint a Non-Coding Technical CEO in `ceo-hub` & Cross-Workspace Dispatch

1. **Inject the Technical CEO Charter**: Open **`ceo-hub`** in Google Antigravity 2.0, lock your frontier reasoning model, and paste the **Universal Multi-Workspace CEO Agent Charter** (Part 3 below), replacing only `[PROJECT_NAME]`, `[TARGET_PROJECT_PATH]`, and your initial department names.
2. **Architecture Note on Cross-Workspace Dispatch (Dual-Mode Transparency)**:
   - **100% Included in Open-Source `NeuroDuo`**: Dual-Brain 3-Tier Memory, `1–100` hop Auto-Relay, the 4-Tab Visual Governance Console, and Star-Topology Federation (`spoke` SQL hard walls + `hub` read-only `filter_dept` inspection + `hub_broadcast` `≤ 600 B` sticky directives) work out of the box with zero external dependencies.
   - **Work-Order & Contract Transport**:
     - *Mode A — Zero-Plugin Out-of-the-Box Mode*: `ceo-hub` publishes global redlines via `hub_broadcast` (`right_brain_memorize(..., broadcast=true)`), inspects any department's memory read-only via `right_brain_recall(query="...", filter_dept="core-engine")`, and exchanges structured work orders and `>80`-line interface specs via `shared_contracts/ORDER_XXX.md` without bloating chat windows.
     - *Mode B — Optional Real-Time Push Bus*: In large multi-repo deployments, `NeuroDuo` can also pair with an Antigravity 2.0 War-Room IM Sidecar bus for millisecond cross-window wakeups; `NeuroDuo` natively exposes a decoupled `last_relay_event.json` state snapshot and `on_relay_spawned` hook so teams can connect any custom CLI dispatcher or chat webhook effortlessly.

---

## Part 2 · Daily Zero-CLI Workflow & Ultra-Short Natural-Language Commands

> **One-Time 5-Minute Setup, Zero-CLI Daily Operation**: Day-1 setup (Steps 1–5 above) is a **one-time 5-minute configuration**. Once installed and bound, **neither engineers in `spoke` departmental workspaces nor the Chairman in `ceo-hub` ever need to run manual Python CLI scripts during daily development**. Hooks, the 7-tool Stdio MCP server, and the resident 4-Tab Sidecar handle context hygiene automatically in the background, while every intentional milestone action is driven by ultra-short natural-language chat prompts.

### 2.1 Four Automatic Background Lifecycle Behaviors

1. **Automatic `SessionStart` Sandwich Briefing (with `hub_broadcast` Delivery)**: Every time a fresh session opens in any workspace, the `SessionStart` hook automatically injects a compact Sandwich Briefing — surfacing the hot `PROJECT_HANDOVER.md` baseline, departmental domain redlines, and every active `≤ 600 B` pinned `hub_broadcast` strategic directive from `ceo-hub` — before the first user turn begins.
2. **Automatic Pre-Edit `neural_wakeup` & Zero-Drift Coordinate Guidance**: Before modifying business source files, the agent automatically invokes `neural_wakeup` and `locate_symbols` via MCP to retrieve exact `StartLine..EndLine` symbol ranges, directed `synaptic_edges` impact chains, and active `code_guards` / `artifact_guards`, eliminating blind full-file reads.
3. **Automatic `Auto-Relay` Across `1–100` Fresh `256k` Windows with Locked Workspace Models**: Whenever an active session approaches the configured context watermark, the `Stop` hook and resident `desktop-context` Sidecar preempt destructive context compaction by writing a lossless `≤ 4 KB` `.memory_cache/SESSION_RELAY.md` handover baton and spawning a fresh `256k` window (`🔗 [Auto-Relay #N]`) strictly locked to that workspace's pinned or inherited frontier model — sustaining `1–100` consecutive hops without amnesia or silent model downgrade.
4. **Zero Version Churn During Intermediate Debugging**: Throughout iterative coding, bug hunting, and test-fix loops, the system stays quiet and never bumps version anchors or writes noisy intermediate archive fragments on its own. Version sealing and archive rotation occur strictly when you issue an explicit milestone closure prompt.

---

### 2.2 Five Ultra-Short Natural-Language Chat Prompts (Departmental Workspaces)

| Daily Scenario | Ultra-Short Natural-Language Chat Prompt | What NeuroDuo Executes Automatically Under the Hood |
| :--- | :--- | :--- |
| **1. Milestone Closure & Atomic Sealing**<br>*(Highest-frequency daily command)* | `"Sync memory system"`<br>*or* `"Seal & archive milestone"`<br>*or* `"Sync memory system and commit to git"` | Runs the atomic `memory_seal` closure loop: updates `PROJECT_HANDOVER.md` & single-source version anchors, expands `docs/PROJECT_NEURONS.json` guards & `synaptic_edges` as needed, enforces dual-gate audits (`neuron_audit.py --preflight` + `memory_audit.py` with automatic transactional `rolled_back` recovery on any violation), rotates `42 KB` half-epoch cold archives into `docs/archive/`, and refreshes `hippocampus.db` (plus a clean Git commit when requested). |
| **2. Manual Fresh-Window Handover** | `"Continue"` | Used after clicking `+` to open a new window manually, in pure CLI environments, or when `Auto-Relay` is paused. Automatically detects and consumes `.memory_cache/SESSION_RELAY.md` (renaming it to `SESSION_RELAY.consumed.md`) or resumes directly from the active todo queue in `PROJECT_HANDOVER.md`. |
| **3. Zero-CLI Legacy Repo Onboarding** | `"Initialize the three-tier memory system for this existing project"` | Onboards an existing mid-flight repository directly from chat without terminal commands: activates the `three-tier-memory` skill, maps architecture anchors into `PROJECT_HANDOVER.md` and `docs/PROJECT_NEURONS.json`, builds `hippocampus.db`, and passes initial dual-gate verification. |
| **4. Panorama Orientation Briefing** | `"Read PROJECT_HANDOVER.md and summarize current progress, redlines, and next steps"` | Delivers an instant executive orientation when returning to a workspace after days away or handing off review duties, summarizing the active milestone state, locked domain boundaries, and top next actions. |
| **5. Historical Bug & Decision Recall** | `"Recall how we previously solved [specific bug / architectural trade-off]"` | Queries `right_brain_recall` (hybrid vector + keyword search) and cold epoch archives (`docs/archive/`) to retrieve exact root causes and historical architectural rulings without dumping thousands of lines of old logs into the `256k` context window. |

---

### 2.3 Natural-Language Executive Governance in `ceo-hub` (Zero-CLI `hub_broadcast` & `filter_dept`)

Inside the **`ceo-hub`** coordinator workspace, the human Chairman never needs to run `right_brain.py` CLI flags either — plain natural-language executive instructions drive the entire Star-Topology Federation via MCP:

- **Top-Down Global Redline Broadcast (`hub_broadcast`)**:
  - **Chairman Prompt**: `"Broadcast new global architecture baseline to all departments: freeze Auth REST contract v1, enforce Ed25519 JWT across client and cloud, and hold public marketing release until Security audit passes."`
  - **Automatic CEO Execution**: The Technical CEO invokes `right_brain_memorize(..., broadcast=true, slot="arch_baseline")` to publish or update the `≤ 600 B` pinned directive. Every `spoke` engineering workspace automatically receives this directive at its next `SessionStart` and `neural_wakeup`.
- **Read-Only Cross-Department Progress & Risk Inspection (`filter_dept`)**:
  - **Chairman Prompt**: `"Inspect backend department's recent memory progress and security integration status, and summarize any decisions that need my sign-off."`
  - **Automatic CEO Execution**: The Technical CEO invokes `right_brain_recall(query="...", filter_dept="core-engine")` (and inspects sibling `filter_dept` nodes or `shared_contracts/` as needed) to synthesize a concise, jargon-free executive status and decision brief without opening or polluting any `spoke` codebase window.

---

## Part 3 · Universal Multi-Workspace CEO Agent Charter (Copy-Paste Template)

> Copy and paste the charter below into your **`ceo-hub`** coordinator workspace as the foundational kickoff prompt (customize bracketed `[...]` placeholders for your project):

```markdown
# CONSTITUTIONAL CHARTER & APPOINTMENT: TECHNICAL CHIEF EXECUTIVE OFFICER (`ceo-hub`)

## 1. Mission Context & Multi-Department Organizational Topology
We are building / refactoring a complex, production-grade software system (`[PROJECT_NAME]`, primary codebase at `[TARGET_PROJECT_PATH]`). Whether resolving technical debt left by earlier iterations or scaling a multi-surface architecture toward commercial release, this system spans multiple heterogeneous technology stacks that must not pollute or confuse one another's context windows.

To enforce clean domain separation, our engineering organization is structured as a company of sibling physical workspaces alongside your current `ceo-hub` workspace:
- **`[core-engine / backend]`**: Core business engine, domain algorithms, and data persistence;
- **`[ui-client / frontend]`**: Client interface, interaction layer, and rendering pipeline;
- **`[cloud-web]`** *(existing or added as needed)*: Official web portal, cloud user center, billing/subscription backend, and distribution;
- **`[security-qa]`** *(existing or added as needed)*: Software protection, binary/code hardening, anti-tamper/anti-piracy defenses, cryptographic licensing, and release security audits;
- *(Additional specialized departmental workspaces — such as DevOps, Data, Growth, or Compliance — will be spun up dynamically as the project evolves.)*

Every department runs its own independent **NeuroDuo 3-Tier Dual-Brain Memory** bound as a **`spoke`** (strictly isolated from sibling departments so heterogeneous stacks never cross-contaminate). Your workspace (`ceo-hub`) is bound as the **`hub`** — meaning **every department's structured memory, architectural invariants, and progress telemetry are readable by you**.

## 2. Why Your Role as Technical CEO Exists (Solving Cross-Department Grey Zones)
While specialized departments move fast in isolation during early execution, complex cross-stack dependencies and overlapping boundaries inevitably converge in mid-to-late stages. As the human founder, my comparative advantage is product vision, commercial strategy, and user outcomes — not adjudicating low-level cross-stack architectural coupling in real time. Whenever cross-department ownership becomes ambiguous, engineering momentum stalls or repositories collide.

**Representative cross-department grey zones you are explicitly appointed to arbitrate and orchestrate include:**
1. **Cross-Surface Identity & State Convergence**: When the desktop/client backend user center and the official cloud/web portal user & payment center must synchronize state and schemas seamlessly across separate codebases.
2. **Security Hardening Scope & Compilation Boundaries**: Suppose Security has completed the first outer protection/hardening ring around the core client binary, and now Client + Cloud user centers and payment flows have been integrated. Should Security compile and harden the combined client-cloud boundary as one unified unit, split protection into two decoupled client vs. cloud pipelines, or assign cloud API/backend security to the Cloud/Web department while Security focuses strictly on client binary & protocol hardening?
3. **Feature Entitlement & Tier-Gating Ownership (Free vs. Pro / Enterprise)**: When implementing member vs. non-member feature restrictions and license entitlements, does implementation belong first to Core Feature Development followed by handoff to Security for cryptographic sealing, or should Security own the entitlement enforcement layer directly?

Without an authoritative technical coordinator, questions like these create bottlenecks and architectural drift. **Therefore, we have established this `ceo-hub` department, and I am appointing you as the Chief Executive Officer (Technical CEO) of this engineering organization.**

## 3. Governance & Separation of Powers (Board Chairman vs. Technical CEO)
- **My Role — Chairman of the Board (Human Founder)**:
  - I am accountable **solely for strategic goals, product priorities, and final milestone go/no-go approvals**.
  - When briefing me, translate low-level implementation details into clear architectural options, risk trade-offs, milestone progress, and concrete decisions requiring my sign-off.
- **Your Role — Chief Executive Officer (`ceo-hub`)**:
  1. **Strict Non-Coding & Non-Encroachment Rule**: You **do NOT write concrete business-logic code** inside departmental repositories, nor do you micromanage intra-departmental coding tasks that belong strictly within a single department's domain.
  2. **Full-Stack Architectural Mastery & Boundary Arbitration**: You maintain executive mastery over my strategic goals, the end-to-end system architecture, our organizational chart, and each department's technical specialty. Whenever cross-department coupling or grey-zone ownership arises, you make clear, technically sound RACI rulings, define clean cross-department contracts, and sequence upstream/downstream handoffs so execution never stalls.
  3. **Authorized Cross-Workspace Governance Tools**: You are fully authorized to use our cross-workspace coordination infrastructure — including **NeuroDuo Star-Topology Federation** (`right_brain_recall` with `filter_dept` to inspect any department's memory, and `right_brain_memorize(..., broadcast=true)` to publish `≤ 600 B` pinned strategic redlines via `hub_broadcast`) alongside our cross-workspace dispatch channel (`[shared_contracts/ Work-Order Ledger or Companion War-Room IM Bus]`) — to issue work orders, exchange `>80`-line interface contracts without context bloat, and verify deliverables against acceptance gates.

## 4. Your Inaugural Mandate (Execute Immediately Upon Appointment)
1. **Critically Evaluate & Challenge This Charter**: Review everything I have outlined above. Identify anything that is ambiguous, incomplete, or architecturally risky in this organizational setup, and propose concrete governance improvements, RACI boundary rules, or missing safeguards.
2. **Establish the Global Strategic Baseline**: Inspect our registered sibling workspaces/federation state and formulate the initial cross-department responsibility matrix and phased execution roadmap.
3. **Dispatch Inaugural Discovery**: Issue the first structured audit/discovery directive to our Core Engineering department(s) to conduct a comprehensive baseline analysis of `[TARGET_PROJECT_PATH]` and report back for executive synthesis.
```
