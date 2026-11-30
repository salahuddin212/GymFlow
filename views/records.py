"""Progress & Goals: weekly target, personal record and strength by exercise."""

from datetime import date
from html import escape

import streamlit as st

import analytics
from storage import StorageError, load_data, update_data
from views import progress_ui as ui

ui.inject_style()
ui.page_title("Progress &amp; Goals")

try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

# 1. Weekly target: a positive whole number saved through update_data
with st.container(key="gf-card-goal"):
    with st.form("weekly_goal_form", border=False):
        target_col, button_col = st.columns([3, 1], vertical_alignment="bottom")
        target = target_col.number_input(
            "Weekly target (sessions)",
            min_value=1,
            step=1,
            value=data["weekly_goal"] or 1,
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
            f'<div class="gf-split"><span class="gf-label">{label}</span>'
            f'<span class="gf-num" style="font-size:1.35rem">{count}'
            f'<span class="gf-unit">of {goal} sessions</span></span></div>'
            + ui.goal_bar(analytics.goal_fraction(count, goal))
        )
    else:
        ui.html(
            f'<p class="gf-note">{label} · {count} {sessions} so far. '
            "Set a weekly target above to track completion.</p>"
        )

# 2. Exercise progress
names = analytics.exercise_names(workouts)
with st.container(key="gf-card-exercise"):
    if not names:
        ui.html(
            '<div class="gf-heading">Exercise progress</div>'
            '<p class="gf-note">No workouts yet. Log a session in the Workout Logger to see progress.</p>'
        )
        st.stop()

    select_col, record_col = st.columns([3, 1], vertical_alignment="bottom")
    exercise_key = select_col.selectbox(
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

    with record_col:
        ui.html(
            '<div style="text-align:right"><span class="gf-label">PR</span> '
            f'<span class="gf-num gf-accent">{analytics.format_number(record["weight_kg"])}</span>'
            '<span class="gf-unit">kg</span>'
            f'<div class="gf-label">{ui.short_date(record["date"])}, {record["date"].year}</div></div>'
        )

    ui.html('<div class="gf-label">Best set (kg)</div>')
    points = analytics.strength_by_day(workouts, names[exercise_key])
    st.altair_chart(ui.strength_chart(points, record["weight_kg"]), width="stretch")
