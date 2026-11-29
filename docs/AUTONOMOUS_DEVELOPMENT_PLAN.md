# AURELIA — Autonomous Development Operating Plan v2

Status: PROPOSED — no scheduled tasks created by this document.
Upstream: yairm210/Unciv 5.0.3, commit 4a3cae2f424e88216adcb3521f16ec38418d3bef.
F0 build evidence: https://github.com/nahwdeutsch/aurelia-empire/actions/runs/46213007315 (success; artifact 15290492980). Runtime on Android NOT verified.
Project: modern landscape-first offline 2.5D grand strategy Android game. Keep upstream rules until visual/UX vertical slice passes. Preserve original Unciv and saves. Application ID com.aurelia.empire.

## Three rotating roles
A — Design & architecture: inspect state and evidence; pick exactly one bounded work item; write acceptance tests, source paths, asset specs, risk and rollback. Generate original assets only when genuinely accessible; otherwise supply executable specs. Hand off READY_FOR_BUILD.
B — Implementation & build: consume approved work item; implement in isolated branch; maintain source provenance, tests, licenses and reproducible patches; submit PR; run bounded GitHub Actions build. Hand off BUILD_SUBMITTED with run/commit IDs; never declare success merely from submission.
C — QA & integration: check run, artifact and matching SHA; perform automated checks and, if available, Android smoke test via authorized Desktop Commander/Termux/ADB. Capture only game evidence. If incomplete, record WAITING or BLOCKED. If pass, merge only when authorized by approved policy; otherwise prepare review. On failure, return precise diagnostics to B. Hand off next A cycle only after gates.

## Coordination
Proposed cadence: A at HH:20, B at HH:40, C at HH:00, each once hourly, subject to scheduler availability, quotas and tool access. This is a polling schedule, not a dependency guarantee. If build is pending, C exits; next C checks again. No simultaneous editing of main or device by multiple workers.
GitHub is canonical. Bootstrap a dedicated coordination branch containing state.json, backlog, ADRs, evidence and run journal. Atomic state claims use a non-force ref update with expected parent and conflict detection, or an equivalent verified CAS implementation. A plain read/write JSON file is not a lock. If atomic claim unavailable, agents do not mutate shared state or run shared device jobs. Unique task/run IDs; lease expiry and explicit reconciliation; no automatic deletion of another worker's branch; never force push. State includes cycle, owner, lease, next_role, item, base_sha, branch, PR, build_run_id, artifact_id, checks, blockers, resource_budget, evidence and handoff. No work if role is not due. One bounded unit per invocation; persist progress before exit. No secrets or personal device information in public repo.
Transitions: PLAN_READY -> READY_FOR_BUILD -> BUILD_SUBMITTED -> QA_READY -> ACCEPTED -> PLAN_READY; failures -> FIX_REQUIRED; external blockers -> BLOCKED; pending CI -> WAITING_CI. QA cannot accept unverified outcomes. Recover abandoned leases only after checking actual remote work and CI.
Scheduled runs must first verify their own tool access to GitHub and device; if unavailable record blocker where possible, no imaginary execution. No use of private account session automation or unsupported APIs to circumvent limits.

## Roadmap and gates
F0 runtime: retrieve artifact, verify SHA/signature/package ID, install alongside original with authorization, launch, create sandbox save, reopen, check logcat. Preserve baseline evidence.
F1 engineering foundation: pin upstream commit; reproducible patch/source integration, source/license notices, stable test signing plan, regression checks; no repeated full download or redundant builds. 
F2 visual vertical slice: choose direction and produce real map HUD with readable resources, selected city/unit panel, stable next-turn, navigation, consistent terrain tiles. Original assets only; use actual runtime screenshots. 
F3 onboarding and setup: main menu, guided new-game wizard, contextual tutorials.
F4 management: city, research, treasury, diplomacy, military; retain gameplay parity first.
F5 polish: terrain, units, cities, localization, accessibility, performance and release QA.
F6 systems: economy, diplomacy and warfare in fictional game, tested data migrations and balancing.
F7 optional advisor integration; offline game remains independent.

## Resource policy
GitHub Actions standard public runner primary for compilation and CPU rendering; at most one active build per work item, bounded timeout, no paid runners. Android is test device only; no heavy builds. Termux isolated directories; no destructive commands or changes to system security without separate approval. No laptop or other project modifications. Kaggle optional only for a defined asset workload with explicit approval/budget and no interference with medical project; default GPU budget zero. Never use multiple accounts to evade quotas. No public tunnel or secrets, no untrusted APK installation. Optional creative/3D/animation skills only if access and zero-cost terms confirmed; no external publishing. 
Quality: 30 FPS target, RAM target <1 GiB measured under repeatable scenario, no crashes in smoke test, readable landscape layout at actual phone resolution, preserved save/reload and turn progression, evidence screenshots, no new serious regression. Targets are not measured facts. Release only after actual device test; otherwise label BUILD-VERIFIED / DEVICE-UNVERIFIED.

## Pilot and reporting
Start with three one-time/manual preflight executions or an initial bounded scheduled cycle; verify connectors and handoffs before enabling recurring work. Report each accepted change, failed build and actionable blocker, not repeated no-op messages where the platform allows. Keep no-op journal lightweight. Pause after repeated identical failures (2 attempts) or missing budget. User controls visual approval, paid resources, security settings and release publication.
