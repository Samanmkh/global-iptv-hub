import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from scheduling import plan

NOW=datetime(2026,12,9,16,tzinfo=timezone.utc)
def row(i,priority="P1",host=None):
    return dict(id=str(i),priority=priority,url="https://"+(host or f"host{i}.example.org")+"/live.m3u8")
def check(hours,success):
    return dict(checked_at=(NOW-timedelta(hours=hours)).isoformat(),success=success)

class SchedulingTests(unittest.TestCase):
    def test_rotation(self):
        rows=[row(i) for i in range(200)]
        first,_=plan(rows,{},100,NOW)
        h={r["id"]:check(1,True) for r in first}
        second,summary=plan(rows,h,100,NOW)
        self.assertEqual(len(second),100)
        self.assertFalse(set(h)&{r["id"] for r in second})
        self.assertEqual(summary["selected_new"],100)
    def test_retry_intervals(self):
        rows=[row(i) for i in range(4)]
        h={"0":check(23,True),"1":check(24,True),"2":check(47,False),"3":check(48,False)}
        batch,s=plan(rows,h,100,NOW)
        self.assertEqual({r["id"] for r in batch},{"1","3"})
        self.assertEqual(s["deferred"],2)
    def test_host_cap(self):
        batch,_=plan([row(i,host="same.example.org") for i in range(30)],{},100,NOW)
        self.assertEqual(len(batch),5)
    def test_lower_priority_reserve(self):
        rows=[row(i) for i in range(100)]+[row(i,"P3") for i in range(100,120)]
        batch,_=plan(rows,{},100,NOW)
        self.assertGreaterEqual(sum(r["priority"]=="P3" for r in batch),10)
    def test_retry_reserve(self):
        rows=[row(i) for i in range(150)]
        h={str(i):check(50,False) for i in range(50)}
        batch,s=plan(rows,h,100,NOW)
        self.assertEqual(len(batch),100)
        self.assertEqual(s["selected_retry"],20)
    def test_empty_due(self):
        batch,s=plan([row(1)],{"1":check(1,False)},100,NOW)
        self.assertEqual(batch,[])
        self.assertEqual(s["deferred"],1)

    def test_successful_recheck_reserve(self):
        rows=[row(i,"P0") for i in range(150)]
        h={str(i):check(25,True) for i in range(30)}
        h.update({str(i):check(50,False) for i in range(30,60)})
        batch,s=plan(rows,h,100,NOW)
        self.assertEqual(len(batch),100)
        self.assertGreaterEqual(s["selected_success_recheck"],20)
        self.assertEqual(s["selected_by_priority"]["P0"],100)
