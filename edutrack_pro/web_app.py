import csv
import os
import time
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory
from main import (
    load_students,
    calculate_results,
    load_exam_schedule,
    get_student_exam_schedules,
    ensure_exams_file,
    EXAMS_FILE,
    RESULT_FOLDER
)
from analysis import generate_performance_graph

app = Flask(__name__)

MIN_ATTENDANCE = 75


def get_project_data():
    """Load the existing CSV data and calculate student results."""
    students = load_students()
    results = calculate_results(students)
    return students, results

def get_attendance_percentage(student):
    held = student["held"]
    attended = student["attended"]
    if held == 0:
        return 0
    return round((attended / held) * 100, 2)


def build_tracker_records(students, results):
    """Build tracker records combining marks, attendance, and class totals."""
    result_lookup = {str(r["student_id"]): r for r in results}
    records = []

    for student_id, student in students.items():
        sid = str(student_id)
        res = result_lookup.get(sid, {})
        avg_marks = round(float(res.get("percentage", 0.0)), 2)
        attendance_pct = get_attendance_percentage(student)
        records.append({
            "student_id": sid,
            "name": student["name"],
            "department": student["department"],
            "semester": student["semester"],
            "average_marks": avg_marks,
            "attendance": attendance_pct,
            "held": student["held"],
            "attended": student["attended"],
            "failed": bool(res.get("failed", False)),
            "grade": res.get("grade", "N/A")
        })

    return records


@app.route("/results-files/<path:filename>")
def serve_result_file(filename):
    """Serve generated charts/CSVs from the results folder."""
    abs_results = os.path.abspath(RESULT_FOLDER)
    return send_from_directory(abs_results, filename)


@app.route("/api/performance-tracker")
def api_performance_tracker():
    """Return student marks and attendance data for the tracker."""
    students, results = get_project_data()
    records = build_tracker_records(students, results)
    graph_path = os.path.join(RESULT_FOLDER, "student_performance_graph.png")
    return jsonify({
        "students": records,
        "graph_available": os.path.exists(graph_path),
        "graph_url": url_for("serve_result_file", filename="student_performance_graph.png"),
        "threshold": MIN_ATTENDANCE
    })


@app.route("/analytics")
def analytics_page():
    students, results = get_project_data()
    records = build_tracker_records(students, results)
    graph_path = os.path.join(RESULT_FOLDER, "student_performance_graph.png")
    summary_path = os.path.join(RESULT_FOLDER, "student_performance_summary.csv")

    if not os.path.exists(graph_path) and records:
        generate_performance_graph(show_plot=False)

    graph_available = os.path.exists(graph_path)
    graph_version = int(os.path.getmtime(graph_path)) if graph_available else int(time.time())

    avg_class_marks = round(
        sum(r["average_marks"] for r in records) / len(records), 2
    ) if records else 0.0
    avg_class_attendance = round(
        sum(r["attendance"] for r in records) / len(records), 2
    ) if records else 0.0

    return render_template(
        "index.html",
        page="Graphical Analysis",
        tracker_records=records,
        avg_class_marks=avg_class_marks,
        avg_class_attendance=avg_class_attendance,
        graph_available=graph_available,
        graph_version=graph_version,
        summary_available=os.path.exists(summary_path),
        min_attendance=MIN_ATTENDANCE
    )


@app.route("/")
def dashboard():
    students, results = get_project_data()
    exams = load_exam_schedule()
    upcoming_exams = [e for e in exams if e["status"] == "Upcoming"]

    total_students = len(students)
    average_percentage = 0

    if results:
        average_percentage = round(
            sum(student["percentage"] for student in results) / len(results),
            2
        )

    defaulters = [
        {**student, "student_id": student_id}
        for student_id, student in students.items()
        if get_attendance_percentage(student) < MIN_ATTENDANCE
    ]

    failed_students = [
        student for student in results
        if student["failed"]
    ]

    return render_template(
        "index.html",
        page="Dashboard",
        total_students=total_students,
        average_percentage=average_percentage,
        total_defaulters=len(defaulters),
        total_failed=len(failed_students),
        upcoming_exams_count=len(upcoming_exams),
        next_exam=upcoming_exams[0] if upcoming_exams else None,
        students=students,
        results=results
    )


@app.route("/exam-schedule", methods=["GET", "POST"])
def exam_schedule_page():
    ensure_exams_file()
    error = None

    if request.method == "POST":
        exam_date = request.form.get("exam_date", "").strip()
        time_slot = request.form.get("time_slot", "").strip()
        subject_code = request.form.get("subject_code", "").strip().upper()
        subject = request.form.get("subject", "").strip()
        department = request.form.get("department", "").strip().upper()
        semester = request.form.get("semester", "").strip()
        room = request.form.get("room", "").strip()
        exam_type = request.form.get("exam_type", "End Semester Theory").strip()

        if not all([exam_date, time_slot, subject_code, subject, department, semester, room]):
            error = "Please fill in all fields for the official examination schedule."
        else:
            try:
                parsed_date = datetime.strptime(exam_date, "%Y-%m-%d")
                day_name = parsed_date.strftime("%A")

                existing_exams = load_exam_schedule()
                next_num = len(existing_exams) + 101
                exam_id = f"EX{next_num}"
                existing_ids = {e["exam_id"] for e in existing_exams}
                while exam_id in existing_ids:
                    next_num += 1
                    exam_id = f"EX{next_num}"

                fieldnames = [
                    "exam_id", "exam_date", "day", "time_slot",
                    "subject_code", "subject", "department",
                    "semester", "room", "exam_type"
                ]
                with open(EXAMS_FILE, "a", newline="", encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writerow({
                        "exam_id": exam_id,
                        "exam_date": exam_date,
                        "day": day_name,
                        "time_slot": time_slot,
                        "subject_code": subject_code,
                        "subject": subject,
                        "department": department,
                        "semester": semester,
                        "room": room,
                        "exam_type": exam_type
                    })

                return redirect(url_for("exam_schedule_page"))
            except ValueError:
                error = "Please provide a valid examination date."
            except OSError:
                error = "Unable to save the exam schedule to exams.csv."

    students, results = get_project_data()
    exams = load_exam_schedule()
    student_schedules = get_student_exam_schedules(students, exams)

    selected_dept = request.args.get("department", "ALL").strip()
    selected_sem = request.args.get("semester", "ALL").strip()

    departments = sorted({e["department"] for e in exams if e["department"]})
    semesters = sorted({str(e["semester"]) for e in exams if e["semester"]})

    filtered_exams = [
        e for e in exams
        if (selected_dept == "ALL" or e["department"].upper() == selected_dept.upper())
        and (selected_sem == "ALL" or str(e["semester"]) == selected_sem)
    ]

    return render_template(
        "index.html",
        page="Exam Schedule",
        exams=filtered_exams,
        all_exams_count=len(exams),
        student_schedules=student_schedules,
        total_students=len(students),
        departments=departments,
        semesters=semesters,
        selected_dept=selected_dept,
        selected_sem=selected_sem,
        today_date=datetime.now().strftime("%d %B %Y"),
        error=error
    )


@app.route("/delete-exam/<exam_id>", methods=["POST"])
def delete_exam(exam_id):
    ensure_exams_file()
    with open(EXAMS_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)

    remaining_rows = [
        row for row in rows
        if row["exam_id"].strip() != exam_id
    ]

    temp_file = EXAMS_FILE + ".tmp"
    with open(temp_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(remaining_rows)

    os.replace(temp_file, EXAMS_FILE)
    return redirect(url_for("exam_schedule_page"))


@app.route("/students")
def students_page():
    students, results = get_project_data()
    return render_template(
        "index.html",
        page="Students",
        students=students,
        results=results
    )


@app.route("/attendance")
def attendance_page():
    students, results = get_project_data()
    defaulters = [
        {
            **student,
            "student_id": student_id
        }
        for student_id, student in students.items()
        if get_attendance_percentage(student) < MIN_ATTENDANCE
    ]

    return render_template(
        "index.html",
        page="Attendance",
        students=students,
        results=results,
        defaulters=defaulters,
        get_attendance_percentage=get_attendance_percentage
    )


@app.route("/rankings")
def rankings_page():
    students, results = get_project_data()
    ranked_students = sorted(
        results,
        key=lambda student: (
            student["percentage"],
            student["total"]
        ),
        reverse=True
    )

    return render_template(
        "index.html",
        page="Rankings",
        students=students,
        results=ranked_students
    )


@app.route("/results")
def results_page():
    students, results = get_project_data()
    return render_template(
        "index.html",
        page="Results",
        students=students,
        results=results
    )


@app.route("/add-student", methods=["GET", "POST"])
def add_student():
    error = None

    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        semester_text = request.form.get("semester", "").strip()

        subjects = request.form.getlist("subject[]")
        marks_list = request.form.getlist("marks[]")
        held_list = request.form.getlist("held[]")
        attended_list = request.form.getlist("attended[]")

        if not all([student_id, name, department, semester_text]):
            error = "Please fill in all student details."
        elif not subjects or not (
            len(subjects) == len(marks_list) ==
            len(held_list) == len(attended_list)
        ):
            error = "Please enter complete details for every subject."
        else:
            try:
                semester = int(semester_text)
                if semester < 1:
                    raise ValueError

                new_rows = []
                seen_subjects = set()

                for subject, marks, held, attended in zip(
                    subjects, marks_list, held_list, attended_list
                ):
                    subject = subject.strip()
                    if not subject:
                        raise ValueError("Subject name cannot be empty.")
                    if subject.lower() in seen_subjects:
                        raise ValueError("A subject has been entered more than once.")
                    seen_subjects.add(subject.lower())

                    marks = int(marks)
                    held = int(held)
                    attended = int(attended)

                    if not 0 <= marks <= 100:
                        raise ValueError("Marks must be between 0 and 100.")
                    if held < 0 or attended < 0 or attended > held:
                        raise ValueError(
                            "Attendance values are invalid. Attended classes "
                            "cannot exceed classes held."
                        )

                    new_rows.append({
                        "student_id": student_id,
                        "name": name,
                        "department": department,
                        "semester": semester,
                        "subject": subject,
                        "marks": marks,
                        "classes_held": held,
                        "classes_attended": attended
                    })

                with open("students.csv", "r", newline="", encoding="utf-8") as file:
                    reader = csv.DictReader(file)
                    existing_ids = {
                        row["student_id"].strip()
                        for row in reader
                    }

                if student_id in existing_ids:
                    error = "This student ID already exists."
                else:
                    fieldnames = [
                        "student_id",
                        "name",
                        "department",
                        "semester",
                        "subject",
                        "marks",
                        "classes_held",
                        "classes_attended"
                    ]
                    with open("students.csv", "a", newline="", encoding="utf-8") as file:
                        writer = csv.DictWriter(file, fieldnames=fieldnames)
                        writer.writerows(new_rows)

                    generate_performance_graph(show_plot=False)
                    return redirect(url_for("students_page"))

            except ValueError as exc:
                error = str(exc) or "Please enter valid numeric values."
            except (TypeError, KeyError, OSError):
                error = "Could not save the student. Check your CSV file and try again."

    return render_template("index.html", page="Add Student", error=error)


@app.route("/edit-student/<student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    csv_file = "students.csv"
    fieldnames = [
        "student_id", "name", "department", "semester",
        "subject", "marks", "classes_held", "classes_attended"
    ]

    with open(csv_file, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    student_rows = [
        row for row in rows
        if row["student_id"].strip() == student_id
    ]

    if not student_rows:
        return "Student not found.", 404

    error = None

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        semester_text = request.form.get("semester", "").strip()

        subjects = request.form.getlist("subject[]")
        marks_list = request.form.getlist("marks[]")
        held_list = request.form.getlist("held[]")
        attended_list = request.form.getlist("attended[]")

        try:
            if not all([name, department, semester_text]):
                raise ValueError("Please complete all student details.")

            semester = int(semester_text)
            if semester < 1:
                raise ValueError("Semester must be at least 1.")

            if not subjects or not (
                len(subjects) == len(marks_list) ==
                len(held_list) == len(attended_list)
            ):
                raise ValueError("Please complete every subject row.")

            updated_rows = []
            seen_subjects = set()

            for subject, marks, held, attended in zip(
                subjects, marks_list, held_list, attended_list
            ):
                subject = subject.strip()
                if not subject:
                    raise ValueError("Subject name cannot be empty.")
                if subject.lower() in seen_subjects:
                    raise ValueError("Duplicate subject names are not allowed.")
                seen_subjects.add(subject.lower())

                marks = int(marks)
                held = int(held)
                attended = int(attended)

                if not 0 <= marks <= 100:
                    raise ValueError("Marks must be between 0 and 100.")
                if held < 0 or attended < 0 or attended > held:
                    raise ValueError("Please check the attendance values.")

                updated_rows.append({
                    "student_id": student_id,
                    "name": name,
                    "department": department,
                    "semester": semester,
                    "subject": subject,
                    "marks": marks,
                    "classes_held": held,
                    "classes_attended": attended
                })

            other_rows = [
                row for row in rows
                if row["student_id"].strip() != student_id
            ]

            temp_file = csv_file + ".tmp"
            with open(temp_file, "w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(other_rows + updated_rows)

            os.replace(temp_file, csv_file)
            generate_performance_graph(show_plot=False)
            return redirect(url_for("students_page"))

        except ValueError as exc:
            error = str(exc)

        student_rows = [
            {
                "student_id": student_id,
                "name": name,
                "department": department,
                "semester": semester_text,
                "subject": subject,
                "marks": marks,
                "classes_held": held,
                "classes_attended": attended
            }
            for subject, marks, held, attended in zip(
                subjects, marks_list, held_list, attended_list
            )
        ]

    student = student_rows[0]

    return render_template(
        "index.html",
        page="Edit Student",
        student=student,
        student_rows=student_rows,
        error=error
    )


@app.route("/delete-student/<student_id>", methods=["POST"])
def delete_student(student_id):
    csv_file = "students.csv"

    with open(csv_file, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = list(reader)

    remaining_rows = [
        row for row in rows
        if row["student_id"].strip() != student_id
    ]

    if len(remaining_rows) == len(rows):
        return "Student not found.", 404

    temp_file = csv_file + ".tmp"
    with open(temp_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(remaining_rows)

    os.replace(temp_file, csv_file)
    generate_performance_graph(show_plot=False)
    return redirect(url_for("students_page"))


@app.route("/toppers")
def toppers_page():
    subject_toppers = {}

    with open("students.csv", "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            subject = row["subject"]
            marks = float(row["marks"])
            if (
                subject not in subject_toppers
                or marks > subject_toppers[subject]["marks"]
            ):
                subject_toppers[subject] = {
                    "name": row["name"],
                    "student_id": row["student_id"],
                    "marks": marks
                }

    return render_template(
        "index.html",
        page="Subject Toppers",
        subject_toppers=subject_toppers
    )


@app.route("/result-card/<student_id>")
def result_card(student_id):
    students, results = get_project_data()
    student_result = next(
        (
            student for student in results
            if str(student["student_id"]) == str(student_id)
        ),
        None
    )

    if student_result is None:
        return "Student result not found.", 404

    return render_template(
        "index.html",
        page="Result Card",
        student=student_result
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)