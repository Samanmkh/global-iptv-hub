# Changelog

## 0.18 verification — 2026-12-09

- v0.18 verification: run #20 (48366235291) failed before probes due to unittest module-name collision; renamed implementation to experimental_playlist.py, updated imports and removed old module (54b1dd2). Run #21 (48368433420) succeeded, 92/92 tests. 100 new probes, 56 successful, cumulative 1,306 tested and 746 ever successful, 14,513 eligible, 13,207 unseen, 22,408 URL hashes, 28 documents zero errors. First global-test.m3u persisted in 57a4d8a; fetched and verified 746 EXTINF entries: Persian 147, English 518, Football 7, Other 50, Unidentified 24; all latest successful, zero not recovered. Direct-link experimental output based on owner attestation, not independently verified. Production global.m3u unchanged. TV playback, identity, actual language and sustained stability unverified. Next add separate playlist to SmartOne without modifying Novin and sample playback.

## 0.18 — 2026-12-09

- v0.18: project owner expressly attests redistribution permission for discovered streams (not independently verified), recorded in config/test_playlist_policy.json. Experimental global-test.m3u is generated from currently recovered, screened public HTTPS HLS direct links whose stream IDs and URL hashes match historical successful checks; no five-bucket stability requirement, no mandatory identity/logo/EPG or minimum resolution. Includes unknowns and alternate streams; deduplicates identical URL hashes, appends stable hash suffix to provisional names, groups latest failed checks separately as Test - Recheck. No credentials or access bypass; production global.m3u approval and stability rules unchanged. Test playlist generated after probe DB transaction; summary records recovered/missing counts, no raw addresses in report. Workflow stages separate test file. Six new tests (92 expected, 86 previously verified). Commits 4d55ba9, 1fbd28d, 23562ce, 530547a. First generation and SmartOne playback pending; 690 historical successes are not a guarantee of recovered addresses or current availability. No actual new test file exists yet.

## 0.17 verification — 2026-12-09

- v0.17 verification: run 48357786880 (#19) passed 86/86 tests. 14,512 eligible, 100 new probes, 57 successful, 10 timeout, 12 missing_av_stream, 18 metadata_failed, 3 decode_failed. Cumulative 1,206 tested, 690 ever successful, 13,306 unseen. 20 unidentified tested, three successful (20 successes across runs #18 and #19). Both video/audio hashes captured for 60 results, 57 successful sampled streams in content report, 13 with declared audio language tags, one shared-content review pair; not proof of identical network or spoken language. Directory 18/20 accessible, 40 normalized reference names; 19 inventory matched, four with historical success. 28 source documents, zero errors, 22,407 URL hashes. Progress persisted 9902b8c; delivery retained test pilot, no approved live output. Next inspect content pair evidence, prioritize actual playable permitted live output and perceptual identity evidence; avoid repeated manual probe-only iterations. Logo recognition and speech detection remain unimplemented.

## 0.17 — 2026-12-09

- v0.17: retain up to 64 unique sampled SHA-256 decoded frame hashes each for video/audio per probe and declared audio language tags; no raw media retained. New content_evidence.py generates review-only candidate pairs from at least five shared exact video and audio hashes within 120 seconds of recorded check times, excluding highly common video hashes. Exact matching is sensitive to re-encoding, timing and sampling, cannot establish network identity; no automatic merging or speech-language recognition. Workflow includes content_evidence.json. Four new tests (86 expected, 82 verified). Commits e298d9a, c8558a9, c6fd534, 7f9448e. Existing public test playlist remains; no approved live streams added, no logo recognition yet. Next verify integrated run and review permitted live pilot candidates.

## 0.16 verification — 2026-12-09

- v0.16 verification: manual run 48355765444 (#18) passed 82/82 tests. 28 M3U/API documents, zero source errors, 22,407 URL hashes. Automatic candidate count rose from 11,705 to 14,506, including 2,801 unidentified, plus six pilots gives 14,512 eligible. Priorities P0 289, P1 3,908, P2 12, P3 10,297. 100 new probes, 59 successes, 11 decode_failed, 15 metadata_failed, 6 timeout, 9 missing_av_stream; 32 unidentified tested, 17 successful. Cumulative 1,106 tested and 633 ever successful, 13,406 unseen. Directory 18/20 accessible, 40 normalized reference names; Novin 19 matched, 70 missing, four uncertain, four matched labels with historical playback success. Progress persisted 68650c9. No live snapshot; public test pilot retained. Unknown identity admission verified; no actual logo/audio recognition yet. Next prioritize playable authorized pilot and identity evidence, not further manual probe-only iterations. Counts represent stream IDs, not distinct channels or sustained availability.

## 0.16 — 2026-12-09

- v0.15 verified: run 48353892882 (#17), 78/78 tests, 100 new probes, 54 successful, 29 decode_failed, 4 timeout, 2 missing_av_stream, 11 metadata_failed; cumulative 1,006 tested, 574 ever successful, 10,705 unseen. Directory 18/20 fetched, 40 distinct normalized reference names; 19 inventory matched, 4 with historical success. Diagnostics counted 39 other and 1 network class occurrences; examples of decode failures had exit code zero and decoded A/V, cause not established. No live snapshot; progress a5eb27a.
- v0.16 principle: maximize discovery and retain candidates independently of identity, quality, logo or EPG; Novin screenshot names are nonauthoritative comparison hints, not scope or ground truth. Unidentified public HLS candidates meeting existing access and network screening can enter test-only queue with null channel_id and stable URL hash ID; prefer resolved metadata when same URL occurs in both pools, without claiming verified identity. Reserve up to 10% fresh-probe capacity for unidentified candidates in addition to existing lower-priority and retry reserves, subject to host caps and availability. Report unidentified eligible/tested/successful counts; four new unit tests (82 expected; 78 verified). Commits e875e229, ea2f5c74, d1ed46e9, 36af621d, 806c20de. Identity recognition from actual video/audio, expanded source ingestion, and authorized live output remain unimplemented. No access-control circumvention; no unidentified streams automatically published. Next verify integrated run.

## 0.15 — 2026-12-09

- v0.15: inspected actual run 48351787150 artifact 16308819045. Persianity matched 30 normalized reference names; ParsaTV desktop/mobile 16 each (same names), Irani Live 4, Zende TV and Iran Live Media 3 each, Pardeh TV 2. CaspianLive HTTPError and Telewebion URLError; other zero matches do not prove absence. All 35 decode_failed records contained decoded video and audio frames; stderr and exit code were not stored so cause remains unknown. Added sanitized error classes, line counts and exit code without weakening strict success criteria (ecbef5aa); expanded visible HTML headings and image alt labels and HTTP diagnostics (879d51d0). Four new tests, 78 expected; 74 previously verified. No live stream additions or player extraction. Next verify diagnostics and directory coverage; actual live pilot, TV acceptance and scheduled trigger remain pending.

## 0.14 verification — 2026-12-09

- v0.14 verification: manual run 48351787150 (#16) passed 74/74 tests, including four Persian coverage tests. Registry 78; 28 M3U/API documents ingested, zero document errors, 22,407 URL hashes. Directory discovery 20 attempted, 18 fetched successfully, 34 distinct normalized reference names matched in visible HTML; not playback evidence. Automatic candidates 11,705: P0 267, P1 3,908, P2 10, P3 7,520; six pilots, total eligible 11,711. 100 new probes, 52 successful (13 height 720, 18 height 1080, three height 1082), 35 decode_failed, 12 metadata_failed, one timeout. History 906 tested, 520 ever successful, 10,805 unseen. Novin name comparison after alias and language/country filtering: 19 matched, 70 missing, four uncertain, zero ambiguous; three matched labels with historical success. Counts are labels not unique channels. Logo coverage 176 exact feed and 11,308 fallback of 11,759 resolved keys. Delivery retained test pilot; no eligible approved live snapshot. Progress persisted in 2e0dc81. Next inspect per-source directory coverage and diagnose decode errors without relaxing playback criteria blindly; obtain permitted real live pilot. SmartOne acceptance and scheduled trigger remain unverified.

## 0.14 — 2026-12-09

- v0.14: registry v6 contains 78 entries including official GEM/Persiana references, ParsaTV, CaspianLive, Telewebion and independent Persian directories. Bounded HTML visible anchor/alt-label discovery on 20 selected directory records, exact normalized reference-name coverage only; no media/player extraction. Directory availability and JS-rendered content limitations remain to be tested. Inventory retains documented alternative channel names; reference matcher uses aliases, TV-number spacing, quality suffix normalization and country/language filtering against unrelated foreign names. Persian P0 precedes English P1; P2/P3 reserve retained, final merged language priority applied before candidate dedup; no audio-language verification implied. New reports web_directory_coverage.json and collection_summary.json included in artifacts. Four new tests, 74 expected; 70 previously verified. Commits 5833a590, 5eebe358, 0b5ea3db, c6ed56cf, 4506e265, efa4da85, 3921afbd, aa1fab7b. No live channels newly published; public test pilot remains. Next verify integrated run and inspect directory coverage, source errors and priority distribution. Actual playable source discovery, authorized live pilot, SmartOne acceptance and scheduled trigger remain pending.

## 0.13 verification — 2026-12-09

- v0.13 verification: manual run 48338518199 (#15) passed 70/70 unit tests, including all three Novin comparison tests. 28 documents, zero source errors, 22,440 URL hashes, 11,712 eligible, 100 new probes, 59 successful (16 HD, 12 FHD), 21 metadata_failed, 9 timeout, 8 missing_av_stream, 3 decode_failed. History 806 tested, 468 ever successful, 10,906 unseen. Novin sample comparison: 21 matched, 67 missing by current name normalization, 4 uncertain, 1 ambiguous; 3 matched labels with historical successful playback. Missing is not proof of absent channel; aliases and identity resolution need refinement. Delivery retained test pilot; no live snapshot. Progress persisted in 8768fad. TV acceptance and scheduled trigger still unverified. Next inspect row-level comparison and improve Persian aliases; prioritize Persian coverage and verified permitted live pilot rather than more generic synthetic infrastructure.

## 0.13 — 2026-12-09

- v0.13: partial Novin reference from 25 user screenshots, 80 numbered category rows, lower bound 351 groups; Iran displayed 184 rows, sampled 98 including five separators and 93 stream labels. Uncertain transcription marked; duplicate category labels preserved; no credentials or URLs. Reference data/novin_reference.json commit 7cfe56bd. Name-level comparison scripts/compare_reference.py uses normalized names and quality suffix removal (preserves PLUS), distinct canonical IDs, stream hash intersection with historical successful checks; missing/ambiguous/uncertain separated, no feed/quality or publication inference. Integrated report novin_coverage.json, commits 5c919912, c4596fa5. Three new unit tests, 70 expected, 67 previously verified. Actual comparison results pending workflow run. Sample incomplete; not a full subscription inventory. No new live streams published.

## 0.12 verification — 2026-12-09

- v0.12 verification: manual run 48333231822 passed 67/67 tests, including both publish synchronization tests. 28 documents, zero source errors, 22,408 URL hashes, 11,712 eligible, 100 new probes, 64 successful (16 HD, 11 FHD), 11 metadata_failed, 5 decode_failed, 9 timeout, 11 missing_av_stream. History 706 tested, 409 ever successful, 11,006 unseen. Delivery reported retain_test_pilot and no_snapshot; actual nonempty live publication not tested. Progress persisted in 8047fa0. SmartOne support subsequently declined manual linking without original transaction ID and confirmed playlists are not automatically transferred/restored. User confirmed multiple playlists can be added independently. Next collect Novin category/channel names from user screenshots as reference, without subscription credentials; compare against independent sources. Existing subscription untouched. TV playback and scheduled trigger remain unverified.

## 0.12 — 2026-12-09

- v0.12: guarded synchronization of root global.m3u from validated snapshot, fixed test-only fallback config/test_pilot.m3u on missing/invalid snapshot, no rewrite if identical; integrated with probe workflow and git staging. Commits 3fa2ccfd, 55190666, d476bc0c, e3d1d86f. Two new tests, 67 expected (65 previously verified). Raw URL unchanged. Automatic sync not yet verified in GitHub Actions; actual live approved catalogue still empty. SmartOne support confirmed no export/API currently, license import requires original transaction ID; user no longer has activation email and requested recovery/manual linking. Existing subscription untouched. TV playback pending. No concurrent rebase implemented; push may fail if main changes during run, avoiding unsafe overwrite.

## 0.11 pilot — 2026-12-09

- v0.11 pilot: root global.m3u committed in 2573a201, containing two Mux public developer HLS test assets (source https://test-streams.mux.dev/), explicitly labelled TEST, including Big Buck Bunny VOD. Stable intended raw URL https://raw.githubusercontent.com/Samanmkh/global-iptv-hub/main/global.m3u. This is a manually staged compatibility pilot, separate from automated approved live snapshot; raw HTTP reachability, actual playback and SmartOne acceptance not yet verified. No automatic overwrite configured, no EPG or logos in pilot, no regular live channel catalogue released. Next TV acceptance then controlled automatic delivery integration.

## 0.10 verification — 2026-12-09

- v0.10 verification: manual run 48329287359 passed 65/65 tests, including all four delivery tests and synthetic AV playback. 28 documents, zero source errors, 22,339 URL hashes, 11,713 eligible, 100 unseen probes, 65 successful (16 HD, 14 FHD), 18 metadata_failed, 8 timeout, 7 missing_av_stream, 2 decode_failed. History 606 tested, 345 ever successful, 11,107 unseen. Logo and EPG coverage unchanged. Delivery staging ran successfully but reported no_snapshot; no nonempty real M3U or public hosting. Progress persisted in 9f43c7a. Cron trigger remains unverified. Next step is a small authorized pilot with a stable delivery URL, then TV acceptance.

## 0.10 — 2026-12-09

- v0.10: Static delivery staging via scripts/delivery.py, fixed filename reports/delivery/global.m3u, snapshot authorization/hash and nonempty EXTINF/group validation, atomic output, delivery_summary.json. Integrated workflow staging and artifacts in 7bd05e4c; delivery implementation 86aef373; four tests 17914407. 65 tests expected, 61 previously verified. No public hosting configured, approved stream registry remains empty, no nonempty real output or TV test yet. Public accessibility is technical evidence only, not automatic redistribution approval. Next verify delivery tests and assemble a permitted pilot before configuring stable hosting.

## 0.9 verification — 2026-12-09

- v0.9 verification: manual run 48325978983 passed 61/61 unit tests and synthetic AV playback. 28 documents, zero source errors, 22,339 distinct URL hashes, 11,713 eligible, 100 unseen probes, 60 successful (17 HD, 13 FHD, 1 UHD), 10 timeout, 21 metadata_failed, 5 missing_av_stream, 4 decode_failed. History 506 tested, 280 ever successful, 11,207 currently unseen. 1,809 groups and 23,679 memberships. Logo coverage unchanged: 176 exact feed and 11,312 fallback of 11,763 resolved keys. Persiana 55 proposed mappings, none fresh; TDTChannels eight corroborated mapping proposals, all fresh, previously zero exact ID matches. Proposals remain unapproved. Health/progress persisted in 457cd90. No eligible approved playlist or snapshot. Cron trigger not yet verified. Next prioritize a permitted nonempty pilot, end-to-end M3U validation and stable delivery before TV acceptance.

## 0.9 — 2026-12-09

- v0.9: EPG crosswalk proposals from unique canonical IDs or corroborated related M3U tvg-id, exact stream hash and normalized display-name agreement. Ambiguous feeds and conflicting evidence excluded. Freshness attached; proposals explicitly unapproved. Added epg_mapping_candidates.json workflow artifact. Commits 7341daef, b5270c25, fdc221ab, 53cdec2b. Five additional tests, 61 expected; 56 previously verified. Actual TDTChannels mapping yield and scheduled execution pending verification. No real metadata mappings approved or playlist published.

## 0.8 verification — 2026-12-09

- v0.8 verification: manual run 48323489441 passed 56/56 tests and synthetic AV. 28 documents, no source errors, 22,436 hashes, 11,713 eligible, 100 new probes, 66 successful (16 FHD, 17 HD), 6 timeout, 12 metadata_failed, 12 missing_av_stream, 4 decode_failed. History 406 tested, 220 ever successful, 11,307 unseen. 1,809 groups; 23,691 memberships. Logo coverage among 11,763 resolved keys: 176 exact feed, 11,312 channel fallback, 275 unmatched. XMLTV Persiana 79 channels, 55 exact matches, 1,564 valid/24 invalid programmes, zero fresh; TDTChannels 190 channels, zero exact matches, 12,061 valid programmes, 175 active/176 upcoming channels. No actual approved mappings or playlist. Health/progress commit f8fd771. Cron trigger not yet verified.

## 0.8 — 2026-12-09

- v0.8: XMLTV coverage diagnostics for registered EPG endpoints, bounded fetch, exact canonical ID overlap, duplicate/invalid records, active and upcoming 48-hour schedule coverage. Integrated into probe workflow artifacts. Logo diagnostics now count exact feed and channel-level fallback matches against inventory. Commits 568361f5, abe68d2b, 41f7d15e, e2a8951f. Four additional tests, 56 expected; 52 previously verified. EPG timestamps without explicit numeric offsets and XML DOCTYPE declarations are conservatively rejected; real provider compatibility pending. No automatic publication approval, visual logo verification or actual guide mappings established. No playlist deployed. Next verify v0.8 workflow and inspect source coverage before populating approved mappings.

## 0.7 verification — 2026-12-09

- Integrated v0.7 manual run 48320701107 verified on 2026-12-09: 52/52 unit tests passed; synthetic AV decoding passed (200 video/375 audio frames); 28 source documents, zero source errors, 22,340 distinct URL hashes, 11,707 automatic candidates + six pilots. 100 unseen probes, 56 successful, 8 timeout, 17 metadata_failed, 11 missing_av_stream, 8 decode_failed; 9 FHD and 18 HD successful. Historical tested IDs 306, ever successful 154, 11,407 currently unseen. 1,809 groups, 23,684 memberships, 31,534 logo candidate keys (not verified logo matches). Progress and health persisted in 428f15f. Playlist selected zero; no snapshot or publication. Primary/backup, guard and EPG formatting verified with synthetic unit tests only; actual approved playlist and TV acceptance remain pending. Manual workflow verified; cron trigger itself not yet verified.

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
