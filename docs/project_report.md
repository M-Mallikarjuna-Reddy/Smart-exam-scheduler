# Smart Exam Scheduler Report

## Title

Smart Exam Scheduler and Slot Booking System Using Greedy Algorithm and Dynamic Programming

## Objective

To build a system that:

- schedules subject-wise exam sessions using free slots
- allows students to choose their exam slot based on department, course, and subject
- shows available and booked slots clearly
- displays the exam location including building, floor, and room number

## Problem Description

Manual exam scheduling and booking can create:

- confusion about available slots
- time clashes
- room under-utilization
- difficulty in tracking booked and remaining seats

This project solves the problem by combining scheduling and student slot booking in one system.

## Algorithms Used

### Greedy Algorithm

The greedy method is used to assign subject exam sessions into the best free time slots.

It considers:

- free slots available for each subject
- conflict relationships between subjects
- current load on each slot

Why Greedy?

- simple to implement
- fast for practical scheduling
- gives a good slot distribution

### Dynamic Programming

Dynamic Programming is used to allocate rooms after the sessions are scheduled.

It finds a room or room combination that:

- can hold the required number of students
- minimizes unused seat capacity
- prefers fewer rooms when possible

## Workflow

1. Read students, subjects, rooms, and time slots from JSON.
2. Build the subject conflict graph.
3. Use greedy scheduling to create exam sessions in free slots.
4. Use DP to assign rooms for each session.
5. Allow students to browse and book slots.
6. Save bookings and export the latest report.

## Input

The input file is [data/sample_input.json](/C:/Users/malli/Desktop/smart-exam-scheduler/data/sample_input.json).

It contains:

- departments
- courses
- students
- subjects
- free slot options
- room details

## Output

The latest generated output is stored in [outputs/sample_schedule.md](/C:/Users/malli/Desktop/smart-exam-scheduler/outputs/sample_schedule.md).

It shows:

- date
- AM or PM
- subject name
- booked seats and total seats
- exam location

## How To Run

```bash
python src/main.py
```

## Time Complexity

- Conflict graph creation: `O(n^2 * s)`
- Greedy session assignment: `O(n * k * c)`
- DP room allocation: approximately `O(m * r * capacity_sum)`

Where:

- `n` = number of subjects
- `s` = average number of students per subject
- `k` = free slots checked for a subject
- `c` = conflict comparisons
- `m` = number of exam sessions
- `r` = number of rooms

## Conclusion

This project shows a practical use of both Greedy and Dynamic Programming in an exam booking system. It is useful, easy to demonstrate, and suitable for GitHub submission.

## Team Details

- Member 1:
- Member 2:
- Member 3:
- Member 4:
- Member 5:
