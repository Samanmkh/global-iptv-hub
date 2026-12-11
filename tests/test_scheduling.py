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

    def test_priority_inventory_and_host_block(self):
        rows=[row(i,"P0",host="same.example.org") for i in range(8)]
        rows.append(row(9,"P0"))
        rows.append(row(10,"P1"))
        h={"9":check(1,True),"10":check(50,False)}
        batch,s=plan(rows,h,100,NOW)
        self.assertEqual(s["inventory_by_priority"]["P0"],dict(eligible=9,unseen=8,due=0,deferred=1,selected=5,host_blocked=3))
        self.assertEqual(s["inventory_by_priority"]["P1"]["due"],1)

    def test_persian_retry_when_discovery_exhausted(self):
        rows=[row(i,"P0") for i in range(40)]+[row(i,"P1") for i in range(40,180)]
        h={str(i):check(25,True) for i in range(10)}
        h.update({str(i):check(50,False) for i in range(10,40)})
        batch,s=plan(rows,h,100,NOW)
        self.assertEqual(len(batch),100)
        self.assertEqual(s["selected_by_priority"]["P0"],30)
        self.assertEqual(s["selected_success_recheck"],10)
        self.assertEqual(s["inventory_by_priority"]["P0"]["unseen"],0)

    def test_previously_working_recovery(self):
        rows=[row(i,"P0") for i in range(4)]
        h={"0":dict(check(5,False),successes=1),"1":dict(check(6,False),successes=1),"2":dict(check(6,False),successes=0),"3":dict(check(48,False),successes=0)}
        batch,_=plan(rows,h,100,NOW)
        self.assertEqual({r["id"] for r in batch},{"1","3"})

    def test_core_priority(self):
        rows=[row(i,"P0") for i in range(100)]
        rows[-1]["channel_id"]="IRIBTV3.ir"
        batch,_=plan(rows,{},20,NOW)
        self.assertEqual(batch[0]["id"],"99")

    def test_sports_retry_when_discovery_exhausted(self):
        rows=[row(i,"P1") for i in range(40)]+[row(i,"P2") for i in range(40,180)]
        h={str(i):check(50,False) for i in range(40)}
        batch,summary=plan(rows,h,100,NOW)
        self.assertEqual(summary["selected_by_priority"]["P1"],20)
        self.assertEqual(len(batch),100)

    def test_lend_exhausted_reserves(self):
        rows=[row(i,"P0" if i<40 else "P1" if i<80 else "P2") for i in range(180)]
        h={str(i):check(50,False) for i in range(80)}
        h.update({str(i):check(25,True) for i in range(20)})
        batch,s=plan(rows,h,100,NOW)
        self.assertEqual(len(batch),100)
        self.assertEqual(s["selected_success_recheck"],20)
        self.assertEqual(s["selected_new"],60)
        self.assertEqual(s["selected_retry"],40)

    def test_recent_media_reserved_without_displacing_protected_slots(self):
        rows=[row(i,"P0" if i<100 else "P1" if i<200 else "P2") for i in range(350)]
        for r in rows:
            r.update(channel_id=r["id"],feed_id="main")
        recent={(str(i),"main") for i in range(340,350)} | {("99","main"),("199","main")}
        batch,s=plan(rows,{},100,NOW,recent_media=recent)
        self.assertEqual(len(batch),100)
        self.assertEqual(s["recent_media_reserved_selected"],5)
        self.assertGreaterEqual(s["selected_by_priority"]["P0"],25)
        self.assertGreaterEqual(s["selected_by_priority"]["P1"],25)
        self.assertFalse(any(r["id"] in ("99","199") for r in batch))
