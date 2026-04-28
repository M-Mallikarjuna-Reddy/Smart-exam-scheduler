# Smart Exam Scheduler

`Smart Exam Scheduler` is an interactive Python project for exam slot booking. Students can check free exam slots by `department`, `course`, and `subject`, then book an available slot and view the exam location.

This project demonstrates:

- `Greedy Algorithm` to place subject exam sessions into free time slots
- `Dynamic Programming (DP)` to choose the best room allocation with minimum extra capacity

## Features

- run with a simple command: `python src/main.py`
- browse exam slots by department, course, and subject
- show exam date, AM/PM, start time, and end time
- show slot status as `AVAILABLE`, `FULL`, or `BOOKED BY YOU`
- show booked seat count for every slot
- show exam location with building, floor, and room number
- take the student ID from the student and store it for later use
- store bookings in [data/bookings.json](/C:/Users/malli/Desktop/smart-exam-scheduler/data/bookings.json)
- store the current student in [data/current_student.json](/C:/Users/malli/Desktop/smart-exam-scheduler/data/current_student.json)
- export the latest report to [outputs/sample_schedule.md](/C:/Users/malli/Desktop/smart-exam-scheduler/outputs/sample_schedule.md)

## Project Structure

```text
smart-exam-scheduler/
|-- src/
|-- data/
|-- outputs/
|-- docs/
|-- README.md
`-- requirements.txt
```

## Algorithms Used

### Greedy Scheduling

The system reads the free slot list for each subject and greedily assigns exam sessions to the best available time slots. It prefers slots with fewer conflicts and lower current load.

### Dynamic Programming Room Allocation

After the slots are chosen, DP selects the room combination that can hold the required students while minimizing wasted seats.

## How To Run In VS Code

1. Open the folder `C:\Users\malli\Desktop\smart-exam-scheduler` in VS Code.
2. Open the terminal inside VS Code.
3. Run:

```bash
python src/main.py
```

On the first run, the program asks the student to enter their own `student ID` and saves it. If that ID is new, the app asks for the student's name, department, course, and subjects once, saves that profile, and then reuses it automatically until you choose `Change student ID`.

## Menu Options

When the program starts, you can:

1. Browse exam slots
2. Book exam slot
3. View student bookings
4. Change student ID
5. Export latest report
6. Exit

## Demo Student IDs

You can test the program with these sample IDs:

- `ST01`, `ST02`, `ST03`, `ST04`, `ST05`, `ST06` for `CSE / B.Tech`
- `ST07`, `ST08`, `ST09`, `ST10` for `ECE / B.Tech`
- `ST11`, `ST12`, `ST13`, `ST14` for `IT / BCA`

## Main Files

- [src/main.py](/C:/Users/malli/Desktop/smart-exam-scheduler/src/main.py)
- [src/scheduler.py](/C:/Users/malli/Desktop/smart-exam-scheduler/src/scheduler.py)
- [data/sample_input.json](/C:/Users/malli/Desktop/smart-exam-scheduler/data/sample_input.json)
- [data/bookings.json](/C:/Users/malli/Desktop/smart-exam-scheduler/data/bookings.json)
- [outputs/sample_schedule.md](/C:/Users/malli/Desktop/smart-exam-scheduler/outputs/sample_schedule.md)

## Submission Idea

For GitHub submission, you can explain that:

- students choose slots based on department, course, and subject
- greedy scheduling is used to place sessions into free slots
- DP is used for room assignment
- the system shows both available and booked slots with exact exam location
