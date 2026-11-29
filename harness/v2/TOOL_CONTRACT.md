# Studio Harness V2.2 — tool contract and safe handoff
Status: isolated qualification, not production adoption. All four n8n workflows are drafts. V1 and agent schedules are unchanged. GitHub remains canonical.
## Tool interface
- get_assignment(role A–E): pinned role-only state, assignment mode, claim_branch/claim_head and separate implementation_branch. Advisory only; re-read actual refs and obtain existing CAS lease before any write.
- get_remaining_checks(role): exact PR/run/job/attempt/artifact metadata and remaining checks. CI green is engineering evidence only.
- validate_completion(role): live product completion always rejected by this prototype; C retains independent runtime and merge gates. Fixture-specific validation available in Tool Lab with SYNTHETIC_QUALIFICATION_ONLY.
- run_acceptance_tests(payload.candidate): fixed HUD_CONTRACT_FIXTURE_V1; executes six deterministic checks on data; no shell, arbitrary code, product build or CI dispatch.
- diagnose_failure(payload.code, payload.checks): known error category, failed IDs and bounded next action; no repeated identical retries.
- save_checkpoint(payload): qualification branch HARNESS-FIXTURE-001 only. Requires exact expected/observed head, spec blob SHA, revision, valid B lease/token and candidate schema. Returns a CAS intent with persisted=false. No claim of persistence until connector verification.
## Checkpoint transport
Using existing GitHub connector: read actual qualification ref and state/spec at exact SHA, compare intent branch/path/spec/revision and lease owner/token/expiry, refuse stale data. Create single-parent commit with checkpoint + state atomically, update_ref(force=false,expected_sha=old head), re-read resulting ref and bytes. Reconcile any failed update; no force. On stop release lease and preserve next action. Resume from committed record only; acquire new lease before correction. Actual proof: failing checkpoint ad6dee49..., rejected stale sibling, resumed passing record 472710698bc3c0ac30cd1044f0252ffc20dead81. Production lanes retain V5 existing CAS protocol; this lab does not write them.
## Fallback
No response, malformed data, error, unavailable n8n or rate limit: use V5 once, no artificial wait or duplicate external work. Never use an expired snapshot as authority. Workflow execution limit 20 seconds; each HTTP request 4 seconds. No model/API calls.
## Reproducibility
Exact saved workflow graphs in workflows/; these replace the initial SDK sketch for audit purposes. Pure core and fixtures in engine.js and fixtures.js; run node harness/v2/test.cjs in an isolated runtime. n8n workflow IDs and execution evidence in qualification-report.json. No credentials in exports. MCP draft uses n8n identity, requires execute permission and does not include user identity in output. Publishing or connecting endpoint, production write/CI adapter, and stage 4 agent loop require separate qualification. Never expose an unauthenticated endpoint.
