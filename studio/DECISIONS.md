# V5 decisions
- Keep M1 and current menu work, main untouched by V5 migration.
- Use independent branch-local leases for planning, art, engineering preparation and F0 QA; retain serialized canonical integration and C-only merge.
- Prefer public standard GitHub runner emulator to phone for preliminary tests; physical G5 remains mandatory.
- Use exact immutable artifact for baseline instead of another full build; read-only token; no extra inference or paid resources.
- Capture candidate goldens and never silently accept visual changes; separate tool-test success from product acceptance.
