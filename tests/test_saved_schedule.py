"""Run the real command in a temporary project without touching saved user data."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class SavedScheduleTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        src = Path(__file__).resolve().parents[1]
        (self.root / "data").mkdir()
        (self.root / "src").mkdir()
        for filename in ["src/main.py", "src/scheduler.py", "data/sample_input.json"]:
            shutil.copy(src / filename, self.root / filename)
        self.path = self.root / "data/bookings.json"

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", "src/main.py", *args],
                              input="ST01\n6\n", cwd=self.root, timeout=8,
                              text=True, capture_output=True)

    def test_stale_bookings_preserved(self):
        for session in ("MA102-S99", "CS101-S1"):
            before = json.dumps({"bookings": [{"student_id": "ST01", "subject_code": "MA102",
                                              "session_id": session}]})
            self.path.write_text(before)
            result = self.cli()
            self.assertEqual(result.returncode, 2)
            self.assertIn(session, result.stderr)
            self.assertIn("Back up", result.stderr)
            self.assertEqual(self.path.read_text(), before)
            self.assertFalse((self.root / "outputs").exists())
            self.assertFalse((self.root / "data/current_student.json").exists())
            self.assertEqual(self.cli("--preview").returncode, 0)

    def test_valid_booking(self):
        self.path.write_text(json.dumps({"bookings": [{"student_id": "ST01",
                            "subject_code": "MA102", "session_id": "MA102-S1"}]}))
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Total booked seats: 1", (self.root / "outputs/sample_schedule.md").read_text())
