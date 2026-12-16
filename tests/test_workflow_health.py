import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from workflow_health import summarize
from monitor_football import espn_leads


class Health(unittest.TestCase):
    now = datetime(2026,12,16,11,30,tzinfo=timezone.utc)

    def run_info(self,age,**kw):
        stamp=(self.now-timedelta(minutes=age)).isoformat()
        return dict(dict(id=age, name="Probe",path=".github/workflows/probe_streams.yml",
                         html_url="https://example.org/",status="completed",conclusion="success",
                         event="schedule",created_at=stamp,updated_at=stamp),**kw)

    def test_backup_does_not_hide_native_delay(self):
        data={"probe_streams.json":[self.run_info(10,event="workflow_dispatch"),self.run_info(300)]}
        rows,alerts=summarize(data.get,self.now)
        self.assertTrue(any(x.get("native_late") for x in rows))
        self.assertFalse(alerts)

    def test_no_primary_and_old_backup(self):
        data={"football-event-review.json":[self.run_info(100,event="workflow_dispatch")]}
        self.assertTrue(summarize(data.get,self.now)[1])

    def test_failure_in_other_workflow(self):
        bad=self.run_info(10,event="push",path=".github/workflows/check.yml",conclusion="failure")
        data={"recent.json":[bad,bad]}
        self.assertEqual([x["key"] for x in summarize(data.get,self.now)[1]],["check-failure-10"])

    def test_stale_espn_excluded(self):
        game=dict(id="ESPN:1",provider="ESPN",home="A",away="B",competition="C",
                  status="TIMED",kickoff_utc=self.now.isoformat(),tv_listings=[dict(territory="US",channel="X")])
        for age,n in [(10,1),(150,0)]:
            self.assertEqual(len(espn_leads(dict(matches=[game],checked_at=self.run_info(age)["created_at"]),self.now)),n)

    def test_gap_since_last_observation(self):
        data={"previous-observation.json":{"as_of":self.run_info(210)["created_at"]},
              "recent.json":[self.run_info(180,conclusion="failure")]}
        self.assertEqual(len(summarize(data.get,self.now)[1]),1)

    def test_recovery_history_missing(self):
        self.assertEqual(summarize({"schedule-recovery.json":[]}.get,self.now)[1][0]["key"],
                         "schedule-recovery-empty")
