import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from playlist_metadata import logo_index,enrich_metadata,public_metadata_url
from group_channels import groups
from build_playlist import render

class MetadataTests(unittest.TestCase):
    def test_logo_candidates(self):
        index=logo_index([dict(channel="Example.us",feed="East",url="https://example.org/logo.png"),dict(channel="Example.us",feed="East",url="https://example.org/logo.png"),dict(channel="Example.us",feed="East",url="https://example.org/logo.png?token=secret")])
        self.assertEqual(index,{("Example.us","East"):["https://example.org/logo.png"]})
    def test_exact_mapping(self):
        row=dict(channel_id="Example.us",feed_id="East")
        mapping={("Example.us","West"):dict(approved=True,evidence="synthetic",logo_url="https://example.org/logo.png",epg_id="West",epg_url="https://example.org/guide.xml")}
        self.assertNotIn("epg_id",enrich_metadata(row,{}, {},mapping))
        mapping[("Example.us","East")]=dict(mapping[("Example.us","West")],epg_id="East")
        self.assertEqual(enrich_metadata(row,{}, {},mapping)["epg_id"],"East")
    def test_unapproved_mapping(self):
        row=dict(channel_id="Example.us")
        self.assertNotIn("logo_url",enrich_metadata(row,{}, {},{("Example.us",""):dict(logo_url="https://example.org/logo.png")}))
    def test_persian_browsing(self):
        row=dict(country="GB",languages=["fas"],categories=["movies"],network="Example")
        self.assertTrue({"GB - Movies","IR - Movies","FA - Movies","IR - Example Group"}.issubset(groups(row)))
        self.assertEqual(row["country"],"GB")
    def test_m3u_metadata(self):
        row=dict(id="a",channel_id="Example.us",name="Example",country="US",categories=["news"],url="https://example.org/live.m3u8",logo_url="https://example.org/logo.png",epg_id="Exact.ID",epg_url="https://example.org/guide.xml")
        output=render([row])
        self.assertIn('x-tvg-url="https://example.org/guide.xml"',output)
        self.assertIn('tvg-id="Exact.ID"',output)
        self.assertIn('tvg-logo="https://example.org/logo.png"',output)
