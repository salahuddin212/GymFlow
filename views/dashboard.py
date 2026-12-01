"""Dashboard: this week at a glance, the strength chart and recent workouts."""

from datetime import date, timedelta
from html import escape

import streamlit as st

import analytics
from storage import StorageError, load_data, name_key
import ui

ui.inject_style()

try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

today = date.today()
workouts = data["workouts"]
goal = data["weekly_goal"]
this_week = analytics.week_workouts(workouts, today)
last_week = analytics.week_workouts(workouts, today - timedelta(days=7))
count = len(this_week)
week_volume = sum(analytics.session_volume(w) for w in this_week)
last_volume = sum(analytics.session_volume(w) for w in last_week)
week = analytics.week_days(workouts, today)
active_days = sum(1 for _, sessions in week if sessions)

ui.page_header("Dashboard", f"{today:%A}, {today:%B} {today.day} · your training at a glance")

# 1. Weekly goal: sessions against the target, as a thick progress bar
with st.container(key="gf-card-goal"):
    ui.card_header("Weekly goal", "views/records.py", "Edit target" if goal else "Set target")
    if goal:
        ui.html(
            '<div class="gf-split gf-wrap">'
            f'<div class="gf-big">{count}<span class="gf-of">/ {goal} sessions</span></div>'
            f"{ui.capsule(analytics.goal_fraction(count, goal))}</div>"
        )
    else:
        sessions = "session" if count == 1 else "sessions"
        ui.html(
            f'<div class="gf-big">{count}<span class="gf-of">{sessions} this week</span></div>'
            '<p class="gf-note">No weekly target yet. Set one to track completion.</p>'
        )
    ui.html(
        '<div class="gf-split gf-foot"><span class="gf-label">Total workouts</span>'
        f'<span class="gf-big" style="font-size:1.15rem">{len(workouts)}</span></div>'
    )

# 2. This week: three stats, each drawn as one ring, and the day shapes
goal_ring = analytics.goal_fraction(count, goal)
if last_volume > 0:
    volume_ring = min(week_volume / last_volume, 1.0)
    volume_of = f"/ {analytics.format_number(last_volume)} last week"
else:
    volume_ring = 1.0 if week_volume > 0 else 0.0
    volume_of = "kg·reps"
stats = [
    ("Sessions", f"{count}", f"/ {goal}" if goal else "no target"),
    ("Volume (kg·reps)", analytics.format_number(week_volume), volume_of),
    ("Active days", f"{active_days}", "/ 7"),
]
stats_html = "".join(
    f'<div class="gf-stat"><span class="gf-label">'
    f'<span class="gf-dot" style="opacity:{ui.ring_opacity(i)}"></span>{label}</span>'
    f'<span class="gf-big">{value}<span class="gf-of">{of}</span></span></div>'
    for i, (label, value, of) in enumerate(stats)
)

tiles = ""
for day, sessions_on_day in week:
    classes = "gf-day"
    if sessions_on_day:
        classes += " gf-on"
    if day == today:
        classes += " gf-today"
    tiles += f'<div class="{classes}"><small>{day:%a}</small><b>{day.day}</b></div>'

with st.container(key="gf-card-week"):
    ui.html(
        '<div class="gf-split"><span class="gf-heading">This week</span>'
        f'<span class="gf-label">{analytics.week_label(today)}</span></div>'
    )
    ui.html(
        f'<div class="gf-activity"><div>{stats_html}</div>'
        f"{ui.rings([goal_ring, volume_ring, active_days / 7])}</div>"
        f'<div class="gf-days">{tiles}</div>'
    )

if not workouts:
    with st.container(key="gf-card-empty"):
        ui.html('<div class="gf-heading">New here? Three steps to get started</div>')
        st.markdown(
            "1. **Workout Planner**: create a routine, for example *Push Day* with "
            "Bench Press, 3 sets of 8.\n"
            "2. **Workout Logger**: after training, record the reps and weight you "
            "actually did.\n"
            "3. **Dashboard** and **Progress & Goals**: see your week, your "
            "heaviest lifts and your trend."
        )
        st.page_link("views/routines.py", label="Start with the Workout Planner →")
    st.stop()

# 3. Strength chart: first exercise alphabetically that has weighted sets
records = analytics.personal_records(workouts)
with st.container(key="gf-card-chart"):
    if records:
        first = records[sorted(records)[0]]
        ui.card_header(f"{escape(first['name'])} · best set (kg)", "views/records.py")
        ui.html(
            f'<div class="gf-big gf-accent">{analytics.format_number(first["weight_kg"])}'
            '<span class="gf-of">kg personal record</span></div>'
        )
        points = analytics.strength_by_day(workouts, first["name"])
        st.altair_chart(ui.strength_chart(points, first["weight_kg"]), width="stretch")
    else:
        ui.card_header("Strength")
        ui.html(
            '<p class="gf-note">No weighted sets yet. '
            "The chart appears once a set has a load above 0 kg.</p>"
        )


# 4. Recent workouts, with the records each session set
def records_set_in(workout: dict) -> list:
    """Records whose heaviest set was lifted in this workout."""
    day = analytics.workout_date(workout)
    found = []
    for key, record in records.items():
        if record["date"] != day:
            continue
        for exercise in workout["exercises"]:
            if name_key(exercise["name"]) == key and any(
                s["weight_kg"] == record["weight_kg"] for s in exercise["sets"]
            ):
                found.append(record)
                break
    return found


def when(day: date) -> str:
    """"Today", "Yesterday" or a short date."""
    if day == today:
        return "Today"
    if day == today - timedelta(days=1):
        return "Yesterday"
    return ui.short_date(day)


rows = ""
for workout in analytics.newest_first(workouts)[:5]:
    # Saved names are escaped so typed text is shown, never run as HTML.
    details = ", ".join(escape(e["name"]) for e in workout["exercises"])
    details += "".join(
        f' · <span class="gf-accent">{escape(r["name"])} PR '
        f'{analytics.format_number(r["weight_kg"])} kg</span>'
        for r in records_set_in(workout)
    )
    rows += (
        f'<div class="gf-item"><div class="gf-icon">{ui.DUMBBELL}</div>'
        f'<div style="min-width:0"><div class="gf-label">{escape(workout["routine_name"])}</div>'
        f'<div class="gf-big">{analytics.format_number(analytics.session_volume(workout))}'
        '<span class="gf-of">kg·reps</span></div>'
        f'<div class="gf-item-sub">{details}</div></div>'
        f'<span class="gf-when">{when(analytics.workout_date(workout))} ›</span></div>'
    )

with st.container(key="gf-card-recent"):
    ui.card_header("Recent workouts", "views/history.py")
    ui.html(rows)
