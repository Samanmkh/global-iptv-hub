# Global IPTV Hub — CURRENT STATE

Updated: 2026-12-12 (Istanbul). Read this file FIRST at the start of every new project chat. GitHub is the durable source of truth; PROJECT_STATUS.md is the full historical log. This checkpoint describes the last documented state, not live telemetry.

## Continuity protocol
1. Read this file, then latest commits and relevant generated reports/config/code. Consult PROJECT_STATUS.md selectively for historical details. Do not load the entire history or raw SQLite into chat unnecessarily.
2. Distinguish implemented, committed, CI-tested, persisted, and device-verified changes. Never infer successful execution from a commit.
3. After each meaningful stage, update this file with the latest verified state, blockers, exact next action and evidence references; append historical details to PROJECT_STATUS.md. Keep this file concise, replacing stale facts rather than appending indefinitely.
4. Avoid unnecessary changes during workflow execution; preserve existing endpoints, schedules, and owner decisions unless explicitly agreed. Do not expose credentials or raw private data.

## Owner priorities
- Comprehensive Iranian/Persian live coverage P0 regardless of genre, country metadata even when language missing; Persian and English worldwide prioritized. Keep distinct regional/language feeds.
- Football: exact live fixture during match, English commentary first; other languages acceptable; football programming/replays outside match windows acceptable. Metadata is not proof of actual match or commentary.
- VOD: verified release years descending from current year (2026) to 2000 inclusive; unknown/conflicting/future/pre-2000 excluded. Recent films preference for non-Persian live movie/series only; never restrict Persian coverage by age.
- Optimize unique genuinely playable channels, not raw URL counts. Reliability, sustained playback, AV quality, startup, cadence, device compatibility; independent reviewed origins for backups, not merely distinct hosts.
- Use authorized public sources; no access-control bypass, restricted/encrypted/credentialed streams or unapproved publication. Preserve existing playlist URL.

## Last documented metrics (not newly verified)
Probe run 48985594706, 2026-12-12 14:28:52 UTC: 14,370 eligible, 3,794 historically tested, 2,121 ever successful, 10,589 unseen, 54/100 latest passes. Quality preview 2,064 feed identities, 936 with options, 65 with three host options. These are not unique playable channel counts or independent origins.
Latest target snapshot checked 14:50:43 UTC: OXIR 1 eligible/2 attempts; 4U 1/2; YourTime 2/4; Arax 1/2; AFRA 2/4; AVA 2/4 (3 inventory candidates); Cafe Film 1/2. Total 10 eligible across groups, 20 attempts, zero success, 8 latest decode_failed, 2 metadata_failed; no latest sustained tests. Not independently globally deduplicated.

## Current task — Persian target failure triage
Last technical commits 4417db71 (allowlisted failure classes, decoded AV, exit status and missing evidence in target report), 8f9fb81d (regression test), 4bf10aca (historical checkpoint). Existing acceptance requires both AV, zero exit and empty stderr; decode_failed does not prove no playback. Raw SQLite (~28 MB) was not independently queried; prior findings are from persisted SQL summary.
NEXT: inspect subsequent GitHub Actions run and confirm new regression test and report persistence; read data/channel_target_snapshot.json and compare failure evidence for each target group. Distinguish metadata, network, codec, corrupt data, timestamp, partial AV and unavailable evidence. Investigate recoverable technical issues and authorized alternatives; do not weaken acceptance or remove sources blindly. Record verification and next action here and in history.

## Other workstreams / open blockers
- Live probe and VOD workflows automated; owner schedule: probe even Istanbul hours at :23, VOD every six hours at 03/09/15/21 (verify current workflow/automation before relying). Persistence conflict mitigation uses bounded fetch/rebase/push, no force. Verify actual runs rather than assuming schedule.
- Football: independent cached event review, EPG proposals and historical health handoff implemented; reviewed schedule evidence, actual match-time playback and commentary verification pending. API-Football tomorrow request rejected by plan; supplemental current Istanbul day only. See config/football_discovery.json.
- Quality preview and reviewed origin selection implemented; approved registry and origin reviews were empty at last documented checkpoint. No final selection switch verified.
- VOD year-policy and modern non-Persian media scheduling implemented; verify latest CI/results, expand authorized modern sources. P0/P1 protected.
- LG 55QNED86T6A/webOS 26: IRIB freezes after 6–7s in SmartOne and SS IPTV, Android 9Xtream smooth on same network/project playlist (owner observation). Exact resolved URL and variants not confirmed. Other subscription has some compatible IRIB; no source identity verified. Preserve Android-compatible feeds; compare authorized alternatives and HLS/container/codec/timestamps, actual LG sustained test.
- SS IPTV Cloudflare CORS playlist loading confirmed by owner: https://global-iptv-player.cyrusdylman1.workers.dev/ssiptv.m3u ; deployed revision synchronization pending. Xtream paused: Android auth/catalog worked but playback failed; LG Smarters authorization failed. No relay/transcoding. Keep main playlist URL unchanged.
- Owner target priorities include OXIR, Arax, Datis, Royal and other Persian channels; target references are not playback approvals.

## Starting references
- PROJECT_STATUS.md (full chronological log; latest entries supersede older entries)
- data/channel_target_snapshot.json, scripts/channel_target_coverage.py, scripts/probe_streams.py, config/channel_expansion_targets.json
- config/football_discovery.json, config/origin_reviews.json, config/modern_media_references.json, config/approved_streams.json
- GitHub Actions run history and relevant generated progress reports.
