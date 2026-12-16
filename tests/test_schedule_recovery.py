import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import schedule_recovery as recovery


class Recovery(unittest.TestCase):
    now = datetime(2026,12,16,11,35,tzinfo=timezone.utc)

    def rows(self, minutes, status="completed"):
        return [dict(created_at=(self.now-timedelta(minutes=minutes)).isoformat(), status=status, id=12)]

    def test_recent_and_inflight(self):
        for key in recovery.SLOTS:
            self.assertEqual(recovery.due(key,self.rows(1),self.now),"covered")
            self.assertEqual(recovery.due(key,self.rows(600,"queued"),self.now),"active")
            self.assertEqual(recovery.due(key,[],self.now),"unknown")

    def test_backup_slots(self):
        for key in ("football-event-review","broadcast-provider-trial"):
            self.assertEqual(recovery.due(key,self.rows(520),self.now),"dispatch")
        self.assertEqual(recovery.due("probe_streams",self.rows(102),self.now),"covered")
        self.assertEqual(recovery.due("football-fixtures",self.rows(53),self.now),"covered")

    def test_dispatch_and_dependencies(self):
        calls=[]
        def fake(path,*args,**opts):
            if path.endswith("dispatches"):
                calls.append((path,json.loads(opts["input"])))
                return ""
            if "/runs?" in path:
                return json.dumps({"workflow_runs":[dict(id=12,status="completed",created_at="2000-01-01T00:00:00Z")]})
            return '{"state":"active"}'
        with patch.object(recovery,"api",side_effect=fake), patch("builtins.print"):
            recovery.main()
        self.assertEqual([c[0] for c in calls],["football-fixtures.yml/dispatches",
            "broadcast-provider-trial.yml/dispatches","probe_streams.yml/dispatches"])
        self.assertEqual(calls[-1][1],{"ref":"main","inputs":{"limit":"100"}})
