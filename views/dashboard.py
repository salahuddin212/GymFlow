"""Dashboard: this week at a glance, the strength chart and recent workouts."""

from datetime import date
from html import escape

import streamlit as st

import analytics
from storage import StorageError, load_data
from views import progress_ui as ui

ui.inject_style()
ui.page_title("Dashboard")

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

# 1. This week: the three numbers, the goal bar and one tile per day
goal_value = (
    f'{len(this_week)}<span class="gf-unit">/ {goal}</span>'
    if goal
    else f'{len(this_week)}<span class="gf-unit">/ –</span>'
)
if goal:
    goal_line = ui.goal_bar(analytics.goal_fraction(len(this_week), goal))
else:
    goal_line = '<p class="gf-note">No weekly target yet. Set one in Progress &amp; Goals.</p>'

tiles = ""
for day, sessions in analytics.week_days(workouts, today):
    classes = "gf-day"
    if sessions:
        classes += " gf-on"
    if day == today:
        classes += " gf-today"
    # Saved names are escaped so typed text is shown, never run as HTML.
    caption = escape(sessions[0]["routine_name"]) if sessions else "·"
    tiles += (
        f'<div class="{classes}"><small>{day:%a}</small><b>{day.day}</b>'
        f"<em>{caption}</em></div>"
    )

with st.container(key="gf-card-week"):
    ui.html(
        '<div class="gf-split"><span class="gf-label">This week</span>'
        f'<span class="gf-label">{analytics.week_label(today)}</span></div>'
        '<div class="gf-stats">'
        f'<div><div class="gf-label">Total workouts</div><div class="gf-num">{len(workouts)}</div></div>'
        f'<div><div class="gf-label">Weekly goal</div><div class="gf-num">{goal_value}</div></div>'
        '<div><div class="gf-label">This week’s volume</div><div class="gf-num">'
        f'{analytics.format_number(week_volume)}<span class="gf-unit">kg·reps</span></div></div>'
        "</div>"
        f"{goal_line}"
        f'<div class="gf-days">{tiles}</div>'
    )

if not workouts:
    with st.container(key="gf-card-empty"):
        ui.html(
            '<div class="gf-heading">No workouts yet</div>'
            '<p class="gf-note">Log your first session in the Workout Logger. '
            "Your chart and records will appear here.</p>"
        )
    st.stop()

# 2. Strength chart: first exercise alphabetically that has weighted sets
records = analytics.personal_records(workouts)
with st.container(key="gf-card-chart"):
    if records:
        first = records[sorted(records)[0]]
        ui.html(
            f'<div class="gf-split"><span class="gf-heading">{escape(first["name"])} '
            '<span class="gf-label" style="font-style:normal;font-weight:400">· best set (kg)</span></span>'
            '<span><span class="gf-label">PR</span> '
            f'<span class="gf-heading gf-accent">{analytics.format_number(first["weight_kg"])}</span>'
            '<span class="gf-unit">kg</span></span></div>'
        )
        points = analytics.strength_by_day(workouts, first["name"])
        st.altair_chart(ui.strength_chart(points, first["weight_kg"]), width="stretch")
    else:
        ui.html(
            '<div class="gf-heading">Strength</div>'
            '<p class="gf-note">No weighted sets yet. The chart appears once a set has a load above 0 kg.</p>'
        )


# 3. Recent workouts, with the records each session set
def records_set_in(workout: dict) -> list:
    """Records whose heaviest set was lifted in this workout."""
    day = analytics.workout_date(workout)
    found = []
    for key, record in records.items():
        if record["date"] != day:
            continue
        for exercise in workout["exercises"]:
            if analytics.normalize_name(exercise["name"]) == key and any(
                s["weight_kg"] == record["weight_kg"] for s in exercise["sets"]
            ):
                found.append(record)
                break
    return found


rows = ""
for workout in analytics.newest_first(workouts)[:5]:
    exercise_list = ", ".join(escape(e["name"]) for e in workout["exercises"])
    record_notes = "".join(
        f' · <span class="gf-accent">{escape(r["name"])} PR '
        f'{analytics.format_number(r["weight_kg"])} kg</span>'
        for r in records_set_in(workout)
    )
    rows += (
        '<div class="gf-row">'
        f'<span class="gf-label">{ui.short_date(analytics.workout_date(workout))}</span>'
        f'<div><div>{escape(workout["routine_name"])}</div>'
        f'<div class="gf-row-sub">{exercise_list}{record_notes}</div></div>'
        f'<span class="gf-num">{analytics.format_number(analytics.session_volume(workout))}'
        '<span class="gf-unit">kg·reps</span></span>'
        "</div>"
    )

with st.container(key="gf-card-recent"):
    ui.html(f'<div class="gf-heading" style="margin-bottom:0.4rem">Recent workouts</div>{rows}')
