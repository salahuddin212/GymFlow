"""Dashboard: this week at a glance, the strength chart and recent workouts."""

import math
from datetime import date
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import analytics
from storage import StorageError, load_data

ACCENT = st.get_option("theme.primaryColor") or "#D4EC5E"

# Page styles. Lines and muted text derive from the theme text color
# (currentColor), so the page reads correctly with whatever theme is set.
STYLE = f"""
<style>
.gf-stats {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.5rem;
  padding-bottom: 1.25rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid color-mix(in srgb, currentColor 14%, transparent);
}}
.gf-label {{ display: block; font-size: 0.85rem; opacity: 0.65; }}
.gf-value {{
  display: block;
  font-size: 1.75rem;
  font-weight: 600;
  line-height: 1.3;
  font-variant-numeric: tabular-nums;
}}
.gf-value small {{ font-size: 1rem; font-weight: 500; }}
.gf-hint {{ display: block; font-size: 0.8rem; opacity: 0.55; margin-top: 0.15rem; }}
.gf-heading {{ font-weight: 600; margin: 0 0 0.25rem; }}
.gf-section {{
  border-top: 1px solid color-mix(in srgb, currentColor 14%, transparent);
  padding-top: 1rem;
  margin-top: 0.5rem;
}}
.gf-recent {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; }}
.gf-row {{ display: flex; gap: 0.75rem; line-height: 1.9; }}
.gf-date {{ min-width: 3.5rem; opacity: 0.65; font-variant-numeric: tabular-nums; }}
.gf-pr {{ color: {ACCENT}; font-weight: 600; line-height: 1.9; }}
.gf-pr span {{ margin-left: 0.6rem; }}
.gf-note {{ opacity: 0.65; }}
</style>
"""


def short_date(day: date) -> str:
    """date(2026, 11, 23) -> "Nov 23"."""
    return f"{day:%b} {day.day}"


def stat(label: str, value: str, hint: str = "") -> str:
    """HTML for one labelled number in the top row."""
    hint_html = f'<span class="gf-hint">{hint}</span>' if hint else ""
    return (
        f'<div><span class="gf-label">{label}</span>'
        f'<span class="gf-value">{value}</span>{hint_html}</div>'
    )


def strength_chart(points: list) -> alt.Chart:
    """Line chart with one dot per day: x = date, y = best set (kg).

    The y axis moves in 10 kg steps with room below the data, so a 2.5 kg
    gain looks like the small step it is instead of filling the whole chart.
    """
    frame = pd.DataFrame(points, columns=["date", "weight_kg"])
    frame["date"] = pd.to_datetime(frame["date"])
    lightest, heaviest = frame["weight_kg"].min(), frame["weight_kg"].max()
    low = max(0, math.floor(lightest / 10) * 10 - 20)
    high = math.ceil(heaviest / 10) * 10
    if high == heaviest:
        high += 10
    base = alt.Chart(frame).encode(
        x=alt.X(
            "date:T",
            title=None,
            axis=alt.Axis(
                format="%b %d", values=list(frame["date"]), grid=False, ticks=False
            ),
        ),
        y=alt.Y(
            "weight_kg:Q",
            title=None,
            scale=alt.Scale(domain=[low, high]),
            axis=alt.Axis(tickMinStep=10, ticks=False, domain=False),
        ),
        tooltip=[
            alt.Tooltip("date:T", title="Date", format="%b %d, %Y"),
            alt.Tooltip("weight_kg:Q", title="Best set (kg)"),
        ],
    )
    line = base.mark_line(color=ACCENT, strokeWidth=1.5)
    dots = base.mark_point(color=ACCENT, filled=True, size=40, opacity=1)
    return (line + dots).properties(height=200).configure_view(stroke=None)


st.title("Dashboard")
st.markdown(STYLE, unsafe_allow_html=True)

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
goal_text = f"{len(this_week)} / {goal if goal else '–'}"
goal_hint = "" if goal else "Set a target in Progress &amp; Goals"
volume_text = f"{analytics.format_number(week_volume)} <small>kg·reps</small>"
st.markdown(
    '<div class="gf-stats">'
    + stat("Total workouts", str(len(workouts)))
    + stat("Weekly goal", goal_text, goal_hint)
    + stat("This week’s volume", volume_text)
    + "</div>",
    unsafe_allow_html=True,
)

if not workouts:
    st.markdown(
        '<p class="gf-note">No workouts yet. Log your first session in the Workout Logger.</p>',
        unsafe_allow_html=True,
    )
    st.stop()

# 2. Strength chart: first exercise alphabetically that has weighted sets
records = analytics.personal_records(workouts)
if records:
    chart_name = records[sorted(records)[0]]["name"]
    st.markdown(
        f'<p class="gf-heading">{escape(chart_name)} · best set (kg)</p>',
        unsafe_allow_html=True,
    )
    points = analytics.strength_by_day(workouts, chart_name)
    st.altair_chart(strength_chart(points), width="stretch")
else:
    st.markdown(
        '<p class="gf-note">No weighted sets yet. '
        "The chart appears once a set has a load above 0 kg.</p>",
        unsafe_allow_html=True,
    )

# 3. Recent workouts and personal record highlights.
# Saved names are escaped so text typed by the user is shown, never run as HTML.
recent_rows = "".join(
    f'<div class="gf-row"><span class="gf-date">{short_date(analytics.workout_date(w))}</span>'
    f"<span>{escape(w['routine_name'])}</span></div>"
    for w in analytics.newest_first(workouts)[:5]
)
record_rows = "".join(
    f'<div class="gf-pr">{escape(r["name"])} PR'
    f'<span>{analytics.format_number(r["weight_kg"])} kg</span></div>'
    for r in sorted(records.values(), key=lambda r: analytics.normalize_name(r["name"]))
)
st.markdown(
    '<div class="gf-section"><p class="gf-heading">Recent workouts</p>'
    f'<div class="gf-recent"><div>{recent_rows}</div><div>{record_rows}</div></div></div>',
    unsafe_allow_html=True,
)
