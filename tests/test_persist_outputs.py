import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/"scripts/persist_outputs.sh"


class Publish(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k:v for k,v in os.environ.items() if not k.startswith(("GIT_", "PUSH_TOKEN"))}
        self.git("init","--bare","-b","main","origin")
        self.git("init","-b","main")
        self.git("config","user.email","test@example.org")
        self.git("config","user.name","test")
        self.git("remote","add","origin",str(self.root/"origin"))
        for name in ("global-test.m3u","health.sqlite"):
            self.put(name,"base")
        self.git("commit","-m","base")
        self.git("push","origin","main")

    def git(self,*args):
        return subprocess.check_output(["git",*args],cwd=self.root,env=self.env,
                                       stderr=subprocess.PIPE,text=True).strip()

    def put(self,name,data):
        (self.root/name).write_text(data)
        self.git("add",name)

    def publish(self,conflict):
        self.put(conflict,"upstream")
        self.git("commit","-m","other writer")
        self.git("push","origin","main")
        self.git("checkout","--detach","HEAD^")
        self.put("global-test.m3u","generated")
        self.put("health.sqlite","fresh")
        return subprocess.run(["bash",str(SCRIPT),"probe"],cwd=self.root,env=self.env,
                              text=True,capture_output=True)

    def test_playlist_edited_during_probe(self):
        p=self.publish("global-test.m3u")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(self.git("show","origin/main:global-test.m3u"),"upstream")
        self.assertEqual(self.git("show","origin/main:health.sqlite"),"fresh")

    def test_concurrent_database_rejected(self):
        self.assertNotEqual(self.publish("health.sqlite").returncode,0)
        self.assertEqual(self.git("show","origin/main:health.sqlite"),"upstream")

    def test_unrelated_commit_kept(self):
        p=self.publish("note")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(self.git("show","origin/main:global-test.m3u"),"generated")
        self.assertEqual(self.git("show","origin/main:note"),"upstream")
