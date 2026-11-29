# STAGE4-BATCH-001 — independent real-code qualification
Scope: harness-stage4 only; no production workflow, agent schedule, main, device or application build changes.
Source: c183068d94a1c7a43bb6cb395963222c240fec43 / harness/v2/workflows/fast.json, nodes Plan exact evidence reads and Return role brief. Both associate HTTP output to planned request by array index. Current successful observations had ordered pairedItem metadata, but reordering or duplicate metadata could misassociate evidence. This is a defensive improvement, not evidence that production misassociation occurred.
A contract, frozen at RED commit:
1. Map responses using explicit n8n pairedItem.item integer, not array position; accept reversed order.
2. Reject missing, multiple, negative, noninteger, out-of-range or duplicate associations, including mixed success/failure. Require one response per plan.
3. Reject duplicate or unknown plan keys; allow state, priority, lane, spec, pr, run, jobs, artifacts only; use null-prototype result map.
4. HTTP 200 must contain a nonempty string, either data or body; if both exist, reject conflicting content. Parse all keys except spec as JSON objects (no null, arrays or primitives). Reject malformed content.
5. Required requests fail closed on non-200 or missing/malformed HTTP status. Optional evidence may be missing on non-200, explicitly reported; never turn failure into successful evidence.
6. No input mutation, no I/O, no credentials. Pure reusable function, deterministic tests. Node standard library only.
7. RED: run frozen tests against current positional baseline; GREEN: B changes only implementation, same tests must pass. C-like independent review: compare frozen test blob, re-run original V2 regression, inspect changed paths and check actual run/head. No product acceptance implied.
Stop: external CI waiting is legitimate; do not start extra builds. No separate scheduled-agent behavior claim from a single interactive run.
