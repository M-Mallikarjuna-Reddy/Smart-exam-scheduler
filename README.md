# Smart Exam Scheduler

Plan exam sessions, assign rooms and let students reserve seats in a browser or a Python terminal. The included dataset covers **8 subjects, 16 sessions and 34 bookable seats**.

[View the full timetable](docs/timetable.md) · [Report a bug](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues/new?template=bug.md) · [Share feedback](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues/new?template=feedback.md)

## Try it in your browser

**[Launch the interactive demo](https://smart-exam-scheduler-mmr.squarealbum2048.chatgpt.site)** · [Download the standalone HTML](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/raw/refs/heads/main/docs/scheduler.html)

1. Select Aarav (ST01) and choose **Suggest remaining sessions** or **Suggest plan** on mobile. Review the dates and rooms before confirming. The planner keeps booked seats, avoids clashes and prefers spreading exams across days. If it cannot fit every remaining subject, it leaves the timetable unchanged.
2. Choose **Switch** beside an alternative session to move an existing booking in one step. Choose **Go back** to keep your current seat.
3. Try another profile to see capacity change. In **Coordinator**, filter by date, department or free seats. Search by subject, session ID or room.
4. Use **Export CSV** for a spreadsheet or **Print / PDF** to save a timetable. Cancel a booking to free a seat or reset the demo to clear all local bookings.

Each browser stores its own fictional bookings. The coordinator view is a simulation with no authentication. There is no shared campus database. Please keep real student records out of this demo.

## Run the web app locally

Use Python 3.11 or later from the repository root. Run `python src/web_app.py` and open [localhost:8000](http://127.0.0.1:8000). The server validates each submitted booking list with the Python scheduling rules. It keeps no student state between requests. The hosted demo uses the same generated timetable with browser-side checks.

To rebuild the offline file after editing [the interface](web) or the trusted sample dataset, run `python src/web_app.py --build docs/scheduler.html`. Open that file directly or serve it on a static host. Only use trusted, fictional sample data. To run the browser logic test as part of the Python suite, install Node.js 20 or later.

## Preview the timetable

Use Python 3.11 or later. The project uses only the standard library.

```sh
git clone https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler.git
cd Smart-exam-scheduler
python src/main.py --preview
```

The preview prints a Markdown timetable using [sample data](data/sample_input.json). It skips student selection, ignores saved bookings and writes no report or student records. On Windows, use `py` if `python` is unavailable.

### Example from the sample timetable

| Session | Subject | Date and time | Location | Available seats |
| --- | --- | --- | --- | ---: |
| CS101-S1 | Programming Fundamentals | 2 May 2026, 9–11 AM | Main Block, Ground Floor, G-101 | 3 |
| EC201-S1 | Digital Circuits | 2 May 2026, 9–11 AM | Main Block, Ground Floor, G-102 | 2 |

## Try a booking

1. Run `python src/main.py`. Enter `ST01` when prompted or choose **4** to switch students if an ID is already saved.
2. Choose **1** to browse sessions for your subjects. Look for an available session for CS101.
3. Choose **2** to reserve a seat, then **3** to check the date, time and room.
4. Choose **5** to export the [booking report](outputs/sample_schedule.md) or **6** to exit.

Other demo IDs include ST07 for ECE and ST11 for IT. The sample dates are fixed for reproducible demonstrations.

## How scheduling works

- **Time slots.** The scheduler connects subjects that share students. It schedules highly connected subjects first, preferring available slots with fewer conflicts and lower load. This greedy approach can leave conflicts in a constrained timetable.
- **Room allocation.** Dynamic programming tracks achievable seat totals. For a session with 10 students, rooms with 4 and 6 seats beat a single 11-seat room. At equal capacity, fewer rooms win.
- **Booking.** The program checks registration, seat limits, duplicate subjects and clashes with exams already booked in the same slot.

See the [scheduling code](src/scheduler.py) and [terminal interface](src/main.py).

## Local data and limitations

The terminal app is a single-user demonstration. Student IDs select profiles without authentication. Bookings, the current student and custom profiles are saved in JSON files under `data/`. Use fictional details and keep local changes to these files and generated reports out of commits. Concurrent writes are unsupported. If a saved session disappears or changes subject, the terminal app stops before writing. Back up `data/bookings.json`, restore the matching timetable and run `python src/main.py --preview` to inspect it before reopening the menu.

## Run the tests

```sh
python -m unittest discover -s tests -v
```

The [test suite](tests/test_scheduler.py) checks room allocation, booking rules, persistence and preview behavior. See [Contributing](CONTRIBUTING.md) for how to reproduce a bug or propose a change.

## Help improve the scheduler

Browse [beginner-friendly issues](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) or [tasks that need help](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22). A reproducible example or feedback on the timetable is useful even without a code change.

[Automated tests](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/actions/workflows/tests.yml) run on pushes, pull requests and Mondays. They check that the published timetable still matches the program.
