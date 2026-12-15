"""Identify IRIB stations using reviewed channel IDs and exact names."""
import json
from pathlib import Path

from identity import normalize

IRIB_GROUP = "Iran - IRIB"
REGISTRY = json.loads(
    (Path(__file__).resolve().parents[1] / "config/irib_channels.json").read_text(encoding="utf-8")
)
CHANNEL_IDS = {key.casefold() for key in REGISTRY["channel_ids"]}
ALIASES = {
    normalize(name)
    for category in REGISTRY["channels"].values()
    for station in category
    for name in station
}
IRAN_ONLY = {normalize(name) for name in REGISTRY["iran_only_aliases"]}


def is_irib(channel):
    channel_id = str(channel.get("channel_id") or "").casefold()
    if channel_id in CHANNEL_IDS:
        return True
    country = str(channel.get("country") or "").upper()
    name = normalize(channel.get("name"))
    if name in IRAN_ONLY:
        return country == "IR"
    return name in ALIASES
