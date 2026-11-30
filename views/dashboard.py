"""Dashboard: this week at a glance, the strength chart and recent workouts."""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

import analytics
from storage import StorageError, load_data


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


st.title("Dashboard")

try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

today = date.today()
workouts = data["workouts"]
goal = data["weekly_goal"]
this_week = analytics.week_workouts(workouts, today)
week_volume = sum(analytics.session_volume(w) for w in this_week)

# 1. Summarize the week
total_col, goal_col, volume_col = st.columns(3)
total_col.metric("Total workouts", len(workouts))
goal_col.metric("Weekly goal", f"{len(this_week)} / {goal if goal else '–'}")
volume_col.metric("This week's volume", f"{analytics.format_number(week_volume)} kg·reps")

if not goal:
    st.caption("No weekly target yet. Set one in Progress & Goals.")

if not workouts:
    st.info("No workouts logged yet. Record your first session in the Workout Logger.")
    st.stop()

# 2. Strength chart: first exercise alphabetically that has weighted sets
records = analytics.personal_records(workouts)
if records:
    first_key = sorted(records)[0]
    chart_name = records[first_key]["name"]
    st.subheader(f"{chart_name} · best set (kg)")
    points = analytics.strength_by_day(workouts, chart_name)
    st.altair_chart(strength_chart(points), width="stretch")
else:
    st.info("No weighted sets yet. The strength chart appears once you log a load above 0 kg.")

# 3. Recent workouts and personal record highlights
st.subheader("Recent workouts")
recent_col, records_col = st.columns(2)
with recent_col:
    for workout in analytics.newest_first(workouts)[:5]:
        day = analytics.workout_date(workout)
        st.markdown(f"{day:%b} {day.day} &nbsp; {workout['routine_name']}")
with records_col:
    for record in sorted(records.values(), key=lambda r: analytics.normalize_name(r["name"])):
        weight = analytics.format_number(record["weight_kg"])
        st.markdown(f":primary[**{record['name']} PR** &nbsp; **{weight} kg**]")
