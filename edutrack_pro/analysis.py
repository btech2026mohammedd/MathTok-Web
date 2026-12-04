import os
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_performance_graph(csv_path="students.csv", show_plot=False):
    df = pd.read_csv(csv_path)
    os.makedirs("results", exist_ok=True)

    df["marks"] = pd.to_numeric(df["marks"], errors="coerce")
    df["classes_held"] = pd.to_numeric(df["classes_held"], errors="coerce")
    df["classes_attended"] = pd.to_numeric(df["classes_attended"], errors="coerce")

    df = df.dropna(
        subset=["student_id", "name", "marks", "classes_held", "classes_attended"]
    )
    if df.empty:
        return None

    student_data = df.groupby(["student_id", "name"]).agg(
        average_marks=("marks", "mean"),
        total_classes=("classes_held", "sum"),
        attended_classes=("classes_attended", "sum")
    ).reset_index()

    student_data["attendance"] = (
        student_data["attended_classes"] /
        student_data["total_classes"].replace(0, np.nan)
    ) * 100
    student_data["attendance"] = student_data["attendance"].fillna(0).round(2)
    student_data["average_marks"] = student_data["average_marks"].round(2)
    student_data.to_csv("results/student_performance_summary.csv", index=False)

    x = np.arange(len(student_data))
    width = 0.35
    fig, ax = plt.subplots(figsize=(13, 7))

    marks_bars = ax.bar(
        x - width / 2,
        student_data["average_marks"],
        width,
        label="Average Marks",
        color="#4F81BD",
        edgecolor="black"
    )
    attendance_bars = ax.bar(
        x + width / 2,
        student_data["attendance"],
        width,
        label="Attendance %",
        color="#70AD47",
        edgecolor="black"
    )

    ax.bar_label(marks_bars, fmt="%.1f", padding=4, fontsize=9)
    ax.bar_label(attendance_bars, fmt="%.1f%%", padding=4, fontsize=9)

    student_labels = [
        f"{row.name}\nID: {row.student_id}"
        for row in student_data.itertuples()
    ]
    ax.set_xticks(x)
    ax.set_xticklabels(student_labels, fontsize=9)
    ax.set_title("EduTrack Pro - Student Performance Analysis", fontsize=16, fontweight="bold", pad=20)
    ax.set_xlabel("Students", fontsize=12, fontweight="bold")
    ax.set_ylabel("Percentage / Average Marks", fontsize=12)
    ax.set_ylim(0, 115)
    ax.set_yticks(np.arange(0, 101, 10))
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", fontsize=10)

    plt.tight_layout()
    plt.savefig("results/student_performance_graph.png", dpi=300, bbox_inches="tight")

    if show_plot:
        plt.show()
    else:
        plt.close(fig)

    return student_data


if __name__ == "__main__":
    matplotlib.use("TkAgg")
    generate_performance_graph(show_plot=True)