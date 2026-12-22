import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import main
from scheduler import (
    BookingError, Room, book_exam_slot, choose_rooms_with_dp,
    create_exam_data, load_bookings, save_bookings,
)


class RoomTests(unittest.TestCase):
    def setUp(self):
        self.rooms = [Room(str(n), "A", "1", str(n), n) for n in (4, 6, 11)]

    def test_exact_fit_beats_one_larger_room(self):
        self.assertEqual(choose_rooms_with_dp(10, self.rooms), tuple(self.rooms[:2]))

    def test_fewer_rooms_breaks_capacity_tie(self):
        single = Room("X", "A", "2", "12", 10)
        self.assertEqual(choose_rooms_with_dp(10, self.rooms + [single]), (single,))

    def test_cannot_reuse_rooms(self):
        with self.assertRaises(ValueError):
            choose_rooms_with_dp(22, self.rooms)


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.data = create_exam_data(main.INPUT_PATH)
        self.bookings = []

    def book(self, student="ST01", session="CS101-S1"):
        return book_exam_slot(student, "CS101", session, self.data, self.bookings)

    def test_no_room_double_booked(self):
        used = set()
        for session in self.data.sessions:
            self.assertGreaterEqual(sum(r.capacity for r in session.rooms), session.seat_limit)
            for room in session.rooms:
                key = (session.time_slot.id, room.id)
                self.assertNotIn(key, used)
                used.add(key)

    def test_duplicate_subject_preserves_original(self):
        original = self.book()
        with self.assertRaisesRegex(BookingError, "already booked"):
            self.book(session="CS101-S2")
        self.assertEqual(self.bookings, [original])

    def test_unknown_student(self):
        with self.assertRaises(BookingError):
            self.book("UNKNOWN")
        self.assertFalse(self.bookings)

    def test_full_session(self):
        students = [s.id for s in self.data.students if "CS101" in s.subjects]
        for student in students[:3]:
            self.book(student)
        with self.assertRaisesRegex(BookingError, "full"):
            self.book(students[3])
        self.assertEqual(len(self.bookings), 3)

    def test_booking_round_trip(self):
        self.book()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "bookings.json"
            save_bookings(path, self.bookings)
            self.assertEqual(load_bookings(path), self.bookings)

    def test_preview_ignores_local_state(self):
        with patch.object(sys, "argv", ["main.py", "--preview"]), \
             patch.object(main, "load_bookings") as load, \
             patch.object(main, "get_current_student") as login, \
             patch.object(main, "export_report") as export, patch("builtins.print"):
            main.main()
            load.assert_not_called()
            login.assert_not_called()
            export.assert_not_called()

    def test_preview_from_another_directory(self):
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(ROOT / "src/main.py"), "--preview"],
                cwd=directory, stdin=subprocess.DEVNULL, capture_output=True,
                text=True, check=True, timeout=10,
            )
        self.assertIn("Total booked seats: 0", result.stdout)
        for session in self.data.sessions:
            self.assertIn(session.session_id, result.stdout)

    def test_published_timetable_matches_preview(self):
        expected = (ROOT / "docs/timetable.md").read_text(encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(ROOT / "src/main.py"), "--preview"],
            capture_output=True, text=True, check=True, timeout=10,
        )
        self.assertEqual(expected, result.stdout)

    def test_invalid_session_counts(self):
        from scheduler import split_enrollment

        for count in (0, -1, True, 1.5, "2", None):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "session_count"):
                split_enrollment(5, count)
        self.assertEqual(split_enrollment(5, 2), [3, 2])

    def test_unmodified_sample_generates_16_sessions(self):
        self.assertEqual(len(self.data.sessions), 16)

    def test_duplicate_time_slot_id_rejected(self):
        payload = json.loads((ROOT / "data/sample_input.json").read_text(encoding="utf-8"))
        repeated_id = payload["time_slots"][0]["id"]
        payload["time_slots"].append(dict(payload["time_slots"][0]))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate_slots.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError) as context:
                create_exam_data(path)

        message = str(context.exception).lower()
        self.assertIn("duplicate", message)
        self.assertIn(repeated_id.lower(), message)
