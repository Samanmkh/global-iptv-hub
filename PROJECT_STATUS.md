# Global IPTV Hub — Project status

Updated: 2026-12-09

## Completed
- ChatGPT project and initial blueprint established (user confirmed).
- Public GitHub repository created; connector read/write verified.
- Candidate registry `config/sources.yml` v3: 52 distinct entry URLs, including playlists, metadata, EPG and discovery pages. All disabled pending validation. Some share upstream data.

## Next milestone
Run Collect channels on main and inspect collection-summary artifact. Review identity resolution, counts, language coverage and source errors before extending collector.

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
