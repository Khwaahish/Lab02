from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt


# ---------- Paths ----------
APP_DIR = Path(__file__).resolve().parents[1]  # Lab02 folder
CSV_PATH = APP_DIR / "data.csv"
JSON_PATH = APP_DIR / "data.json"


# ---------- Loaders ----------
def load_csv() -> pd.DataFrame:
    if not CSV_PATH.exists():
        return pd.DataFrame()

    try:
        df = pd.read_csv(CSV_PATH)
    except Exception:
        return pd.DataFrame()

    # Ensure expected columns exist (avoid crashes)
    expected = {"major", "hours_sleep", "stress_level", "caffeine_cups", "exercise_frequency"}
    if not expected.issubset(set(df.columns)):
        return pd.DataFrame()

    # Clean types
    df["major"] = df["major"].fillna("Undeclared/Other").astype(str)
    df["hours_sleep"] = pd.to_numeric(df["hours_sleep"], errors="coerce")
    df["stress_level"] = pd.to_numeric(df["stress_level"], errors="coerce")
    df["caffeine_cups"] = pd.to_numeric(df["caffeine_cups"], errors="coerce")

    df = df.dropna(subset=["hours_sleep", "stress_level", "caffeine_cups"])
    return df


def load_json() -> dict:
    if not JSON_PATH.exists():
        return {}

    try:
        with JSON_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def caffeine_to_category(cups: int) -> str:
    if cups <= 0:
        return "0 cups"
    if cups <= 2:
        return "1-2 cups"
    return "3+ cups"


# ---------- Page ----------
st.set_page_config(page_title="Visuals", layout="wide")
st.title("Visualizations")

df = load_csv()
data = load_json()

if df.empty:
    st.warning("No CSV data found yet. Go to the Survey page and submit a few responses first.")
    st.stop()

# ============================================================
# Visualization 1 (STATIC) — JSON Bar Chart (different type: bar)
# ============================================================
st.header("1) Static Visualization (JSON): Exercise Frequency Counts")

exercise_counts = (
    data.get("counts", {})
        .get("exercise_frequency", {})
)

if not exercise_counts:
    st.info("No JSON exercise counts found yet. Submit survey responses (or check data.json).")
else:
    ex_labels = list(exercise_counts.keys())
    ex_values = list(exercise_counts.values())

    fig1, ax1 = plt.subplots()
    ax1.bar(ex_labels, ex_values)
    ax1.set_xlabel("Exercise Frequency")
    ax1.set_ylabel("Count")
    ax1.set_title("Exercise Frequency (from data.json)")

    plt.xticks(rotation=20, ha="right")
    st.pyplot(fig1, clear_figure=True)

st.caption("This graph is static: it uses only the stored JSON values and does not change with user input on this page.")


# ============================================================
# Visualization 2 (DYNAMIC) — CSV Scatter (different type: scatter)
# Two interactions + session state
# ============================================================
st.header("2) Dynamic Visualization (CSV): Sleep vs Stress Scatter Plot")

# Session state defaults
if "major_filter" not in st.session_state:
    st.session_state.major_filter = "All"
if "stress_range" not in st.session_state:
    st.session_state.stress_range = (1, 5)

majors = sorted(df["major"].unique().tolist())
major_options = ["All"] + majors

colA, colB = st.columns(2)

with colA:
    st.session_state.major_filter = st.selectbox(
        "Filter by major",
        options=major_options,
        index=major_options.index(st.session_state.major_filter)
        if st.session_state.major_filter in major_options else 0,
    )

with colB:
    st.session_state.stress_range = st.slider(
        "Filter by stress level range",
        min_value=1,
        max_value=5,
        value=st.session_state.stress_range,
    )

filtered = df.copy()
lo, hi = st.session_state.stress_range
filtered = filtered[(filtered["stress_level"] >= lo) & (filtered["stress_level"] <= hi)]

if st.session_state.major_filter != "All":
    filtered = filtered[filtered["major"] == st.session_state.major_filter]

# Extra credit metrics (update with filters)
mcol1, mcol2, mcol3 = st.columns(3)
with mcol1:
    st.metric("Filtered rows", int(len(filtered)))
with mcol2:
    st.metric("Mean sleep (filtered)", round(filtered["hours_sleep"].mean(), 2) if len(filtered) else "N/A")
with mcol3:
    st.metric("Median sleep (filtered)", round(filtered["hours_sleep"].median(), 2) if len(filtered) else "N/A")

fig2, ax2 = plt.subplots()
ax2.scatter(filtered["hours_sleep"], filtered["stress_level"])
ax2.set_xlabel("Hours of Sleep")
ax2.set_ylabel("Stress Level (1–5)")
ax2.set_title("Sleep vs Stress (from data.csv, filtered)")

st.pyplot(fig2, clear_figure=True)

st.caption(
    "Dynamic graph: it changes with (1) major filter and (2) stress range slider. "
    "Session state stores your selections so you can update repeatedly without resetting."
)


# ============================================================
# Visualization 3 (DYNAMIC) — CSV Pie (different type: pie)
# Two interactions + session state
# ============================================================
st.header("3) Dynamic Visualization (CSV): Caffeine Categories Pie Chart")

if "include_zero_caffeine" not in st.session_state:
    st.session_state.include_zero_caffeine = True
if "caffeine_grouping" not in st.session_state:
    st.session_state.caffeine_grouping = "Categories (0 / 1-2 / 3+)"

colC, colD = st.columns(2)

with colC:
    st.session_state.caffeine_grouping = st.radio(
        "Grouping mode",
        options=["Categories (0 / 1-2 / 3+)", "Exact cups (top 6 values)"],
        index=0 if st.session_state.caffeine_grouping == "Categories (0 / 1-2 / 3+)" else 1,
    )

with colD:
    st.session_state.include_zero_caffeine = st.checkbox(
        "Include 0-cup responses",
        value=st.session_state.include_zero_caffeine,
    )

caf_df = df.copy()

if not st.session_state.include_zero_caffeine:
    caf_df = caf_df[caf_df["caffeine_cups"] > 0]

fig3, ax3 = plt.subplots()

if len(caf_df) == 0:
    st.warning("No data left after filters for caffeine plot.")
else:
    if st.session_state.caffeine_grouping == "Categories (0 / 1-2 / 3+)":
        caf_df["caffeine_category"] = caf_df["caffeine_cups"].astype(int).apply(caffeine_to_category)
        counts = caf_df["caffeine_category"].value_counts()

        ax3.pie(counts.values, labels=counts.index, autopct="%1.1f%%")
        ax3.set_title("Caffeine Categories (from data.csv)")
    else:
        # Exact cups, show top 6 values, group rest as "Other"
        counts = caf_df["caffeine_cups"].astype(int).value_counts()
        top = counts.head(6)
        other_sum = counts.iloc[6:].sum()

        labels = top.index.astype(str).tolist()
        values = top.values.tolist()
        if other_sum > 0:
            labels.append("Other")
            values.append(int(other_sum))

        ax3.pie(values, labels=labels, autopct="%1.1f%%")
        ax3.set_title("Caffeine Cups (Top 6, from data.csv)")

    st.pyplot(fig3, clear_figure=True)

st.caption(
    "Dynamic graph: it changes with (1) grouping mode radio and (2) include-zero checkbox, "
    "with session state storing both settings."
)

st.divider()
st.subheader("Data Preview (optional)")
st.dataframe(df.tail(15), use_container_width=True)