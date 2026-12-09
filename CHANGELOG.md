# Changelog

## 0.7 — 2026-12-09

- v0.7: Added conservative channel/feed logo candidate indexing, explicit approved logo/EPG mappings, M3U tvg-logo/tvg-id/x-tvg-url rendering, inventory metadata enrichment, Persian IR browsing groups alongside true country, expanded categories, automatic group and logo coverage reports. Commits 4f0e1b01, eaa4fc4b, 823f56bb, 70e235bf, 310ceb49, 21036bb3. Five additional tests; 52 expected, not yet verified. Metadata mappings empty; EPG XML acquisition, schedule validity, logo visual and permission review, and LG rendering remain pending. No published playlist. Logo counts represent candidates rather than verified images.

## 0.6 — 2026-12-09

- v0.6: atomic authorized preview snapshot in data/playlist_snapshot.json, retention on source errors or loss of >20% previous channel/feed identities, empty-output protection, stale flag, permission/URL revocation overrides retention. Commits 09a9d5bd, b616de64, d085eeba. Snapshot persisted by probe workflow; public repository history is not a revocation/erasure mechanism. Retention can preserve temporarily dead streams and must be reported as stale, not healthy. No deployed playlist or actual SmartOne refresh tested. Five additional tests, 47 expected; runtime verification pending.

## 0.5 — 2026-12-09

- Primary/backup selection implemented in e7b5a2d6: approved healthy candidates only, channel/feed isolation, URL deduplication, ranked alternatives and URL-free selection report. Rebuilding selects next healthy alternative when primary fails; no instantaneous player failover. Four additional regression tests, 42 expected total; actual run not yet verified. No approved output yet.

## 0.4 — 2026-12-09
- Schedule experimental probes every two hours, default 100; keep manual dispatch.
- Add persistent compact progress and GitHub summary, seven-day artifacts, partial playback egress guard and checkout credential hygiene.
- 38 tests expected; new scheduled pipeline not yet run. No production publication.

## 0.3 — 2026-12-09
- Automatic technical HLS screening, optional manual rules, runtime-only candidate URLs.
- Full candidate pool and persistent history-aware scheduling, 24/48h cooldowns, host cap and priority reserves.
- Verified runs 48315370304 and 48316873857: 200 new probes, 94 successful; 206 historical tested IDs and 98 ever successful. 37 tests passed.
- Canonical BLUEPRINT.md created; PROJECT_STATUS.md remains detailed evidence ledger. Publication and TV acceptance pending.

## 0.2 — historical project blueprint
- Source registry v4, identity/grouping/catalog, six-stream pilot, ranking and gated playlist builder. See PROJECT_STATUS.md for earlier milestones.
