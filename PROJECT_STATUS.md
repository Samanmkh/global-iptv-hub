# Global IPTV Hub — Project status

Updated: 2026-12-09

## Completed
- ChatGPT project and initial blueprint established (user confirmed).
- Public GitHub repository created; connector read/write verified.
- Candidate registry `config/sources.yml` v3: 52 distinct entry URLs, including playlists, metadata, EPG and discovery pages. All disabled pending validation. Some share upstream data.

## Next milestone
Review candidate publication eligibility and implement a persistent eligible-stream inventory with bounded playback probes. Improve football classification and feed identity tests; no access-control bypass or unapproved URL publication.

## Agreed direction
- Broad discovery of public free-to-view sources; exclude restricted, encrypted or credentialed streams and require appropriate permission for publication.
- Normalize channel/feed identity and country/category/network metadata, keeping distinct language and regional feeds separate.
- Keep alternate stream URLs internally. Publish the best healthy compatible stream per channel/feed in each intentional group.
- Rank reliability over nominal resolution; measure video/audio availability, startup time, repeated success and actual resolution. No fixed numerical ranking weights approved yet.
- Retest failures and exclude unhealthy streams from publication. Retain the last known good output on pipeline-wide failure, with freshness reporting.
- GitHub Actions checks are not proof of playback in Türkiye; validate on LG webOS / SmartOne separately.
- No paid account credentials in the public repository; no always-on VPS required for playlist generation.

## Not yet implemented
Persistent candidate inventory, stream probes, ranking, playlist generation, EPG merge and scheduled workflows.

## User priorities (2026-12-09)
- Persian and English audio worldwide are highest priority, including English-language channels in multilingual countries.
- Football: English commentary first, other languages next; never exclude countries by language alone.
- Actively discover local, regional and specialist channels in Australia, New Zealand, Canada, US, UK, Ireland and other English-speaking markets, including Africa, Caribbean, Asia and Oceania.
- Keep separate country, category and network groups, and English/Persian discovery views; availability and compatibility gates apply equally to every language.
- Registry v3 contains 52 candidate endpoints; 18 added in this round, including directories and official broadcaster pages. They are not all independent playlists or validated streams. All disabled pending endpoint and publication review.

## Source validation implementation
- `scripts/validate_sources.py` and `.github/workflows/validate_sources.yml` committed; execution and tests pending.
- Manual workflow uses read-only repository permissions and uploads `reports/source_validation.json` as an artifact. It does not publish playlists or enable sources.
- Checks all 52 candidate entries; reports format, status, entry count and timing. Discovery pages are not playlists. Counts are not unique channel counts or playback verification.
- Next user action: Actions > Validate sources > Run workflow (main). No VPS needed.

## First validation run — 2026-12-09
- Run 48276555792, conclusion success; Python execution approximately 7.4 seconds.
- Artifact 16270021442 downloaded and JSON inspected: 52 entries, 36 valid (24 M3U, 9 metadata, 2 EPG, 1 JSON discovery), 15 discovery pages, 1 HTTP error.
- M3U total 61,739 entries before deduplication; IPTV-org stream API 19,045 entries; channel metadata 32,069 records. These are not unique or verified playable channel counts.
- AussieTV returned HTTP 403; retain disabled, do not bypass access restriction.
- Australia/New Zealand M3U: 733 entries; US local M3U: 174 entries.
- All source publication permissions remain pending. No stream playback probes or scheduled updates yet.
- Runner reported deprecation warnings for Node 20 actions; review action versions before production.

## Collector prototype — 2026-12-09
- Added scripts/collect_channels.py and .github/workflows/collect_channels.yml; not executed or tested yet.
- Revalidates M3U and selected metadata/API documents; conservative identity matching using known channel/feed IDs, separate unresolved URL hashes, exact URL deduplication for aggregate reporting.
- Only aggregate diagnostics are exported. No raw candidate URLs or playable playlist published, no stream probes. Inventory currently in memory, not persistent. Logo matching, aliases, football-specific priority and full language inference remain pending.
- Next action: run Collect channels workflow manually on main; inspect artifact and logs. Existing source validation remains unchanged.

## First collection run — 2026-12-09
- Run 48277835876 completed successfully; artifact 16271145639 produced. Summary verified from job logs.
- 28 documents collected, zero document errors; 75,798 accepted stream entries, 4,986 additional entries skipped by URL filter. 22,437 distinct URL hashes; 53,361 repeated URL occurrences among accepted entries (70.4%).
- 17,139 candidate channel/feed keys: 11,634 resolved to known channel IDs, 5,505 unresolved URL-based keys. Not a unique channel or playable-stream count.
- Metadata language counts: English 3,005; Persian (fas) 187; P1 3,188, P2 365, P3 13,586. Language counts overlap and are not audio verification. Football-specific detection pending.
- Known country key counts: US 2,143; UK 275; CA 142; AU 52; NZ 12; IE 17; IR 130. Unresolved records have no country in this prototype.
- No stream URLs published, no playback tests, no persistent inventory yet. Next: conservative alias/feed matching, country/language enrichment, eligible persistent inventory and probe design.

## Collector v2 — 2026-12-09
- Added scripts/identity.py and tests/test_identity.py; updated collector and manual workflow. All four writes succeeded; execution pending.
- Exact unique alias matching with ambiguous names and multiple feeds left unresolved; source language/category hints and network prefixes; football keyword heuristic. These are not verified audio or definitive football classifications.
- Workflow runs five regression tests before collection and uploads channel_inventory.json (metadata and URL hashes only) alongside collection_summary.json. Artifact snapshot is not a durable playable stream database; raw URLs, eligibility review and history remain pending.
- Next action: manually run Collect channels on main; compare against v1 (11,634 resolved keys, 5,505 unresolved keys, 22,437 distinct URL hashes). No automatic schedule or playlist publication yet.

## Collection v2 run — 2026-12-09
- Run 48278521497 succeeded; all five identity regression tests passed. Artifact 16271027196 produced (metadata snapshot and summary); statistics verified from job logs, not individual artifact records.
- 75,798 accepted entries, 22,437 distinct URL hashes, 4,986 skipped entries, 28 documents, zero document errors.
- 16,106 candidate identity keys, 11,764 resolved, 4,342 unresolved (v1: 17,139 / 11,634 / 5,505). Reduction of 1,163 unresolved keys does not prove every alias is correct; exact_alias method used on 1,361 entry occurrences.
- English metadata 3,063; Persian fas 217; football keyword candidates 17, English-tagged 6. Football classification is incomplete; P2 changed from broad sports to football, so P2 counts are not comparable to v1.
- Country keys US 2159, UK 279, CA 151, IR 130, AU 58, NZ 14, IE 17, ZA 29, SG 39.
- Metadata snapshot is not a durable playable-stream database; no publication permissions approved, no playback probes or published streams yet. Next milestone is eligible stream inventory and probe pilot, with publication review and no restricted streams.

## Health pilot implementation — 2026-12-09
- Added scripts/probe_streams.py, config/approved_streams.json and .github/workflows/probe_streams.yml. Execution pending.
- Synthetic local AV fixture self-test; bounded FFprobe metadata and FFmpeg eight-second decoding; max 20 reviewed streams per manual run, prioritizing P1. SQLite history committed by workflow, subject to GitHub write permissions. No schedule or playlist publication.
- Approved list is empty: zero real streams currently eligible. First run only validates synthetic media and database persistence. Individual stream eligibility review still required; declared unencrypted status is not automated DRM detection. FPS is reported metadata; elapsed timing is not actual playback startup latency. Short decoding is not long-term stability or Turkish LG compatibility.
- Next action: run Probe streams on main and inspect synthetic test, health report, and database commit. Then review official public broadcaster candidates individually.

## First health pilot run — 2026-12-09
- Run 48279285976 completed successfully; synthetic fixture decoded 200 video frames and 375 audio frames, 320x180, 25 FPS, MPEG4/AAC; metadata 38 ms and total local probe 155 ms.
- Approved list empty; zero real streams tested or published. SQLite persistence step succeeded and created data/health.sqlite (commit short SHA 1a83040).
- Next: review official broadcaster stream candidates and populate evidence-based approved list; run a bounded real-stream pilot. Synthetic timings are not network playback latency. Node action deprecation warnings remain.

## Real-stream technical pilot — 2026-12-09
- Added config/pilot_streams.json with three public broadcaster endpoint candidates (France 24 English, NHK World Japan, VOA Persian). Updated probe engine to accept test_only entries separately from publication-approved entries; removed crypto protocol from network probe allowlist.
- Public viewing and candidate endpoint evidence are recorded, but live availability, encryption and regional accessibility have not been independently established. VOA official live page indicated unavailable at search time. No publication permission inferred; approved_streams.json remains unchanged.
- Next: manually run Probe streams on main, inspect technical results and database history. No real pilot run yet; no playlist publication.

## Health and ranking v2 — 2026-12-09
- Real pilot run 48281025760: France 24 English and VOA Persian succeeded at 1080p/25 FPS H264/AAC; NHK World received AV at 720p but decode_failed. History persisted (a507ef7). No publication.
- Added scripts/ranking.py and tests/test_ranking.py, updated scripts/probe_streams.py and manual workflow. Up to 20 streams per run with three parallel workers; oldest-first reserve of five slots; failed observations retained for later retry, not immediately retried. Changed URL under same ID rejected to preserve history integrity.
- Provisional score uses reliability with conservative prior, resolution, AV success and metadata response proxy; no TV compatibility or actual startup score until measured. Six-hour UTC observation buckets, 30-day window, latest failure requires retry, 48-hour freshness and five independent observations with >=80% success for healthy_candidate. No publication approval granted by scoring.
- Next: run Probe streams on main; inspect 12 unit tests, synthetic test, three real pilot results, ranking output and SQLite persistence. Changes committed but not yet executed. SmartOne support ticket pending; no changes to current TV subscription. ParsaTV and additional Persian discovery sources not yet added.

## Health and ranking v2 verification — 2026-12-09
- Run 48304631806 successful; all 12 regression tests and synthetic AV test passed. SQLite history persistence succeeded (8c08cb3).
- France24: score 87.99, 2/2 successful, 1080p25, metadata 811ms, total 2887ms. VOA Persian: 80.14, 2/2 successful, 1080p25, metadata 7873ms, total 13466ms. NHK World: 34.54, 0/2 successful, 720p29.97, AV decoded but decode_failed, metadata 5578ms, total 10083ms.
- France24 and VOA provisional; NHK retry_required. No healthy_candidate yet, no TV compatibility or actual startup measurements, no published streams. Two UTC observation buckets per stream, not proof of long-term stability.
- Next: expand discovery registry with verified ParsaTV and Persian source documentation; broaden technical pilot with suitable public broadcaster streams, then implement category grouping and playlist eligibility checks. SmartOne support response pending.

## Registry v4 and grouping preview — 2026-12-09
- Registry expanded from 52 to 55 entries: ParsaTV, mehrdad-dd/myiptv and Koms TV, as discovery references only. No raw streams imported from these references; their endpoint validation and discovery adapters remain pending.
- Technical-only pilot expanded from 3 to 6 endpoints: DW English, Al Jazeera English, TRT World added; actual availability, encryption and regional compatibility unverified. Existing health history preserved. Approved publication list remains separate and empty.
- Added scripts/group_channels.py and tests/test_groups.py; Collect channels workflow now generates group_summary.json and uploads it alongside existing reports. Three new grouping tests bring total expected tests to 15. Groups derive from candidate metadata, not verified broadcast audio or playable channels. No M3U emitted.
- Next user actions: manually run Collect channels and Probe streams on main; inspect logs and artifacts. Changes committed, not yet run. Source validation may be rerun separately. SmartOne support pending; no modifications to existing TV setup.

## Registry v4 grouping and health verification — 2026-12-09
- Collect channels run 48305535261 and Probe streams run 48305572534 both completed successfully. All 15 regression tests passed in both runs.
- Collection: 75,805 accepted entries, 22,437 distinct URL hashes, 11,764 resolved and 4,342 unresolved identities, 28 documents, zero document errors. English metadata 3,063, Persian 217. Group preview: 1,612 groups, 23,240 memberships; no M3U publication. Discovery references newly registered in v4 are not yet consumed by collector.
- Real probes: 4/6 successful. France24 score 88.27, 3/3 success, 1080p25; VOA Persian 82.28, 3/3, 1080p25; TRT World 80.88, 1/1, 1080p25; DW English 61.15, 1/1, 270p50; NHK 38.30, 0/3, 720p29.97 AV decoded but decode_failed; Al Jazeera 25.86, 0/1, metadata_failed. SQLite persisted in 8ff1cfb. No stream is yet a healthy_candidate under independent observation rules; none published.
- Next: improve probe diagnostics and quality selection, review alternate official public endpoints and discovery adapters, implement scalable test-only candidate queue distinct from publication approval, and build a minimal playlist generator with regression tests. Review overly granular groups. SmartOne support response pending.

## Queue matching and playlist preview — 2026-12-09
- Added scripts/build_probe_queue.py: matches existing reviewed pilot/approved URLs by hash to collected metadata and reports ambiguities; does not automatically enroll the 22,437 candidate URLs or drive probe scheduling yet.
- Added scripts/build_playlist.py: selects highest ranked approved healthy candidate per channel/feed, checks URL hash against health history, renders multiple intentional groups, does not generate an empty playlist or publish files. Approved list still empty; expected result no_eligible_streams.
- Added six tests in tests/test_playlist.py; expected total 21 tests. Updated Collect channels and Probe streams workflows to produce queue and playlist summaries. All commits succeeded; execution pending.
- Next: run both workflows on main, inspect queue coverage and regression results; expand reviewed technical candidate pool, improve discovery adapters and connect queue scheduling. No new streams added in this milestone, no increase to current 20-probe limit, no actual preview until eligible streams exist. Logo/EPG, scheduled operation, TV test and SmartOne support remain pending.

## Queue verification and persistent catalog — 2026-12-09
- Collect run 48306604458 and Probe run 48306632044 passed all 21 tests; queue 6 entries, 1 matched, 0 ambiguous; 4/6 successful probes; no eligible M3U streams. Health history commit 7b1ce95.
- Added scripts/catalog.py (9220cd98) and connected persistence to Collect channels (1f2efc2f). Collect run 48308176661 succeeded: 22,340 distinct URL hashes, 24,289 hash/identity associations, 1,612 groups, 23,228 memberships; 21 tests passed. Catalog persisted in commit 63bd41a. Prior snapshot had 22,437 hashes; cause of difference not yet investigated.
- Catalog stores hash-only candidate metadata and first/last seen timestamps, not playable URLs. Persistence verified for first run only; dedicated catalog regression tests and repeat-run persistence verification remain pending. Queue remains six reviewed pilot streams; automatic scheduling and broad technical testing not yet implemented. Discovery adapters for new sources pending. Avoid concurrent catalog and health pushes until shared serialization is implemented.

## Capacity reconciliation — 2026-12-09
- Capacity commits ee3335ae, 91eafb53, 1b5fad45: maximum 100 probes, five workers, manual limits 20/50/100, shared database-write concurrency. Not yet exercised. Blueprint v0.2 uploaded to ChatGPT Project by user. Actual queue remains six; no broad testing or public M3U yet.

## Runtime discovery queue integration — 2026-12-09
- Added discovery_queue.py, config/probe_rules.json, collection --probe-discovery mode and runtime consumption in Probe streams. Candidate URLs are kept in a job-local file, removed after loading, not included in uploaded reports. Exact channel/host/path rules with documented technical permission and unencrypted access required. Rules currently EMPTY; no expanded pool claimed. Existing six pilot entries retained. Added seven regression tests (28 expected) including catalog retention. Workflow test pending.
- Next: run Probe streams with limit 20 to verify integrated ingestion, tests, and health persistence; then review and populate broadcaster admission rules. ParsaTV adapters, 100 actual streams, redirect/private-network protections, per-host rate limits and public M3U remain pending. Do not publish discovered candidates.

## Runtime discovery integration verification — 2026-12-09
- Probe run 48313169513 succeeded: 28/28 unit tests, 28 source documents, zero source errors, 75,804 entries, 22,340 distinct hashes, 16,100 identity keys (11,764 resolved; 4,336 unresolved). Capacity 20, five workers. Runtime discovery admitted zero new candidates because rules are empty. Six tested; four succeeded. France24 5/5, VOA Persian 5/5, TRT 3/3, DW 3/3 (270p); NHK 0/5 and Al Jazeera 0/3. Independent observation counts remain insufficient; no eligible M3U. History commit 3ae060d.

## First automatic 100-stream technical batch — 2026-12-09
- Automatic public HLS candidate screening implemented in b000ef78, activated in 79ee7561, regression tests added in 07e526e7. No publication permission inferred from technical access.
- Probe run 48315370304 succeeded; 31/31 tests, 28 source documents, zero source errors, 22,437 hashes. 100 new candidates admitted; 106 eligible including six previous pilot streams. 100 new streams tested, 39 successful, 31 timeout, 15 metadata_failed, 10 missing_av_stream, 5 decode_failed. Success resolutions: 1080p 10, 720p 13, 576p 5, 480p 1, 360p 6, 240p 3, unknown 1. DB commit c018ef0. No approved M3U output.
- Batch selection currently truncates the discovered pool before health scheduling; next improvement must rotate through the larger candidate pool and avoid repeatedly testing the same first 100. Validate source provenance, safe network access and actual unencrypted playback; technical success is not publication approval. Preserve old observations and prioritize Persian/English/football without excluding other regions.

## History-aware queue rotation — 2026-12-09
- Added scripts/scheduling.py (26e40c96), removed premature discovery truncation (832e52a6, 328581f9), connected full runtime pool to history-aware scheduling (d12e6ec2), added six scheduling tests (b699f6fc); 37 tests expected.
- Scheduling defaults: successful observations due after 24h, unsuccessful after 48h, reserve up to 20% for due retries and 10% for unseen lower-priority candidates, fill remaining with unseen then due candidates. At most five probes per hostname per run. Existing history preserved. Full pool held in runtime only; no new URLs published. Same hostname cap is not a complete per-provider rate limiter or network security boundary.
- Next: run Probe streams limit 100 on main; verify 37 tests, full pool count, selected_new/selected_retry/deferred, no immediate repeats of previous 100, new success totals, and SQLite persistence. Changes committed but not yet exercised. Blueprint GitHub copy, additional source adapters, publication review and TV test remain pending.

## Rotation verified — 2026-12-09
- Run 48316873857 passed 37/37 tests. 28 documents, zero source errors, 22,437 hashes, 11,707 automatically screened candidates plus six pilots. Scheduler: 11,607 unseen before run, 106 deferred, zero due; selected 100 unseen and zero retries. 55 successful, 10 timeout, 20 metadata_failed, 12 missing_av_stream, 3 decode_failed. 11 Full HD and 11 HD successful. History now 206 tested IDs, 98 with at least one success; 11,507 currently unseen. DB commit a2d5780. No published playlist. Rotation verified for immediate consecutive runs, retry timings covered by unit tests only.

## Scheduled experimental pipeline — 2026-12-09
- Added compact URL-free progress reporting (43bf4f24), scheduled probe workflow every two hours at minute 17 UTC (84e3088b), restored network after probe and masked push authorization (fa21d29e), added progress regression test (b55b36d8); 38 tests expected, 37 previously verified.
- 100 probes per scheduled run, 12 nominal runs/day, 25-minute timeout, shared DB writer concurrency, seven-day artifacts. Checkout credentials not persisted. Partial private/reserved IPv4 and all IPv6 TCP blocking during playback only; ingestion and complete network/TLS/redirect isolation still pending. IPv6-only streams may fail. No published playlist. First scheduled or manual run of new pipeline must be verified; no dispatch tool exposed. No claim of successful automatic run yet.

## Primary and backup selection — 2026-12-09

- Primary/backup selection implemented in e7b5a2d6: approved healthy candidates only, channel/feed isolation, URL deduplication, ranked alternatives and URL-free selection report. Rebuilding selects next healthy alternative when primary fails; no instantaneous player failover. Four additional regression tests, 42 expected total; actual run not yet verified. No approved output yet.

## Last-known-good preview protection — 2026-12-09

- v0.6: atomic authorized preview snapshot in data/playlist_snapshot.json, retention on source errors or loss of >20% previous channel/feed identities, empty-output protection, stale flag, permission/URL revocation overrides retention. Commits 09a9d5bd, b616de64, d085eeba. Snapshot persisted by probe workflow; public repository history is not a revocation/erasure mechanism. Retention can preserve temporarily dead streams and must be reported as stale, not healthy. No deployed playlist or actual SmartOne refresh tested. Five additional tests, 47 expected; runtime verification pending.

## Metadata and browsing groups — 2026-12-09

- v0.7: Added conservative channel/feed logo candidate indexing, explicit approved logo/EPG mappings, M3U tvg-logo/tvg-id/x-tvg-url rendering, inventory metadata enrichment, Persian IR browsing groups alongside true country, expanded categories, automatic group and logo coverage reports. Commits 4f0e1b01, eaa4fc4b, 823f56bb, 70e235bf, 310ceb49, 21036bb3. Five additional tests; 52 expected, not yet verified. Metadata mappings empty; EPG XML acquisition, schedule validity, logo visual and permission review, and LG rendering remain pending. No published playlist. Logo counts represent candidates rather than verified images.

## Integrated v0.7 verification — 2026-12-09

- Integrated v0.7 manual run 48320701107 verified on 2026-12-09: 52/52 unit tests passed; synthetic AV decoding passed (200 video/375 audio frames); 28 source documents, zero source errors, 22,340 distinct URL hashes, 11,707 automatic candidates + six pilots. 100 unseen probes, 56 successful, 8 timeout, 17 metadata_failed, 11 missing_av_stream, 8 decode_failed; 9 FHD and 18 HD successful. Historical tested IDs 306, ever successful 154, 11,407 currently unseen. 1,809 groups, 23,684 memberships, 31,534 logo candidate keys (not verified logo matches). Progress and health persisted in 428f15f. Playlist selected zero; no snapshot or publication. Primary/backup, guard and EPG formatting verified with synthetic unit tests only; actual approved playlist and TV acceptance remain pending. Manual workflow verified; cron trigger itself not yet verified.

## EPG and logo coverage diagnostics — 2026-12-09

- v0.8: XMLTV coverage diagnostics for registered EPG endpoints, bounded fetch, exact canonical ID overlap, duplicate/invalid records, active and upcoming 48-hour schedule coverage. Integrated into probe workflow artifacts. Logo diagnostics now count exact feed and channel-level fallback matches against inventory. Commits 568361f5, abe68d2b, 41f7d15e, e2a8951f. Four additional tests, 56 expected; 52 previously verified. EPG timestamps without explicit numeric offsets and XML DOCTYPE declarations are conservatively rejected; real provider compatibility pending. No automatic publication approval, visual logo verification or actual guide mappings established. No playlist deployed. Next verify v0.8 workflow and inspect source coverage before populating approved mappings.

## v0.8 verification — 2026-12-09

- v0.8 verification: manual run 48323489441 passed 56/56 tests and synthetic AV. 28 documents, no source errors, 22,436 hashes, 11,713 eligible, 100 new probes, 66 successful (16 FHD, 17 HD), 6 timeout, 12 metadata_failed, 12 missing_av_stream, 4 decode_failed. History 406 tested, 220 ever successful, 11,307 unseen. 1,809 groups; 23,691 memberships. Logo coverage among 11,763 resolved keys: 176 exact feed, 11,312 channel fallback, 275 unmatched. XMLTV Persiana 79 channels, 55 exact matches, 1,564 valid/24 invalid programmes, zero fresh; TDTChannels 190 channels, zero exact matches, 12,061 valid programmes, 175 active/176 upcoming channels. No actual approved mappings or playlist. Health/progress commit f8fd771. Cron trigger not yet verified.

## EPG crosswalk proposals — 2026-12-09

- v0.9: EPG crosswalk proposals from unique canonical IDs or corroborated related M3U tvg-id, exact stream hash and normalized display-name agreement. Ambiguous feeds and conflicting evidence excluded. Freshness attached; proposals explicitly unapproved. Added epg_mapping_candidates.json workflow artifact. Commits 7341daef, b5270c25, fdc221ab, 53cdec2b. Five additional tests, 61 expected; 56 previously verified. Actual TDTChannels mapping yield and scheduled execution pending verification. No real metadata mappings approved or playlist published.

## v0.9 verification — 2026-12-09

- v0.9 verification: manual run 48325978983 passed 61/61 unit tests and synthetic AV playback. 28 documents, zero source errors, 22,339 distinct URL hashes, 11,713 eligible, 100 unseen probes, 60 successful (17 HD, 13 FHD, 1 UHD), 10 timeout, 21 metadata_failed, 5 missing_av_stream, 4 decode_failed. History 506 tested, 280 ever successful, 11,207 currently unseen. 1,809 groups and 23,679 memberships. Logo coverage unchanged: 176 exact feed and 11,312 fallback of 11,763 resolved keys. Persiana 55 proposed mappings, none fresh; TDTChannels eight corroborated mapping proposals, all fresh, previously zero exact ID matches. Proposals remain unapproved. Health/progress persisted in 457cd90. No eligible approved playlist or snapshot. Cron trigger not yet verified. Next prioritize a permitted nonempty pilot, end-to-end M3U validation and stable delivery before TV acceptance.

## Static M3U delivery staging — 2026-12-09

- v0.10: Static delivery staging via scripts/delivery.py, fixed filename reports/delivery/global.m3u, snapshot authorization/hash and nonempty EXTINF/group validation, atomic output, delivery_summary.json. Integrated workflow staging and artifacts in 7bd05e4c; delivery implementation 86aef373; four tests 17914407. 65 tests expected, 61 previously verified. No public hosting configured, approved stream registry remains empty, no nonempty real output or TV test yet. Public accessibility is technical evidence only, not automatic redistribution approval. Next verify delivery tests and assemble a permitted pilot before configuring stable hosting.

## v0.10 verification — 2026-12-09

- v0.10 verification: manual run 48329287359 passed 65/65 tests, including all four delivery tests and synthetic AV playback. 28 documents, zero source errors, 22,339 URL hashes, 11,713 eligible, 100 unseen probes, 65 successful (16 HD, 14 FHD), 18 metadata_failed, 8 timeout, 7 missing_av_stream, 2 decode_failed. History 606 tested, 345 ever successful, 11,107 unseen. Logo and EPG coverage unchanged. Delivery staging ran successfully but reported no_snapshot; no nonempty real M3U or public hosting. Progress persisted in 9f43c7a. Cron trigger remains unverified. Next step is a small authorized pilot with a stable delivery URL, then TV acceptance.

## Compatibility pilot — 2026-12-09

- v0.11 pilot: root global.m3u committed in 2573a201, containing two Mux public developer HLS test assets (source https://test-streams.mux.dev/), explicitly labelled TEST, including Big Buck Bunny VOD. Stable intended raw URL https://raw.githubusercontent.com/Samanmkh/global-iptv-hub/main/global.m3u. This is a manually staged compatibility pilot, separate from automated approved live snapshot; raw HTTP reachability, actual playback and SmartOne acceptance not yet verified. No automatic overwrite configured, no EPG or logos in pilot, no regular live channel catalogue released. Next TV acceptance then controlled automatic delivery integration.

## Automatic delivery synchronization — 2026-12-09

- v0.12: guarded synchronization of root global.m3u from validated snapshot, fixed test-only fallback config/test_pilot.m3u on missing/invalid snapshot, no rewrite if identical; integrated with probe workflow and git staging. Commits 3fa2ccfd, 55190666, d476bc0c, e3d1d86f. Two new tests, 67 expected (65 previously verified). Raw URL unchanged. Automatic sync not yet verified in GitHub Actions; actual live approved catalogue still empty. SmartOne support confirmed no export/API currently, license import requires original transaction ID; user no longer has activation email and requested recovery/manual linking. Existing subscription untouched. TV playback pending. No concurrent rebase implemented; push may fail if main changes during run, avoiding unsafe overwrite.

## v0.12 verification — 2026-12-09

- v0.12 verification: manual run 48333231822 passed 67/67 tests, including both publish synchronization tests. 28 documents, zero source errors, 22,408 URL hashes, 11,712 eligible, 100 new probes, 64 successful (16 HD, 11 FHD), 11 metadata_failed, 5 decode_failed, 9 timeout, 11 missing_av_stream. History 706 tested, 409 ever successful, 11,006 unseen. Delivery reported retain_test_pilot and no_snapshot; actual nonempty live publication not tested. Progress persisted in 8047fa0. SmartOne support subsequently declined manual linking without original transaction ID and confirmed playlists are not automatically transferred/restored. User confirmed multiple playlists can be added independently. Next collect Novin category/channel names from user screenshots as reference, without subscription credentials; compare against independent sources. Existing subscription untouched. TV playback and scheduled trigger remain unverified.

## Novin reference comparison — 2026-12-09

- v0.13: partial Novin reference from 25 user screenshots, 80 numbered category rows, lower bound 351 groups; Iran displayed 184 rows, sampled 98 including five separators and 93 stream labels. Uncertain transcription marked; duplicate category labels preserved; no credentials or URLs. Reference data/novin_reference.json commit 7cfe56bd. Name-level comparison scripts/compare_reference.py uses normalized names and quality suffix removal (preserves PLUS), distinct canonical IDs, stream hash intersection with historical successful checks; missing/ambiguous/uncertain separated, no feed/quality or publication inference. Integrated report novin_coverage.json, commits 5c919912, c4596fa5. Three new unit tests, 70 expected, 67 previously verified. Actual comparison results pending workflow run. Sample incomplete; not a full subscription inventory. No new live streams published.

## v0.13 verification — 2026-12-09

- v0.13 verification: manual run 48338518199 (#15) passed 70/70 unit tests, including all three Novin comparison tests. 28 documents, zero source errors, 22,440 URL hashes, 11,712 eligible, 100 new probes, 59 successful (16 HD, 12 FHD), 21 metadata_failed, 9 timeout, 8 missing_av_stream, 3 decode_failed. History 806 tested, 468 ever successful, 10,906 unseen. Novin sample comparison: 21 matched, 67 missing by current name normalization, 4 uncertain, 1 ambiguous; 3 matched labels with historical successful playback. Missing is not proof of absent channel; aliases and identity resolution need refinement. Delivery retained test pilot; no live snapshot. Progress persisted in 8768fad. TV acceptance and scheduled trigger still unverified. Next inspect row-level comparison and improve Persian aliases; prioritize Persian coverage and verified permitted live pilot rather than more generic synthetic infrastructure.

## Persian directory coverage and priority — 2026-12-09

- v0.14: registry v6 contains 78 entries including official GEM/Persiana references, ParsaTV, CaspianLive, Telewebion and independent Persian directories. Bounded HTML visible anchor/alt-label discovery on 20 selected directory records, exact normalized reference-name coverage only; no media/player extraction. Directory availability and JS-rendered content limitations remain to be tested. Inventory retains documented alternative channel names; reference matcher uses aliases, TV-number spacing, quality suffix normalization and country/language filtering against unrelated foreign names. Persian P0 precedes English P1; P2/P3 reserve retained, final merged language priority applied before candidate dedup; no audio-language verification implied. New reports web_directory_coverage.json and collection_summary.json included in artifacts. Four new tests, 74 expected; 70 previously verified. Commits 5833a590, 5eebe358, 0b5ea3db, c6ed56cf, 4506e265, efa4da85, 3921afbd, aa1fab7b. No live channels newly published; public test pilot remains. Next verify integrated run and inspect directory coverage, source errors and priority distribution. Actual playable source discovery, authorized live pilot, SmartOne acceptance and scheduled trigger remain pending.

## v0.14 verification — 2026-12-09

- v0.14 verification: manual run 48351787150 (#16) passed 74/74 tests, including four Persian coverage tests. Registry 78; 28 M3U/API documents ingested, zero document errors, 22,407 URL hashes. Directory discovery 20 attempted, 18 fetched successfully, 34 distinct normalized reference names matched in visible HTML; not playback evidence. Automatic candidates 11,705: P0 267, P1 3,908, P2 10, P3 7,520; six pilots, total eligible 11,711. 100 new probes, 52 successful (13 height 720, 18 height 1080, three height 1082), 35 decode_failed, 12 metadata_failed, one timeout. History 906 tested, 520 ever successful, 10,805 unseen. Novin name comparison after alias and language/country filtering: 19 matched, 70 missing, four uncertain, zero ambiguous; three matched labels with historical success. Counts are labels not unique channels. Logo coverage 176 exact feed and 11,308 fallback of 11,759 resolved keys. Delivery retained test pilot; no eligible approved live snapshot. Progress persisted in 2e0dc81. Next inspect per-source directory coverage and diagnose decode errors without relaxing playback criteria blindly; obtain permitted real live pilot. SmartOne acceptance and scheduled trigger remain unverified.

## Playback and directory diagnostics — 2026-12-09

- v0.15: inspected actual run 48351787150 artifact 16308819045. Persianity matched 30 normalized reference names; ParsaTV desktop/mobile 16 each (same names), Irani Live 4, Zende TV and Iran Live Media 3 each, Pardeh TV 2. CaspianLive HTTPError and Telewebion URLError; other zero matches do not prove absence. All 35 decode_failed records contained decoded video and audio frames; stderr and exit code were not stored so cause remains unknown. Added sanitized error classes, line counts and exit code without weakening strict success criteria (ecbef5aa); expanded visible HTML headings and image alt labels and HTTP diagnostics (879d51d0). Four new tests, 78 expected; 74 previously verified. No live stream additions or player extraction. Next verify diagnostics and directory coverage; actual live pilot, TV acceptance and scheduled trigger remain pending.

## Discovery-first architecture — 2026-12-09

- v0.15 verified: run 48353892882 (#17), 78/78 tests, 100 new probes, 54 successful, 29 decode_failed, 4 timeout, 2 missing_av_stream, 11 metadata_failed; cumulative 1,006 tested, 574 ever successful, 10,705 unseen. Directory 18/20 fetched, 40 distinct normalized reference names; 19 inventory matched, 4 with historical success. Diagnostics counted 39 other and 1 network class occurrences; examples of decode failures had exit code zero and decoded A/V, cause not established. No live snapshot; progress a5eb27a.
- v0.16 principle: maximize discovery and retain candidates independently of identity, quality, logo or EPG; Novin screenshot names are nonauthoritative comparison hints, not scope or ground truth. Unidentified public HLS candidates meeting existing access and network screening can enter test-only queue with null channel_id and stable URL hash ID; prefer resolved metadata when same URL occurs in both pools, without claiming verified identity. Reserve up to 10% fresh-probe capacity for unidentified candidates in addition to existing lower-priority and retry reserves, subject to host caps and availability. Report unidentified eligible/tested/successful counts; four new unit tests (82 expected; 78 verified). Commits e875e229, ea2f5c74, d1ed46e9, 36af621d, 806c20de. Identity recognition from actual video/audio, expanded source ingestion, and authorized live output remain unimplemented. No access-control circumvention; no unidentified streams automatically published. Next verify integrated run.

## v0.16 verification — 2026-12-09

- v0.16 verification: manual run 48355765444 (#18) passed 82/82 tests. 28 M3U/API documents, zero source errors, 22,407 URL hashes. Automatic candidate count rose from 11,705 to 14,506, including 2,801 unidentified, plus six pilots gives 14,512 eligible. Priorities P0 289, P1 3,908, P2 12, P3 10,297. 100 new probes, 59 successes, 11 decode_failed, 15 metadata_failed, 6 timeout, 9 missing_av_stream; 32 unidentified tested, 17 successful. Cumulative 1,106 tested and 633 ever successful, 13,406 unseen. Directory 18/20 accessible, 40 normalized reference names; Novin 19 matched, 70 missing, four uncertain, four matched labels with historical playback success. Progress persisted 68650c9. No live snapshot; public test pilot retained. Unknown identity admission verified; no actual logo/audio recognition yet. Next prioritize playable authorized pilot and identity evidence, not further manual probe-only iterations. Counts represent stream IDs, not distinct channels or sustained availability.

## Content evidence — 2026-12-09

- v0.17: retain up to 64 unique sampled SHA-256 decoded frame hashes each for video/audio per probe and declared audio language tags; no raw media retained. New content_evidence.py generates review-only candidate pairs from at least five shared exact video and audio hashes within 120 seconds of recorded check times, excluding highly common video hashes. Exact matching is sensitive to re-encoding, timing and sampling, cannot establish network identity; no automatic merging or speech-language recognition. Workflow includes content_evidence.json. Four new tests (86 expected, 82 verified). Commits e298d9a, c8558a9, c6fd534, 7f9448e. Existing public test playlist remains; no approved live streams added, no logo recognition yet. Next verify integrated run and review permitted live pilot candidates.

## v0.17 verification — 2026-12-09

- v0.17 verification: run 48357786880 (#19) passed 86/86 tests. 14,512 eligible, 100 new probes, 57 successful, 10 timeout, 12 missing_av_stream, 18 metadata_failed, 3 decode_failed. Cumulative 1,206 tested, 690 ever successful, 13,306 unseen. 20 unidentified tested, three successful (20 successes across runs #18 and #19). Both video/audio hashes captured for 60 results, 57 successful sampled streams in content report, 13 with declared audio language tags, one shared-content review pair; not proof of identical network or spoken language. Directory 18/20 accessible, 40 normalized reference names; 19 inventory matched, four with historical success. 28 source documents, zero errors, 22,407 URL hashes. Progress persisted 9902b8c; delivery retained test pilot, no approved live output. Next inspect content pair evidence, prioritize actual playable permitted live output and perceptual identity evidence; avoid repeated manual probe-only iterations. Logo recognition and speech detection remain unimplemented.

## Experimental TV playlist — 2026-12-09

- v0.18: project owner expressly attests redistribution permission for discovered streams (not independently verified), recorded in config/test_playlist_policy.json. Experimental global-test.m3u is generated from currently recovered, screened public HTTPS HLS direct links whose stream IDs and URL hashes match historical successful checks; no five-bucket stability requirement, no mandatory identity/logo/EPG or minimum resolution. Includes unknowns and alternate streams; deduplicates identical URL hashes, appends stable hash suffix to provisional names, groups latest failed checks separately as Test - Recheck. No credentials or access bypass; production global.m3u approval and stability rules unchanged. Test playlist generated after probe DB transaction; summary records recovered/missing counts, no raw addresses in report. Workflow stages separate test file. Six new tests (92 expected, 86 previously verified). Commits 4d55ba9, 1fbd28d, 23562ce, 530547a. First generation and SmartOne playback pending; 690 historical successes are not a guarantee of recovered addresses or current availability. No actual new test file exists yet.

## v0.18 verification — 2026-12-09

- v0.18 verification: run #20 (48366235291) failed before probes due to unittest module-name collision; renamed implementation to experimental_playlist.py, updated imports and removed old module (54b1dd2). Run #21 (48368433420) succeeded, 92/92 tests. 100 new probes, 56 successful, cumulative 1,306 tested and 746 ever successful, 14,513 eligible, 13,207 unseen, 22,408 URL hashes, 28 documents zero errors. First global-test.m3u persisted in 57a4d8a; fetched and verified 746 EXTINF entries: Persian 147, English 518, Football 7, Other 50, Unidentified 24; all latest successful, zero not recovered. Direct-link experimental output based on owner attestation, not independently verified. Production global.m3u unchanged. TV playback, identity, actual language and sustained stability unverified. Next add separate playlist to SmartOne without modifying Novin and sample playback.

## Sustained playback and television feedback — 2026-12-09

- v0.19: real SmartOne M3U import and sample playback verified by user: 20 sampled stream variants, 13 played, six stalled after seconds (Baran twice, IRIB TV1/2/3, iFilm), one no playback (21 Jump Street). Sample not representative; observation duration unmeasured. BBC Persian three variants played and quality increased after startup. TV observations stored data/tv_observations.json (773229e), exact URL hashes only where variants unambiguous. Baran and iFilm candidates share Telewebion infrastructure; causation not confirmed. New stability.py tests up to 12 recovered previously successful streams per run, four workers, host cap three, 120 seconds target media duration, 180 seconds wall timeout, requires successful FFmpeg completion and at least 118 seconds output media duration with no stderr errors. Separate stability_checks history and summary artifact. Exact TV failures prioritized, then TV successes, then other candidates; 24h cooldown. Existing broad test playlist moves exact TV failures or latest stability failures to Test - Recheck, retains bank/history. Separate global-stable-test.m3u includes latest short-success plus latest stability-success excluding exact observed TV failures. This is not a real-time stall detector, HLS segment continuity analyzer or SmartOne emulation; server-side media duration can advance faster than wall clock. Alternative Telewebion sources and explicit freeze detection remain pending. Six new tests (98 expected, 92 verified), commits 31eadf9, 4e76ce8, ffd4790, 593bbbd, f9ced24. First sustained run and stable file generation pending.

- Verified manual run #22 (48385901484): all steps succeeded, 98 tests passed, 100 short probes / 59 successful, cumulative 1406 tested / 805 ever successful, 14513 eligible. Sustained checks 12/12 passed server-side, including three exact TV failure hashes (inferred from 12 passes and nine stable subset entries; individual stability result artifact not inspected). Broad experimental playlist 805 entries, three Recheck. Stable test file fetched and verified nine entries, SHA 1c589d003d4169f60cd1ec1de7916cdc0e0f2af7. Server media-duration checks do not reproduce TV failures; real-time freeze/segment continuity diagnostics and client/geography differences require further investigation. No TV failure removed from bank.

## v0.20 — real-time playback diagnostics (2026-12-09)
- Implemented paced FFmpeg input (-re), wall-clock progress sampling, startup <=30 seconds, progress gaps <=12 seconds, minimum elapsed 117 seconds, 120 seconds target media duration. FFmpeg freezedetect at -60 dB / five seconds flags review, not automatic failure; static scenes can trigger flags. Separate method realtime_v2 allows prior v0.19 samples to be retested immediately. Per-hash diagnostic output logged. Four new unit tests added; execution pending. This is not SmartOne emulation or explicit HLS segment continuity analysis. Previous stable subset remains until next successful run; alternative sources and segment diagnostics pending.

## v0.21 — Sports priority and verified run 23 (2026-12-09)
- Manual run #23 (48391375343) succeeded: 102 tests, 100 short probes / 59 successful, cumulative 1506 tested / 864 ever successful, 14513 eligible. Realtime v2 sustained 11/12 passed; both Baran hashes and 21 Jump Street passed with no detected freezes despite TV failure. One hash 0239fbdd... timed out with no progress. Broad playlist 864 entries, four Recheck, stable subset nine. TV discrepancy unresolved.
- Owner priority now P0 Persian, P1 sports, P2 English, P3 other. Sports family recognition includes TNT Sports, Sky Sports, beIN SPORTS, Astro, SuperSport, ESPN, Fox Sports, Sportsnet, TSN, DAZN, Eurosport, Sport TV, Premier Sports, FIFA+, Sportitalia. Reserve up to 25% of fresh short probe budget for P1 when available subject to host caps and overall limit. Experimental primary group Test - Sports, production grouping metadata WORLD - Sports - network. Existing playlist remains until next successful run. New source coverage not yet verified; no claim of free access to subscription networks. Tests and compatibility of changed priority labels pending; source expansion and HLS continuity diagnostics pending.

### v0.21 completion before manual run
- Added data/sports_reference.json from owner screenshots (39 Favorites displayed, incomplete visible list, metadata only). Added sports naming variants and consistent enrich priority. Added scripts/sports_coverage.py, workflow report and three tests. Family-level metadata matching and historical short-success counts only; exact feed identity, rights, regional availability, quality and live event coverage not verified. No new stream sources added. Expected 105 tests, not yet run. Pending first v0.21 workflow and possible legacy test expectation updates.

### Verified run #24 — 2026-12-09 UTC
- Run 48395388371 completed successfully; 105 tests passed. 100 short probes, 45 successful, cumulative 1606 tested / 909 ever successful, 14513 eligible. Probe priorities P1 85, P2 10, P0 5. Sustained 7/12 passed, historical 25 tested; stable subset 16. Broad playlist 909 entries: Sports 106, English 545, Persian 151, Other 62, Unidentified 36, Recheck 9. Family metadata coverage: Sky 15 candidate hashes / 0 historical successes, ESPN 32/0, beIN 13/2, DAZN 17/0, TNT 6/0, Astro, both SuperSport regions and Movistar zero. Family matches not exact feed or rights verification. Zero successes does not imply all candidates tested. Sports source expansion remains pending.

## v0.22 — classification, balanced capacity and sports quality
- Corrected known news false positives (France24, TRT World, DW English, VOA Persian); reserved up to 25 fresh Persian and 25 fresh sports probes per 100 subject to candidate availability and host caps; remaining quotas and fill retained. Added sports quality summary from latest successful P1 short-probe measurements: resolution-height bands and declared FPS >=49, not sustained frame-rate measurement. Added official viewing page reference registry data/official_sports_sources.json; URLs and access conditions require live verification, no new direct M3U sources added. Three additional unit tests, expected 108, execution pending. HLS segment continuity, TV discrepancy and additional authorized direct-source expansion remain open.

### Verified run #25 — 2026-12-10 Türkiye time
- Run 48427331248 completed successfully; 108 tests passed. 100 short probes, 56 successful, cumulative 1706 tested / 965 ever successful, 14466 currently eligible (47 fewer than previous run; reason not established). Priorities P0 5, P1 80, P2 10, P3 5. Sustained 6/12 passed, historical 37 tested, stable subset 22. Broad playlist 965 entries: Sports 149, English 552, Persian 150, Other 62, Unidentified 37, Recheck 15. Sports quality 155 latest short-success samples: 40 >=1080 below2160, 35 >=720 below1080, 80 below720, 11 declared FPS >=49. beIN family five historical successes / 13 candidate hashes; other target families unchanged. No new direct source added. Persian reserve not filled; reason not established. Family identity and client playback remain unverified.

### Scope expansion — 2026-12-10
- Owner requested Movies and Series VOD in addition to Live TV, as in existing paid SmartOne playlist. Requirements recorded in data/vod_requirements.json. Separate catalog, movie metadata, season/episode organization, availability/duration/seek checks, authorized sources, and SmartOne delivery compatibility investigation planned. No VOD collector, sources or playable entries implemented yet. Live discovery v0.23 remains in progress.

### VOD research — 2026-12-10
- Registered 16 research references in data/vod_sources.json, including open media, catalog/API, official player and metadata sources. SmartOne official supported-tags documentation confirms tvg-type live/movie/serie, tvg-serie, tvg-season, serie-title, tvg-logo and tvg-tmdb. Device compatibility not tested. All ingestion disabled pending individual review. MyMoviz private integration deferred; no credentials stored. No VOD entries generated or direct media verified. Live v0.23 discovery remains pending integration.

### VOD discovery iteration — 2026-12-10
- Verified first manual VOD run 48437061646: four tests passed and persisted empty catalog (zero matches). Cause not independently established. Updated discover_vod.py to query four archival collections separately, latest page plus rotating backfill page, up to 800 metadata records per execution before deduplication. Source license claims retained, no automatic playback publication. Per-query result totals and partial failures reported; all-request failure preserves previous file. Four additional tests added, eight VOD tests expected, not yet executed. New direct sources, episode verification and media probes remain pending. Six-hour schedule configured but scheduled execution not yet verified.

### Verified VOD run #2 — 2026-12-10
- Run 48442396102 succeeded; eight VOD tests passed. All eight metadata requests succeeded. Persisted catalog contains 597 candidates: 199 each from feature films, classic TV, and animation collections. API reported 30705, 11019 and 16448 matching records respectively (58172 summed before cross-collection deduplication). Documentary collection query returned zero; cause not established. These are metadata records, not unique verified titles or playable media. Direct media selection, episode identification, item-specific review, playback validation, additional source integration and scheduled-run verification remain pending.

### VOD metadata and reviewed playback pilot — 2026-12-10
- Added bounded Internet Archive metadata inspection (20 records per run, seven-day recheck, MP4/MKV/WebM candidate file metadata only), three unit tests, and workflow integration. Added two reviewed open-content pilot entries: Big Buck Bunny and Caminandes episode 2; direct endpoint availability unverified. probe_vod.py checks duration, video metadata and five-second audio/video decode at beginning and midpoint, then atomically generates movies-test.m3u, series-test.m3u and vod-test.m3u from successful reviewed pilots only. Midpoint decoding is a proxy for seekability, not proof of TV seek behavior. Workflow now includes metadata and pilot steps; 11 VOD tests expected, first integrated execution pending. No live playlist change. Automatic archive candidate promotion, complete episode mapping, additional sources, last-good VOD publication guard and TV compatibility remain pending.

### VOD run #3 failure and dependency fix — 2026-12-10
- Manual run 48443101053: all 11 VOD unit tests passed; discovery reported 300 new / 897 total and metadata inspection 20/20 successful with video files. Job failed at command availability check for FFmpeg/FFprobe; playback and persistence skipped, so these new discovery results were not committed. Added conditional apt installation and version checks. Node.js deprecation was a warning, not the failure cause. Fix requires a new run; pilot playback and TV compatibility remain unverified.

### Verified VOD run #4 — 2026-12-10
- Run 48443409427 completed successfully, all 11 VOD tests passed, FFmpeg installation succeeded. Discovery 300 new / 897 total; 20/20 metadata inspections successful with video files. Pilot playback 0/2: Big Buck Bunny metadata_failed; Caminandes duration 146.126s, 1920x1080 VP8, start and midpoint decode checks failed. Generated VOD playlist has no playable entries. Exact media failure causes not established; sanitized diagnostic reporting and alternate reviewed pilot sources needed. Scheduled execution remains unverified.

### VOD pilot diagnostics and alternate endpoints — 2026-12-10
- Added sanitized FFmpeg error categories, frame counts at start/midpoint, audio codec reporting and missing-audio detection. Added two alternate open-film MP4 pilot endpoints on Google sample bucket; endpoint availability not yet verified. Four total pilot entries, including two versions of Big Buck Bunny. Last-good state retains exact previously successful approved IDs/URLs during failures and removes revoked entries; retained entries may be temporarily unavailable and are counted separately. No expiry or multi-file transactional publication yet. Three additional unit tests added (14 VOD expected); execution pending. Archive promotion, additional source integration and TV validation remain pending.

### VOD run #5 and diagnostic control — 2026-12-10
- Run 48444053042 succeeded: 14 tests, 300 new / 1197 total candidates, 19/20 metadata inspections successful, 40 inspected total, 39 with video files. Remote pilots 0/4; three metadata failures, Caminandes start/midpoint zero decoded frames (exit 0 and 8 respectively). Generic error labels did not establish root cause. Persisted 4618066.
- Commits 59eb5a1, eadc1a8, c7a99a0 add explicit rawvideo single-thread and PCM framehash output, crypto protocol support, fixed diagnostic signatures, two regression tests and local synthetic H.264/AAC MP4 control at start and midpoint. Expected 16 VOD tests; next manual run #6 required. Local control isolates local FFmpeg command from remote delivery but is not the entire Python probe or TV test. No new remote sources or confirmed playable VOD yet; Live TV unchanged.

### VOD run #6 and alternate pilot batch — 2026-12-10
Run 48445183889 succeeded: 16 tests passed, local MP4 audiovisual control passed at start/midpoint, 298 new / 1495 discovery records, 20/20 new metadata inspections, 58/60 records with video files. Remote 0/4: Blender 404, Google two 403, Caminandes midpoint 429 and initial failure unspecified. Persisted 5329cc5. Commits e76a03b and a6bf87c pause the four failed pilots (retain registry), add two explicitly labeled 30-second open movie clips and one full-film archive candidate, add two reviewed hostnames and three seconds spacing between pilot checks. No circumvention of access restrictions. New endpoints not verified, no playable VOD or series yet; redirect safety and persistent retry scheduling remain pending. Next manual VOD run #7; live unchanged.

### First successful remote VOD pilot — 2026-12-10
Run 48445755286 (#7) passed 16/16 VOD tests and local audiovisual control; 300 new / 1795 discovery records; 19/20 new metadata inspections successful, 80 inspected total, 77 with video files. All three remote pilots passed five-second start and midpoint audio/video decoding: 480p 30s clip, 1080p 30s clip (300 video frames per 5s), and 640x360 full film 596.48s (not 720p despite URL name). All H.264/AAC. Persisted f008564. Verified vod-test.m3u and movies-test.m3u each contain three entries, series-test.m3u empty. No TV compatibility or full-duration playback established. Next: separate SmartOne VOD import and seek test; expand reviewed public source coverage and episode pilots. No live changes.

### Unified TV playlist — 2026-12-10
Owner requests one TV URL for Live TV, Movies and Series. Existing global-test.m3u updated in aea1364: 965 live entries tagged tvg-type=live and three verified movie pilot entries; zero series. Both live and VOD workflows now invoke idempotent merge_vod.py under existing shared concurrency; separate VOD files are internal/debug outputs. Two new tests added, not yet executed in CI. TV refresh and category/seek behavior pending. Production and stable-only outputs unchanged.

### SmartOne Movies acceptance — 2026-12-10
Owner supplied television photo showing all three movie pilot entries and posters in the existing unified playlist, then confirmed all requested playback tests succeeded: 1080p picture/audio, approximately one minute of full-film playback, and seeking to about minute five with resumed playback. This confirms initial Movies interoperability on the owner's LG/SmartOne in Türkiye; not a full-duration or representative catalog test. Poster display was observed, but its retrieval mechanism was not established. Series acceptance remains pending (zero series entries at last verified output). Next: add an episode pilot, validate season/episode display and playback, expand accessible VOD source coverage, and verify unified workflow regression tests. Do not change the owner's existing playlist URL.

### Series pilot — 2026-12-10
Commit 3bd3235 registers Caminandes episodes 1 and 2 as season 1 of one series, using public Internet Archive MP4 candidate endpoints from indexed references. Endpoint availability, actual resolution, decoding and TV season grouping not yet verified. Existing three movie pilots retained. Next execute VOD workflow, verify merge regression tests and generated unified playlist, then test Series on SmartOne. No change to live source coverage or TV URL.

### Series pilot verification — 2026-12-10
Run 48556370555 (#8) succeeded: 18/18 VOD tests including merge regression tests, local audiovisual control passed, 299 new / 2094 discovery records, 20/20 new metadata inspections, 97/100 records with video files. Five of five remote pilots passed start and midpoint audio/video decoding; Caminandes S01E01 and S01E02 both 1920x1080 H.264/AAC, durations 90 and 146 seconds. Persisted 01e6717. Next refresh existing unified SmartOne playlist and verify series grouping, episode playback and seeking. Full-duration stability and live workflow merge execution not established.

### SmartOne Series acceptance — 2026-12-10
Owner confirmed all requested Series acceptance tests succeeded after refreshing the existing unified playlist: Series section appeared, Caminandes grouped as one series with both episodes in season 1, both episodes played, and seeking worked. Together with earlier Live TV sampling and Movies acceptance, this establishes initial interoperability of all three content types through one M3U URL on the owner's LG/SmartOne. It does not establish representative catalog-wide or sustained playback reliability. Latest verified unified output contained 1009 live entries, three movie pilot entries and two episodes. Next development priority: scalable public source discovery and ingestion, bounded media candidate selection and validation, metadata enrichment, deduplication, retry/freshness scheduling, and parallel live coverage and stability improvements. Preserve the existing unified TV URL. No new implementation or workflow run in this acceptance-only update.

### Scalable VOD technical review queue — 2026-12-10
Commits 65c1599, bd6381e, fb3032d add a bounded technical queue of up to 10 archival MP4 candidates per VOD run, restricted to recognized open-license metadata claims, with source provenance, URL hash identity, one selected file per item, and persistent latest technical results. Prefer higher declared resolution; size bounds 1 MB–4 GB; actual resolution and playback checked by existing probe. Retry cooldown 2 days after failure and 7 days after success; 3-second pacing. No automatic publication or automatic assertion of rights; series candidates excluded until episode mapping is available. Existing accepted pilots and unified TV URL unchanged. VOD workflow timeout increased to 40 minutes. Two new regression tests, 20 VOD tests expected; execution and queue yield pending. Remaining: additional source adapters, review/promotion mechanism, series identity, alternative variants, metadata enrichment, stronger safety and live coverage improvements.

### Verified VOD review queue run #9 — 2026-12-10
Run 48565177749 succeeded; 20/20 VOD tests, local control passed, 300 new / 2394 discovery records, 20/20 metadata inspections, 117/120 inspected records with video files. Existing five published pilots all passed. New technical queue selected eight candidates and all eight passed start/midpoint decoding; none published. Inspection of persisted review health shows all H.264/AAC, six files approximately 53–63 minutes long and two short files (284 and 81 seconds). A trailer-like identifier and a short educational candidate illustrate that technical success and source metadata do not prove movie identity, completeness or rights. Persisted 3f4bdfd. Next implement content-type/duration filters, item-specific review and promotion, episode mapping and additional sources; no live or TV playlist changes in this verification update.

### VOD classification and publication gate — 2026-12-10
Commits 302ed6c, 289f2c8, 5c96fe4, 1f41364 add classification of successful technical candidates (trailer/clip, short/episode review, feature-length candidate 40–300 minutes, long/collection review, codec review), explicit exact-file approval registry, seven-day freshness requirement, H.264/AAC requirement, URL hash verification and work-ID deduplication. Approved supplement is rendered after pilot generation and before unified playlist merge; existing five pilots remain. Approval registry initially empty; no new films published by this implementation alone. Dedup selects first eligible approved record in sorted hash order, not highest-quality version; duration heuristic does not prove completeness. Three regression tests added; 23 VOD tests expected, execution pending. Next verify run #10, inspect classification yield, review specific candidates and expand source/episode handling. Live TV unchanged.

### VOD run #12 and discovery yield improvements — 2026-12-10
Run 48581953887 verified 23 tests, five pilots passed, 3298 discovery records, 177/180 inspected records with video files. Review queue zero new; eight historical technical successes classified as six feature-length candidates, one trailer and one short/episode-review; zero promoted. Inspection found 164 metadata records without license_claim and only eight with recognized permissive/public-domain hints. Commits 0275841 and 215ee67 increase bounded metadata inspections from 20 to 40, prioritize source license hints for three quarters of slots while retaining general discovery capacity, and add two targeted archival queries (12 requests total). Added one priority regression test; 24 VOD tests expected. Query syntax/yield and integrated execution pending. No new publication approvals or live changes. Next run #13 if no intervening scheduled runs, inspect queue yield and review candidates individually.

### VOD run #13 and quality selection — 2026-12-10
Run 48582695790 succeeded: 24/24 tests, five published pilots passed, 3598 discovery records (+300), 40/40 metadata inspections, 217/220 records with video files, 10/10 new technical candidates passed (18 cumulative). Classification: nine feature-length candidates, eight short/episode review, one trailer; zero promoted. Four targeted search requests failed with missing response object (KeyError); underlying API reason not established. Commit 0d2a549 replaces wildcard URL queries with license-field existence queries and reports missing response explicitly; syntax/yield unverified. Commits c6e1111 and abda78d select highest measured height then width among eligible approved variants of same work, with regression test. Expected 25 VOD tests next run. Approval registry remains empty; no new public films, live or TV URL changes. Next validate targeted queries and review exact candidate identity and permission; expand episode and source coverage.
