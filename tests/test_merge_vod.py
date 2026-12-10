import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from merge_vod import merge

class MergeVODTests(unittest.TestCase):
    def test_merge_and_repeat(self):
        live='#EXTM3U\n#EXTINF:-1 group-title="News",News\nhttps://example.org/live.m3u8\n'
        vod='#EXTM3U\n#EXTINF:-1 tvg-type="movie",Film\nhttps://example.org/film.mp4\n#EXTINF:-1 tvg-type="serie",Episode\nhttps://example.org/episode.mp4\n'
        result=merge(live,vod)
        self.assertIn('tvg-type="live"',result)
        self.assertEqual(result.count("#EXTINF:"),3)
        self.assertEqual(merge(result,vod),result)
        self.assertEqual(merge(result,"#EXTM3U\n").count("#EXTINF:"),1)
    def test_bad_input(self):
        with self.assertRaises(ValueError):
            merge("#EXTM3U\n","#EXTM3U\n#EXTINF:-1,Broken\n")
