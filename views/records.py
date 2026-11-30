"""Progress & Goals: weekly target, personal record and strength by exercise."""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

import analytics
from storage import StorageError, load_data, update_data


def strength_chart(points: list) -> alt.Chart:
    """Line chart with one dot per day: x = date, y = best set (kg)."""
    frame = pd.DataFrame(points, columns=["date", "weight_kg"])
    frame["date"] = pd.to_datetime(frame["date"])
    base = alt.Chart(frame).encode(
        x=alt.X(
            "date:T",
            title=None,
            axis=alt.Axis(format="%b %d", values=list(frame["date"]), grid=False),
        ),
        y=alt.Y(
            "weight_kg:Q",
            title=None,
            scale=alt.Scale(zero=False, padding=30),
            axis=alt.Axis(tickCount=3),
        ),
        tooltip=[
            alt.Tooltip("date:T", title="Date", format="%b %d, %Y"),
            alt.Tooltip("weight_kg:Q", title="Best set (kg)"),
        ],
    )
    color = st.get_option("theme.primaryColor") or "#D4EC5E"
    line = base.mark_line(color=color)
    dots = base.mark_point(color=color, filled=True, size=60, opacity=1)
    return (line + dots).properties(height=240)


st.title("Progress & Goals")

try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

# 1. Weekly target: a positive whole number saved through update_data
with st.form("weekly_goal_form"):
    target_col, button_col = st.columns([2, 1], vertical_alignment="bottom")
    target = target_col.number_input(
        "Weekly target (sessions)",
        min_value=1,
        step=1,
        value=data["weekly_goal"] or 1,
    )
    submitted = button_col.form_submit_button("Save goal", type="primary")

if submitted:

    def set_goal(saved: dict) -> None:
        saved["weekly_goal"] = int(target)

    try:
        data = update_data(set_goal)
        st.success(f"Weekly target saved: {int(target)} sessions.")
    except StorageError as error:
        st.error(f"Could not save the target: {error}")

# Weekly completion: true count in the text, bar capped at 100%
today = date.today()
workouts = data["workouts"]
goal = data["weekly_goal"]
count = len(analytics.week_workouts(workouts, today))
label = analytics.week_label(today)

if goal:
    st.progress(
        analytics.goal_fraction(count, goal),
        text=f"{label} · {count} of {goal} sessions",
    )
else:
    sessions = "session" if count == 1 else "sessions"
    st.info(
        f"{label} · {count} {sessions} so far. "
        "Set a weekly target above to track completion."
    )

# 2. Exercise progress
names = analytics.exercise_names(workouts)
if not names:
    st.info("No workouts logged yet. Record a session in the Workout Logger to see progress.")
    st.stop()

select_col, record_col = st.columns([2, 1], vertical_alignment="bottom")
exercise_key = select_col.selectbox(
    "Exercise",
    options=list(names),
    format_func=names.get,
    key="records_exercise",
)

record = analytics.personal_records(workouts).get(exercise_key)
if record is None:
    st.info(
        f"{names[exercise_key]} has no weighted sets yet, so there is no record or chart. "
        "Bodyweight sets still count as workouts."
    )
    st.stop()

record_day = record["date"]
with record_col:
    st.markdown(f"### :primary[PR &nbsp; {analytics.format_number(record['weight_kg'])} kg]")
    st.caption(f"Set on {record_day:%b} {record_day.day}, {record_day.year}")
st.caption("Best set (kg)")
points = analytics.strength_by_day(workouts, names[exercise_key])
st.altair_chart(strength_chart(points), width="stretch")
