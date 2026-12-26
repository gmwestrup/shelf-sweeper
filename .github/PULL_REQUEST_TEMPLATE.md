## What this changes

## Checklist
- [ ] `python tests/test_smoke.py` passes
- [ ] If I changed `shelf_sweeper.pyw`, I made the same change in BOTH `windows/` and `docker/` (the smoke test checks they are identical)
- [ ] Parser fix? I added a case to `tests/test_regressions.py` for the layout that was wrong
- [ ] Nothing here breaks a rule in CONTRIBUTING.md (Copy never changes originals, Scan writes nothing, no network unless the lookup is on)
- [ ] No personal paths, IPs, user names or e-mail addresses in the diff
- [ ] Notes added under `## [Unreleased]` in CHANGELOG.md
