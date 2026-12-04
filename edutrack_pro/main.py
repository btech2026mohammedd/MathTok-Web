import csv
import os
import re
from collections import defaultdict
from datetime import datetime

DATA_FILE = "students.csv"
EXAMS_FILE = "exams.csv"
RESULT_FOLDER = "results"
CARDS_FOLDER = "results/result_cards"

PASS_MARKS = 40
MIN_ATTENDANCE = 75

os.makedirs(RESULT_FOLDER, exist_ok=True)
os.makedirs(CARDS_FOLDER, exist_ok=True)


def calculate_grade(percentage):
    if percentage >= 90:
        return "A+"
    elif percentage >= 80:
        return "A"
    elif percentage >= 70:
        return "B"
    elif percentage >= 60:
        return "C"
    elif percentage >= 50:
        return "D"
    elif percentage >= 40:
        return "E"
    else:
        return "F"


def load_students():
    students = defaultdict(lambda: {
        "name": "",
        "department": "",
        "semester": "",
        "subjects": {},
        "attendance": {},
        "held": 0,
        "attended": 0
    })

    if not os.path.exists(DATA_FILE):
        print("Error: Student CSV file is missing!")
        return {}

    try:
        with open(DATA_FILE, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            required_columns = {
                "student_id", "name", "department",
                "semester", "subject", "marks",
                "classes_held", "classes_attended"
            }

            if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
                print("Error: CSV file has missing or incorrect columns!")
                return {}

            seen = set()

            for row in reader:
                try:
                    student_id = row["student_id"].strip()
                    name = row["name"].strip()
                    subject = row["subject"].strip()

                    if not student_id or not name or not subject:
                        raise ValueError("Missing student information")

                    marks = float(row["marks"])
                    held = int(row["classes_held"])
                    attended = int(row["classes_attended"])

                    if not 0 <= marks <= 100:
                        raise ValueError("Marks must be between 0 and 100")

                    if held <= 0 or attended < 0 or attended > held:
                        raise ValueError("Invalid attendance data")

                    key = (student_id, subject.lower())
                    if key in seen:
                        raise ValueError("Duplicate student-subject record")
                    seen.add(key)

                    student = students[student_id]
                    if student["name"] and student["name"] != name:
                        raise ValueError("Inconsistent student name")

                    student["name"] = name
                    student["department"] = row["department"].strip()
                    student["semester"] = row["semester"].strip()
                    student["subjects"][subject] = marks
                    student["attendance"][subject] = {
                        "held": held,
                        "attended": attended
                    }
                    student["held"] += held
                    student["attended"] += attended

                except (ValueError, TypeError, KeyError) as error:
                    print("Skipping invalid record:", error)

    except (OSError, csv.Error, UnicodeError) as error:
        print("Unable to read CSV file:", error)
        return {}

    return dict(students)


def ensure_exams_file():
    """Create exams.csv with sample official timetable entries if it does not exist."""
    if os.path.exists(EXAMS_FILE):
        return

    fieldnames = [
        "exam_id", "exam_date", "day", "time_slot",
        "subject_code", "subject", "department",
        "semester", "room", "exam_type"
    ]
    sample_exams = [
        {
            "exam_id": "EX101",
            "exam_date": "2026-12-14",
            "day": "Monday",
            "time_slot": "10:00 AM - 01:00 PM",
            "subject_code": "CS101",
            "subject": "Python",
            "department": "CSE",
            "semester": "1",
            "room": "Block A - Hall 201",
            "exam_type": "End Semester Theory"
        },
        {
            "exam_id": "EX102",
            "exam_date": "2026-12-16",
            "day": "Wednesday",
            "time_slot": "10:00 AM - 01:00 PM",
            "subject_code": "MA102",
            "subject": "Maths",
            "department": "CSE",
            "semester": "1",
            "room": "Block A - Hall 202",
            "exam_type": "End Semester Theory"
        },
        {
            "exam_id": "EX103",
            "exam_date": "2026-12-18",
            "day": "Friday",
            "time_slot": "02:00 PM - 05:00 PM",
            "subject_code": "HS103",
            "subject": "English",
            "department": "CSE",
            "semester": "1",
            "room": "Block B - Room 105",
            "exam_type": "End Semester Theory"
        },
        {
            "exam_id": "EX104",
            "exam_date": "2026-12-21",
            "day": "Monday",
            "time_slot": "10:00 AM - 12:00 PM",
            "subject_code": "CS104L",
            "subject": "Python Practical",
            "department": "CSE",
            "semester": "1",
            "room": "Computer Lab - 3",
            "exam_type": "Practical / Viva"
        }
    ]
    with open(EXAMS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sample_exams)


def load_exam_schedule():
    """Load and sort upcoming exams chronologically by exam_date."""
    ensure_exams_file()
    exams = []
    today_str = datetime.now().strftime("%Y-%m-%d")

    try:
        with open(EXAMS_FILE, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                exam_date = row.get("exam_date", "").strip()
                day_name = row.get("day", "").strip()
                if exam_date and not day_name:
                    try:
                        day_name = datetime.strptime(exam_date, "%Y-%m-%d").strftime("%A")
                    except ValueError:
                        day_name = ""

                status = "Upcoming" if exam_date >= today_str else "Completed"
                exams.append({
                    "exam_id": row.get("exam_id", "").strip(),
                    "exam_date": exam_date,
                    "day": day_name,
                    "time_slot": row.get("time_slot", "").strip(),
                    "subject_code": row.get("subject_code", "").strip(),
                    "subject": row.get("subject", "").strip(),
                    "department": row.get("department", "").strip(),
                    "semester": row.get("semester", "").strip(),
                    "room": row.get("room", "").strip(),
                    "exam_type": row.get("exam_type", "End Semester Theory").strip(),
                    "status": status
                })
    except (OSError, csv.Error, UnicodeError) as error:
        print("Unable to read exams CSV file:", error)
        return []

    exams.sort(key=lambda item: (item["exam_date"], item["time_slot"]))
    return exams


def get_student_exam_schedules(students, exams):
    """Map upcoming exams to each registered student based on department, semester, and subjects."""
    student_schedules = []

    for student_id, student in students.items():
        held = student["held"]
        attended = student["attended"]
        attendance_pct = round((attended / held) * 100, 2) if held else 0.0
        eligible = attendance_pct >= MIN_ATTENDANCE

        student_subjects_lower = {subj.lower() for subj in student["subjects"].keys()}
        matched_exams = []

        for exam in exams:
            dept_match = (
                not exam["department"]
                or exam["department"].lower() == "all"
                or exam["department"].lower() == student["department"].lower()
            )
            sem_match = (
                not exam["semester"]
                or exam["semester"].lower() == "all"
                or str(exam["semester"]) == str(student["semester"])
            )
            subject_match = (
                exam["subject"].lower() in student_subjects_lower
                or any(subj in exam["subject"].lower() for subj in student_subjects_lower)
            )

            if dept_match and sem_match and subject_match:
                matched_exams.append(exam)

        student_schedules.append({
            "student_id": student_id,
            "name": student["name"],
            "department": student["department"],
            "semester": student["semester"],
            "subjects": list(student["subjects"].keys()),
            "attendance": attendance_pct,
            "eligible": eligible,
            "exams": matched_exams
        })

    return student_schedules


def calculate_results(students):
    results = []

    for student_id, student in students.items():
        marks = student["subjects"]
        if not marks:
            continue

        total = sum(marks.values())
        maximum = len(marks) * 100
        percentage = (total / maximum) * 100
        grade = calculate_grade(percentage)
        attendance = (student["attended"] / student["held"]) * 100 if student["held"] else 0
        failed = any(mark < PASS_MARKS for mark in marks.values())

        results.append({
            "student_id": student_id,
            "name": student["name"],
            "department": student["department"],
            "semester": student["semester"],
            "subjects": marks,
            "total": total,
            "maximum": maximum,
            "percentage": percentage,
            "grade": grade,
            "attendance": attendance,
            "failed": failed
        })

    return results


def display_results(results):
    print("\n========== STUDENT RESULTS ==========")
    for student in results:
        status = "FAIL" if student["failed"] else "PASS"
        print("\nStudent ID:", student["student_id"])
        print("Name:", student["name"])
        print("Total:", student["total"], "/", student["maximum"])
        print("Percentage:", round(student["percentage"], 2), "%")
        print("Grade:", student["grade"])
        print("Attendance:", round(student["attendance"], 2), "%")
        print("Result:", status)


def show_defaulters(results):
    print("\n========== ATTENDANCE DEFAULTERS ==========")
    found = False
    for student in results:
        if student["attendance"] < MIN_ATTENDANCE:
            print(student["name"], "-", round(student["attendance"], 2), "%")
            found = True
    if not found:
        print("No attendance defaulters found.")


def show_failed_students(results):
    print("\n========== FAILED STUDENTS ==========")
    found = False
    for student in results:
        if student["failed"]:
            print(student["name"])
            for subject, marks in student["subjects"].items():
                if marks < PASS_MARKS:
                    print("Failed in:", subject, "-", marks)
            found = True
    if not found:
        print("No failed students found.")


def show_exam_schedule():
    exams = load_exam_schedule()
    print("\n========== OFFICIAL UPCOMING EXAM SCHEDULE ==========")
    if not exams:
        print("No exams scheduled.")
        return
    for exam in exams:
        print(
            f"{exam['exam_date']} ({exam['day']}) | {exam['time_slot']} | "
            f"[{exam['subject_code']}] {exam['subject']} | "
            f"{exam['department']} Sem-{exam['semester']} | Room: {exam['room']}"
        )


def generate_rank_list(results):
    ranked = sorted(
        results,
        key=lambda student: (student["percentage"], student["total"]),
        reverse=True
    )
    file_path = os.path.join(RESULT_FOLDER, "rank_list.txt")
    with open(file_path, "w", encoding="utf-8") as file:
        file.write("========== OVERALL RANK LIST ==========\n\n")
        for rank, student in enumerate(ranked, start=1):
            line = (
                f"Rank {rank} | {student['name']} | "
                f"{student['percentage']:.2f}% | "
                f"Grade: {student['grade']}\n"
            )
            file.write(line)
            print(line, end="")
    print("\nRank list saved successfully.")


def find_subject_toppers(students):
    subject_marks = defaultdict(list)
    for student_id, student in students.items():
        for subject, marks in student["subjects"].items():
            subject_marks[subject].append((student["name"], marks))

    file_path = os.path.join(RESULT_FOLDER, "subject_toppers.txt")
    with open(file_path, "w", encoding="utf-8") as file:
        file.write("========== SUBJECT TOPPERS ==========\n\n")
        for subject, records in subject_marks.items():
            records.sort(key=lambda item: item[1], reverse=True)
            highest = records[0][1]
            toppers = [name for name, marks in records if marks == highest]
            line = f"{subject}: {', '.join(toppers)} ({highest} marks)\n"
            file.write(line)
            print(line, end="")
    print("\nSubject toppers saved successfully.")


def generate_result_cards(results):
    for student in results:
        safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", student["student_id"])
        file_path = os.path.join(CARDS_FOLDER, f"result_{safe_id}.txt")
        status = "FAIL" if student["failed"] else "PASS"
        with open(file_path, "w", encoding="utf-8") as file:
            file.write("====================================\n")
            file.write("          STUDENT RESULT CARD\n")
            file.write("====================================\n\n")
            file.write(f"Student ID: {student['student_id']}\n")
            file.write(f"Name: {student['name']}\n")
            file.write(f"Department: {student['department']}\n")
            file.write(f"Semester: {student['semester']}\n\n")
            file.write("SUBJECT-WISE MARKS\n")
            file.write("------------------------------------\n")
            for subject, marks in student["subjects"].items():
                file.write(f"{subject}: {marks}/100\n")
            file.write("------------------------------------\n")
            file.write(f"Total: {student['total']}/{student['maximum']}\n")
            file.write(f"Percentage: {student['percentage']:.2f}%\n")
            file.write(f"Grade: {student['grade']}\n")
            file.write(f"Attendance: {student['attendance']:.2f}%\n")
            file.write(f"Final Result: {status}\n")
            file.write("\n====================================\n")
    print("\nAll individual result cards generated successfully.")


def main():
    print("\n========================================")
    print(" STUDENT ATTENDANCE AND RESULT SYSTEM")
    print("========================================")

    students = load_students()
    if not students:
        print("No valid student records available.")
        return

    results = calculate_results(students)

    while True:
        print("\n--------------- MAIN MENU ---------------")
        print("1. Display Student Results")
        print("2. Show Attendance Defaulters")
        print("3. Show Failed Students")
        print("4. Generate Overall Rank List")
        print("5. Find Subject-wise Toppers")
        print("6. Generate Individual Result Cards")
        print("7. View Upcoming Exam Schedule")
        print("8. Exit")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            display_results(results)
        elif choice == "2":
            show_defaulters(results)
        elif choice == "3":
            show_failed_students(results)
        elif choice == "4":
            generate_rank_list(results)
        elif choice == "5":
            find_subject_toppers(students)
        elif choice == "6":
            generate_result_cards(results)
        elif choice == "7":
            show_exam_schedule()
        elif choice == "8":
            print("\nThank you for using the system!")
            break
        else:
            print("Invalid choice! Please select 1 to 8.")


if __name__ == "__main__":
    main()