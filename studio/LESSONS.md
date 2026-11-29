# Verified lessons
- SDK 37 unavailable in first build; SDK 36 compatibility fallback without bypassing dependencies; see F0 runs 46212872686 and 46213007315.
- F1 overlay must validate all inputs before mutation; PR #2, 34 independent fixture cases recorded by C.
- Lock screen alone must not block cloud or authorized background work; physical UI still gated.
- Old F0 ZIP contains six entries and no project-commit.txt; verify project SHA from immutable GitHub artifact metadata, ZIP digest and internal APK digest. Pilot run 46229643875 exposed this.
- First terrain candidate shape IoU 0.8513–0.8606; not integrated. Normalize geometry and compare orientation; rerun 46229720611.
- ReactiveCircus action executes script lines in separate shells; use one bash script to retain variables and fail closed.

- Run 46229720611 succeeded: 12 tests, five actual PNGs, exact historical APK hash and Android emulator install/launch/relaunch. Independent artifact inspection: ZIP digest matched; shape IoU 0.9604–0.9709. Launch captures have Android immersive dialog, not approved goldens. Follow-up UI pilot 46230368238.
- B latest run bd0adc3e-d480-8326-a3cc-e57cb6b08677 stopped after 8.9 seconds without reading context or claiming; reduce mandatory startup reads via compact RUNPACK and batched fetch. Re-evaluate after 2–3 eligible cycles; no guaranteed runtime.
- Real CAS probe stale sibling rejected and independent ref accepted; two isolated probe branches, no live lease mutations.

- UI run 46230368238 failed because shortcut opened keyboard; corrected touch navigation in 46230893853. Menu and new-game screens visually inspected; world has welcome modal and research identical, reject research as semantic evidence. No automatic golden promotion.
- Device command timed out; C must verify connectivity before physical actions, continue cloud work when independent and eligible.
