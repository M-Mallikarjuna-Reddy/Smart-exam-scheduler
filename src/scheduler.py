from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class TimeSlot:
    id: str
    date: str
    period: str
    start_time: str
    end_time: str

    @property
    def label(self) -> str:
        return f"{self.date} | {self.period} | {self.start_time} - {self.end_time}"


@dataclass(frozen=True)
class Room:
    id: str
    building: str
    floor: str
    room_no: str
    capacity: int

    @property
    def location_label(self) -> str:
        return f"{self.building}, {self.floor}, Room {self.room_no}"


@dataclass(frozen=True)
class Student:
    id: str
    name: str
    department: str
    course: str
    subjects: tuple[str, ...]


@dataclass(frozen=True)
class Subject:
    code: str
    name: str
    department: str
    course: str
    duration_hours: int
    session_count: int
    available_slot_ids: tuple[str, ...]
    students: tuple[str, ...]

    @property
    def enrollment(self) -> int:
        return len(self.students)


@dataclass(frozen=True)
class PlannedSession:
    subject: Subject
    slot_id: str
    seat_limit: int
    session_number: int

    @property
    def session_id(self) -> str:
        return f"{self.subject.code}-S{self.session_number}"


@dataclass(frozen=True)
class ExamSession:
    session_id: str
    subject: Subject
    time_slot: TimeSlot
    rooms: tuple[Room, ...]
    seat_limit: int

    @property
    def location_label(self) -> str:
        return " | ".join(room.location_label for room in self.rooms)


@dataclass(frozen=True)
class Booking:
    student_id: str
    subject_code: str
    session_id: str


@dataclass(frozen=True)
class SavedStudent:
    student_id: str


@dataclass
class ExamData:
    time_slots: list[TimeSlot]
    rooms: list[Room]
    students: list[Student]
    subjects: list[Subject]
    sessions: list[ExamSession]
    conflicts: dict[str, set[str]]


class BookingError(ValueError):
    pass


def load_input(input_path: str | Path) -> tuple[list[TimeSlot], list[Room], list[Student], list[Subject]]:
    payload = json.loads(Path(input_path).read_text(encoding="utf-8"))

    time_slots = [
        TimeSlot(
            id=item["id"],
            date=item["date"],
            period=item["period"],
            start_time=item["start_time"],
            end_time=item["end_time"],
        )
        for item in payload["time_slots"]
    ]
    rooms = [
        Room(
            id=item["id"],
            building=item["building"],
            floor=item["floor"],
            room_no=item["room_no"],
            capacity=item["capacity"],
        )
        for item in payload["rooms"]
    ]
    students = [
        Student(
            id=item["id"],
            name=item["name"],
            department=item["department"],
            course=item["course"],
            subjects=tuple(item["subjects"]),
        )
        for item in payload["students"]
    ]
    subjects = [
        Subject(
            code=item["code"],
            name=item["name"],
            department=item["department"],
            course=item["course"],
            duration_hours=item["duration_hours"],
            session_count=item["session_count"],
            available_slot_ids=tuple(item["available_slot_ids"]),
            students=tuple(item["students"]),
        )
        for item in payload["subjects"]
    ]
    return time_slots, rooms, students, subjects


def validate_unique_time_slot_ids(time_slots: list[TimeSlot]) -> None:
    seen_ids: set[str] = set()
    for slot in time_slots:
        if slot.id in seen_ids:
            raise ValueError(f"Duplicate time slot ID: {slot.id}")
        seen_ids.add(slot.id)


def build_conflict_graph(subjects: list[Subject]) -> dict[str, set[str]]:
    conflicts: dict[str, set[str]] = {subject.code: set() for subject in subjects}

    for index, subject in enumerate(subjects):
        subject_students = set(subject.students)
        for other in subjects[index + 1 :]:
            if subject_students.intersection(other.students):
                conflicts[subject.code].add(other.code)
                conflicts[other.code].add(subject.code)

    return conflicts


def split_enrollment(enrollment: int, session_count: int) -> list[int]:
    if type(session_count) is not int or session_count < 1:
        raise ValueError("session_count must be a positive integer.")
    base, remainder = divmod(enrollment, session_count)
    targets = []
    for index in range(session_count):
        targets.append(base + (1 if index < remainder else 0))
    return [target for target in targets if target > 0]


def greedy_session_assignment(
    subjects: list[Subject], time_slots: list[TimeSlot], conflicts: dict[str, set[str]]
) -> list[PlannedSession]:
    slot_order = {slot.id: index for index, slot in enumerate(time_slots)}
    slot_usage: dict[str, list[str]] = defaultdict(list)
    planned_sessions: list[PlannedSession] = []

    ordered_subjects = sorted(
        subjects,
        key=lambda subject: (-len(conflicts[subject.code]), -subject.enrollment, subject.code),
    )

    for subject in ordered_subjects:
        selected_slots: list[str] = []
        seat_targets = split_enrollment(subject.enrollment, subject.session_count)

        for session_number, seat_limit in enumerate(seat_targets, start=1):
            remaining_slots = [
                slot_id
                for slot_id in subject.available_slot_ids
                if slot_id not in selected_slots and slot_id in slot_order
            ]
            if not remaining_slots:
                raise ValueError(
                    f"Not enough free slots to schedule all sessions for subject {subject.code}."
                )

            slot_id = min(
                remaining_slots,
                key=lambda candidate: (
                    sum(
                        1
                        for scheduled_subject in slot_usage[candidate]
                        if scheduled_subject in conflicts[subject.code]
                    ),
                    len(slot_usage[candidate]),
                    slot_order[candidate],
                ),
            )
            selected_slots.append(slot_id)
            slot_usage[slot_id].append(subject.code)
            planned_sessions.append(
                PlannedSession(
                    subject=subject,
                    slot_id=slot_id,
                    seat_limit=seat_limit,
                    session_number=session_number,
                )
            )

    return planned_sessions


def choose_rooms_with_dp(required_capacity: int, available_rooms: list[Room]) -> tuple[Room, ...]:
    states: dict[int, tuple[int, ...]] = {0: ()}

    for index, room in enumerate(available_rooms):
        snapshot = list(states.items())
        for capacity, room_indexes in snapshot:
            new_capacity = capacity + room.capacity
            candidate = room_indexes + (index,)
            existing = states.get(new_capacity)
            if existing is None or len(candidate) < len(existing):
                states[new_capacity] = candidate

    valid_capacities = [capacity for capacity in states if capacity >= required_capacity]
    if not valid_capacities:
        raise ValueError(
            f"Unable to allocate rooms for a required capacity of {required_capacity} seats."
        )

    best_capacity = min(
        valid_capacities,
        key=lambda capacity: (
            capacity - required_capacity,
            len(states[capacity]),
            tuple(available_rooms[index].id for index in states[capacity]),
        ),
    )
    return tuple(available_rooms[index] for index in states[best_capacity])


def allocate_rooms(
    planned_sessions: list[PlannedSession], rooms: list[Room], time_slots: list[TimeSlot]
) -> list[ExamSession]:
    validate_unique_time_slot_ids(time_slots)
    sessions_by_slot: dict[str, list[PlannedSession]] = defaultdict(list)
    for session in planned_sessions:
        sessions_by_slot[session.slot_id].append(session)

    final_sessions: list[ExamSession] = []
    slot_order = {slot.id: index for index, slot in enumerate(time_slots)}
    slot_lookup = {slot.id: slot for slot in time_slots}

    for slot in time_slots:
        slot_sessions = sessions_by_slot.get(slot.id, [])
        if not slot_sessions:
            continue

        remaining_rooms = sorted(
            rooms,
            key=lambda room: (room.capacity, room.building, room.floor, room.room_no),
        )
        ordered_sessions = sorted(
            slot_sessions,
            key=lambda session: (-session.seat_limit, session.subject.code, session.session_number),
        )

        for session in ordered_sessions:
            selected_rooms = choose_rooms_with_dp(session.seat_limit, remaining_rooms)
            final_sessions.append(
                ExamSession(
                    session_id=session.session_id,
                    subject=session.subject,
                    time_slot=slot_lookup[session.slot_id],
                    rooms=selected_rooms,
                    seat_limit=session.seat_limit,
                )
            )
            used_room_ids = {room.id for room in selected_rooms}
            remaining_rooms = [
                room for room in remaining_rooms if room.id not in used_room_ids
            ]

    return sorted(
        final_sessions,
        key=lambda session: (
            slot_order[session.time_slot.id],
            session.subject.code,
            session.session_id,
        ),
    )


def create_exam_data(input_path: str | Path) -> ExamData:
    time_slots, rooms, students, subjects = load_input(input_path)
    validate_unique_time_slot_ids(time_slots)
    conflicts = build_conflict_graph(subjects)
    planned_sessions = greedy_session_assignment(subjects, time_slots, conflicts)
    final_sessions = allocate_rooms(planned_sessions, rooms, time_slots)
    return ExamData(
        time_slots=time_slots,
        rooms=rooms,
        students=students,
        subjects=subjects,
        sessions=final_sessions,
        conflicts=conflicts,
    )


def load_bookings(bookings_path: str | Path) -> list[Booking]:
    path = Path(bookings_path)
    if not path.exists():
        return []

    payload = json.loads(path.read_text(encoding="utf-8"))
    return [
        Booking(
            student_id=item["student_id"],
            subject_code=item["subject_code"],
            session_id=item["session_id"],
        )
        for item in payload.get("bookings", [])
    ]


def save_bookings(bookings_path: str | Path, bookings: list[Booking]) -> None:
    path = Path(bookings_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "bookings": [
            {
                "student_id": booking.student_id,
                "subject_code": booking.subject_code,
                "session_id": booking.session_id,
            }
            for booking in bookings
        ]
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_saved_student(student_path: str | Path) -> SavedStudent | None:
    path = Path(student_path)
    if not path.exists():
        return None

    payload = json.loads(path.read_text(encoding="utf-8"))
    student_id = payload.get("student_id", "").strip().upper()
    if not student_id:
        return None
    return SavedStudent(student_id=student_id)


def save_student(student_path: str | Path, student_id: str) -> None:
    path = Path(student_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"student_id": student_id.strip().upper()}
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_student_profiles(student_profiles_path: str | Path) -> list[Student]:
    path = Path(student_profiles_path)
    if not path.exists():
        return []

    payload = json.loads(path.read_text(encoding="utf-8"))
    return [
        Student(
            id=item["id"],
            name=item["name"],
            department=item["department"],
            course=item["course"],
            subjects=tuple(item["subjects"]),
        )
        for item in payload.get("students", [])
    ]


def save_student_profiles(student_profiles_path: str | Path, students: list[Student]) -> None:
    path = Path(student_profiles_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "students": [
            {
                "id": student.id,
                "name": student.name,
                "department": student.department,
                "course": student.course,
                "subjects": list(student.subjects),
            }
            for student in sorted(students, key=lambda item: item.id)
        ]
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def upsert_student_profile(student_profiles_path: str | Path, student: Student) -> None:
    students = [
        existing_student
        for existing_student in load_student_profiles(student_profiles_path)
        if existing_student.id != student.id
    ]
    students.append(student)
    save_student_profiles(student_profiles_path, students)


def build_session_lookup(sessions: list[ExamSession]) -> dict[str, ExamSession]:
    return {session.session_id: session for session in sessions}


def build_student_lookup(students: list[Student]) -> dict[str, Student]:
    return {student.id: student for student in students}


def build_subject_lookup(subjects: list[Subject]) -> dict[str, Subject]:
    return {subject.code: subject for subject in subjects}


def get_departments(subjects: list[Subject]) -> list[str]:
    return sorted({subject.department for subject in subjects})


def get_courses_for_department(subjects: list[Subject], department: str) -> list[str]:
    return sorted(
        {subject.course for subject in subjects if subject.department == department}
    )


def get_subjects_for_department_course(
    subjects: list[Subject], department: str, course: str
) -> list[Subject]:
    return sorted(
        [
            subject
            for subject in subjects
            if subject.department == department and subject.course == course
        ],
        key=lambda subject: subject.code,
    )


def get_student_sessions_for_subject(
    student: Student, subject_code: str, sessions: list[ExamSession]
) -> list[ExamSession]:
    return [
        session
        for session in sessions
        if session.subject.code == subject_code
        and session.subject.department == student.department
        and session.subject.course == student.course
    ]


def count_bookings_by_session(bookings: list[Booking]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for booking in bookings:
        counts[booking.session_id] += 1
    return dict(counts)


def get_student_bookings(student_id: str, bookings: list[Booking]) -> list[Booking]:
    return [booking for booking in bookings if booking.student_id == student_id]


def get_student_subject_booking(
    student_id: str, subject_code: str, bookings: list[Booking]
) -> Booking | None:
    for booking in bookings:
        if booking.student_id == student_id and booking.subject_code == subject_code:
            return booking
    return None


def has_slot_conflict(
    student_id: str,
    candidate_session: ExamSession,
    bookings: list[Booking],
    session_lookup: dict[str, ExamSession],
) -> bool:
    for booking in get_student_bookings(student_id, bookings):
        booked_session = session_lookup[booking.session_id]
        if booked_session.time_slot.id == candidate_session.time_slot.id:
            if booked_session.subject.code != candidate_session.subject.code:
                return True
    return False


def get_session_status(
    student: Student,
    subject_code: str,
    session: ExamSession,
    bookings: list[Booking],
    session_lookup: dict[str, ExamSession],
) -> str:
    subject_booking = get_student_subject_booking(student.id, subject_code, bookings)
    if subject_booking and subject_booking.session_id == session.session_id:
        return "BOOKED BY YOU"
    if subject_booking and subject_booking.session_id != session.session_id:
        return "OTHER SLOT BOOKED"

    booking_counts = count_bookings_by_session(bookings)
    if booking_counts.get(session.session_id, 0) >= session.seat_limit:
        return "FULL"
    if has_slot_conflict(student.id, session, bookings, session_lookup):
        return "TIME CONFLICT"
    return "AVAILABLE"


def book_exam_slot(
    student_id: str,
    subject_code: str,
    session_id: str,
    data: ExamData,
    bookings: list[Booking],
) -> Booking:
    student_lookup = build_student_lookup(data.students)
    session_lookup = build_session_lookup(data.sessions)

    student = student_lookup.get(student_id)
    if student is None:
        raise BookingError("Student ID was not found.")
    if subject_code not in student.subjects:
        raise BookingError(
            f"{student.name} is not registered for subject {subject_code}."
        )

    session = session_lookup.get(session_id)
    if session is None:
        raise BookingError("Selected exam session was not found.")
    if session.subject.code != subject_code:
        raise BookingError("Selected session does not belong to the chosen subject.")
    if session.subject.department != student.department or session.subject.course != student.course:
        raise BookingError(
            "Selected session does not match the student's department and course."
        )

    existing_booking = get_student_subject_booking(student_id, subject_code, bookings)
    if existing_booking is not None:
        raise BookingError(
            "This student has already booked a slot for the selected subject."
        )

    booking_counts = count_bookings_by_session(bookings)
    if booking_counts.get(session_id, 0) >= session.seat_limit:
        raise BookingError("This slot is already full.")

    if has_slot_conflict(student_id, session, bookings, session_lookup):
        raise BookingError(
            "This slot conflicts with another exam already booked by the student."
        )

    booking = Booking(student_id=student_id, subject_code=subject_code, session_id=session_id)
    bookings.append(booking)
    return booking


def build_schedule_report(data: ExamData, bookings: list[Booking]) -> str:
    booking_counts = count_bookings_by_session(bookings)
    sessions_by_slot: dict[str, list[ExamSession]] = defaultdict(list)
    for session in data.sessions:
        sessions_by_slot[session.time_slot.id].append(session)

    conflict_edges = sum(len(neighbours) for neighbours in data.conflicts.values()) // 2
    total_seats = sum(session.seat_limit for session in data.sessions)
    total_booked = sum(booking_counts.values())
    utilization = (total_booked / total_seats * 100) if total_seats else 0.0

    lines = [
        "# Smart Exam Scheduler Booking Report",
        "",
        f"- Subjects scheduled: {len(data.subjects)}",
        f"- Exam sessions generated: {len(data.sessions)}",
        f"- Conflict pairs detected by greedy scheduling: {conflict_edges}",
        f"- Total bookable seats: {total_seats}",
        f"- Total booked seats: {total_booked}",
        f"- Booking utilization: {utilization:.2f}%",
        "",
    ]

    for slot in data.time_slots:
        slot_sessions = sessions_by_slot.get(slot.id, [])
        if not slot_sessions:
            continue
        lines.append(f"## {slot.label}")
        lines.append("")
        for session in sorted(slot_sessions, key=lambda item: item.subject.code):
            booked = booking_counts.get(session.session_id, 0)
            room_names = ", ".join(room.room_no for room in session.rooms)
            lines.append(
                f"- {session.session_id} | {session.subject.code} - {session.subject.name} | "
                f"{session.subject.department} / {session.subject.course} | "
                f"Booked: {booked}/{session.seat_limit} | "
                f"Location: {session.location_label} | Rooms: {room_names}"
            )
        lines.append("")

    return "\n".join(lines).strip() + "\n"
