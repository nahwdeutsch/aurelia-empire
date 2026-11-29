# F1-OVERLAY-002 — Fail-closed overlay preflight and regression coverage

Base: a4d2d8e497eced9de1beadfc5d6c7a83c5c1f04d. Post-merge CI 46218117895 completed successfully. Previous PR #1 accepted. F0 runtime remains unverified; this is reversible infrastructure only.

## Observed defect
At base, patches/apply_f0.py writes android/build.gradle.kts before checking android/res/values/strings.xml. A missing/changed label or missing XML therefore leaves a partially modified checkout. SDK environment is converted to int without an explicit allowlist, and assertions can be disabled by python -O. Existing tests/test_overlay.py covers SDK 36/37 and rerun rejection, but not unchanged bytes on invalid inputs.

## Implementation contract for B
Branch engineer/f1-overlay-002 from exact base (if main advances, reconcile before edits). Modify only patches/apply_f0.py and tests/test_overlay.py. Read and validate both files and SDK before writing either; accept exactly SDK strings 36 or 37; require exactly one occurrence of each existing marker. Use explicit exceptions or SystemExit with useful non-secret diagnostics, not assert for validation. Preserve successful replacements exactly: applicationId com.aurelia.empire, compileSdk selected 36/37, app_name AURELIA F0. Do not alter namespace, AndroidLauncher, Gradle signing, dependencies, Kotlin/LibGDX sources, or assets. This is preflight atomicity for validation errors, not a claim of crash-safe multi-file filesystem transactions.

## Acceptance
- Existing positive tests for both SDKs pass; second invocation fails with both files byte-identical to their post-first-run contents.
- Missing/invalid SDK (including 35, 38, nonnumeric), missing/duplicate applicationId marker, missing/duplicate compileSdk marker, missing/duplicate label marker, missing strings file: nonzero exit and every pre-existing input file byte-identical to before invocation.
- At least one invalid marker test under python -O proves checks cannot be disabled.
- python3 -m unittest discover -s tests -v passes; git diff --check passes.
- PR exact head CI completes successfully; APK identity/signature evidence and upstream pin preserved. No duplicate workflow dispatch if PR triggers CI. C independently reviews diff and exact SHA before any merge.
- No device acceptance claimed; no PNG or Kotlin changes needed. No Kaggle or paid tools.
- Rollback: revert isolated PR commit(s); no device or save changes.

Evidence: https://github.com/nahwdeutsch/aurelia-empire/actions/runs/46218117895 ; source paths at pinned base. Game-specific skill not exposed in this run; irrelevant to this infrastructure item.
