> 🌐 **Language**: **English** | [简体中文 (ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md)](ARCHITECTURE_BLUEPRINT_v3.1.5_zh-CN.md) · [🏠 Repository Home](../README.md) · [🚀 5-Step Multi-Workspace & CEO Playbook](QUICKSTART_MULTI_AGENT_CEO_PLAYBOOK.md) · [🖼️ Interactive 3-Page Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/)

# 🧠 NeuroDuo (`v3.1.5`) — Biomimetic Dual-Brain Pre-Retrieval & Lossless Three-Tier Context Governance Architecture

> **Open-Source Repository**: [`https://github.com/xuxijie888-cyber/NeuroDuo`](https://github.com/xuxijie888-cyber/NeuroDuo) (`Apache-2.0` · Python 3.8+ Standard Library · Zero Mandatory 3rd-Party Dependencies)  
> **[🔍 Live Interactive Pan & Zoom Architecture Viewer (`https://xuxijie888-cyber.github.io/NeuroDuo/`)](https://xuxijie888-cyber.github.io/NeuroDuo/)** (`50%–500%` Cursor-Centered Pure-Vector SVG Zoom · Drag-to-Pan · Instant `EN / ZH-CN` Toggle · `3×` Retina 4K PNGs)  
> **Document Scope**: Canonical English technical whitepaper and **1:1 Full-Granularity Three-Page Panoramic Architecture Suite (`3` Vector SVG Blueprints + Editable Mermaid Sources)** for **NeuroDuo `v3.1.5`**, prepared for **Google DeepMind / Google Research** engineering review and the global open-source community.
>
> ---
>
> ### 🏆 Production Provenance & Battle-Tested Proof (`300,000+ LoC` Pure Gemini)
> Prior to open-sourcing, NeuroDuo was battle-tested in continuous real-world production for **5 months**, serving as the cognitive memory and multi-agent governance backbone for a **300,000+ LoC commercial Computational Geometry / CAD Engine & Cloud Commercialization system written 100% by Google Gemini inside Google Antigravity 2.0**. Across **400+ consecutive fresh conversation windows** and **205 formal engineering work orders**, the architecture crystallized **397 domain invariants** enforced by **1,700+ physical anti-regression guards with zero architectural drift**, while autonomously coordinating **7 independent department workspaces (`1 CEO Hub + 6 Specialized Spokes`)** in parallel with **zero cross-department context contamination** via the Star-Federation SQL Physical Hard-Wall, `hub_broadcast` pinned slots, and the Cross-Workspace War-Room IM Collaboration Bus.
>
> ---
>
> ### ⚠️ Client Adaptation Scope — Google Antigravity 2.0 Exclusive Visual Adaptation Notice
> Due to solo-developer bandwidth constraints, all interactive visual governance panels and deep runtime IDE integrations—specifically the **4-Tab Dual-Brain Control Panel & Cross-Session Auto-Relay Sidecar (`desktop-context`)** and the companion **Cross-Workspace War-Room IM Collaboration Bus**—are **deeply and natively adapted exclusively for Google Antigravity 2.0**. Other agent clients (Claude Code, Codex, Gemini CLI, Cursor, OpenCode, DeepSeek) are provided with the underlying headless Python CLI scripts, prompt-rule templates, and 7-tool Stdio MCP engine only; porting visual control panels and resident UI sidecars to other clients has not yet been done and awaits community/self-adaptation.
>
> ---
>
> ### 🌐 Historical Visual Concept Portal (`v3.0.12` Archive)
> The online visual concept portal [`https://ssso.top`](https://ssso.top) and [`https://ssso.top/blueprint.html`](https://ssso.top/blueprint.html) are **intentionally preserved un-updated at the earlier `v3.0.12` milestone** as a historical design archive for evolutionary comparison. For the latest canonical `v3.1.5` architecture, Sovereign Local GPU `2560d` engine, 5 Cross-Domain Pillars, and live hot-reload implementation, always refer to this repository's source code and this `v3.1.5` whitepaper.

---

## Executive Architecture Thesis

Long-horizon autonomous coding and multi-agent research fail primarily because existing agent harnesses rely on *reactive post-hoc context compaction* (lossy auto-summarization near 80%–90% window occupancy) and *unbounded flat RAG scanning*. **NeuroDuo (`v3.1.5`)** replaces reactive compression with a **pre-retrieval biomimetic dual-hemisphere architecture**:

1. **Deterministic Left Hemisphere (`hippocampus.db` + `PROJECT_NEURONS.json`)**: Polyglot code AST/indentation + full-spectrum structured document/config (`Markdown / JSON / YAML / TOML / SQL / Shell`) line-span indexing, `O(1)` `byte_offset` cold-rule slicing, and machine-enforced lexical-scope / artifact / behavioral anti-regression gates.
2. **Associative Right Hemisphere (`right_brain.db`)**: Dual-cortex episodic & semantic associative network with **`20,000`-scale NumPy BLAS contiguous batch vector direct scan**, **sovereign local GPU `2560d` embedding (`Ollama + qwen3-embedding:4b`, `keep_alive="3m"`, `< 0.35s` TCP pre-probe, zero-`NO_PROXY` `ProxyHandler({})` loopback bypass)**, `supersedes` belief-evolution chains, `--collapse-relays` checkpoint folding, and **Star-Topology (`spoke | hub | mesh`) SQL Physical Hard-Wall** with `hub_broadcast` (`≤ 600 B`) pinned governance slots.
3. **Thalamus & Corpus Callosum Router + `O(1)` Four-State Co-Source Cross-Window Relay**: Synthesizes `< 6 KB` (`< 4.5k` tokens) surgical wakeup capsules prior to action and executes lossless `1..100`-hop baton passes across fresh full-budget windows via `≤ 3,800 B` thin relay tickets.

### 🧬 Why "Biomimetic" Memory? — Associative Synaptic Networks, Reciprocal Feedback & Retrograde Sensitization

The name **NeuroDuo ("Biomimetic Dual-Hemisphere Memory")** is not a marketing metaphor—it mirrors the biological human brain's **neuron–synapse association and memory consolidation** mechanics at the data-structure and routing level:

- **⚡ Associative Synaptic Networks, Reciprocal Feedback & Retrograde Sensitization**: Neither a literal keyword index (BM25) nor a flat, topology-blind vector RAG table, biological memory is encoded across an associative network of **neurons (nodes) and synapses (directed connections)**—where activating a local cue triggers forward spreading activation alongside **reciprocal feedback loops and retrograde chemical sensitization** to complete the relevant memory engram (pattern completion). NeuroDuo wires code modules, configuration sections, historical bug episodes, and domain invariants together as **neurons linked by directed synaptic edges (`synaptic_edges` & cross-cortex synapses)**. Activating a target neuron propagates excitation **1-hop forward to downstream dependents and traces incoming edges via retrograde upstream sensitization (`Dirty_Upstream ➔ Active`)**—automatically surfacing coupled upstream uncommitted risks, downstream side-effect zones, and months-old anti-regression invariants that the user's prompt never mentioned by name.
- **🛡️ Thalamic Lateral Inhibition (Preventing Context Seizures)**: Unchecked synaptic excitation in the human brain would trigger an epileptic storm; **thalamic gating and lateral inhibition** suppress peripheral noise so only the decisive circuit enters conscious working memory. Analogously, NeuroDuo's thalamic router prunes low-salience branches after bidirectional synaptic spreading, distilling the activated circuit into a high-signal surgical working-memory capsule (`< 4.5k` tokens / `≤ 6 KB`).
- **🧠 Left/Right Hemisphere Specialization & Sleep Consolidation**: A rational **Left Hemisphere (`hippocampus.db`)** enforces deterministic structural coordinates and physical guardrails while an associative **Right Hemisphere (`right_brain.db`)** preserves cross-session warmth and belief-updating reconsolidation chains (`superseded_by`), unified by a **Corpus Callosum** router and background **Sleep Consolidation** (`--collapse-relays` & batch vector crystallization) across 400+ continuous windows.

---

## Authoritative Engineering Baseline Scorecard (NeuroDuo v3.1.5)

| Dimension | Verified Baseline (NeuroDuo v3.1.5) | Architectural Significance |
| :--- | :--- | :--- |
| **Production Battle Proof** | **`300,000+ LoC`** (`100%` Google Gemini in Antigravity 2.0) · **`5` months** · **`400+` consecutive fresh sessions** · **`205` work orders** · **`397` rules / `1,700+` guards** · **`7` isolated department compartments** | Proven zero amnesia, zero regression, and zero cross-compartment bleed over long-horizon production on commercial computational-geometry/CAD & cloud platforms |
| **Self-Hosting Rule Coverage** | `NeuroDuo v3.1.5` · **`Rule 1 ~ Rule 31`** (`31/31 = 100.0%` physical direct enforcement · `0` orphans · `0` anti-pattern gaps) | Encodes every historical failure root cause into a machine-verifiable physical hard gate, permanently ending "verbal guideline regression" |
| **Guard Matrix** | **`182`** `code_guards.scope` (bidirectional `103` / anti-bypass `88` / negative ratio `56.6%`) + **`3`** declarative `artifact_guards` (`3/3 STRICT PASS`) | Simultaneously enforces lexical code scopes, anti-bypass/anti-short-circuit invariants, and non-code deliverables (JSON metrics / file size / image dimensions & ROI) |
| **Neural Topology** | **`5`** core hub neurons + **`11`** cross-hub directed synaptic edges (`docs/PROJECT_NEURONS.json`) | Lateral inhibition truncates context noise while uncommitted upstream edits trigger reverse firing (`Dirty_Upstream ➔ Active`) |
| **SSoT Integrity** | **`11`** `ssot_version_files` (`17/17` version anchors aligned to `v3.1.5` · `7/7` rule anchors aligned to `Rule 31` · `0` drift) | `--strict-drift` physically locks engine, installer, release docs, Sidecar, and Web UI versions in zero-drift lockstep |
| **Test Suite** | **`197/197 PASS`** (`136` core engine unit tests + `61` Sidecar / Relay / UI unit tests) | Supports dynamic change-targeted regression via `--preflight --run-tests` and `pre-commit --auto-tests` |
| **Universal Bundle** | **`407.3 KB`** (`417,038 B`) / **`41`** files (including `10`-file `desktop-context` physical three-source SHA-256 mirror) | Zero third-party dependencies (pure standard library), idempotent across 7 major AI Agent clients, pure-LF deterministic build |
| **Left-Brain Speedup** | `FileAnalysisCache` + two-stage O(1) symbol lookup ➔ **`21.5×` speedup** (`31.60s ➔ 1.47s`, 4.03 MB / 1,348-guard stress benchmark, bit-identical SHA-256) | Makes second-level full pre-commit gate audits routine even on massive monolithic codebases |
| **Right-Brain P2** | `episodic_archived` zero-migration cold archive + dual covering indexes skipping 12 KB BLOB overflow pages ➔ **`13.8×` speedup** (10k×3072d `123.4 MB` DB median **`88.6 ms`**) | Zero active-set bloat with non-destructive full audit trails across long-horizon megabyte-scale multi-agent memory stores |
| **Vector Direct Scan** | **`20,000`** full-DB direct scan (`12k` lexical + `8k` anchor slots) + `_batch_dot_blobs_with_query` NumPy matrix dot-product (**`~1.13 ms`** / 1k×768d, `< 5 ms` hard ceiling) | Permanently eliminates false negatives where zero-lexical-overlap colloquial cross-department queries were prematurely filtered out |
| **Sovereign GPU** | **`Ollama + qwen3-embedding:4b`** (`2560d`) + `keep_alive="3m"` + `< 0.35s` dual-stack TCP pre-probe + `15s/120s` tiered cold-load timeout + `ProxyHandler({})` proxy-free loopback | 100% local privacy at zero cloud cost, automatic VRAM reclamation, and complete immunity against system global proxies hijacking localhost |

---

## Part I — Three-Page Panoramic Dual-Brain Architecture Blueprints (`NeuroDuo v3.1.5`)

> **Note to Reviewers**: The three panoramic vector blueprints below (`Diagram 1`, `Diagram 2`, `Diagram 3`) capture the complete `NeuroDuo v3.1.5` architecture across spatial layers, 39-step runtime lifecycle sequencing, and 7-department Star-Federation isolation, using standardized systems and ML-engineering terminology with all proprietary commercial product identifiers cleanly anonymized. Every blueprint embeds both a pure-vector SVG canvas and its full editable portrait-optimized Mermaid source.

### Diagram 1: Five-Layer Biomimetic Dual-Brain Pre-Retrieval, Five Cross-Domain Pillars, Sovereign 2560d Local GPU Engine, Resident Hot-Reload & Trinity + Artifact + Atomic Seal Closed-Loop Architecture (`NeuroDuo v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.svg">
    <img src="diagrams/diagram1_en.svg" alt="NeuroDuo v3.1.5 Diagram 1 (English)" width="100%" />
  </a>
</p>

> 🔍 **Zoom & Explore:** [Interactive 50%–500% Pan & Zoom Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.svg) · [3× Retina 4K PNG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram1_en.png)

<details>
<summary>📐 Click to expand editable Mermaid source (Portrait-Optimized)</summary>

```mermaid
flowchart TD
    classDef l1 fill:#e0f2fe,stroke:#0284c7,stroke-width:2px,color:#0c4a6e
    classDef guard fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef upgrade fill:#ffedd5,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    classDef thalamus fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#3b0764
    classDef leftBrain fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
    classDef rightBrain fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#581c87
    classDef gpuNode fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#134e4a
    classDef store fill:#f1f5f9,stroke:#475569,stroke-width:1.5px,color:#0f172a
    classDef gate fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    subgraph EN_L1["Layer 1: 7-Runtime Offline Bundle · L0 Brainstem Orchestration · SessionStart Sandwich"]
        EN_L1_Pkg["Universal 7-Runtime Offline Bundle (407.3 KB / 41 files · Pure LF)<br/>Antigravity · Claude Code · Codex · Gemini CLI · Cursor · OpenCode · DeepSeek<br/>Embeds 10-file desktop-context Three-Source SHA-256 Mirror (Rule 4, 16, 31)"]
        EN_L1_Brain["L0 Brainstem Invariant Rules (always_on · Compaction-Immune)<br/>L1 ➔ L2 (invoke_subagent) ➔ L3-A (run_workflow) ➔ L3-B (auto-swarm)<br/>Parent cap ≤4 reads / 600 lines · Subagent arithmetic line budget<br/>PARTIAL_HANDOVER segmented relay (Rule 6, 9, 23)"]
        EN_L1_Sand["SessionStart Sandwich Briefing (≤1,500 chars · Zero Network)<br/>① hub_broadcast Pinned Global Slot (≤600B · 0-cost standalone exit)<br/>② North-Star Skeleton + Unsealed Git Sensitization<br/>+ Role-Isolated 3-Turn Warmth (Rule 14, 15, 26)"]
        EN_L1_Pkg --> EN_L1_Brain
        EN_L1_Pkg --> EN_L1_Sand
    end

    subgraph EN_Gear["Sideband Governance: Anti-Hang · Watermark · 4-Tab Zero-Cache Console · Hot-Reload"]
        EN_GB_Hang["PreToolUse(run_command) Zero-DB Anti-Hang Dual Gate (Rule 18)<br/>Quote-aware pipeline parser blocks non-TTY stdin deadlocks<br/>(rg / grep / findstr / pause / more / interactive git commit)<br/>Auto-overwrites 180s watchdog (100% Parent & Subagents)"]
        EN_GB_UI["4-Tab Zero-Cache Console (Sidecar /api/hub & Web serve --open · v3.1.5)<br/>4 Zero-Cache headers (Cache-Control: no-store...) + X-TTM-UI-Version<br/>Tab 4 Live Unsaved Ping (in-memory temp_cfg reuses disk key · adapter.ping)<br/>'Local GPU Ollama 2560d' preset · #emb-provider scrub (AQ.*)<br/>Mode 0o600 --request-file isolation (Rule 14, 30, 31)"]
        EN_GB_Hook["context_guard_hook.py Watermark Sensor & 7-Gate Fallback (Rule 10, 25)<br/>Native trajectory_metadata_blob subagent check · file:// cleanup · 256KB log<br/>Elastic slider 45–85% · Large-window cascade 62% ➔ 70% ➔ 78%<br/>7-Gate auto-synthesized ≤3,800B conservative STANDBY_READY thin relay card<br/>Stop lifecycle four-state co-source dual-brain sync"]
        EN_GB_Upgrade["install.py / sync_and_pack.py Hot-Reload & 3-Source Mirror (Rule 29, 31)<br/>Fail-Closed 10-file guard · _atomic_copy_file_with_verify SHA-256 + HTML<br/>home_dir-scoped hot-reload: ProxyHandler({}) POST /shutdown-for-upgrade<br/>Fallback Source-A (sidecar_endpoint.json) + Source-B (sidecar.log)<br/>Verifies main.mjs cmdline ➔ single-PID kill only"]
        EN_GB_Sidecar["desktop-context Sidecar Dual Daemons (relay_engine.mjs + main.mjs)<br/>isCurrentEndpointOwner zombie fence & reconnect · resolveRelaySpawnModel pinning<br/>agentapi 1–100 hop full-budget relay · emitRelaySpawnedExtensions decoupled hooks<br/>startAutoBackfillDaemon (15s debounce / 120s) · Token-auth POST /shutdown-for-upgrade"]
        EN_GB_Hang -->|"Lifecycle PreInvocation & Stop"| EN_GB_Hook
        EN_GB_UI -->|"Zero-Cache Policy & Live Ping"| EN_GB_Hook
        EN_GB_Hang ~~~ EN_GB_Upgrade
        EN_GB_Hook -->|"Stop 4-State Co-Source: Refresh Hippo +<br/>Episodic + 0.35s /poke-backfill & /poke-relay"| EN_GB_Sidecar
        EN_GB_Upgrade -.->|"Auth Drain / Single-PID main.mjs<br/>Restart + 3-Source SHA-256"| EN_GB_Sidecar
    end

    subgraph EN_L2["Layer 2: Thalamus & Corpus Callosum Router (neural_mcp_server.py · 7-Tool Stdio MCP)"]
        EN_L2_MCP["7-Tool Zero-Dependency Stdio MCP Bus (Rule 3, 13, 21, 26)<br/>🔵 Left-Brain 3 Tools: neural_wakeup · locate_symbols · slice_rules<br/>🟣 Right-Brain 3 Tools: right_brain_recall · right_brain_memorize · right_brain_status<br/>🧾 7th Tool: memory_seal (Atomic Single-Card Ledger Seal & Transactional Rollback)"]
        EN_L2_Thal["Lateral Inhibition + Targeted Full Expansion + Bidirectional Synaptic Resonance<br/>--target exact hit pinned uncollapsed via target_matched · Surgical capsule ≤ 6 KB<br/>Dirty_Upstream ➔ Active reverse sensitization across Corpus Callosum<br/>expand_offline_synonyms zero-network bilingual bridge"]
        EN_L2_MCP --> EN_L2_Thal
    end

    subgraph EN_L3["Layer 3 (Pre-Retrieval Dam): Dual-Brain Navigation · 20k NumPy Scan · Local 2560d GPU"]
        subgraph EN_LeftNav["🔵 Left Brain: Code & Config Hippocampus"]
            EN_L3_Hippo["🗄️ hippocampus.db (SQLite FTS5 + byte_offset)<br/>Polyglot AST/Indent + Fence-Aware MD / JSON / YAML / TOML / SQL / Shell<br/>Rule 1–31 O(1) byte_offset slicing · 5 Core Neurons / 11 Directed Edges<br/>FileAnalysisCache 2-stage O(1) (21.5× speedup) · Excludes chat_archive & cold shards"]
        end
        subgraph EN_RightNav["🟣 Right Brain: Dual-Cortex & 20k Direct Scan"]
            EN_L3_Right["🗄️ right_brain.db (Cortex-A Doc Tree + Cortex-B Episodic Web)<br/>20,000-Scale Vector Direct Scan (12k lexical + 8k anchor · >20k prioritizes is_semantic)<br/>_batch_dot_blobs_with_query Contiguous NumPy BLAS Dot (≈1.13ms/1k · Pure-Python fallback)<br/>Dual Covering Indexes skip 12KB overflow (13.8× · 88.6ms) + Zero-DELETE episodic_archived<br/>--collapse-relays Folding · spoke / hub / mesh SQL Hard Wall & hub_broadcast Pass-Through"]
        end
        subgraph EN_LocalGPU["⚡ Sovereign Local GPU 2560d & Zero-Proxy Multi-Provider Layer"]
            EN_L3_GPU["Local GPU: Ollama + qwen3-embedding:4b (2560d) · DEFAULT_OLLAMA_KEEP_ALIVE='3m' · 15s/120s Cold-Load<br/>≤0.35s Dual-Stack _probe_local_tcp_reachable ➔ ≤0.5s Zero-urlopen Fail-Open to local_idf<br/>_LOOPBACK_NO_PROXY_OPENER (ProxyHandler({})) Loopback Bypass · Cloud Gemini 50× / OpenAI 32× (4.5s)<br/>_resolve_active_backend Anti-Leak Scrubbing Across Providers (Rule 17, 27–30)"]
        end
        EN_L3_Hippo ~~~ EN_L3_GPU
        EN_L3_Right <-->|"Single / 50× Batch Embed · 15s Debounced Backfill · Anti-Leak Scrub"| EN_L3_GPU
    end

    subgraph EN_L4["Layer 4 (Post-Retrieval Cold/Hot Vaults): 0 Baseline Tokens · O(1) Surgical Slicing"]
        subgraph EN_LeftStore["📦 Left Vault: Tiered Memory & Codebase"]
            EN_L4_Tier["Lossless Three-Tier Sliding Memory (45KB UTF-8 Byte-Wall)<br/>Tier-1: PROJECT_HANDOVER.md (≤340 lines & ≤44KB)<br/>Tier-1.5: RULES_RADAR_INDEX.md (31-Rule Single-Line Radar)<br/>Tier-2/3: CRITICAL_RULES_ARCHIVE.md (≤45KB) + docs/rules/ Half-Epoch Shards"]
            EN_L4_Code["Polyglot Source Code · MD/JSON/YAML/TOML/SQL/Shell Configs<br/>Automated Regression Suite (197/197 PASS: 136 Engine + 61 Sidecar)"]
            EN_L4_Tier ~~~ EN_L4_Code
        end
        subgraph EN_RightStore["🗂️ Right Vault: Corpus & Episodic Stream"]
            EN_L4_Docs["Structured & Unstructured Design/PRD Section Trees<br/>(chat_archive permanently excluded from active indexes)"]
            EN_L4_Epis["Stop Incremental Episodic Stream (episodic_archived preserves lineage)<br/>SHA1-Deduped 3-Hop Relay Chain + 7-Gate Thin Card (≤3,800B STANDBY_READY)"]
            EN_L4_Docs ~~~ EN_L4_Epis
        end
    end

    subgraph EN_L5["Layer 5: Five-Dimensional Anti-Regression Gates & Atomic Single-Card Seal (v3.1.5)"]
        EN_L5_Static["1️⃣ Static Lexical Scope & SSoT Drift Gates (neuron_audit + memory_audit)<br/>182 code_guards.scope (103 bidirectional / 88 anti-bypass / anti_short_circuit)<br/>asset_hygiene_guards (read_file_snapshot honors git rm --cached)<br/>--strict-drift: 11 ssot_version_files (17/17 version · 7/7 rule anchors · 0 drift)"]
        EN_L5_DebtArt["2️⃣ Guard-Debt Hygiene & Declarative Artifact / Visual ROI Gates (Rule 19, 26)<br/>--guard-debt --strict-antipattern: 31/31 = 100.0% Direct Coverage · 0 Orphans · 0 Gaps<br/>3 Declarative artifact_guards (3/3 STRICT PASS): json_metric / file_check / image_check ROI"]
        EN_L5_Behav["3️⃣ Topology-Targeted Behavioral Regression (--preflight --run-tests / pre-commit)<br/>Deduplicated execution of test suites mapped to modified neurons/edges (197/197 PASS)<br/>Strict stdin=DEVNULL + timeout subprocess deadlock protection"]
        EN_L5_Seal["4️⃣ memory_seal 7th MCP Tool Atomic Single-Card Ledger Engine (Rule 26)<br/>Single JSON Card ➔ 4-File Sync + 42KB --auto-split Half-Epoch Shard + --collapse-relays<br/>Transactional Gate Chain: Any Gate Failure Triggers Full rolled_back Snapshot Restore"]
        EN_L5_Static -->|"Gate 1 ➔ 3"| EN_L5_Behav
        EN_L5_DebtArt -->|"Gate 2 ➔ 3"| EN_L5_Behav
        EN_L5_DebtArt -->|"All 5D Gates ➔ Atomic Seal"| EN_L5_Seal
    end

    EN_L1_Brain -->|"[1] Shell commands pass Zero-DB<br/>Anti-Hang & 180s Watchdog"| EN_GB_Hang
    EN_L1_Sand ~~~ EN_GB_UI

    EN_GB_Sidecar -->|"[2] Mandatory Pre-Retrieval Wakeup<br/>before Coding/Debug (L1 ➔ L2 MCP)"| EN_L2_MCP
    EN_GB_Sidecar -.->|"Stop Hook: Refresh Hippo Offsets &<br/>Sidecar 15s Batch embed_backfill_all"| EN_L3_GPU

    EN_L2_Thal -->|"Exact Symbols/Rules +<br/>Offline Synonyms"| EN_L3_Hippo
    EN_L2_Thal -->|"Semantic Context +<br/>coupled_neurons"| EN_L3_Right

    EN_L3_GPU ~~~ EN_L4_Tier
    EN_L3_GPU ~~~ EN_L4_Docs
    EN_L3_Hippo -->|"[3A] O(1) byte_offset Rule &<br/>[3B] Start..End Code Slicing"| EN_L4_Tier
    EN_L3_Right -->|"[3C] Doc Ranges · [3D] Consensus/Broadcasts<br/>+ Stop Incremental Episodic & Thin Relay"| EN_L4_Docs

    EN_L4_Code -.->|"Pre-Commit / Pre-Seal: 45KB Wall,<br/>182 Scoped Guards & SSoT Drift"| EN_L5_Static
    EN_L4_Epis -.->|"7th MCP Tool memory_seal Commit,<br/>3/3 Artifact ROI & Relay Folding"| EN_L5_DebtArt
    EN_L3_Hippo -.-|"↑ On Seal PASS: Rebuild Hippo<br/>+ Seal Consensus"| EN_L5_Behav
    EN_L3_Right -.-|"↑ On Seal PASS: Crystallize<br/>& Fold Relays"| EN_L5_Seal

    class EN_L1_Pkg,EN_L1_Brain,EN_L1_Sand l1
    class EN_GB_Hang,EN_GB_Hook,EN_GB_UI,EN_GB_Sidecar guard
    class EN_GB_Upgrade upgrade
    class EN_L2_MCP,EN_L2_Thal thalamus
    class EN_L3_Hippo leftBrain
    class EN_L3_Right rightBrain
    class EN_L3_GPU gpuNode
    class EN_L4_Tier,EN_L4_Code,EN_L4_Docs,EN_L4_Epis store
    class EN_L5_Static,EN_L5_DebtArt,EN_L5_Behav,EN_L5_Seal gate

    style EN_L1 fill:#f0f9ff,stroke:#0284c7,stroke-width:1.5px,color:#0c4a6e
    style EN_Gear fill:#fffbeb,stroke:#d97706,stroke-width:1.5px,color:#78350f
    style EN_L2 fill:#f5f3ff,stroke:#7c3aed,stroke-width:1.5px,color:#3b0764
    style EN_L3 fill:#faf5ff,stroke:#6d28d9,stroke-width:1.5px,color:#4c1d95
    style EN_LeftNav fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a
    style EN_RightNav fill:#fdf4ff,stroke:#9333ea,stroke-width:1.5px,color:#581c87
    style EN_LocalGPU fill:#f0fdfa,stroke:#0d9488,stroke-width:1.5px,color:#134e4a
    style EN_L4 fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a
    style EN_LeftStore fill:#f1f5f9,stroke:#475569,stroke-width:1px,color:#0f172a
    style EN_RightStore fill:#f8fafc,stroke:#64748b,stroke-width:1px,color:#0f172a
    style EN_L5 fill:#f0fdf4,stroke:#16a34a,stroke-width:1.5px,color:#14532d
```

</details>

---

### Diagram 2: `O(1)` Four-State Co-Source Cross-Window Relay, Workspace Model Pinning, Anti-Hang Watchdog, Atomic Single-Card Seal (`memory_seal`) & Scoped Single-PID Hot-Reload Sequence (`NeuroDuo v3.1.5` · 39 Steps)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.svg">
    <img src="diagrams/diagram2_en.svg" alt="NeuroDuo v3.1.5 Diagram 2 (English)" width="100%" />
  </a>
</p>

> 🔍 **Zoom & Explore:** [Interactive 50%–500% Pan & Zoom Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.svg) · [3× Retina 4K PNG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram2_en.png)

<details>
<summary>📐 Click to expand editable Mermaid source (Portrait-Optimized)</summary>

```mermaid
sequenceDiagram
    autonumber
    participant User as 👤 Human<br/>Engineer
    participant W1 as Active Win<br/>(Parent/Sub)
    participant Hook as context_guard<br/>_hook.py
    participant Console as 4-Tab Console<br/>(UI + Dash)
    participant Brain as Dual-Brain<br/>(Hippo+RB+GPU)
    participant SealGate as 5D Gates &<br/>memory_seal
    participant Sidecar as desktop-context<br/>Sidecar
    participant Installer as install.py /<br/>sync_and_pack
    participant W2 as Fresh Win<br/>(0 Token)

    rect rgba(224, 242, 254, 0.42)
        Note over User,Brain: Phase 1 — SessionStart Sandwich Wakeup (hub_broadcast 600B Slot & In-Flight Sensitization)
        User->>W1: Issue complex multi-stage objective
        W1->>Hook: Trigger SessionStart (file:// URI cleanup + native trajectory_metadata_blob check)
        Hook-->>W1: Inject ≤1,500-char Sandwich (hub_broadcast 600B slot + North-Star + Unsealed Git Sensitization + 3-Turn Warmth)
        W1->>Brain: Invoke neural_wakeup (with --target uncollapsed expansion + offline bilingual synonym bridge)
        Brain-->>W1: Return <6KB Surgical Capsule (zero-drift Start..End + Dirty_Upstream reverse synapse + coupled consensus)
    end

    rect rgba(254, 243, 199, 0.42)
        Note over W1,Sidecar: Phase 2 — Zero-DB Anti-Hang, Loopback No-Proxy Local GPU 2560d Recall & Tab 4 Live Unsaved Ping
        W1->>Hook: Invoke run_command ➔ PreToolUse (Zero-DB quote-aware fast path)
        alt Non-TTY block
            Hook-->>W1: Sub-ms decision='deny' (unpiped rg/pause/interactive commit) + safe rewrite (Select-String / locate-symbols)
        else Normal cmd
            Hook-->>W1: Valid non-daemon omitted timeout ➔ decision='allow' + overwrite NotificationTimeoutSeconds=180 (3-min watchdog)
        end
        W1->>Brain: Invoke right_brain_recall (20,000-scale direct vector scan + NumPy BLAS matrix dot)
        alt Loopback Ollama reachable (<0.35s dual-stack TCP probe)
            Brain-->>W1: Route 127.0.0.1/localhost/::1 via ProxyHandler({}) to Ollama 2560d (keep_alive='3m' · 15s/120s) ➔ Top-K hits
        else Local Ollama offline (<0.5s zero-urlopen short-circuit)
            Brain-->>W1: Mark embed_pending=1 & fail open to local_idf + expand_offline_synonyms with zero stall
        end
        User->>Console: Click 'Local GPU Ollama 2560d' preset or edit Tab 4 form & click Live Ping
        Console->>Sidecar: Scrub cross-provider residue & post live form (api_key written via mode 0o600 --request-file by main.mjs)
        Sidecar->>Console: memory_dashboard.py builds in-memory temp_cfg (reusing disk key if blank) ➔ adapter.ping() & unlinks in finally
        Console-->>User: Display sanitized diagnostics (effective_provider · dim · latency_ms · error_kind · http_status · zero disk write)
    end

    rect rgba(220, 252, 231, 0.42)
        Note over W1,SealGate: Phase 3 — Atomic Single-Card Ledger Seal (memory_seal 7th MCP Tool) & Transactional Rollback
        W1->>SealGate: Submit structured JSON seal card to memory_seal (with --auto-split & --collapse-relays)
        SealGate->>SealGate: Pre-check 42KB byte-wall (auto half-epoch shard) + atomically update 4 tiers & 11 SSoT anchors
        SealGate->>SealGate: Run full 5D gates: neuron_audit (182 guards + 3/3 artifact_guards + 31/31 debt) + memory_audit (--strict-drift) + 197/197 tests
        alt All 5D gates pass (0 errors · 0 warnings)
            SealGate->>Brain: Refresh hippocampus.db + commit Right-Brain semantic crystallization & fold transient relay checkpoints
            SealGate-->>W1: Return SEAL_COMMITTED atomic receipt (version · rule index · telemetry summary)
        else Any 5D gate fails
            SealGate-->>W1: Static/artifact/SSoT/test failure ➔ immediate rolled_back snapshot restore (zero partial state on disk)
        end
    end

    rect rgba(243, 232, 255, 0.42)
        Note over W1,W2: Phase 4 — Adaptive Watermark Cutoffs, 7-Gate Fallback Relay & Sidecar Zombie Fence + Model Pinning
        W1->>Hook: Trigger PreInvocation watermark audit (large window cascades eff_warn=62% ➔ eff_soft=70% ➔ eff_hard=78%)
        Hook-->>W1: Emit strict wrap-up directive (exemptions removed) to write ≤4KB thin SESSION_RELAY.md (AUTO_RELAY READY)
        W1->>Hook: Turn ends ➔ Stop lifecycle hook (100% co-source across auto and manual modes)
        Hook->>Brain: Incrementally refresh Left-Brain line offsets + SHA1-deduped 3-hop checkpoint & episodic card (embed_pending=1)
        Hook--)Sidecar: 0.35s Fail-Open poke to POST /poke-backfill (15s debounce triggers embed_backfill_all 50× batch backfill)
        alt 7-Gate PASS
            Hook->>Hook: Exceeds eff_soft & verified non-subagent · no OFF · anti-loop · ≤max_hops ➔ auto-synthesize ≤3,800B STANDBY_READY thin card
        else Manual/skip
            Hook->>Hook: Manual relay card or <eff_soft ➔ deduplicate enqueue fingerprint idempotently (human input resets hop counter to 0)
        end
        Hook->>Sidecar: Atomically enqueue relay_state.json + POST /poke-relay (authenticated via x-relay-token)
        Sidecar->>Sidecar: isCurrentEndpointOwner zombie fence + resolveRelaySpawnModel workspace pinning (pinned > inherit > system)
        Sidecar->>W2: Spawn full-budget W2 via agentapi new-conversation preserving ANTIGRAVITY_PROJECT_ID
        Sidecar--)Sidecar: emitRelaySpawnedExtensions appends last_relay_event.json / relay_events.jsonl & invokes on_relay_spawned hooks
        W2->>Hook: Trigger SessionStart ➔ Sandwich Briefing ➔ Read thin relay card & rename .consumed.md ➔ Resume at ≈3k Tokens
    end

    rect rgba(255, 237, 213, 0.48)
        Note over User,Installer: Phase 5 — In-Place Upgrade Three-Source Verify, Scoped Single-PID main.mjs Hot-Reload & Zero-Cache Refresh (Rule 31)
        User->>Installer: Execute install.py in-place upgrade or sync_and_pack.py --push-live
        Installer->>Installer: Fail-Closed 10-file payload check + _atomic_copy_file_with_verify SHA-256 + HTML marker assertion
        Installer->>Sidecar: Target home_dir loopback via ProxyHandler({}) ➔ POST /shutdown-for-upgrade (with x-relay-token)
        alt Token verified
            Sidecar-->>Installer: Return 200 shutting_down=true ➔ invoke handleSuperseded('installer_upgrade_restart') graceful exit
        else Legacy fallback
            Installer->>Installer: Timeout/legacy ➔ lookup PID via Source-A (sidecar_endpoint.json) + Source-B (sidecar.log) ➔ assert main.mjs ➔ single-PID kill
        end
        Installer-->>Console: Launch fresh v3.1.5 Sidecar ➔ app.page('/') & _send_html emit 4 no-store headers + X-TTM-UI-Version v3.1.5
    end
```

</details>

---

### Diagram 3: 7-Department Star-Topology Federation (`1 CEO Hub + 6 Specialized Spokes` · `spoke | hub | mesh`) SQL Physical Hard Wall, `hub_broadcast` 600B Pinned State Slot & War-Room IM Zero-Contamination Multi-Agent Topology (`NeuroDuo v3.1.5`)

<p align="center">
  <a href="https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.svg">
    <img src="diagrams/diagram3_en.svg" alt="NeuroDuo v3.1.5 Diagram 3 (English)" width="100%" />
  </a>
</p>

> 🔍 **Zoom & Explore:** [Interactive 50%–500% Pan & Zoom Viewer](https://xuxijie888-cyber.github.io/NeuroDuo/) · [Full-Screen Vector SVG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.svg) · [3× Retina 4K PNG (EN)](https://xuxijie888-cyber.github.io/NeuroDuo/diagrams/diagram3_en.png)

<details>
<summary>📐 Click to expand editable Mermaid source (Portrait-Optimized)</summary>

```mermaid
flowchart TB
    classDef spoke fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#1e3a8a
    classDef spokeBus fill:#e0e7ff,stroke:#4338ca,stroke-width:2px,color:#1e1b4b
    classDef meshNode fill:#ccfbf1,stroke:#0d9488,stroke-width:2px,color:#134e4a
    classDef wall fill:#fee2e2,stroke:#dc2626,stroke-width:2.5px,color:#7f1d1d
    classDef fedEngine fill:#f3e8ff,stroke:#9333ea,stroke-width:2px,color:#581c87
    classDef broadcast fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef hub fill:#fef9c3,stroke:#ca8a04,stroke-width:2.5px,color:#713f12
    classDef bus fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d

    subgraph EN_TopTier["🏛️ Tier 1: Executive Hub & Explicit Control Plane (1 Hub + Cross-Workspace Task/Contract Bus)"]
        EN_Coord["👑 Coordinator / CEO Hub (role: hub)<br/>Global read-only aggregation across all spokes · targeted filter_dept drill-down<br/>Sole authority for slot-keyed hub_broadcast · zero lateral private draft leakage<br/>Dispatches cross-spoke task orders & large contracts via Explicit Control Plane"]
        EN_Bus["🏛️ Explicit Control Plane / Task Bus (Decoupled Orchestration)<br/>Task Orders + 80+ Line Anti-Overflow Shared Contract Vault + Release Milestones<br/>Integrates externally via decoupled last_relay_event.json & on_relay_spawned hooks"]
    end

    subgraph EN_FedDB["🗄️ Tier 2: Shared Federated Right-Brain (~/.gemini/memory_federation/{project}/right_brain.db)"]
        EN_Broadcast["📢 hub_broadcast Idempotent Pinned Slot Engine (Rule 26)<br/>Slot-keyed top-down governance directives<br/>Prior slot entry auto-marked superseded_by<br/>SessionStart _extract_hub_broadcast_layer ≤600B<br/>(0-cost early exit in standalone workspaces)"]
        EN_VecCore["⚡ 20k Direct Scan + 2560d Local GPU + P2 Covering Index<br/>NumPy BLAS dot (≈1.13ms/1k) · Ollama keep_alive='3m'<br/>ProxyHandler({}) loopback bypass · expand_offline_synonyms<br/>Zero-DELETE episodic_archived (13.8×) · 15s debounced<br/>db_path-deduped embed_backfill_all (Rule 17, 24, 27–29)"]
        EN_SQLWall["🧱 SQL Physical Isolation Wall & Access Arbiter (Rule 16, 26)<br/>① spoke recall / corpus_df / 1-hop doc_synapses & memory_edges / 3-hop checkpoints / SessionStart warmth<br/>strictly locked to own dept_id & workspace_key (never backfills <3 warmth items across spokes)<br/>② Unauthorized spoke attempt to emit hub_broadcast ➔ hard PermissionError rejection<br/>③ Selectively passes through active hub_broadcast global pinned slots & global hub read-only queries"]
        EN_Broadcast <-->|"Read-Only Active Slot Pass-Through"| EN_SQLWall
        EN_VecCore <-->|"Vector Recall & 15s Sleep Backfill"| EN_SQLWall
    end

    subgraph EN_Spokes["📡 Tier 3: Domain Execution Workspaces (role: spoke · 6 Specialized R&D Spokes · SQL Hard-Wall Isolated)"]
        EN_SpokeBus["🔌 6-Spoke Federated R/W & Control Gateway Bus (Unified NeuroDuo v3.1.5 Pillars)<br/>↑ Unidirectional Bottom-Up Sedimentation (--collapse-relays)  ·  ↓ Receive ≤600B Pinned hub_broadcast & Explicit Task/Contract Orders"]
        EN_S1["📡 S1: Core Geometry & CAD Engine<br/>[300k+ LoC Production Mainline]<br/>spoke isolation · 397 domain rules<br/>1,700+ physical guards active"]
        EN_S2["📡 S2: Security & Cryptography<br/>[Release & Hardening Spoke]<br/>spoke isolation · binary hardening<br/>license auth & release security audit"]
        EN_S3["📡 S3: Cloud Web & SEO/GEO<br/>[Global Distribution Spoke]<br/>spoke isolation · dual-origin APIs<br/>global search & generative SEO/GEO"]
        EN_S4["📡 S4: Commercialization & Growth<br/>[Monetization & Pricing Spoke]<br/>spoke isolation · multi-tier pricing<br/>entitlement & growth ops execution"]
        EN_S5["📡 S5: Neuro-Memory Core [v3.1.5]<br/>[Self-Hosting Architecture Spoke]<br/>spoke isolation · 31/31 rules · 185 guards<br/>197/197 tests · 407.3 KB 7-runtime bundle"]
        EN_S6["📡 S6: War-Room IM & Collab Bus<br/>[Cross-Workspace Bus Spoke]<br/>spoke isolation · sub-second wakeup<br/>205 orders & 80+ line Contract Vault"]

        EN_SpokeBus --> EN_S1 & EN_S2 & EN_S3
        EN_S1 --- EN_S4
        EN_S2 --- EN_S5
        EN_S3 --- EN_S6
    end

    subgraph EN_Mesh["🔗 Tier 4: Optional Peer Mesh Zone (role: mesh · Explicitly Authorized Squads Only)"]
        EN_M1["🔗 Mesh Squad A ↔ Mesh Squad B (Explicit Opt-In Symmetric Recall)<br/>Shared episodic/semantic crystallization within authorized squad · retains chat_archive exclusion & 20k direct scan"]
    end

    EN_Coord -->|"Top-Down Slot-Keyed Idempotent hub_broadcast"| EN_Broadcast
    EN_Bus ~~~ EN_VecCore
    EN_Coord <-->|"Global Read-Only Aggregation (filter_dept)"| EN_SQLWall

    EN_SQLWall <-->|"↑ Unidirectional Spoke Sedimentation (--collapse-relays)<br/>🧱 Strict dept_id & workspace_key SQL Hard Wall"| EN_SpokeBus
    EN_Broadcast -.->|"↓ SessionStart ≤600B Pinned Slot Injection"| EN_SpokeBus
    EN_Bus -.->|"↓ Explicit Cross-Spoke Task Orders & 80+ Line Contracts"| EN_SpokeBus

    EN_S5 ~~~ EN_M1
    EN_SQLWall <-->|"Explicit Opt-In role: mesh Symmetric Channel"| EN_M1

    class EN_SpokeBus spokeBus
    class EN_S1,EN_S2,EN_S3,EN_S4,EN_S5,EN_S6 spoke
    class EN_M1 meshNode
    class EN_SQLWall wall
    class EN_Broadcast broadcast
    class EN_VecCore fedEngine
    class EN_Coord hub
    class EN_Bus bus

    style EN_TopTier fill:#fefce8,stroke:#ca8a04,stroke-width:1.5px,color:#713f12
    style EN_FedDB fill:#faf5ff,stroke:#7c3aed,stroke-width:1.5px,color:#4c1d95
    style EN_Spokes fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a
    style EN_Mesh fill:#f0fdfa,stroke:#0d9488,stroke-width:1.5px,color:#134e4a
```

</details>

---

## Part II — Ten Core Industrial Moats (Rule 1 ~ Rule 31)

1. **Zero-Inflation Three-Tier Sliding Memory & 45 KB UTF-8 Byte-Wall Auto-Sharding (`Rule 1, 7, 26`)**  
   Enforces a bounded Tier-1 hot hub (`PROJECT_HANDOVER.md` capped at `<= 340` lines & `<= 44 KB` FIFO sliding window), a lossless Tier-1.5 single-line radar index (`docs/RULES_RADAR_INDEX.md` covering `Rule 1 ~ 31`), and Tier-2/3 cold archives strictly capped below the `45.0 KB` (`46,080 B`) single-read UTF-8 truncation wall. Approaching `42 KB` triggers automated half-epoch sharding (`memory_seal --auto-split` into `docs/rules/RULES_EPOCH_*.md`) paired with `O(1)` SQLite `byte_offset` slicing, keeping per-wakeup token payloads invariant at `< 6 KB` across unbounded 400+ window lifecycles.

2. **Left-Brain Polyglot Code + Full-Spectrum Doc/Config Index & `21.5×` `FileAnalysisCache` (`Rule 2, 3, 21, 24, 26`)**  
   The Left-Brain Hippocampus (`hippocampus.db`) parses both multi-language AST/indentation scopes (`StartLine..EndLine`) and fence-aware structured artifacts (`Markdown` heading stacks, `JSON/YAML` key paths, `TOML`, `SQL`, and `Shell` functions), permanently excluding cold shards and raw `chat_archive` logs. Shared `FileAnalysisCache` and two-stage `O(1)` identifier lookup (explicitly protecting `.html` `<script>` stripping by forbidding `prestripped_active` reuse on HTML) accelerate monolithic static verification (`4.03 MB`, `1,348` guards) by **`21.5×`** (`31.60s ➔ 1.47s`) with bit-identical SHA-256 output.

3. **Right-Brain Dual-Cortex Engine, `20,000`-Scale NumPy Direct Scan & `13.8×` P2 Covering Index (`Rule 13, 17, 23, 24, 27`)**  
   The decoupled Right Brain (`right_brain.db`) separates Cortex-A (document section trees + rare-anchor synapses) from Cortex-B (`last_byte_offset` incremental episodic cards + `superseded_by` obsolescence suppression), permanently excluding `chat_archive`. Three performance breakthroughs co-operate: (i) zero-migration `episodic_archived` cold compaction (reclaiming `12 KB`/row BLOBs without destructive `DELETE`, preserving strong edges and audit lineage); (ii) dual covering indexes (`idx_memory_nodes_meta_cover` / `idx_doc_sections_meta_cover`) bypassing SQLite `12 KB` BLOB overflow page chains (**`13.8×`** faster, `88.6 ms` median at `10k × 3072d` `123.4 MB` DB); and (iii) **`20,000`-scale full vector direct scan** (`VECTOR_PREFILTER_THRESHOLD = 20000`, `12k` lexical + `8k` anchor slots, `is_semantic` priority beyond `20k`) accelerated by contiguous NumPy BLAS matrix-vector products (`_batch_dot_blobs_with_query`, `~1.13 ms` per 1k×768d vectors) with seamless pure-stdlib fallback and hardened `4.5s` cloud cold-handshake timeouts.

4. **Sovereign Local GPU `2560d` Embedding, Zero-Proxy Loopback Bypass & Sub-350ms Pre-Probe (`Rule 28, 29`)**  
   Native sovereign local GPU embedding (`Ollama + qwen3-embedding:4b`, `2560d`) eliminates cloud API costs and external privacy exposure while enforcing three systems-level invariants: (i) `DEFAULT_OLLAMA_KEEP_ALIVE = "3m"` automatic VRAM reclamation so heavy 3D/CAD/rendering workloads are never starved (forbidding `-1`/`forever`); (ii) tiered cold-load budgets (`15.0s` online single / `120.0s` batch backfill) gated by an IPv4-first dual-stack `< 0.35s` TCP pre-probe (`_probe_local_tcp_reachable`) that fails open to `local_idf` in `< 0.5s` without touching `urlopen`; and (iii) scoped `_LOOPBACK_NO_PROXY_OPENER = ProxyHandler({})` selected via `_is_loopback_http_url` (`127.0.0.1` / `localhost` / `::1`), bypassing global VPN/TUN HTTP proxies with zero `NO_PROXY` setup while preserving normal proxy routing for remote cloud providers.

5. **Trinity Anti-Regression Gates: `182` Scoped Code Guards + `3` Declarative Artifact & Visual ROI Guards (`Rule 19, 20, 21, 26`)**  
   Combines four orthogonal verification layers prior to commit/seal: (i) `182` lexically scoped code guards (`103` bidirectional, `88` anti-bypass via `forbidden_patterns` + `max_matches` + `must_be_guarded_by`, plus `anti_short_circuit` ordering checks); (ii) `--guard-debt --strict-antipattern` proving `31/31 = 100.0%` direct rule coverage with `0` orphan rules and `0` anti-pattern gaps; (iii) `3` declarative `artifact_guards` (`3/3 STRICT PASS`) auditing JSON schema metrics (`json_metric`), bundle byte bounds (`file_check`), and pure-stdlib PNG/JPEG/BMP dimensions / optional Pillow ROI pixel baselines (`image_check`); and (iv) topology-targeted behavioral testing (`--preflight --run-tests` & `pre-commit --auto-tests`, `197/197 PASS`, strictly enforcing `stdin=DEVNULL` + subprocess timeouts).

6. **Four-Tier Orchestration, Global Anti-Hang Gate & `O(1)` Four-State Co-Source Cross-Window Relay (`Rule 6, 8~12, 15, 18, 22, 23, 25`)**  
   Implements conflict-free `L1 ➔ L2 (invoke_subagent) ➔ L3-A (run_workflow) ➔ L3-B (swarm)` scheduling with strict arithmetic line budgets; a zero-DB quote-aware `PreToolUse(run_command)` fast path blocking non-TTY stdin deadlocks and auto-injecting `180s` watchdogs across both parent and subagents; native `trajectory_metadata_blob` subagent detection, `file://` URI sanitization, adaptive large-window cutoffs (`62% ➔ 70% ➔ 78%`), and a **7-Gate Fallback** synthesizing conservative `STANDBY_READY` `<= 3,800 B` thin relay cards; plus Antigravity `desktop-context` Sidecar governance featuring the `isCurrentEndpointOwner` zombie fence, per-workspace `resolveRelaySpawnModel` model-lock inheritance (`pinned > inherit > system`), and decoupled `emitRelaySpawnedExtensions` hooks across `1~100` `agentapi` hops.

7. **Lossless Relay Checkpoint Folding, In-Flight Upstream Sensitization & Zero-Network Synonym Bridging (`Rule 15, 26`)**  
   Transient `relay_checkpoint` nodes automatically mark `superseded_by` and reset `embed_pending=0` upon sliding past the 3-hop window, then fold losslessly on ledger seal (`--collapse-relays`) so procedural breadcrumbs never dilute long-term semantic recall. Uncommitted upstream Git edits trigger reverse synaptic ignition (`Dirty_Upstream ➔ Active`) across the Corpus Callosum, while zero-network `expand_offline_synonyms` (damped via `OFFLINE_SYNONYM_DAMPING`) bridges bilingual roots, neuron lexicons, and optional `MEMORY_SYNONYMS.json` locally without external HTTP calls.

8. **Star-Topology Federation (`spoke | hub | mesh`) SQL Hard Wall & `hub_broadcast` `600 B` Pinned State Slot (`Rule 16, 26`)**  
   Enforces a SQL-level `spoke | hub | mesh` isolation wall across primary recall, `corpus_df`, 1-hop synaptic expansion, 3-hop checkpoints, and `SessionStart` warmth across multi-department repositories (proven across **1 CEO Hub + 6 Specialized Spokes**). Spokes remain hermetically isolated from sibling private memories and receive a hard `PermissionError` on unauthorized broadcast attempts, while the Hub enjoys read-only global visibility (`filter_dept` drill-down) and exclusive idempotent `slot`-keyed `hub_broadcast` publishing surfaced in a `<= 600 B` pinned startup layer (zero-overhead early exit for standalone repos).

9. **4-Tab Control Console Live Unsaved Ping, Cross-Provider Sanitization & `0o600` Secret Isolation (`Rule 14, 30`)**  
   Dual-homed Antigravity Sidecar (`/api/hub`) and standalone web console (`memory_dashboard.py serve --open`) share the unified `CONSOLE_TABS` 4-Tab UI. Tab 4 provides a one-click local GPU `Ollama 2560d` preset, dual frontend (`sanitizeEmbeddingFormForProvider`) and backend (`_resolve_active_backend`) cross-provider residual scrubbing (fully compatible with official Google `AQ.*` and `AIza*` keys), and live unsaved-form `adapter.ping()` diagnostics over an in-memory `temp_cfg` (reusing stored secrets when blank, returning sanitized `effective_provider`/`dim`/`latency_ms`/`error_kind`/`http_status` without mutating disk). Any payload carrying a non-empty `api_key` is marshaled via an ephemeral `mode: 0o600` `--request-file` and unlinked in `finally` to prevent OS process-table leakage.

10. **Zero-Cache WebView Headers, Scoped Single-PID `main.mjs` Hot-Reload & Three-Source SHA-256 Bundle (`Rule 4, 5, 16, 29, 31`)**  
    Eliminates stale resident Sidecars and cached WebViews across in-place upgrades: (i) `main.mjs` and `memory_dashboard.py` enforce four zero-cache HTTP headers (`Cache-Control: no-store, no-cache, must-revalidate, max-age=0`, `Pragma: no-cache`, `Expires: 0`, `X-TTM-UI-Version`) plus a visible `id="ttm-ui-version"` badge; (ii) `relay_engine.mjs` exposes token-authenticated `POST /shutdown-for-upgrade` (`403` on mismatch) for graceful drain; (iii) `install.py` and `--push-live` execute `home_dir`-scoped `restart_resident_desktop_context_sidecar` over loopback `ProxyHandler({})`, falling back to dual-source (`sidecar_endpoint.json` + `sidecar.log`) PID lookup verified against `_get_process_cmdline` containing `main.mjs` before single-PID termination (strictly forbidding `/T`, `/IM`, `pkill`, or `killall`); and (iv) enforces Fail-Closed atomic copy (`_atomic_copy_file_with_verify`) with post-write SHA-256 & HTML marker assertions alongside three-source SHA-256 equivalence across repo source, physical `installer/payload/plugins/desktop-context/` mirror, and the `407.3 KB` 7-runtime zip bundle.

---

## Part III — Full-Dimension 16-Axis Four-Generation Evolution Matrix (`v3.0.6 ➔ v3.0.12 ➔ v3.1.0 ➔ v3.1.5`)

| Evolution Axis | `v3.0.6` Dual-Brain Genesis | `v3.0.12` Trinity Anti-Regression (`ssso.top` Archive) | `v3.1.0` Five Cross-Industry Pillars | **`v3.1.5` Sovereign GPU & Hot-Reload Release** |
| :--- | :--- | :--- | :--- | :--- |
| **1. Core Rules & Direct Enforcement** | `Rule 1 ~ 13` (partially reliant on manual review) | `Rule 1 ~ 19` (`19/19`; introduced `--guard-debt` quantification) | `Rule 1 ~ 26` (`26/26 = 100%` physical direct enforcement, `0` orphans) | **`Rule 1 ~ 31` (`31/31 = 100.0%` physical direct enforcement · `0` orphans · `0` anti-pattern gaps)** |
| **2. Static Code & Anti-Bypass Guards** | `38` basic positive lexical-scope guards | `61` guards + `--strict-antipattern` negative admission gate | `142` guards (introduced anti-bypass `forbidden_patterns`/`max_matches`/`must_be_guarded_by` & `anti_short_circuit`) | **`182` full-domain scope guards (bidirectional `103` / anti-bypass `88` / negative ratio `56.6%`)** |
| **3. Deliverable & Visual Baseline Gates** | None (source text verification only) | None (relied on manual external inspection) | Pioneered `artifact_guards` (`json_metric` / `file_check` / zero-dep stdlib `image_check` + optional Pillow ROI) | **`3` declarative `artifact_guards` (`3/3 STRICT PASS` · supports `--verify-artifacts` / `--strict-artifacts`)** |
| **4. Left-Brain Scope & Audit Speed** | Traditional programming languages only; no file-level cache | Traditional programming languages only; tens of seconds per audit on large repos | Extended to `MD/JSON/YAML/TOML/SQL/Shell` section/key-path parsing + `FileAnalysisCache` `21.5×` speedup | **Polyglot code + full-spectrum doc/config indexing + `FileAnalysisCache` two-stage O(1) lookup (`21.5×` speedup, `1.47s` across 4.03 MB monolith)** |
| **5. Right-Brain Vector Scale & P2 Speed** | Serial per-item HTTP; no cold archive; full wide-table scan | `50×` batch backfill + 15s sleep consolidation; `300/200` thresholds | P2 `episodic_archived` cold archive + dual covering indexes **`13.8×`** (10k median `88.6ms`); excludes `chat_archive` | **`20,000` full-DB direct vector scan (`12k/8k` slots) + NumPy BLAS matrix dot-product (`1.13ms`/1k) + `4.5s` cloud handshake + `13.8×` P2 covering index** |
| **6. Local GPU Backbone & Proxy Resilience** | Basic Ollama adapter only; no VRAM lifecycle control; vulnerable to system proxy hijacking | Same as `v3.0.6`; short timeouts with no offline pre-probe | Local config supported, but cold model loads risked false timeout fallbacks | **`Ollama + qwen3-embedding:4b` (`2560d`) + `keep_alive="3m"` + `<0.35s` dual-stack pre-probe + `15s/120s` timeouts + `ProxyHandler({})` proxy-free loopback** |
| **7. MCP Tool Surface & Atomic Seal** | 6 tools (3 Left + 3 Right); error-prone manual 4-doc updates | 6 tools; manual 5-step sealing SOP | **7th MCP tool `memory_seal`** single-card atomic sealing (4-doc sync + `42KB` `--auto-split` + dual-gate failure `rolled_back`) | **7-tool zero-dependency Stdio MCP + self-hosted `memory_seal` + `--collapse-relays` transactional coordination** |
| **8. Offline Synonyms & Checkpoint Folding** | No synonym bridging; relay checkpoints lingered indefinitely | 3-hop rolling checkpoints; no offline synonyms | `expand_offline_synonyms` (zero-network + damped decay) + >3-hop / seal auto-folding via `superseded_by` | **Dual-brain offline bilingual/graph synonym bridging + lossless `relay_checkpoint` full-lifecycle folding** |
| **9. Star Federation & Top-Down Broadcast** | Flat peer sharing (prone to cross-department bleed) | `spoke \| hub \| mesh` SQL hard wall (bottom-up one-way aggregation only) | Added `hub_broadcast` idempotent slot broadcast, `spoke` `PermissionError` guard, and `600B` session-start pinned layer | **Bidirectional asymmetric secure federation (validated across 7 production departments): zero `spoke` leak + read-only `hub` + zero-overhead `600B` pinned redline slot** |
| **10. Multi-Agent Orchestration & Telemetry** | L1/L2 subagent monitoring (`discover_subagents` + peak retention) | Same + arithmetic line-budget caps & `PARTIAL_HANDOVER` | Upgraded to **L1/L2/L3-A(`run_workflow`)/L3-B(`auto-swarm`)** 4-tier conflict-free orchestration + full telemetry | **4-tier orchestration + native `trajectory_metadata_blob` subagent detection (eliminating system-only main-window false kills)** |
| **11. Physical Terminal Anti-Hang Gate** | Prompt-only soft instructions | `PreToolUse(run_command)` zero-DB stdin deadlock interception + `180s` watchdog + `DEVNULL` | Extended end-to-end across `memory_seal` and `--auto-tests` child processes | **100% zero-DB physical anti-hang across main/subagents + quote-aware pipeline parser + end-to-end `DEVNULL` & timeout circuit breakers** |
| **12. Cross-Window Relay & Sidecar Governance** | Fixed `72%/84%/90%`; basic 5-hop `agentapi` | Elastic slider `45~85%` + `1~100` hops + 4-state parity + in-flight sensitization | Large-window `62%➔70%➔78%` curve + 7-gate `STANDBY_READY` fallback + zombie fence + per-workspace model lock + zero-coupling hook | **Automatic/manual 4-state unified relay (400+ consecutive windows verified) + `file://` URI sanitization + 256KB rolling logs + zero-hardcode extension event stream** |
| **13. Visual Governance Console & Secret Safety** | No GUI console (CLI only) | 4-Tab console (Sidecar/Web parity) + secret masking; Ping read stale saved config | Same + dual-end `set_model_policy` & unified model catalog | **Tab 4 save-free live-form Ping (blank key reuses stored secret) + 1-click `Ollama 2560d` preset + cross-provider sanitization (`AQ.*` compatible) + `0o600` `--request-file`** |
| **14. In-Place Upgrade Hot-Reload & Zero-Cache** | Manual client restart required; WebView prone to stale cached UI | Same; dynamic Sidecar assembly inside archive | Same as `v3.0.12` | **Authenticated `POST /shutdown-for-upgrade` + dual-source single-PID `main.mjs` surgical hot-restart + 4 `no-store` headers + `X-TTM-UI-Version` badge** |
| **15. SSoT Anti-Drift & Three-Source Mirror** | No automated SSoT hard check | `7/7` basic version reconciliation | Introduced `check_unsynced_memory_drift` (`--strict-drift`) | **`11` `ssot_version_files` (`17/17` version & `7/7` rule zero-drift) + pure-LF `dist/README.md` mirror + 10-file physical three-source SHA-256 equality + atomic post-write readback** |
| **16. Test Suite Scale & 7-Agent Bundle** | `36` unit tests · `~210 KB` | `82/82 PASS` · `274.4 KB` (`39` files) | `157/157 PASS` · `~368 KB` (`41` files) | **`197/197 PASS` (`136` Core Engine + `61` Sidecar) · `407.3 KB` (`417,038 B`) / `41`-file 7-agent universal offline bundle** |

---

## Part IV — Research Implications (Breaking Beyond the 1M-Token Ceiling) & 30-Second Zero-Dependency Verification

### 1. Breaking Beyond the 1M-Token Ceiling: From Post-Hoc Memory Hygiene to Pre-Retrieval Dual-Brain Symbiosis
- **Why Raw `1M+` Context Windows Still Fail Long-Horizon Engineering**: Scaling raw transformer windows to `1M+` tokens does not eliminate architectural drift—unbounded session transcripts inevitably suffer from quadratic attention dilution ("lost-in-the-middle"), runaway per-turn token billing, and abrupt lossy compaction collapse once the hard ceiling is reached. By gating every action behind pre-retrieval synaptic routing (`< 6 KB` / `< 4.5k`-token surgical wakeup capsules) and `<= 3,800 B` thin cross-window relay tickets, NeuroDuo breaks beyond the 1M-token ceiling with flat `O(1)` latency, cost, and full-density attention across `400+` consecutive sessions.
- **Autobiographical Engineering Selfhood (Beyond `autoDream` Defragmentation)**: Current background consolidation mechanisms in coding agents act primarily as **cognitive defragmenters**—pruning stale transcript notes to save tokens. Because NeuroDuo's Right Hemisphere preserves temporal `supersedes` belief-evolution chains alongside episodic dialogue warmth while the Left Hemisphere crystallizes non-negotiable shared invariants (`code_guards` + `artifact_guards`), an agent running across hundreds of windows diverges from a generic base model into a domain-hardened, non-regressing engineering partner.
- **Default-Mode Subconscious Pulse (Future Cloud/Local Extension)**: Coupling a low-frequency idle heartbeat to NeuroDuo's dual SQLite engines enables offline rumination—re-traversing recent episodic nodes not merely to delete duplicates, but to detect latent cross-spoke architectural tension, pre-compute synaptic bridges, and evolve salience weights between sessions.

### 2. 30-Second Zero-Dependency Verification
NeuroDuo requires **only Python 3.8+ standard library** (Node.js 18+ optional only if running Antigravity Sidecar JS integration tests; NumPy/Ollama optional for local GPU vector acceleration).

```bash
# 1. Clone the clean-room repository
git clone https://github.com/xuxijie888-cyber/NeuroDuo.git
cd NeuroDuo

# 2. Run Left-Brain Neuron Graph, 182 Scoped Code Guards, 31/31 Guard-Debt & 3 Artifact Guards
python tools/neuron_audit.py --validate
python tools/neuron_audit.py --preflight --verify-artifacts --strict-artifacts
python tools/neuron_audit.py --guard-debt --strict-antipattern

# 3. Run 3-Tier Memory 45KB Byte-Wall & 11-File SSoT Version Drift Audit
python tools/memory_audit.py

# 4. Run the full 197-test automated verification suite (136 Engine + 61 Sidecar tests)
python -m unittest discover -s tools/tests -p "test_*.py"
python -m unittest discover -s plugins/desktop-context/tests -p "test_*.py"
```

---

*Baseline Provenance: `NeuroDuo v3.1.5` (`Apache-2.0` Open-Source Release) · Battle-Tested on `300,000+ LoC` Pure Gemini Production Codebase (`5` Months · `400+` Windows · `205` Work Orders · `397` Rules · `1,700+` Guards · `7` Independent Department Workspaces) · Self-Hosting Mother Hub: `31/31` Rules Enforced (`100.0%`) · `182` Scoped Code Guards + `3/3` Declarative Artifact Guards · `11` SSoT Anchors (`0` Drift) · `197/197` Automated Tests Passing · `407.3 KB` / `41`-File 7-Runtime Offline Bundle.*
