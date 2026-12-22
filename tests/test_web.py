import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import web_app


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = web_app.create_exam_data(ROOT / "data/sample_input.json")

    def test_catalog(self):
        catalog = web_app.catalog(self.data)
        self.assertEqual(len(catalog["sessions"]), 16)
        self.assertEqual(sum(s["seats"] for s in catalog["sessions"]), 34)
        for student in catalog["students"]:
            for code in student["subjects"]:
                self.assertTrue(any(s["code"] == code for s in catalog["sessions"]))

    def test_server_accepts_bookings_without_saving(self):
        batch = [["ST01", "CS101-S1"], ["ST01", "MA102-S1"]]
        self.assertEqual(len(web_app.validate(self.data, batch)), 2)
        self.assertEqual(web_app.validate(self.data, []), [])

    def test_server_rejects_invalid_bookings(self):
        for batch in ([["ST01", "NO"]], [["ST01", "EC201-S1"]],
                      [["ST01", "CS101-S1"], ["ST01", "CS101-S2"]], [None]):
            with self.assertRaises(ValueError):
                web_app.validate(self.data, batch)

    def test_standalone(self):
        page = web_app.build(self.data)
        self.assertIn('"server": false', page)
        self.assertNotIn("/*DATA*/", page)
        self.assertIn('"server": true', web_app.build(self.data, True))

    def test_client(self):
        import shutil
        if not shutil.which("node"):
            self.skipTest("Node.js required for client test")
        subprocess.run(["node", str(ROOT / "tests/client.cjs")], check=True,
                       input=json.dumps(web_app.catalog(self.data)), text=True)

    def test_offline_build_matches_source(self):
        self.assertEqual((ROOT / "docs/scheduler.html").read_text(encoding="utf-8"),
                         web_app.build(self.data))

    def test_capacity_limit(self):
        batch = [[student, "CS101-S1"] for student in ["ST01", "ST02", "ST03"]]
        self.assertEqual(len(web_app.validate(self.data, batch)), 3)
        with self.assertRaisesRegex(ValueError, "full"):
            web_app.validate(self.data, batch + [["ST04", "CS101-S1"]])
