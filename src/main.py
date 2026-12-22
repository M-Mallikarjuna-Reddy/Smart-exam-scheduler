from __future__ import annotations

import argparse
from pathlib import Path

from scheduler import (
    BookingError,
    Student,
    build_schedule_report,
    build_session_lookup,
    build_student_lookup,
    book_exam_slot,
    count_bookings_by_session,
    create_exam_data,
    get_courses_for_department,
    get_departments,
    get_session_status,
    get_student_bookings,
    get_student_sessions_for_subject,
    get_subjects_for_department_course,
    load_bookings,
    load_saved_student,
    load_student_profiles,
    save_bookings,
    save_student,
    upsert_student_profile,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = PROJECT_ROOT / "data" / "sample_input.json"
BOOKINGS_PATH = PROJECT_ROOT / "data" / "bookings.json"
CURRENT_STUDENT_PATH = PROJECT_ROOT / "data" / "current_student.json"
STUDENT_PROFILES_PATH = PROJECT_ROOT / "data" / "student_profiles.json"
REPORT_PATH = PROJECT_ROOT / "outputs" / "sample_schedule.md"


def export_report(data, bookings) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(build_schedule_report(data, bookings), encoding="utf-8")


def choose_from_menu(title: str, options: list[str]) -> str:
    while True:
        print("")
        print(title)
        for index, option in enumerate(options, start=1):
            print(f"{index}. {option}")
        choice = input("Enter your choice number: ").strip()
        if choice.isdigit():
            selected_index = int(choice) - 1
            if 0 <= selected_index < len(options):
                return options[selected_index]
        print("Invalid choice. Please enter a valid number.")


def choose_multiple_from_menu(title: str, options: list[str]) -> list[str]:
    while True:
        print("")
        print(title)
        for index, option in enumerate(options, start=1):
            print(f"{index}. {option}")
        raw_choice = input("Enter choice numbers separated by commas: ").strip()
        indexes = [item.strip() for item in raw_choice.split(",") if item.strip()]
        if not indexes or not all(item.isdigit() for item in indexes):
            print("Invalid input. Please enter numbers like 1,2.")
            continue

        selected: list[str] = []
        seen: set[int] = set()
        valid = True
        for item in indexes:
            selected_index = int(item) - 1
            if not 0 <= selected_index < len(options):
                valid = False
                break
            if selected_index not in seen:
                selected.append(options[selected_index])
                seen.add(selected_index)

        if valid and selected:
            return selected

        print("Invalid choice. Please select valid subject numbers.")


def add_or_replace_runtime_student(data, student: Student) -> None:
    data.students = [existing for existing in data.students if existing.id != student.id]
    data.students.append(student)


def register_new_student(data, student_id: str) -> Student:
    print("")
    print("Student ID not found in existing records.")
    print("Please complete your profile once. It will be saved for later.")

    name = input("Enter your name: ").strip()
    if not name:
        name = student_id

    department = choose_from_menu("Choose your department", get_departments(data.subjects))
    course = choose_from_menu(
        "Choose your course",
        get_courses_for_department(data.subjects, department),
    )
    available_subjects = get_subjects_for_department_course(data.subjects, department, course)
    subject_labels = [f"{subject.code} - {subject.name}" for subject in available_subjects]
    selected_subject_labels = choose_multiple_from_menu(
        "Choose your subjects",
        subject_labels,
    )
    selected_subject_codes = tuple(
        label.split(" - ", 1)[0] for label in selected_subject_labels
    )

    student = Student(
        id=student_id,
        name=name,
        department=department,
        course=course,
        subjects=selected_subject_codes,
    )
    upsert_student_profile(STUDENT_PROFILES_PATH, student)
    add_or_replace_runtime_student(data, student)
    return student


def prompt_and_store_student(data) -> Student:
    student_lookup = build_student_lookup(data.students)

    while True:
        student_id = input("Enter your student ID: ").strip().upper()
        if not student_id:
            print("Student ID cannot be empty.")
            continue

        student = student_lookup.get(student_id)
        if student is None:
            student = register_new_student(data, student_id)
            student_lookup = build_student_lookup(data.students)

        save_student(CURRENT_STUDENT_PATH, student.id)
        print("")
        print("Student ID saved successfully.")
        print(f"Student: {student.name}")
        print(f"Department: {student.department}")
        print(f"Course: {student.course}")
        return student


def get_current_student(data) -> Student:
    for student in load_student_profiles(STUDENT_PROFILES_PATH):
        add_or_replace_runtime_student(data, student)

    student_lookup = build_student_lookup(data.students)
    saved_student = load_saved_student(CURRENT_STUDENT_PATH)
    if saved_student is not None:
        student = student_lookup.get(saved_student.student_id)
        if student is not None:
            return student

    return prompt_and_store_student(data)


def display_sessions(student, subject_code: str, sessions, bookings, session_lookup) -> None:
    booking_counts = count_bookings_by_session(bookings)

    print("")
    print("Available exam sessions:")
    for index, session in enumerate(sessions, start=1):
        status = get_session_status(student, subject_code, session, bookings, session_lookup)
        booked = booking_counts.get(session.session_id, 0)
        print(
            f"{index}. {session.session_id} | {session.time_slot.date} | {session.time_slot.period} | "
            f"{session.time_slot.start_time} - {session.time_slot.end_time} | "
            f"Status: {status} | Booked: {booked}/{session.seat_limit} | "
            f"Location: {session.location_label}"
        )


def browse_slots(data, bookings, student) -> None:
    department = student.department
    course = student.course
    subjects = [
        subject
        for subject in get_subjects_for_department_course(data.subjects, department, course)
        if subject.code in student.subjects
    ]
    subject_labels = [f"{subject.code} - {subject.name}" for subject in subjects]
    selected_label = choose_from_menu("Choose subject", subject_labels)
    selected_code = selected_label.split(" - ", 1)[0]

    print("")
    print(f"Department: {department}")
    print(f"Course: {course}")
    print(f"Subject: {selected_label}")
    print("")

    booking_counts = count_bookings_by_session(bookings)
    sessions = [session for session in data.sessions if session.subject.code == selected_code]
    for session in sessions:
        booked = booking_counts.get(session.session_id, 0)
        status = "FULL" if booked >= session.seat_limit else "AVAILABLE"
        print(
            f"- {session.session_id} | {session.time_slot.date} | {session.time_slot.period} | "
            f"{session.time_slot.start_time} - {session.time_slot.end_time} | "
            f"{status} | Booked: {booked}/{session.seat_limit} | "
            f"Location: {session.location_label}"
        )


def book_slot(data, bookings, student) -> None:
    print("")
    print(f"Student: {student.name}")
    print(f"Department: {student.department}")
    print(f"Course: {student.course}")

    subject_options = []
    for subject_code in student.subjects:
        subject = next(subject for subject in data.subjects if subject.code == subject_code)
        subject_options.append(f"{subject.code} - {subject.name}")

    selected_subject_label = choose_from_menu("Choose subject to book", subject_options)
    subject_code = selected_subject_label.split(" - ", 1)[0]
    sessions = get_student_sessions_for_subject(student, subject_code, data.sessions)

    if not sessions:
        print("No sessions are available for the selected subject.")
        return

    display_sessions(
        student,
        subject_code,
        sessions,
        bookings,
        build_session_lookup(data.sessions),
    )
    session_choice = input("Enter the session number you want to book: ").strip()
    if not session_choice.isdigit():
        print("Invalid session number.")
        return

    session_index = int(session_choice) - 1
    if session_index < 0 or session_index >= len(sessions):
        print("Invalid session number.")
        return

    session = sessions[session_index]
    try:
        book_exam_slot(student.id, subject_code, session.session_id, data, bookings)
    except BookingError as error:
        print(str(error))
        return

    save_bookings(BOOKINGS_PATH, bookings)
    export_report(data, bookings)

    print("")
    print("Booking confirmed.")
    print(f"Student: {student.name}")
    print(f"Subject: {session.subject.code} - {session.subject.name}")
    print(
        f"Exam time: {session.time_slot.date} | {session.time_slot.period} | "
        f"{session.time_slot.start_time} - {session.time_slot.end_time}"
    )
    print(f"Location: {session.location_label}")


def view_student_bookings(data, bookings, student) -> None:
    session_lookup = build_session_lookup(data.sessions)

    student_bookings = get_student_bookings(student.id, bookings)
    print("")
    print(f"Bookings for {student.name}:")
    if not student_bookings:
        print("No slots booked yet.")
        return

    for booking in student_bookings:
        session = session_lookup[booking.session_id]
        print(
            f"- {session.subject.code} - {session.subject.name} | "
            f"{session.time_slot.date} | {session.time_slot.period} | "
            f"{session.time_slot.start_time} - {session.time_slot.end_time} | "
            f"Location: {session.location_label}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Browse and book exam sessions.")
    parser.add_argument("--preview", action="store_true",
                        help="Print the sample timetable without reading or saving bookings.")
    args = parser.parse_args()
    try:
        data = create_exam_data(INPUT_PATH)
    except ValueError as error:
        parser.error(f"{INPUT_PATH.name} - {error}")
    if args.preview:
        print(build_schedule_report(data, []))
        return

    try:
        bookings = load_bookings(BOOKINGS_PATH)
        sessions = build_session_lookup(data.sessions)
        stale = sorted({
            b.session_id for b in bookings
            if b.session_id not in sessions or sessions[b.session_id].subject.code != b.subject_code
        })
        if stale:
            raise ValueError("Missing or mismatched sessions: " + ", ".join(stale))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as err:
        parser.error(
            f"Cannot use {BOOKINGS_PATH.name}: {err}. No files changed. "
            "Back up bookings.json and restore the matching timetable before retrying. "
            "Use --preview to inspect the current schedule."
        )
    current_student = get_current_student(data)
    export_report(data, bookings)

    while True:
        print("")
        print("Smart Exam Scheduler")
        print(f"Current student: {current_student.name} ({current_student.id})")
        print("1. Browse my exam slots")
        print("2. Book exam slot")
        print("3. View my bookings")
        print("4. Change student ID")
        print("5. Export latest report")
        print("6. Exit")

        choice = input("Enter your choice number: ").strip()
        if choice == "1":
            browse_slots(data, bookings, current_student)
        elif choice == "2":
            book_slot(data, bookings, current_student)
        elif choice == "3":
            view_student_bookings(data, bookings, current_student)
        elif choice == "4":
            current_student = prompt_and_store_student(data)
        elif choice == "5":
            export_report(data, bookings)
            print(f"Report exported to: {REPORT_PATH}")
        elif choice == "6":
            print("Exiting Smart Exam Scheduler.")
            break
        else:
            print("Invalid choice. Please select a number from 1 to 6.")


if __name__ == "__main__":
    main()
