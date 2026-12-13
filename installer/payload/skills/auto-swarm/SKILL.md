---
name: auto-swarm
description: Authorizes Antigravity's native `swarm` tool for L3-B single-repository heavy concurrent multi-author or multi-role peer-collaboration campaigns (>= 3 independent parallel code authors editing distinct files/modules with workspace:"share", OR open peer-review/debate/verification between author + reviewer + tester on the shared swarm board). Do NOT trigger for L1 light tasks, L2 invoke_subagent tasks (< 3 write modules), L3-A deterministic run_workflow pipelines/fan-outs, or cross-repo ceo-war-room coordination.
---

# Auto-Swarm — L3-B Single-Repository Multi-Role Collaboration Protocol

> **Official Native Swarm Authorization**: When a user's request meets the **L3-B Trigger Criteria** below, this skill **explicitly instructs and authorizes you to invoke Antigravity's native `swarm` tool** (`title`, `add`, `status`, `model`, `kill`) directly—without requiring the user to type `/swarm` manually.

## 1. When to Activate (L3-B Only)

Call `swarm` **ONLY** when a **single repository** task satisfies at least one of the following:
1. **Heavy Parallel Multi-Author Development**: `>= 3` genuinely independent write modules / disjoint file sets that benefit from simultaneous implementation in isolated working copies (`workspace:"share"`).
2. **Multi-Role Open Peer Collaboration**: The task requires iterative, open-ended back-and-forth coordination on a shared message board across distinct roles (for example, `author` + independent `reviewer` + `tester`/`auditor` debating design edge cases, verifying fixes, and iterating until consensus).

## 2. Five Non-Negotiable Guardrails

### Guardrail 1 — Hard L3-B Threshold (Anti-Overuse)
- **Refuse `swarm`** for:
  - **L1** single Q&A or small edits (`<= 2` files): handle directly in the main conversation window.
  - **L2** standard complex tasks (`< 3` independent write modules or straightforward bounded sub-tasks): use `invoke_subagent`.
  - **L3-A** deterministic multi-stage relays (`pipeline` + `phase`), structured fan-out code reviews / batch scans aggregated via strict JSON schema (`parallel`), or `trajectory(...)` log slicing: read `run-workflow` and use `run_workflow`.
- Never spin up a swarm just for ceremony or single-module edits.

### Guardrail 2 — Exclusive Write Isolation & Concurrency Mutex
- Every swarm worker that edits, builds, or modifies repository files **MUST** be spawned with `workspace:"share"` (or `workspace:"branch"` when a fully isolated clone is required).
- Pure read-only reviewers, researchers, and verifiers keep the default `workspace:"inherit"`.
- **Hard Mutex**: **NEVER** run `swarm` code writers concurrently with `invoke_subagent` or `run_workflow` code writers against the same working directory. Only one orchestration engine may own writes during a given phase.

### Guardrail 3 — Thalamus-First Briefing (Zero Blind Scanning)
- Before calling `swarm(action="add", ...)`, if the repository has `three-tier-memory` deployed, run `neural_wakeup` / `locate_symbols` (or `python tools/neural_router.py wakeup ...`) first to retrieve exact file paths, `StartLine..EndLine` coordinate ranges, and active rule invariants.
- Because workers start fresh and do not see your conversation history (unless `fork` is passed), every `brief` posted to the board MUST include:
  1. **Disjoint ownership**: exact files/modules and line scopes owned by this worker (zero overlapping write targets across parallel writers),
  2. **Invariants & constraints**: relevant project rules, code guards, and acceptance commands,
  3. **Definition of done**: explicit instruction to run local checks and report back on the board to `@coordinator` with changed files, verification results, and branch readiness when finished.

### Guardrail 4 — Land ➔ Index ➔ Dual-Gate ➔ Kill Closure
- `swarm(action="kill")` **permanently deletes** the worker's `share` / `branch` workspace. **NEVER** kill a worker before its work is safely landed.
- Mandatory shutdown sequence after workers report completion:
  1. **Land**: Merge or apply each worker's verified changes/branch into the main working copy (do NOT push to remote unless explicitly requested by the user).
  2. **Index**: If the repository uses `three-tier-memory`, run `python tools/neural_indexer.py -q` to refresh hippocampus coordinates.
  3. **Dual-Gate & Verify**: Run `python tools/neuron_audit.py --preflight --validate` and `python tools/memory_audit.py` (when present), plus syntax/unit checks, confirming **0 errors**.
  4. **Kill**: Only after the main working copy is landed and green, call `swarm(action="kill", name="<worker>")` to reclaim finished workers and temporary workspaces.

### Guardrail 5 — Strict Single-Repository Boundary
- `swarm` is strictly for **single-repository** engineering campaigns.
- Cross-department, multi-repository coordination, executive bulletins, campaign Gantt tracking, and cross-workspace contract handoffs MUST stay in `ceo-war-room` (or dedicated cross-repo workflows)—never misuse `swarm` across separate repositories.

## 3. Standard Execution Playbook

1. **Name the Swarm**: Call `swarm(action="title", title="<concise campaign goal>")` (and follow `swarm_pane` if updating the Swarm UI overview).
2. **Thalamus Pre-Scan**: Gather exact symbol/line coordinates and invariants via `neural_wakeup` / `locate_symbols` (do not exceed main-window read caps).
3. **Spawn Roster**:
   - Call `swarm(action="add", name="<role>", workspace="share", brief="<scoped ownership + invariants + acceptance + report back to @coordinator>")` for each independent code author (or use `tasks=[...]` for sharded groups).
   - Call `swarm(action="add", name="<reviewer|tester>", workspace="inherit", brief="...")` for read-only reviewers/verifiers.
   - Omit `model` to inherit your current model unless the user explicitly asks for another; use `swarm(action="model", ...)` only on quota/capacity exhaustion or explicit user request.
4. **Coordinate & Monitor**: Let workers collaborate on the board; check `swarm(action="status")` when needed without busy-polling.
5. **Close Cleanly**: Execute **Land ➔ `python tools/neural_indexer.py -q` ➔ `python tools/neuron_audit.py --preflight --validate` & `python tools/memory_audit.py` ➔ `swarm(action="kill")`**, then deliver a concise final summary to the user.
