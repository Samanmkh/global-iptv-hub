"""Experimental direct-link playlist; user attestation, not independent rights audit."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from playlist_guard import atomic_write
from build_playlist import clean
from discovery_queue import public_candidate
from irib_channels import IRIB_GROUP, is_irib

ROOT=Path(__file__).resolve().parents[1]
GROUPS={"P0":"Test - Persian","P1":"Test - Sports","P2":"Test - English","P3":"Test - Other"}

COUNTRY_NAMES = {
  "AE": "United Arab Emirates",
  "AF": "Afghanistan",
  "AL": "Albania",
  "AM": "Armenia",
  "AO": "Angola",
  "AR": "Argentina",
  "AT": "Austria",
  "AU": "Australia",
  "AW": "Aruba",
  "AZ": "Azerbaijan",
  "BA": "Bosnia and Herzegovina",
  "BB": "Barbados",
  "BD": "Bangladesh",
  "BE": "Belgium",
  "BF": "Burkina Faso",
  "BG": "Bulgaria",
  "BH": "Bahrain",
  "BI": "Burundi",
  "BJ": "Benin",
  "BM": "Bermuda",
  "BN": "Brunei",
  "BO": "Bolivia",
  "BR": "Brazil",
  "BS": "Bahamas",
  "BT": "Bhutan",
  "BW": "Botswana",
  "BY": "Belarus",
  "BZ": "Belize",
  "CA": "Canada",
  "CD": "DR Congo",
  "CF": "Central African Republic",
  "CG": "Republic of the Congo",
  "CH": "Switzerland",
  "CI": "Cote d'Ivoire",
  "CL": "Chile",
  "CM": "Cameroon",
  "CN": "China",
  "CO": "Colombia",
  "CR": "Costa Rica",
  "CU": "Cuba",
  "CV": "Cape Verde",
  "CY": "Cyprus",
  "CZ": "Czechia",
  "DE": "Germany",
  "DJ": "Djibouti",
  "DK": "Denmark",
  "DO": "Dominican Republic",
  "DZ": "Algeria",
  "EC": "Ecuador",
  "EE": "Estonia",
  "EG": "Egypt",
  "EH": "Western Sahara",
  "ER": "Eritrea",
  "ES": "Spain",
  "ET": "Ethiopia",
  "FI": "Finland",
  "FJ": "Fiji",
  "FR": "France",
  "GA": "Gabon",
  "GB": "United Kingdom",
  "GD": "Grenada",
  "GE": "Georgia",
  "GH": "Ghana",
  "GM": "Gambia",
  "GN": "Guinea",
  "GQ": "Equatorial Guinea",
  "GR": "Greece",
  "GT": "Guatemala",
  "GU": "Guam",
  "GW": "Guinea-Bissau",
  "GY": "Guyana",
  "HK": "Hong Kong",
  "HN": "Honduras",
  "HR": "Croatia",
  "HT": "Haiti",
  "HU": "Hungary",
  "ID": "Indonesia",
  "IE": "Ireland",
  "IL": "Israel",
  "IN": "India",
  "IQ": "Iraq",
  "IR": "Iran",
  "IS": "Iceland",
  "IT": "Italy",
  "JM": "Jamaica",
  "JO": "Jordan",
  "JP": "Japan",
  "KE": "Kenya",
  "KG": "Kyrgyzstan",
  "KH": "Cambodia",
  "KI": "Kiribati",
  "KM": "Comoros",
  "KN": "Saint Kitts and Nevis",
  "KP": "North Korea",
  "KR": "South Korea",
  "KW": "Kuwait",
  "KZ": "Kazakhstan",
  "LA": "Laos",
  "LB": "Lebanon",
  "LC": "Saint Lucia",
  "LI": "Liechtenstein",
  "LK": "Sri Lanka",
  "LR": "Liberia",
  "LS": "Lesotho",
  "LT": "Lithuania",
  "LU": "Luxembourg",
  "LV": "Latvia",
  "LY": "Libya",
  "MA": "Morocco",
  "MC": "Monaco",
  "MD": "Moldova",
  "ME": "Montenegro",
  "MG": "Madagascar",
  "MK": "North Macedonia",
  "ML": "Mali",
  "MM": "Myanmar",
  "MN": "Mongolia",
  "MO": "Macao",
  "MR": "Mauritania",
  "MT": "Malta",
  "MU": "Mauritius",
  "MV": "Maldives",
  "MW": "Malawi",
  "MX": "Mexico",
  "MY": "Malaysia",
  "MZ": "Mozambique",
  "NA": "Namibia",
  "NE": "Niger",
  "NG": "Nigeria",
  "NI": "Nicaragua",
  "NL": "Netherlands",
  "NO": "Norway",
  "NP": "Nepal",
  "NZ": "New Zealand",
  "OM": "Oman",
  "PA": "Panama",
  "PE": "Peru",
  "PG": "Papua New Guinea",
  "PH": "Philippines",
  "PK": "Pakistan",
  "PL": "Poland",
  "PR": "Puerto Rico",
  "PS": "Palestine",
  "PT": "Portugal",
  "PY": "Paraguay",
  "QA": "Qatar",
  "RO": "Romania",
  "RS": "Serbia",
  "RU": "Russia",
  "RW": "Rwanda",
  "SA": "Saudi Arabia",
  "SD": "Sudan",
  "SE": "Sweden",
  "SG": "Singapore",
  "SI": "Slovenia",
  "SK": "Slovakia",
  "SL": "Sierra Leone",
  "SM": "San Marino",
  "SN": "Senegal",
  "SO": "Somalia",
  "SR": "Suriname",
  "SS": "South Sudan",
  "SV": "El Salvador",
  "SY": "Syria",
  "SZ": "Eswatini",
  "TD": "Chad",
  "TG": "Togo",
  "TH": "Thailand",
  "TJ": "Tajikistan",
  "TL": "Timor-Leste",
  "TM": "Turkmenistan",
  "TN": "Tunisia",
  "TO": "Tonga",
  "TR": "Turkey",
  "TT": "Trinidad and Tobago",
  "TW": "Taiwan",
  "TZ": "Tanzania",
  "UA": "Ukraine",
  "UG": "Uganda",
  "UK": "United Kingdom",
  "US": "United States",
  "UY": "Uruguay",
  "UZ": "Uzbekistan",
  "VA": "Vatican City",
  "VC": "Saint Vincent and the Grenadines",
  "VE": "Venezuela",
  "VG": "British Virgin Islands",
  "VI": "US Virgin Islands",
  "VN": "Vietnam",
  "VU": "Vanuatu",
  "WS": "Samoa",
  "XK": "Kosovo",
  "YE": "Yemen",
  "ZA": "South Africa",
  "ZM": "Zambia",
  "ZW": "Zimbabwe",
  "AD": "Andorra",
  "AG": "Antigua and Barbuda",
  "AI": "Anguilla",
  "AQ": "Antarctica",
  "AS": "American Samoa",
  "AX": "Aland Islands",
  "BL": "Saint Barthelemy",
  "BQ": "Caribbean Netherlands",
  "BV": "Bouvet Island",
  "CC": "Cocos Islands",
  "CK": "Cook Islands",
  "CW": "Curacao",
  "CX": "Christmas Island",
  "DM": "Dominica",
  "FK": "Falkland Islands",
  "FO": "Faroe Islands",
  "GF": "French Guiana",
  "GG": "Guernsey",
  "GI": "Gibraltar",
  "GL": "Greenland",
  "GP": "Guadeloupe",
  "GS": "South Georgia and South Sandwich Islands",
  "HM": "Heard and McDonald Islands",
  "IM": "Isle of Man",
  "IO": "British Indian Ocean Territory",
  "JE": "Jersey",
  "KY": "Cayman Islands",
  "MF": "Saint Martin",
  "MH": "Marshall Islands",
  "MP": "Northern Mariana Islands",
  "MQ": "Martinique",
  "MS": "Montserrat",
  "NC": "New Caledonia",
  "NF": "Norfolk Island",
  "NR": "Nauru",
  "NU": "Niue",
  "PF": "French Polynesia",
  "PM": "Saint Pierre and Miquelon",
  "PN": "Pitcairn Islands",
  "PW": "Palau",
  "RE": "Reunion",
  "SB": "Solomon Islands",
  "SC": "Seychelles",
  "SH": "Saint Helena",
  "SJ": "Svalbard and Jan Mayen",
  "ST": "Sao Tome and Principe",
  "SX": "Sint Maarten",
  "TC": "Turks and Caicos Islands",
  "TF": "French Southern Territories",
  "TK": "Tokelau",
  "TV": "Tuvalu",
  "UM": "US Minor Outlying Islands",
  "WF": "Wallis and Futuna",
  "YT": "Mayotte",
  "FM": "Micronesia",
  "UNKNOWN": "Unknown Country"
}

def country_name(code):
    code=str(code or "UNKNOWN").upper()
    return COUNTRY_NAMES.get(code, "Unknown Country ("+code+")")

def browsing_group(item, priority):
    if not item:
        return GROUPS.get(priority,"Test - Other")
    country=str(item.get("country") or "UNKNOWN").upper()
    persian=priority=="P0" or bool(set(item.get("languages") or []) & {"fas","pes"})
    from group_channels import TOPICS
    categories=set(item.get("categories") or [])
    if is_irib(item):
        return IRIB_GROUP
    if item.get("football_candidate") or "football" in categories:
        return "Football"
    if persian or country == "IR":
        if str(item.get("name") or "").strip().casefold() in {
            "arvan tv", "datis tv", "payam javan", "payam javan tv", "persiana travel",
        }:
            return "Iran - All"
        return "Iran - Other"
    prefix=country_name(country)
    for c in ("football","sports","news","movies","series","documentary","kids","music","entertainment","general"):
        if c in categories:
            return prefix+" - "+TOPICS[c]
    return prefix+" - General"

def review(rows, db, inventory, tv=None, stability=None, grouped=False, recheck_hashes=None):
    """Technical preview only. No publication permission or output writes."""
    tv=tv or {}
    stability=stability or {}
    seen=set()
    names={}
    metadata={}
    for item in inventory:
        cid=item.get("channel_id")
        if cid:
            for h in item.get("streams",{}):
                names[(cid,h)]=item.get("name") or cid
                metadata[(cid,h)]=item
    history={sid:h for sid,h in db.execute("SELECT s.id,s.url_hash FROM streams s JOIN checks c ON s.id=c.stream_id WHERE c.success=1 GROUP BY s.id,s.url_hash")}
    latest={}
    for sid,ok,result in db.execute("SELECT stream_id,success,result FROM checks ORDER BY checked_at,id"):
        latest[sid]=(bool(ok),json.loads(result))
    out=[]
    for row in rows:
        url=row["url"]
        h=hashlib.sha256(url.encode()).hexdigest()
        if h in seen or history.get(row["id"])!=h:
            continue
        if not public_candidate({"url":url},{"channel_id":row.get("channel_id")}):
            continue
        seen.add(h)
        cid=row.get("channel_id")
        ok,result=latest[row["id"]]
        group=GROUPS.get(row.get("priority"),"Test - Other") if cid else "Test - Unidentified"
        if grouped and cid:
            item=metadata.get((cid,h)) or {"channel_id":cid}
            group=browsing_group(item,row.get("priority"))
        if not ok or tv.get(h) in ("stalled","no_playback") or stability.get(h) is False:
            if group not in (IRIB_GROUP, "Iran - All", "Iran - Other", "Football"):
                group="Test - Recheck"
            elif recheck_hashes is not None:
                recheck_hashes.add(h)
        name=clean(names.get((cid,h)) or cid or "Unknown "+h[:10])
        name+=" ["+h[:8]+"]"
        out.append((group,name,url,h,ok))
    out.sort()
    return out,dict(ever_successful=len(history),included=len(out),latest_success=sum(r[4] for r in out),groups=dict(Counter(r[0] for r in out)),not_recovered=len(set(history.values())-seen))

def build(rows, db, inventory, authorized, tv=None, stability=None, grouped=False, recheck_hashes=None):
    output,report=review(rows,db,inventory,tv,stability,grouped,recheck_hashes)
    if authorized is not True:
        raise ValueError("Project owner authorization required")
    return output,report

# Keep the original country placements. Only cross-list exact reviewed labels.
FOOTBALL_LINKS = {
    ("Turkey - Sports", "Tivibu Spor"),
    ("Poland - Sports", "TOP Barca"),
    ("Iraq - Sports", "Al Iraqia Sport"),
    ("Kuwait - Sports", "KTV Sport"),
    ("United States - Sports", "Fubo Sports Network"),
}


# Preserve the original placement, including adverse history in Test - Recheck.
# Match the reviewed URL hash AND channel label wherever the source moves.
REVIEWED_FOOTBALL = {
    "566e28ac643b3f10e3cc26dc2cd674cf5d269eaf6c2373168a92e6780a39ccb5": "ge TV",
    "1f20bde3c6c30abc6157969bede82f71321a8d1840c842b51263c103b67f3f0a": "KTV Sport Plus",
    "2a1cdba3b9bdaba19ac2552465bb17241153a23a08950f7e80abb64136563d48": "TVR Sport",
    "3b163a60f83c9eedf91c0b2ebf784233fca326a1b366c29a0ce4c5073b66ef05": "TVR Sport",
    "c6cd888ceed6be566297408813d5fbe7b78486ad75c0bbc7ba4f7e2ff5b8a3ba": "ESPN",
    "8880022041ee03a5f6f7d17543c5e88c2dd9ca6424534c5389851ac1db5f5a9f": "ESPN 3",
    "4dd3439134154204356f938df8990228bd35f6dbb2e6753686e9009e68128c72": "ESPN 4",
    "43aa0398bbb7ac92fa0faaa1a9dba67a76268086ac93a3de87953628d925c05d": "ge TV",
    "6839b39a79da9c36794a83ce31f39c1dd09f2d9ecacfbf8ca3a29a6308f1e543": "Inter TV",
    "4b437a3f9873095ce6e20a20e8b70aa9d0aec227e05969ce8b111784c1d95e08": "Jordan Sport",
    "2757b44360a35916a6509ba9bd1d24c28d76d385e61598520cdb59157812fc13": "L'Equipe",
    "af3f76d347fea794ec2490c55767135c3e733a7036dc7ce98de34d0af1267851": "Sharjah Sports",
    "21a7974f76800aa9294b5f14002d263c4812fd873c76601a13861fbea3de9042": "Bahrain Sports 1",
    "2c634ea2e6e0c1b92e53ac880b55234b3e2fac77ad204535f71a113078b37663": "Bahrain Sports 2",
    "a473fc40570f020281b0ebf7e7f7fde5a2ed72e1634655e72a1a023b17a6f030": "Oman Sports TV",
    "2dfdb9c79c960858501e382884a0739527d38484c3f44b7d1086f4711dd22863": "TRT 1"
}


def football_memberships(rows, recheck_hashes=None):
    seen = {row[3] for row in rows if row[0] == "Football"}
    result = list(rows)
    for group, name, url, key, ok in rows:
        label = name.rsplit(" [", 1)[0]
        reviewed = REVIEWED_FOOTBALL.get(key) == label
        if ((group,label) in FOOTBALL_LINKS or reviewed) and key not in seen:
            if group == "Test - Recheck" and recheck_hashes is not None:
                recheck_hashes.add(key)
            result.append(("Football", name, url, key, ok))
            seen.add(key)
    return result


def render(rows, recheck_hashes=()):
    lines=["#EXTM3U"]
    for group,name,url,h,_ in sorted(rows, key=lambda row: (row[0], row[1].rsplit(" [", 1)[0].casefold(), row[3])):
        status = ' x-iptv-recheck="true"' if h in recheck_hashes else ""
        lines.extend([f'#EXTINF:-1 tvg-id="{h}" group-title="{group}"{status},{name}',url])
    return "\n".join(lines)+"\n"

def manual_group(stream):
    if is_irib(stream):
        return IRIB_GROUP
    if stream.get("football") is True:
        return "Football"
    name = stream["name"].strip()
    if name.startswith("TRT ") or name == "Kanal D":
        return "Turkey - General"
    if name in {"MBC 1", "MBC 4", "MBC Bollywood", "MBC Drama"}:
        return "Saudi Arabia - General"
    if name in {"BBC News Persian", "Iran International", "NewFlix"}:
        return "Iran - Other"
    return "Iran - All"


# These are test candidates only. No entry is added by this table.
# Public fixed relay URLs are exact matches, never arbitrary query strings.
GEM_RELAY_CANDIDATES = {
    "GEM Drama Plus": "https://still-mud-3642.nqanzvyuupxwcahtfq.workers.dev/?url=https://ca-rt.onetv.app/gemdramaplus/index-0.m3u8",
    "GEM Mifa": "https://wild-dawn-81ef.srmhoburfqyupzwxbu.workers.dev/?url=https://ca-rt.onetv.app/gemmifa/index-0.m3u8",
    "GEM Mifa Plus": "https://still-mud-3642.nqanzvyuupxwcahtfq.workers.dev/?url=https://ca-rt.onetv.app/gemmifaplus/index-0.m3u8",
    "GEM Onyx": "https://still-mud-3642.nqanzvyuupxwcahtfq.workers.dev/?url=https://ca-rt.onetv.app/gemonyx/index-0.m3u8",
    "GEM River Plus": "https://still-mud-3642.nqanzvyuupxwcahtfq.workers.dev/?url=https://ca-rt.onetv.app/gemriverplus/index-0.m3u8",
    "GEM Rubix Plus": "https://still-mud-3642.nqanzvyuupxwcahtfq.workers.dev/?url=https://ca-rt.onetv.app/gemrubixplus/index-0.m3u8",
    "GEM Series Plus": "https://still-mud-3642.nqanzvyuupxwcahtfq.workers.dev/?url=https://ca-rt.onetv.app/gemseriesplus/index-0.m3u8"
}


def reviewed_relay(stream):
    name=stream.get("name")
    return (name in GEM_RELAY_CANDIDATES
            and stream.get("url")==GEM_RELAY_CANDIDATES[name]
            and stream.get("manifest_check")=="public_media_playlist"
            and stream.get("short_check")=="decoded"
            and type(stream.get("check_run")) is int and stream["check_run"]>0
            and bool(stream.get("source")))


def manual_tv_rows(streams):
    result = {}
    for stream in streams:
        reviewed_media = bool(stream.get("source")) and stream.get("manifest_check") in {
            "public_media_playlist", "public_transport_stream",
        }
        if not reviewed_relay(stream) and not public_candidate(stream, {}, reviewed_media=reviewed_media):
            raise ValueError("Manual TV test requires a public HLS URL or a reviewed public media URL")
        url = stream["url"]
        key = hashlib.sha256(url.encode()).hexdigest()
        name = clean(stream["name"]) + " [" + key[:8] + "]"
        group = manual_group(stream)
        result[key] = (group, name, url, key, False)
    return result


def publish_test(rows,db):
    policy=json.loads((ROOT/"config/test_playlist_policy.json").read_text())
    inventory=json.loads((ROOT/"reports/channel_inventory.json").read_text())
    observations=json.loads((ROOT/"data/tv_observations.json").read_text())["observations"]
    tv={h:o["status"] for o in observations if o.get("identity_exact") for h in o.get("stream_hashes",[])}
    stability={h:bool(ok) for h,ok in db.execute("SELECT url_hash,success FROM stability_checks ORDER BY checked_at,id")}
    recheck_hashes = set()
    output,report=review(rows,db,inventory,tv,stability,grouped=True,recheck_hashes=recheck_hashes)
    report["technical_review_count"]=len(output)
    if policy.get("owner_authorized") is not True:
        # Finish technical processing even when publication is withheld.
        # Withdraw live output rather than retaining a previously approved playlist.
        for name in ("global-test.m3u","global-stable-test.m3u"):
            atomic_write(ROOT/name,"#EXTM3U\n")
        report.update(publication_withheld=True,included=0,stable_test_count=0,manual_tv_test_count=0,latest_success=0,groups={})
        (ROOT/"reports/test_playlist_summary.json").write_text(json.dumps(report,indent=2)+"\n")
        return
    report["publication_withheld"]=False
    stable=[r for r in output if r[4] and stability.get(r[3]) is True and tv.get(r[3]) not in ("stalled","no_playback")]
    atomic_write(ROOT/"global-stable-test.m3u",render(stable))
    report["stable_test_count"]=len(stable)
    manual_config = ROOT / "config/manual_tv_test.json"
    entries = json.loads(manual_config.read_text())["streams"]
    manual = manual_tv_rows(entries)
    recheck_hashes.update(hashlib.sha256(entry["url"].encode()).hexdigest()
                          for entry in entries if entry.get("short_check") == "decoded_with_warning")
    report["manual_tv_test_count"] = len(manual)
    output = [row for row in output if row[3] not in manual]
    atomic_write(ROOT/"global-test.m3u",render(football_memberships(output + list(manual.values()), recheck_hashes), recheck_hashes))
    report["rights_basis"]="Project owner attestation; not independently verified"
    report["path"]="global-test.m3u"
    (ROOT/"reports/test_playlist_summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"test_playlist":report}))
