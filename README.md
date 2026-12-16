# Global IPTV Hub

Refresh the current SS IPTV list to see TR Sport, four Football shortcuts and [five additional open films and episodes with credits](OPEN_FILMS.md). See [current playback and test status](CURRENT_STATE.md).

The [automation status](CURRENT_STATE.md) includes recovery schedules, conflict handling and [football source freshness](data/monitoring/football-guide.md).

## GEM expansion · 16 December 2026 · LG playback confirmed

Refresh the current SS IPTV list and open **Iran - All**. Added GEM Drama, GEM River, GEM Rubix, GEM Series and GEM TV from the [public catalog](https://github.com/mahvareh-online/mahvareh-online/blob/ba9cfd8b6458c1eb7aa55260f7120d464a73ee17/web/darknama-alt.m3u). The group now has 67 rows including 18 GEM labels. The owner confirmed these five after the first 13. All 18 [delivered GEM entries](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49743775757) have [LG webOS / SS IPTV playback observations](data/tv_observations.json). Duration was not measured. No changes to the stable list or subscription settings.

## Independent monitoring and LG results · 16 December 2026

The owner confirmed playback of all 13 original GEM entries in Iran - All on LG SS IPTV. URL-level observations are in data/tv_observations.json. No additional feed passed the latest checks. The experimental lineup remains unchanged.

Both ChatGPT monitoring tasks were disabled after verification. Follow the [football guide](data/monitoring/football-guide.md), [monitor history](data/monitoring/independent-history.json) and [execution alerts](https://github.com/Samanmkh/global-iptv-hub/issues?q=is%3Aissue+IPTV+monitor). Earlier validation and subscription notes are historical.

## GEM on LG · 16 December 2026, 10:01 Istanbul

Refresh the existing SS IPTV external playlist and open **Iran - All**. The experimental list now includes 13 public GEM entries from [FATV](https://fatv.live/fa/watch/gem-film-1ka06e2). No separate subscription or local import was used. Earlier availability notes and the offline snapshot predate this change.

See [GEM test evidence](FOOTBALL_GEM.md) for playback warnings and remaining gaps.

Experimental Live TV and VOD playlists for LG webOS and other IPTV clients. GitHub Actions checks streams and refreshes the catalog. Playback depends on the player, device and region.

## Project guide

Start with [Current state](CURRENT_STATE.md) for the latest verified results and next checks. See [Blueprint](BLUEPRINT.md) for design decisions, [Project status](PROJECT_STATUS.md) for the implementation history and [Changelog](CHANGELOG.md) for changes.

## Football

[Offline private GEM builder instructions](FOOTBALL_GEM.md#private-gem-playlist--16-december-2026). Keep exported files private.

[Football entries, GEM directory and test results](FOOTBALL_GEM.md)

[Fixture guide with Istanbul times, TV sources and playlist candidates](data/monitoring/football-guide.md). Check the snapshot timestamp and provisional labels before viewing.

## Playlist access

- [Combined test playlist](https://raw.githubusercontent.com/Samanmkh/global-iptv-hub/main/global-test.m3u)
- [Stable test subset](https://raw.githubusercontent.com/Samanmkh/global-iptv-hub/main/global-stable-test.m3u)
- [SS IPTV delivery endpoint](https://global-iptv-player.cyrusdylman1.workers.dev/ssiptv.m3u) — all 4,404 entries matched main in the [16 December delivery audit](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49671995634).

## Monitoring

As of 16 December 2026, the [independent monitor](https://github.com/Samanmkh/global-iptv-hub/actions/workflows/independent-iptv-monitoring.yml) has completed three fallback runs and opened alerts. [Persistent history](data/monitoring/independent-history.json) includes the [first automatic archive commit](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49662798679) from a code push and the [verified fixture-triggered write](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49666038953). [Project checks](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49669789299) passed 273 tests and synthetic playback. Inline review and archiving succeeded. API-Football is disabled. ESPN and TheSportsDB provide experimental supplemental fixture data. Keep both existing ChatGPT monitors active during validation. Review [Actions](https://github.com/Samanmkh/global-iptv-hub/actions) and [issues](https://github.com/Samanmkh/global-iptv-hub/issues) for current results.
