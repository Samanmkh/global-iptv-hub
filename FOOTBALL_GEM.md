# Football and GEM · 16 December 2026

## LG SS IPTV confirmation · 16 December 2026

The owner confirmed playback of TR Sport, TRT 1, Bahrain Sports 1 and 2, and Oman Sports TV. The five videos added in 68ab7f9f displayed and played correctly with forward and backward seeking. [Observations by URL hash](data/tv_observations.json) preserve earlier evidence. No playback duration was measured.

## Football and open films · 16 December 2026, 15:44 Istanbul

Commit 68ab7f9f added TR Sport (Italy) to Football and linked four existing streams there by exact name and URL hash. TRT 1 keeps its Turkish placement. Bahrain Sports 1, Bahrain Sports 2 and Oman Sports TV retain their recheck indicators. All five passed [three-segment sampling](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49798979036). Match coverage and sustained LG playback remain unconfirmed. The [GEM Series +](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49798057467) and [Drama +](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49798735113) attempts timed out. The original 18 GEM entries remain in Iran - All.

[Open films and attribution](OPEN_FILMS.md) covers three short films, Caminandes episode 3 and the Cosmos Laundromat pilot. All five passed [start and midpoint checks](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49798515316). They came from individual catalog review. None of the 90 newly discovered IDs in VOD #51 were among the 40 metadata checks. All 40 lacked an explicit year in the details response. The next refresh prioritizes recognized open license claims for up to 30 of 40 slots, reserving general discovery capacity. Only a valid item date agreeing with the index may fill a missing year for technical review. Publication still needs separate evidence.

[SS IPTV delivery](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49799436828) matched all 4,648 entries, including 41 Football memberships, four Open Movies and four Open Series entries. Check the next VOD refresh for year and license coverage.

[Project checks](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49799436856) passed 291 tests. [Monitor #32](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49799436865) archived zero new execution alerts. Older counts below are historical.

## GEM expansion · 16 December 2026 · LG playback confirmed

Refresh the current SS IPTV list and open **Iran - All**. Added GEM Drama, GEM River, GEM Rubix, GEM Series and GEM TV from the [public catalog](https://github.com/mahvareh-online/mahvareh-online/blob/ba9cfd8b6458c1eb7aa55260f7120d464a73ee17/web/darknama-alt.m3u). The group now has 67 rows including 18 GEM labels. The owner confirmed these five after the first 13. All 18 [delivered GEM entries](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49743775757) have [LG webOS / SS IPTV playback observations](data/tv_observations.json). Duration was not measured. No changes to the stable list or subscription settings.

[Short decode](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49743276249) at f683dbd found five different H.264/AAC samples. GEM Series had 432 lines and the other four had 540. [Multi-segment check](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49743525125) at f2aa878 used up to four segments per feed. All five decoded audio and video without reported errors, each with 398 distinct video frames. The Series Plus source timed out and the same-host Drama Plus check was skipped. Neither Plus label was added. The next Probe will rebuild generated coverage statistics. The earlier source review and offline snapshots below are historical.

## Independent monitoring and LG results · 16 December 2026

The owner confirmed playback of all 13 original GEM entries in Iran - All on LG SS IPTV. URL-level observations are in data/tv_observations.json. No additional feed passed the latest checks. The experimental lineup remains unchanged.

Both ChatGPT monitoring tasks were disabled after verification. Follow the [football guide](data/monitoring/football-guide.md), [monitor history](data/monitoring/independent-history.json) and [execution alerts](https://github.com/Samanmkh/global-iptv-hub/issues?q=is%3Aissue+IPTV+monitor). Earlier validation and subscription notes are historical.

[Automatic history](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49739990182) showed seven consecutive fixture-completion monitor runs. The :53 cron is a fallback. The [post-change archive](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49741666064) recorded 44 fixtures, 15 with listings and 3 with playlist candidates. Ten ESPN broadcast leads were captured independently of curated inputs. Unspecified means the provider gave no territory. Timezone Football was stale. Coverage is partial. The automated guide does not perform open-ended research or send Persian chat notifications. Probe schedule lag was flagged even though dispatch runs succeeded. Keep the scheduler token reminder.

GEM evidence: [Sport and USA](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49741190998), [Drama and Onyx](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49741562260), [River, Rubix, Series and TV](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49741748998), [CloudFront](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49741934509), [additional hosts](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49742180248). Host-level errors stop further checks on the affected origin. A successful workflow only means the diagnostic completed.

## GEM on LG · 16 December 2026, 10:01 Istanbul

Refresh the existing SS IPTV external playlist and open **Iran - All**. The experimental list now includes 13 public GEM entries from [FATV](https://fatv.live/fa/watch/gem-film-1ka06e2). No separate subscription or local import was used. Earlier availability notes and the offline snapshot predate this change.

[First test](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49677323525) and [recheck](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49739610748) decoded 720-line H.264 and AAC. The 3-second recheck produced 13 distinct video samples with SPS warnings. All entries carry the recheck flag in global-test.m3u. The owner confirmed LG playback for these 13 entries. Duration and channel identity were not independently measured. No stable promotion.

GEM Bollywood, GEM Classic, GEM Comedy, GEM Entertainment, GEM Film, GEM FIT, GEM Food, GEM Food 2, GEM Junior, GEM Kids, GEM Life, GEM Nature, GEM Pixel. Food 2 is a separate source label. GEM TV, Series, Drama and Sports remain open.

[Fixture guide](data/monitoring/football-guide.md) · [Channel targets](config/channel_expansion_targets.json) · [Screenshot inventory](data/sports_reference.json)

## Private GEM playlist · 16 December 2026

[Offline builder](tools/GEM-Local.html) · [Download HTML](https://github.com/Samanmkh/global-iptv-hub/raw/main/tools/GEM-Local.html)

Save the HTML and open it locally. Select an authorized external-player M3U export already supplied by the subscriber's provider. Select only desired GEM rows and save the private M3U. The optional Iran - All snapshot has 49 entries dated 16 December. It does not auto-refresh. The builder uses a 32-name allowlist, ignores non-HTTP and player-specific entries and keeps Plus feeds separate. It makes no remote requests. Never commit the generated M3U or send account data. It can contain credentials.

[SS IPTV instructions](https://ss-iptv.com/en/users/documents/how-to-upload-playlist) allow multiple external lists or one internal live list. Only use the editor if the provider permits it and you accept sharing the file with SS IPTV. Back up the internal list before replacing it. Existing external project URLs remain independent. Subscription expiry, player restrictions and temporary URLs can interrupt playback. No changes were made to the public playlist, Cloudflare, or the subscriber's TV.

[Public health check](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49675671393) saw the default nginx page for OneTV web, HTTP 404 at the official GEM live page and DNS failure for three alternative directory samples. No authenticated endpoints or broadcast media were requested. No free direct GEM URL was verified.

[Chrome check](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49676269495) verified both exports (54 combined, five selected) with synthetic data and no HTTP requests. [Project checks](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49676269157) passed. Real subscription and TV playback remain unverified.

## LG viewing checklist

Refresh the existing SS IPTV playlist. Open Football and check HT Spor and the Real Madrid variants for at least two minutes each. Record the suffix, start time, picture, sound and any freeze. The English variants share an origin. A club channel can carry archive and studio programmes. See the fixture guide for event evidence.

| Entry | ID suffix | Test result |
| --- | --- | --- |
| HT Spor | 7e516907 | Short H.264/AAC decode with diagnostic warning. Retain for LG recheck. |
| Real Madrid TV (Spanish) | fb98b6bf | Short audio and video decode |
| Real Madrid TV English (adaptive) | 40227f33 | Short decode of one rendition |
| Real Madrid TV English (720p) | d786c398 | Short decode at 720p |

[Decode test](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49671358427) · [Official HT Spor page](https://www.htspor.com/canli-yayin) · [Real Madrid TV](https://www.realmadrid.com/en-US/real-madrid-tv)

## Football folder

[SS IPTV delivery](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49671995634) matched 4,404 entries on main, including these 36 unique Football URLs. Six additional group memberships retain the original country entries. A dash means no recheck marker in this export. It is not proof of playback.

| Playlist label | Recheck |
| --- | --- |
| A Spor [60fd4b33] | — |
| Al Iraqia Sport [e696acb5] | — |
| beIN SPORTS XTRA (CDN alternate) [d317a538] | — |
| beIN SPORTS XTRA (English) [6cbb62ac] | — |
| beIN SPORTS XTRA (Fire TV) [44d8843a] | — |
| beIN SPORTS XTRA (Xumo) [57c5d75d] | — |
| beIN SPORTS XTRA Español (CDN) [6ae7fe14] | — |
| beIN SPORTS XTRA Español (Xumo) [7c79d681] | — |
| CBS Sports Golazo Network [28b86585] | Yes |
| FIFA+ [0fa16044] | Yes |
| FIFA+ [113002c9] | Yes |
| FIFA+ [42eec6f2] | Yes |
| FIFA+ [49fee1b3] | Yes |
| FIFA+ [4c910fe5] | Yes |
| FIFA+ [627b4e3b] | Yes |
| FIFA+ [76a7edc0] | Yes |
| FIFA+ [7d7615de] | Yes |
| FIFA+ [85765fc3] | Yes |
| FIFA+ [d692edd1] | Yes |
| FIFA+ (English FAST) [5cfdc2e4] | Yes |
| FIFA+ Women (Samsung UK) [fb260586] | Yes |
| Fubo Sports Network [1cc83336] | — |
| Fubo Sports Network [dfabbbce] | — |
| HT Spor [7e516907] | Yes |
| KTV Sport [a234138a] | — |
| Persiana Sports [cbb72772] | — |
| Real Madrid TV (Spanish) [fb98b6bf] | — |
| Real Madrid TV English (720p) [d786c398] | — |
| Real Madrid TV English (adaptive) [40227f33] | — |
| Sportitalia (main feed) [d0471037] | — |
| Sportitalia SoloCalcio [dcd29bc0] | — |
| Tivibu Spor [fc77027f] | — |
| TOP Barca [7723b302] | — |
| TRT Spor [4f46a19d] | — |
| TRT Spor (fixed variant) [e28ce300] | — |
| TRT Spor Yildiz [251a9b1c] | — |

## Screenshot priorities

The saved extraction has 34 explicit labels from a screen reporting 39 favorites. The later 21 group labels are navigation hints. Separate languages, regions and paid editions. No subscription links were imported.

| Family | Requested labels |
| --- | --- |
| Sky Sport | IT - SKY CALCIO 1 UHD, IT - SKY SPORT CALCIO UHD, Sky Sport+ 1, Sky Sport+ 2 |
| ESPN | LAT - MXC/  ESPN DEPORTES UHD, LAT - ESPN, LAT - ESPN 2, LAT - ESPN ARGENTINA, LAT - ESPN PREMIUM, LAT - ESPN UHD |
| SuperSport Albania | ALB - SUPER SPORT 1 UHD, ALB - SUPER SPORT 2 UHD, ALB - SUPER SPORT 3 UHD, ALB - SUPER SPORT 4 UHD, ALB - SUPER SPORT 5 UHD, ALB - SUPER SPORT 6 UHD |
| SuperSport | UK - SUPERSPORT 4 HD |
| beIN SPORTS | BEIN SPORTS 1 4k, BEIN SPORTS 2 4k, BEIN SPORTS 3 4k, BEIN SPORTS 4 4k, BEIN SPORTS 5 4k, BEIN SPORTS 6 4k, BEIN SPORTS 5 HEVC, UK - BEIN SPORTS 1 HD, UK - BEIN SPORT 1 EN HD, UK - BEIN SPORT 2 EN HD, UK - BEIN SPORT 3 EN HD, BEIN SPORTS 1 UHD |
| Astro Sports | UK - ASTRO SPORTS 1 HD, UK - ASTRO SPORTS 2 HD, UK - ASTRO SPORTS 3 HD |
| DAZN | IT - DAZN CHANNEL HD |
| Movistar Plus+ | ES - MOVISTAR PLUS+ HD |
| TNT Sports | Owner priority |

No new matching English beIN 1–3, Sky Calcio, SuperSport Albania, Astro, ESPN Premium, Movistar or TNT match feeds passed review. [beIN free offerings](https://www.bein.com/en/ufaq/does-bein-provide-free-channels/) are distinct from numbered subscriptions. [DAZN / FIFA+](https://www.dazn.com/en-GB/help/articles/36029102113053-fifa-on-dazn-everything-you-need-to-know), [UEFA Youth League](https://www.uefa.com/uefayouthleague/news/0253-0d0486752771-231f0dccf347-1000--where-to-watch-the-games/), [Tivibu Spor](https://www.tivibu.com.tr/kanallar/tivibu-spor), [Fubo Sports](https://www.fubosportsnetwork.com/) and [TOP Barça](https://penyes.fcbarcelona.com/en/news/4148791/barca-studios-launches-top-barca-new-fast-channel-available-on-content-platforms-worldwide) are research routes. Availability varies by event and territory.

[Manifest review](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49671078207) found access errors for Alkass, network failures for Abu Dhabi, and no confirmed media for several club and regional feeds. Dubai Sports and GEM Sport failed the later connection test. Premier Sports returned dynamic or cross-host variants. No permanent exclusions.

## GEM Group

[Official directory](https://www.gemgroup.tv/en/channels) · [Satellite information](https://www.gemgroup.tv/en/satellite-frequencies) · [Contact](https://www.gemgroup.tv/en/contact)

The [directory check](https://github.com/Samanmkh/global-iptv-hub/actions/runs/49670839791) identified 32 detail links. The official live link returned HTTP 404 from the runner. The Persian directory had 25 matching names, including 24 OneTV entries that failed static URL selection. Observed token parameters were not copied into the playlist. No passing direct GEM stream was found. The links below are channel information pages. Plus variants have independent identities. Ignore Australian 9Gem, unrelated GEM Shopping and other regions with similar names.

| Name | Candidate observation |
| --- | --- |
| [GEM 24B](https://www.gemgroup.tv/en/channel-details/gem-24b) | OneTV listing excluded |
| [GEM Arabia](https://www.gemgroup.tv/en/channel-details/gem-arabia) | No matching name in scanned Persian directory |
| [GEM AZ](https://www.gemgroup.tv/en/channel-details/gem-az) | No matching name in scanned Persian directory |
| [GEM Bollywood](https://www.gemgroup.tv/en/channel-details/gem-bollywood) | OneTV listing excluded |
| [GEM Classic](https://www.gemgroup.tv/en/channel-details/gem-classic) | OneTV listing excluded |
| [GEM Comedy](https://www.gemgroup.tv/en/channel-details/gem-comedy) | OneTV listing excluded |
| [GEM Documentary](https://www.gemgroup.tv/en/channel-details/gem-documentary) | No matching name in scanned Persian directory |
| [GEM Drama](https://www.gemgroup.tv/en/channel-details/gem-drama) | OneTV listing excluded |
| [GEM Drama +](https://www.gemgroup.tv/en/channel-details/gem-drama-plus) | OneTV listing excluded |
| [GEM Entertainment](https://www.gemgroup.tv/en/channel-details/gem-entertainment) | OneTV listing excluded |
| [GEM Film](https://www.gemgroup.tv/en/channel-details/gem-film) | OneTV listing excluded |
| [GEM Fit](https://www.gemgroup.tv/en/channel-details/gem-fit) | OneTV listing excluded |
| [GEM Food](https://www.gemgroup.tv/en/channel-details/gem-food) | OneTV listing excluded |
| [GEM Junior](https://www.gemgroup.tv/en/channel-details/gem-junior) | OneTV listing excluded |
| [GEM Kids](https://www.gemgroup.tv/en/channel-details/gem-kids) | OneTV listing excluded |
| [GEM Latino](https://www.gemgroup.tv/en/channel-details/gem-latino) | No matching name in scanned Persian directory |
| [GEM Life](https://www.gemgroup.tv/en/channel-details/gem-life) | OneTV listing excluded |
| [GEM Mifa](https://www.gemgroup.tv/en/channel-details/gem-mifa) | OneTV listing excluded |
| [GEM Mifa +](https://www.gemgroup.tv/en/channel-details/gem-mifa-plus) | OneTV listing excluded |
| [GEM Modern Economy](https://www.gemgroup.tv/en/channel-details/gem-modern-economy) | No matching name in scanned Persian directory |
| [GEM Nature](https://www.gemgroup.tv/en/channel-details/gem-nature) | OneTV listing excluded |
| [GEM Onyx](https://www.gemgroup.tv/en/channel-details/gem-onyx) | OneTV listing excluded |
| [GEM Pixel](https://www.gemgroup.tv/en/channel-details/gem-pixel) | Connection failed |
| [GEM River](https://www.gemgroup.tv/en/channel-details/gem-river) | OneTV listing excluded |
| [GEM River +](https://www.gemgroup.tv/en/channel-details/gem-river-plus) | OneTV listing excluded |
| [GEM Rubix](https://www.gemgroup.tv/en/channel-details/gem-rubix) | OneTV listing excluded |
| [GEM Rubix +](https://www.gemgroup.tv/en/channel-details/gem-rubix-plus) | OneTV listing excluded |
| [GEM Series](https://www.gemgroup.tv/en/channel-details/gem-series) | No matching name in scanned Persian directory |
| [GEM Series +](https://www.gemgroup.tv/en/channel-details/gem-series-plus) | OneTV listing excluded |
| [GEM Sport](https://www.gemgroup.tv/en/channel-details/gem-sport) | Connection failed |
| [GEM TV](https://www.gemgroup.tv/en/channel-details/gem-tv) | OneTV listing excluded |
| [GEM TV +](https://www.gemgroup.tv/en/channel-details/gem-tv-plus) | OneTV listing excluded |

Next check the generated [coverage reports](data/channel_target_snapshot.json) after a Probe rebuild. For independently confirmed public HLS sources, check access, identity, territorial restrictions, publication permission and device compatibility before inclusion.
