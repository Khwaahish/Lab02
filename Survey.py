from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st


# ---------- Paths (safe for Streamlit Cloud + Gradescope) ----------
APP_DIR = Path(__file__).resolve().parents[1]  # Lab02 folder
CSV_PATH = APP_DIR / "data.csv"
JSON_PATH = APP_DIR / "data.json"


# ---------- JSON helpers ----------
def _default_json() -> dict:
    return {
        "meta": {
            "last_updated": None,
            "notes": "Auto-updated by Survey.py. Counts are used in Visuals.py.",
        },
        "counts": {
            "exercise_frequency": {
                "Never": 0,
                "1-2 times/week": 0,
                "3-5 times/week": 0,
                "Daily": 0,
            },
            "caffeine_category": {
                "0 cups": 0,
                "1-2 cups": 0,
                "3+ cups": 0,
            },
        },
    }


def load_json() -> dict:
    if not JSON_PATH.exists():
        data = _default_json()
        save_json(data)
        return data

    try:
        with JSON_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        data = _default_json()
        save_json(data)

    # Ensure required keys exist
    if "counts" not in data:
        data["counts"] = _default_json()["counts"]
    if "exercise_frequency" not in data["counts"]:
        data["counts"]["exercise_frequency"] = _default_json()["counts"]["exercise_frequency"]
    if "caffeine_category" not in data["counts"]:
        data["counts"]["caffeine_category"] = _default_json()["counts"]["caffeine_category"]
    if "meta" not in data:
        data["meta"] = _default_json()["meta"]

    return data


def save_json(data: dict) -> None:
    data["meta"]["last_updated"] = datetime.now().isoformat(timespec="seconds")
    with JSON_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def caffeine_to_category(cups: int) -> str:
    if cups <= 0:
        return "0 cups"
    if cups <= 2:
        return "1-2 cups"
    return "3+ cups"


# ---------- CSV helpers ----------
CSV_COLUMNS = [
    "timestamp",
    "name",
    "major",
    "hours_sleep",
    "stress_level",
    "caffeine_cups",
    "exercise_frequency",
]


def append_to_csv(row: dict) -> None:
    # Make sure the CSV exists with headers
    if not CSV_PATH.exists():
        pd.DataFrame(columns=CSV_COLUMNS).to_csv(CSV_PATH, index=False)

    df_row = pd.DataFrame([row], columns=CSV_COLUMNS)
    df_row.to_csv(CSV_PATH, mode="a", header=False, index=False)


# ---------- UI ----------
st.title("Survey: Student Habits")

st.markdown(
    """
Fill out the form below. When you submit:
- Your response is appended to **data.csv**
- Summary counts in **data.json** are updated for later graphs
"""
)

with st.form("survey_form", clear_on_submit=True):
    name = st.text_input("Name (string input required)", max_chars=40)
    major = st.text_input("Major", max_chars=60)

    hours_sleep = st.slider("Hours of sleep last night", min_value=0, max_value=12, value=7)
    stress_level = st.slider("Stress level (1 = low, 5 = high)", min_value=1, max_value=5, value=3)
    caffeine_cups = st.number_input("Caffeine cups today (integer)", min_value=0, max_value=20, value=0, step=1)

    exercise_frequency = st.selectbox(
        "Exercise frequency",
        ["Never", "1-2 times/week", "3-5 times/week", "Daily"],
        index=1,
    )

    submitted = st.form_submit_button("Submit response")


if submitted:
    name_clean = name.strip()
    major_clean = major.strip()

    # Basic validation: make sure at least the required string input is present
    if not name_clean:
        st.error("Please enter your name before submitting.")
        st.stop()

    # 1) Write to CSV
    row = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "name": name_clean,
        "major": major_clean if major_clean else "Undeclared/Other",
        "hours_sleep": int(hours_sleep),
        "stress_level": int(stress_level),
        "caffeine_cups": int(caffeine_cups),
        "exercise_frequency": exercise_frequency,
    }
    append_to_csv(row)

    # 2) Update JSON counts
    data = load_json()

    data["counts"]["exercise_frequency"][exercise_frequency] = (
        data["counts"]["exercise_frequency"].get(exercise_frequency, 0) + 1
    )

    caf_cat = caffeine_to_category(int(caffeine_cups))
    data["counts"]["caffeine_category"][caf_cat] = (
        data["counts"]["caffeine_category"].get(caf_cat, 0) + 1
    )

    save_json(data)

    st.success("Submitted! Your response was added to data.csv and data.json was updated.")

    # Optional: show the latest few rows so you can verify it works
    st.subheader("Latest responses (preview)")
    try:
        df = pd.read_csv(CSV_PATH)
        st.dataframe(df.tail(10), use_container_width=True)
    except Exception:
        st.warning("Could not read data.csv preview, but your submission may still have been written.")