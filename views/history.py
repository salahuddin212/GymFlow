"""Workout History: browse saved sessions, filter by date, inspect and delete."""

from __future__ import annotations

from datetime import date

import streamlit as st

import ui
from analytics import format_number, newest_first, session_volume, workout_date
from storage import StorageError, load_data, update_data

FROM_KEY = "history_from"
TO_KEY = "history_to"
SELECTED_KEY = "history_selected"
CONFIRM_KEY = "history_confirm_delete"
FLASH_KEY = "history_flash"


def _in_range(workout: dict, start: date | None, end: date | None) -> bool:
    """Both ends are included. A blank end means no limit."""
    day = workout_date(workout)
    return (start is None or day >= start) and (end is None or day <= end)


def _session_label(workout: dict) -> str:
    day = workout_date(workout)
    return f"{ui.short_date(day)}, {day.year} · {workout['routine_name']}"


def _set_rows(workout: dict) -> list[dict]:
    """One table row per completed set."""
    return [
        {
            "Exercise": exercise["name"],
            "Reps": str(done["reps"]),
            "Weight (kg)": f"{done['weight_kg']:g}",
        }
        for exercise in workout["exercises"]
        for done in exercise["sets"]
    ]


def _clear_filter() -> None:
    # Runs as a button callback, i.e. before the date inputs are drawn.
    # Setting their keys later in the script would raise an error.
    st.session_state[FROM_KEY] = None
    st.session_state[TO_KEY] = None


def _delete(workout_id: str) -> bool:
    """Remove one session. Returns False if it was already gone."""
    found = False

    def change(data: dict) -> None:
        nonlocal found
        remaining = [w for w in data["workouts"] if w["id"] != workout_id]
        found = len(remaining) != len(data["workouts"])
        data["workouts"] = remaining

    update_data(change)
    return found


ui.page_header(
    "Workout History",
    "Every workout you have saved. Filter by date, open one to see its sets, "
    "or delete a mistake.",
)

if flash := st.session_state.pop(FLASH_KEY, None):
    st.success(flash)

try:
    workouts = load_data()["workouts"]
except StorageError as error:
    st.error(f"Saved data could not be read: {error}")
    st.caption("The file was left unchanged. Fix or remove it, then reload.")
    st.stop()

if not workouts:
    st.info("No workouts saved yet. Record one on the **Workout Logger** page.")
    st.stop()

# The filter only changes what this page lists. The Dashboard and
# Progress & Goals always use every saved workout.
from_col, to_col, clear_col = st.columns(3, vertical_alignment="bottom")
start = from_col.date_input("From", value=None, format="YYYY-MM-DD", key=FROM_KEY)
end = to_col.date_input("To", value=None, format="YYYY-MM-DD", key=TO_KEY)
clear_col.button("Clear filter", on_click=_clear_filter)

if start and end and start > end:
    st.error("**From** must be on or before **To**.")
    st.stop()

matches = newest_first([w for w in workouts if _in_range(w, start, end)])
if not matches:
    st.warning("No workouts match this date range.")
    st.caption(f"{len(workouts)} saved in total. Use **Clear filter** to see them all.")
    st.stop()

labels = {w["id"]: _session_label(w) for w in matches}
st.subheader(f"Session · {len(matches)} match{'es' if len(matches) != 1 else ''}")
selected_id = st.selectbox(
    "Session",
    options=list(labels),
    format_func=labels.get,
    key=SELECTED_KEY,
    label_visibility="collapsed",
)
workout = next(w for w in matches if w["id"] == selected_id)

routine_col, volume_col = st.columns([2, 1])
routine_col.metric("Routine", workout["routine_name"])
volume_col.metric("Volume", f"{format_number(session_volume(workout))} kg·reps")
st.dataframe(_set_rows(workout), hide_index=True)

if st.session_state.get(CONFIRM_KEY) != selected_id:
    if st.button("Delete session"):
        st.session_state[CONFIRM_KEY] = selected_id
        st.rerun()
    st.stop()

st.warning(f"Delete **{labels[selected_id]}** permanently? This cannot be undone.")
yes_col, no_col, _ = st.columns([1, 1, 4])
if yes_col.button("Confirm delete", type="primary"):
    st.session_state.pop(CONFIRM_KEY, None)
    try:
        removed = _delete(selected_id)
    except StorageError as error:
        st.error(f"The session was not deleted: {error}")
        st.stop()
    st.session_state.pop(SELECTED_KEY, None)
    st.session_state[FLASH_KEY] = (
        "Session deleted." if removed else "That session was already deleted."
    )
    st.rerun()
if no_col.button("Cancel"):
    st.session_state.pop(CONFIRM_KEY, None)
    st.rerun()
