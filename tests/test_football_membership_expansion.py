import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from experimental_playlist import football_memberships, REVIEWED_FOOTBALL


class MembershipTests(unittest.TestCase):
    def test_cross_listing_keeps_history_and_original(self):
        key=next(k for k,n in REVIEWED_FOOTBALL.items() if n=="Bahrain Sports 1")
        row=("Test - Recheck","Bahrain Sports 1 ["+key[:8]+"]","https://example.org/live",key,False)
        flags=set()
        out=football_memberships([row],flags)
        self.assertEqual(out,[row,("Football",*row[1:])])
        self.assertEqual(flags,{key})
        self.assertEqual(football_memberships(out),out)
        self.assertEqual(len(football_memberships([(*row[:3],"other",False)])),1)
        self.assertEqual(len(football_memberships([(row[0],"Other",*row[2:])])),1)
