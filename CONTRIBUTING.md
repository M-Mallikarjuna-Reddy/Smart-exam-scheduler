# Contributing to Smart Exam Scheduler

## Report a problem

Open an [issue](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues) with your Python version, operating system, command, demo ID and session ID. Include what you expected and what happened. Use fictional student details only.

## Test a change

1. Work on a branch in a fresh checkout with Python 3.11 or later.
2. Run `python src/main.py --preview` for a read-only sample schedule.
3. Add a focused test in [tests](tests/test_scheduler.py). For a bug, check that the test reproduces the failure before applying the fix.
4. Run `python -m unittest discover -s tests -v`.
5. Check `git diff --staged` for personal information, saved bookings and generated files before committing.

In your pull request, explain the scheduling or booking rule affected, give a small example and include the test result. For changes to room selection, cover both spare capacity and tie-breaking.

## First contribution

Try [duplicate slot validation](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues/2) or check [open issues](https://github.com/M-Mallikarjuna-Reddy/Smart-exam-scheduler/issues) for current work. Read the discussion before starting so you can coordinate with anyone already working on a fix.

If you intentionally change the sample output, regenerate the timetable from the repository root with `python -c "import subprocess, sys, pathlib; pathlib.Path('docs/timetable.md').write_bytes(subprocess.check_output([sys.executable, 'src/main.py', '--preview']))"`. Check the diff for unexpected changes before committing.
