"""Student Attendance & Roll-Call Tracker backed by local JSON persistence."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

DATA_FILE = Path(__file__).resolve().parent / "attendance.json"


def current_timestamp() -> str:
    """Return the current local timestamp formatted for display and JSON storage."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def build_default_students() -> list[dict[str, Any]]:
    """Return 3 sample B.Tech student records for initial setup."""
    now = current_timestamp()
    return [
        {
            "id": 1,
            "name": "Aarav Sharma",
            "roll_no": "BT24CSE001",
            "status": "Present",
            "timestamp": now,
        },
        {
            "id": 2,
            "name": "Priya Nair",
            "roll_no": "BT24CSE002",
            "status": "Present",
            "timestamp": now,
        },
        {
            "id": 3,
            "name": "Rohan Verma",
            "roll_no": "BT24CSE003",
            "status": "Absent",
            "timestamp": now,
        },
    ]


def save_students(students: list[dict[str, Any]]) -> None:
    """Persist student records to attendance.json."""
    DATA_FILE.write_text(json.dumps(students, indent=2) + "\n", encoding="utf-8")


def ensure_data_file() -> None:
    """Create attendance.json with sample B.Tech students if it does not exist."""
    if not DATA_FILE.exists():
        save_students(build_default_students())


def load_students() -> list[dict[str, Any]]:
    """Load student records from attendance.json, auto-creating it if missing."""
    ensure_data_file()
    raw = DATA_FILE.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("attendance.json must contain a JSON array of student records.")
    return data


def next_student_id(students: list[dict[str, Any]]) -> int:
    """Compute the next unique integer student ID."""
    numeric_ids = [
        int(student["id"])
        for student in students
        if isinstance(student.get("id"), int) or str(student.get("id", "")).isdigit()
    ]
    return max(numeric_ids, default=0) + 1


def toggle_attendance(students: list[dict[str, Any]], student_id: Any) -> None:
    """Toggle a student's status between Present and Absent and update timestamp."""
    for student in students:
        if student["id"] == student_id:
            student["status"] = "Absent" if student["status"] == "Present" else "Present"
            student["timestamp"] = current_timestamp()
            break
    save_students(students)


def delete_student(students: list[dict[str, Any]], student_id: Any) -> list[dict[str, Any]]:
    """Remove a student by ID and persist the updated roster."""
    updated = [student for student in students if student["id"] != student_id]
    save_students(updated)
    return updated


st.set_page_config(
    page_title="Student Attendance & Roll-Call Tracker",
    page_icon=":material/how_to_reg:",
    layout="wide",
)

st.title("Student Attendance & Roll-Call Tracker", icon=":material/how_to_reg:")
st.caption("Track live classroom attendance with instant JSON persistence.")

try:
    students = load_students()
except (json.JSONDecodeError, ValueError) as exc:
    st.error(f"Could not read `attendance.json`: {exc}", icon=":material/error:")
    st.stop()

# --- Top Metrics ---
total_students = len(students)
present_count = sum(1 for student in students if student.get("status") == "Present")
attendance_pct = (present_count / total_students * 100.0) if total_students else 0.0

metric_cols = st.columns(3)
with metric_cols[0]:
    st.metric(
        "Total Students",
        total_students,
        icon=":material/groups:",
        border=True,
    )
with metric_cols[1]:
    st.metric(
        "Present Count",
        present_count,
        icon=":material/check_circle:",
        border=True,
    )
with metric_cols[2]:
    st.metric(
        "Live Attendance Percentage",
        f"{attendance_pct:.1f}%",
        icon=":material/percent:",
        border=True,
    )

# --- Add Student (Create) ---
st.subheader("Add student", icon=":material/person_add:")
with st.form("add_student_form", clear_on_submit=True):
    input_col1, input_col2, submit_col = st.columns([2, 2, 1], vertical_alignment="bottom")
    with input_col1:
        student_name = st.text_input("Student Name", placeholder="e.g., Ananya Gupta")
    with input_col2:
        roll_no = st.text_input("Roll Number", placeholder="e.g., BT24CSE004")
    with submit_col:
        submitted = st.form_submit_button(
            "Add Student",
            type="primary",
            icon=":material/add:",
            width="stretch",
        )

    if submitted:
        clean_name = student_name.strip()
        clean_roll = roll_no.strip()
        if not clean_name or not clean_roll:
            st.warning("Please enter both Student Name and Roll Number.", icon=":material/warning:")
        elif any(s.get("roll_no", "").strip().lower() == clean_roll.lower() for s in students):
            st.warning(
                f"A student with Roll Number `{clean_roll}` already exists.",
                icon=":material/warning:",
            )
        else:
            new_student = {
                "id": next_student_id(students),
                "name": clean_name,
                "roll_no": clean_roll,
                "status": "Present",
                "timestamp": current_timestamp(),
            }
            students.append(new_student)
            save_students(students)
            st.rerun()

# --- Live Roster & Toggle (Read, Update, Delete) ---
st.subheader("Live roster", icon=":material/fact_check:")

if not students:
    st.info("No students found in the roster. Add a student above to get started.", icon=":material/info:")
else:
    for student in students:
        sid = student["id"]
        is_present = student.get("status") == "Present"

        with st.container(border=True):
            col_name, col_roll, col_status, col_time, col_toggle, col_delete = st.columns(
                [2.2, 1.4, 1.3, 2.1, 1.8, 1.2],
                vertical_alignment="center",
            )

            with col_name:
                st.markdown(f"**{student['name']}**")
            with col_roll:
                st.markdown(f"`{student['roll_no']}`")
            with col_status:
                if is_present:
                    st.badge("Present", icon=":material/check_circle:", color="green")
                else:
                    st.badge("Absent", icon=":material/cancel:", color="red")
            with col_time:
                st.caption(f":material/schedule: {student['timestamp']}")
            with col_toggle:
                if is_present:
                    if st.button(
                        ":red[Mark Absent]",
                        key=f"toggle_{sid}",
                        icon=":material/person_off:",
                        width="stretch",
                    ):
                        toggle_attendance(students, sid)
                        st.rerun()
                else:
                    if st.button(
                        ":green[Mark Present]",
                        key=f"toggle_{sid}",
                        icon=":material/how_to_reg:",
                        width="stretch",
                    ):
                        toggle_attendance(students, sid)
                        st.rerun()
            with col_delete:
                if st.button(
                    "Delete",
                    key=f"delete_{sid}",
                    icon=":material/delete:",
                    width="stretch",
                ):
                    delete_student(students, sid)
                    st.rerun()

# --- Live JSON Inspector ---
with st.expander("Inspect Raw attendance.json", icon=":material/data_object:"):
    raw_json = DATA_FILE.read_text(encoding="utf-8") if DATA_FILE.exists() else "[]"
    st.code(raw_json, language="json")
