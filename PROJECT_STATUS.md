# Global IPTV Hub — Project status

Updated: 2026-12-09

## Completed
- ChatGPT project and initial blueprint established (user confirmed).
- Public GitHub repository created; connector read/write verified.
- Candidate registry `config/sources.yml` v3: 52 distinct entry URLs, including playlists, metadata, EPG and discovery pages. All disabled pending validation. Some share upstream data.

## Next milestone
Run the newly committed manual Validate sources workflow and inspect its JSON artifact. Correct endpoint and parser failures before building the collector. Source-level success is not proof of playback.

## Agreed direction
- Broad discovery of public free-to-view sources; exclude restricted, encrypted or credentialed streams and require appropriate permission for publication.
- Normalize channel/feed identity and country/category/network metadata, keeping distinct language and regional feeds separate.
- Keep alternate stream URLs internally. Publish the best healthy compatible stream per channel/feed in each intentional group.
- Rank reliability over nominal resolution; measure video/audio availability, startup time, repeated success and actual resolution. No fixed numerical ranking weights approved yet.
- Retest failures and exclude unhealthy streams from publication. Retain the last known good output on pipeline-wide failure, with freshness reporting.
- GitHub Actions checks are not proof of playback in Türkiye; validate on LG webOS / SmartOne separately.
- No paid account credentials in the public repository; no always-on VPS required for playlist generation.

## Not yet implemented
Collector, stream probes, ranking, playlist generation, EPG merge and scheduled workflows.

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
