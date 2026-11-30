"""Workout History — Student 2 (feature/workouts).

Browse saved workout snapshots, inspect one session's sets and volume, filter
the list by date and delete an incorrect session. Reads saved data through
storage.load_data and writes only through storage.update_data.
"""

from __future__ import annotations

from datetime import date

import streamlit as st

from storage import StorageError, load_data, update_data


# --------------------------------------------------------------------------
# Local helpers for the naming and date rules on page 05 of the handbook.
# Defined here rather than imported, because the shared storage contract
# guarantees only load_data, update_data, save_data and StorageError. The
# RULES are shared; the implementation is three lines, so this view stays
# independent of how storage happens to spell them internally.
# --------------------------------------------------------------------------

def normalize_name(name: object) -> str:
    """Trim and collapse whitespace, keeping the display spelling."""
    return " ".join(str(name).split())


def parse_iso_date(value: str) -> date:
    """Read a YYYY-MM-DD string from saved data."""
    return date.fromisoformat(value)

FROM_KEY = "history_from"
TO_KEY = "history_to"
SELECTED_KEY = "history_selected"
CONFIRM_KEY = "history_confirm_delete"
FLASH_KEY = "history_flash"


# --------------------------------------------------------------------------
# ordering and filtering
# --------------------------------------------------------------------------

def _ordered(workouts: list[dict]) -> list[dict]:
    """Newest date first; within a date, most recently saved first.

    The index in the saved list is the insertion order, so pairing it with the
    date breaks ties without needing a timestamp in the contract.
    """
    indexed = list(enumerate(workouts))
    indexed.sort(key=lambda pair: (parse_iso_date(pair[1]["date"]), pair[0]), reverse=True)
    return [workout for _, workout in indexed]


def _in_range(workout: dict, start: date | None, end: date | None) -> bool:
    """Both bounds inclusive. A blank bound is open."""
    workout_date = parse_iso_date(workout["date"])
    if start is not None and workout_date < start:
        return False
    if end is not None and workout_date > end:
        return False
    return True


def _format_volume(volume: float) -> str:
    return f"{volume:,.0f}" if float(volume).is_integer() else f"{volume:,.1f}"


def _session_label(workout: dict) -> str:
    shown = parse_iso_date(workout["date"])
    # Built by hand rather than with %-d / %#d, which are platform specific.
    return f"{shown:%b} {shown.day}, {shown.year} · {normalize_name(workout['routine_name'])}"


def _set_rows(workout: dict) -> list[dict]:
    """Flatten the snapshot into display rows, one per completed set."""
    rows = []
    for exercise in workout["exercises"]:
        for completed_set in exercise["sets"]:
            weight = completed_set["weight_kg"]
            rows.append(
                {
                    "Exercise": normalize_name(exercise["name"]),
                    "Reps": str(completed_set["reps"]),
                    "Weight (kg)": f"{weight:g}",
                }
            )
    return rows


# --------------------------------------------------------------------------
# deletion
# --------------------------------------------------------------------------

def _clear_filter() -> None:
    """Blank both bounds.

    Runs as an on_click callback, which Streamlit executes before the widgets
    are instantiated on the next run. Assigning these keys inline would raise
    StreamlitWidgetAlreadyInstantiatedError, because the date inputs above
    already own them by the time the button is reached.
    """
    st.session_state[FROM_KEY] = None
    st.session_state[TO_KEY] = None


def _delete(workout_id: str) -> bool:
    """Remove one session by ID. Returns False if it was already gone."""
    found = False

    def change(data: dict) -> None:
        nonlocal found
        remaining = [
            workout for workout in data["workouts"] if workout["id"] != workout_id
        ]
        found = len(remaining) != len(data["workouts"])
        data["workouts"] = remaining

    update_data(change)
    return found


# --------------------------------------------------------------------------
# page
# --------------------------------------------------------------------------

def render() -> None:
    st.title("Workout History")

    if flash := st.session_state.pop(FLASH_KEY, None):
        st.success(flash)

    try:
        data = load_data()
    except StorageError as error:
        st.error(f"Saved data could not be read: {error}")
        st.caption("The previous file is preserved. Fix or remove it, then reload.")
        return

    # The full log, untouched. Filtering below changes only what this page
    # shows: Dashboard and Progress & Goals always read every workout.
    workouts = data["workouts"]
    if not workouts:
        st.info("No workouts saved yet. Record one on the **Workout Logger** page.")
        return

    # ---- filter ----------------------------------------------------------
    columns = st.columns([1, 1, 1])
    start = columns[0].date_input("From", value=None, format="YYYY-MM-DD", key=FROM_KEY)
    end = columns[1].date_input("To", value=None, format="YYYY-MM-DD", key=TO_KEY)
    columns[2].markdown("<div style='height:1.75rem'></div>", unsafe_allow_html=True)
    columns[2].button("Clear filter", on_click=_clear_filter)

    if start is not None and end is not None and start > end:
        st.error("**From** must be on or before **To**. Adjust the dates to see results.")
        return

    matches = _ordered([w for w in workouts if _in_range(w, start, end)])

    if not matches:
        st.warning("No workouts match this date range.")
        st.caption(f"{len(workouts)} saved in total. Use **Clear filter** to see them all.")
        return

    # ---- select ----------------------------------------------------------
    labels = {workout["id"]: _session_label(workout) for workout in matches}
    st.subheader(f"Session · {len(matches)} match{'es' if len(matches) != 1 else ''}")
    selected_id = st.selectbox(
        "Session",
        options=list(labels),
        format_func=lambda workout_id: labels[workout_id],
        key=SELECTED_KEY,
        label_visibility="collapsed",
    )

    workout = next(item for item in matches if item["id"] == selected_id)

    # ---- inspect ---------------------------------------------------------
    headline = st.columns([2, 1])
    headline[0].metric("Routine", normalize_name(workout["routine_name"]))
    volume = sum(
        completed["reps"] * completed["weight_kg"]
        for exercise in workout["exercises"]
        for completed in exercise["sets"]
    )
    headline[1].metric("Volume", f"{_format_volume(volume)} kg·reps")

    st.dataframe(_set_rows(workout), hide_index=True)

    # ---- delete ----------------------------------------------------------
    if st.session_state.get(CONFIRM_KEY) != selected_id:
        if st.button("Delete session", type="secondary"):
            st.session_state[CONFIRM_KEY] = selected_id
            st.rerun()
        return

    st.warning(f"Delete **{labels[selected_id]}** permanently? This cannot be undone.")
    confirm = st.columns([1, 1, 4])
    if confirm[0].button("Confirm delete", type="primary"):
        st.session_state.pop(CONFIRM_KEY, None)
        try:
            removed = _delete(selected_id)
        except StorageError as error:
            st.error(f"The session was not deleted: {error}")
            return
        st.session_state.pop(SELECTED_KEY, None)
        st.session_state[FLASH_KEY] = (
            "Session deleted." if removed else "That session was already deleted."
        )
        st.rerun()
    if confirm[1].button("Cancel"):
        st.session_state.pop(CONFIRM_KEY, None)
        st.rerun()


render()
