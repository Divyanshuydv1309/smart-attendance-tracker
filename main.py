# SMART ATTENDANCE TRACKER
# A simple menu-driven project for CSE101

import csv
import json
from datetime import datetime
from collections import Counter

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# ---------- CUSTOM EXCEPTION ----------
class InvalidRollNumberError(Exception):
    pass


# ---------- CLASSES ----------
class Student:
    def __init__(self, roll_no, name):
        roll_no = str(roll_no).strip().upper()
        if not roll_no.isalnum():
            raise InvalidRollNumberError("Roll number should contain letters/numbers only.")
        self.__roll_no = roll_no       # encapsulation
        self.name = name.strip()

    @property
    def roll_no(self):
        return self.__roll_no

    def show_details(self):
        return f"{self.roll_no} - {self.name}"


class ClassStudent(Student):          # inheritance
    def show_details(self):            # method overriding / polymorphism
        return f"Student: {self.roll_no} - {self.name}"


class Attendance:
    def __init__(self, roll_no, subject, day, status):
        self.roll_no = roll_no.upper()
        self.subject = subject.title()
        self.day = day
        self.status = status.upper()
        datetime.strptime(day, "%Y-%m-%d")
        if self.status not in ("P", "A"):
            raise ValueError("Enter P for Present or A for Absent.")


# ---------- FILE HANDLING ----------
STUDENT_FILE = "data/students.csv"
ATTENDANCE_FILE = "data/attendance.csv"
SUBJECT_FILE = "data/subjects.json"


def create_files():
    """Create the data files if they are not already present."""
    try:
        with open(STUDENT_FILE, "x", newline="") as f:
            csv.writer(f).writerow(["roll_no", "name"])
    except FileExistsError:
        pass

    try:
        with open(ATTENDANCE_FILE, "x", newline="") as f:
            csv.writer(f).writerow(["roll_no", "subject", "date", "status"])
    except FileExistsError:
        pass

    try:
        with open(SUBJECT_FILE, "x") as f:
            json.dump(["Python", "Mathematics", "Electronics"], f, indent=4)
    except FileExistsError:
        pass


def get_students():
    with open(STUDENT_FILE, newline="") as f:
        return list(csv.DictReader(f))


def get_attendance():
    with open(ATTENDANCE_FILE, newline="") as f:
        return list(csv.DictReader(f))


# ---------- MAIN FEATURES ----------
def add_student():
    try:
        roll = input("Enter roll number: ").strip()
        name = input("Enter student name: ").strip()

        student = ClassStudent(roll, name)
        students = get_students()

        # Set is used to check duplicate roll numbers.
        roll_numbers = {s["roll_no"] for s in students}
        if student.roll_no in roll_numbers:
            print("This roll number already exists.")
            return

        with open(STUDENT_FILE, "a", newline="") as f:
            csv.writer(f).writerow([student.roll_no, student.name])

        print("Student added successfully!")

    except InvalidRollNumberError as error:
        print("Error:", error)


def mark_attendance():
    students = get_students()
    if not students:
        print("Please add a student first.")
        return

    roll = input("Enter roll number: ").strip().upper()

    # List comprehension is used to find the student.
    found = [s for s in students if s["roll_no"] == roll]
    if not found:
        print("Student not found.")
        return

    with open(SUBJECT_FILE) as f:
        subjects = json.load(f)

    print("Available subjects:", ", ".join(subjects))
    subject = input("Enter subject: ").strip().title()

    if subject not in subjects:
        print("Invalid subject.")
        return

    day = input("Enter date (YYYY-MM-DD): ").strip()
    status = input("Enter P for Present or A for Absent: ").strip().upper()

    try:
        record = Attendance(roll, subject, day, status)

        # Tuple is used as a unique attendance key.
        attendance = get_attendance()
        keys = {(a["roll_no"], a["subject"], a["date"]) for a in attendance}
        key = (record.roll_no, record.subject, record.day)

        if key in keys:
            print("Attendance is already marked for this date.")
            return

        with open(ATTENDANCE_FILE, "a", newline="") as f:
            csv.writer(f).writerow([record.roll_no, record.subject, record.day, record.status])

        print("Attendance saved successfully!")

    except ValueError as error:
        print("Invalid input:", error)


def calculate_percentage(present, total):
    if total == 0:
        return 0
    return (present / total) * 100


def recursive_count(records):
    """Count attendance records using recursion."""
    if len(records) == 0:
        return 0
    return 1 + recursive_count(records[1:])


def show_report():
    students = get_students()
    attendance = get_attendance()

    if not attendance:
        print("No attendance records available.")
        return

    # Dictionary stores each student's present and total classes.
    report = {}
    for student in students:
        report[student["roll_no"]] = {
            "name": student["name"],
            "present": 0,
            "total": 0
        }

    # Counter counts attendance records subject-wise.
    subject_count = Counter()

    for item in attendance:
        roll = item["roll_no"]
        if roll in report:
            report[roll]["total"] += 1
            if item["status"] == "P":
                report[roll]["present"] += 1
            subject_count[item["subject"]] += 1

    result = []
    for roll, info in report.items():
        percent = calculate_percentage(info["present"], info["total"])
        result.append({
            "roll_no": roll,
            "name": info["name"],
            "present": info["present"],
            "total": info["total"],
            "percentage": round(percent, 2)
        })

    # Lambda is used to sort by attendance percentage.
    result = sorted(result, key=lambda x: x["percentage"], reverse=True)

    print("\n----- ATTENDANCE REPORT -----")
    print("Roll No   Name                 Present  Total  Percentage")
    for item in result:
        print(f'{item["roll_no"]:<9} {item["name"]:<20} '
              f'{item["present"]:<8} {item["total"]:<6} {item["percentage"]:.2f}%')

    print("\nStudents below 75% attendance:")
    defaulters = [x for x in result if x["total"] > 0 and x["percentage"] < 75]
    if defaulters:
        for student in defaulters:
            print(student["name"], "-", student["percentage"], "%")
    else:
        print("No defaulters.")

    print("\nSubject record count:", dict(subject_count))
    print("Total attendance records (recursion):", recursive_count(attendance))


def make_charts():
    """Use Pandas, NumPy and Matplotlib for simple data analysis."""
    data = pd.read_csv(ATTENDANCE_FILE)
    students = pd.read_csv(STUDENT_FILE)

    # Clean missing values and duplicate rows.
    data = data.dropna()
    data = data.drop_duplicates(subset=["roll_no", "subject", "date"])
    data["status"] = data["status"].astype(str).str.upper()
    data = data[data["status"].isin(["P", "A"])]
    data = data[data["roll_no"].isin(students["roll_no"])]

    if data.empty:
        print("No data available for charts.")
        return

    # Group records by student.
    grouped = data.groupby("roll_no").agg(
        total=("status", "count"),
        present=("status", lambda x: (x == "P").sum())
    ).reset_index()

    grouped["percentage"] = grouped["present"] / grouped["total"] * 100

    # NumPy calculations.
    average = np.mean(grouped["percentage"])
    highest = np.max(grouped["percentage"])
    lowest = np.min(grouped["percentage"])

    print("\nDATA ANALYSIS")
    print("Average attendance:", round(float(average), 2), "%")
    print("Highest attendance:", round(float(highest), 2), "%")
    print("Lowest attendance:", round(float(lowest), 2), "%")

    # Chart 1: attendance percentage of students.
    plt.figure(figsize=(8, 4))
    plt.bar(grouped["roll_no"], grouped["percentage"])
    plt.title("Student Attendance Percentage")
    plt.xlabel("Roll Number")
    plt.ylabel("Attendance (%)")
    plt.ylim(0, 100)
    plt.tight_layout()
    plt.savefig("reports/student_attendance.png")
    plt.close()

    # Chart 2: present and absent records by subject.
    subject_data = data.groupby(["subject", "status"]).size().unstack(fill_value=0)
    subject_data.plot(kind="bar", title="Present and Absent by Subject")
    plt.xlabel("Subject")
    plt.ylabel("Number of Records")
    plt.tight_layout()
    plt.savefig("reports/subject_attendance.png")
    plt.close()

    # Chart 3: day-wise attendance trend.
    daily = data.groupby("date")["status"].apply(
        lambda x: (x == "P").mean() * 100
    )
    plt.figure(figsize=(8, 4))
    plt.plot(daily.index, daily.values, marker="o")
    plt.title("Day-wise Attendance Trend")
    plt.xlabel("Date")
    plt.ylabel("Present (%)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("reports/daily_trend.png")
    plt.close()

    with open("reports/insights.txt", "w") as f:
        f.write("SMART ATTENDANCE TRACKER - INSIGHTS\n")
        f.write(f"Average attendance: {average:.2f}%\n")
        f.write(f"Highest attendance: {highest:.2f}%\n")
        f.write(f"Lowest attendance: {lowest:.2f}%\n")
        f.write(f"Total cleaned records: {len(data)}\n")

    print("Three charts and insights saved in the reports folder.")


# ---------- MENU ----------
def main():
    create_files()

    while True:
        print("\n===== SMART ATTENDANCE TRACKER =====")
        print("1. Add Student")
        print("2. Mark Attendance")
        print("3. View Attendance Report")
        print("4. Generate Charts and Analysis")
        print("5. Exit")

        try:
            choice = int(input("Enter your choice: "))
        except ValueError:
            print("Please enter a number.")
            continue

        if choice == 1:
            add_student()
        elif choice == 2:
            mark_attendance()
        elif choice == 3:
            show_report()
        elif choice == 4:
            make_charts()
        elif choice == 5:
            print("Thank you!")
            break
        else:
            print("Invalid choice. Select 1 to 5.")


if __name__ == "__main__":
    main()
