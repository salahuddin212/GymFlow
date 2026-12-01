"""Progress & Goals: weekly target, personal record and strength by exercise."""

from datetime import date
from html import escape

import streamlit as st

import analytics
from storage import StorageError, load_data, update_data
import ui

ui.inject_style()
ui.page_header(
    "Progress & Goals",
    "Choose how many workouts you want per week, then follow your heaviest lift for each exercise.",
)

try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

# 1. Weekly target: a positive whole number saved through update_data
with st.container(key="gf-card-goal"):
    ui.card_header("Weekly target")
    with st.form("weekly_goal_form", border=False):
        target_col, button_col = st.columns([3, 1], vertical_alignment="bottom")
        target = target_col.number_input(
            "Weekly target (sessions)",
            min_value=1,
            step=1,
            value=data["weekly_goal"] or 1,
            label_visibility="collapsed",
        )
        submitted = button_col.form_submit_button("Save goal", type="primary", width="stretch")

    if submitted:

        def set_goal(saved: dict) -> None:
            saved["weekly_goal"] = int(target)

        try:
            data = update_data(set_goal)
            st.success(f"Weekly target saved: {int(target)} sessions.")
        except StorageError as error:
            st.error(f"Could not save the target: {error}")

    # Weekly completion: the true count in the text, the bar capped at 100%
    today = date.today()
    workouts = data["workouts"]
    goal = data["weekly_goal"]
    count = len(analytics.week_workouts(workouts, today))
    label = analytics.week_label(today)
    sessions = "session" if count == 1 else "sessions"

    if goal:
        ui.html(
            '<div class="gf-split gf-wrap">'
            f'<div><div class="gf-label">{label}</div>'
            f'<div class="gf-big">{count}<span class="gf-of">of {goal} sessions</span></div></div>'
            f"{ui.capsule(analytics.goal_fraction(count, goal))}</div>"
        )
    else:
        ui.html(
            f'<p class="gf-note">{label} · {count} {sessions} so far. '
            "Set a weekly target above to track completion.</p>"
        )

# 2. Exercise progress
names = analytics.exercise_names(workouts)
with st.container(key="gf-card-exercise"):
    ui.card_header("Exercise progress")
    if not names:
        ui.html(
            '<p class="gf-note">No workouts yet. Log a session in the Workout Logger to see progress.</p>'
        )
        st.stop()

    exercise_key = st.selectbox(
        "Exercise",
        options=list(names),
        format_func=names.get,
        key="records_exercise",
    )

    record = analytics.personal_records(workouts).get(exercise_key)
    if record is None:
        ui.html(
            f'<p class="gf-note">{escape(names[exercise_key])} has no weighted sets yet, '
            "so there is no record or chart. Bodyweight sets still count as workouts.</p>"
        )
        st.stop()

    record_day = record["date"]
    ui.html(
        '<div class="gf-split"><div>'
        '<div class="gf-label">Personal record</div>'
        f'<div class="gf-big gf-accent">{analytics.format_number(record["weight_kg"])}'
        '<span class="gf-of">kg</span></div></div>'
        f'<span class="gf-label">Set on {ui.short_date(record_day)}, {record_day.year}</span></div>'
    )
    ui.html('<div class="gf-label">Best set per day (kg)</div>')
    points = analytics.strength_by_day(workouts, names[exercise_key])
    st.altair_chart(ui.strength_chart(points, record["weight_kg"]), width="stretch")
