"""Workout Logger — Student 2 (feature/workouts).

Record the sets actually completed for one routine on one date, and save them
as a single immutable snapshot. Reads and writes saved data only through
storage.load_data and storage.update_data.
"""

from __future__ import annotations

import uuid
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


def name_key(name: object) -> str:
    """Comparison key for an exercise or routine name."""
    return normalize_name(name).casefold()

# Session-state keys. Namespaced so they cannot collide with another view.
ROUTINE_KEY = "logger_routine_id"
DRAFT_KEY = "logger_draft_id"
FLASH_KEY = "logger_flash"


class StaleRoutineError(Exception):
    """The routine changed on disk while the draft was being filled in."""


# --------------------------------------------------------------------------
# draft lifecycle
# --------------------------------------------------------------------------

def _new_draft() -> str:
    """Mint one workout ID for the draft now on screen."""
    st.session_state[DRAFT_KEY] = str(uuid.uuid4())
    return st.session_state[DRAFT_KEY]


def _draft_id() -> str:
    if DRAFT_KEY not in st.session_state:
        return _new_draft()
    return st.session_state[DRAFT_KEY]


def _reset_draft_if_routine_changed(routine_id: str) -> None:
    """A different routine means a different plan, so start a fresh draft."""
    if st.session_state.get(ROUTINE_KEY) != routine_id:
        st.session_state[ROUTINE_KEY] = routine_id
        _new_draft()


# --------------------------------------------------------------------------
# plan -> rows
# --------------------------------------------------------------------------

def _plan_signature(routine: dict) -> tuple:
    """Identity of a plan: which exercises, how many sets, what target reps."""
    return tuple(
        (name_key(exercise["name"]), exercise["sets"], exercise["reps"])
        for exercise in routine["exercises"]
    )


def _plan_rows(routine: dict) -> list[dict]:
    """One row per planned set, in plan order."""
    rows = []
    for exercise in routine["exercises"]:
        display = normalize_name(exercise["name"])
        for set_number in range(1, exercise["sets"] + 1):
            rows.append(
                {
                    "exercise": display,
                    "set_number": set_number,
                    "target_reps": exercise["reps"],
                    "label": f"{display} / {set_number}",
                }
            )
    return rows


def _tidy_weight(value: float) -> float | int:
    """Store 60 rather than 60.0, but keep 62.5 intact."""
    return int(value) if float(value).is_integer() else float(value)


def _build_snapshot(
    workout_id: str,
    workout_date: date,
    routine: dict,
    completed: list[dict],
) -> dict:
    """Group the checked rows into the saved workout record."""
    by_exercise: dict[str, dict] = {}
    # Sort by set number so the saved sets read in the order they were planned,
    # whatever order the rows were checked in.
    for row in sorted(completed, key=lambda item: item["set_number"]):
        key = name_key(row["exercise"])
        entry = by_exercise.setdefault(key, {"name": row["exercise"], "sets": []})
        entry["sets"].append(
            {"reps": int(row["reps"]), "weight_kg": _tidy_weight(row["weight"])}
        )

    # Keep plan order for the exercises that actually have completed sets.
    exercises = [
        by_exercise[name_key(planned["name"])]
        for planned in routine["exercises"]
        if name_key(planned["name"]) in by_exercise
    ]

    return {
        "id": workout_id,
        "date": workout_date.isoformat(),
        "routine_id": routine["id"],
        "routine_name": normalize_name(routine["name"]),
        "exercises": exercises,
    }


# --------------------------------------------------------------------------
# the write
# --------------------------------------------------------------------------

def _save(
    workout_id: str,
    workout_date: date,
    routine_id: str,
    signature: tuple,
    completed: list[dict],
) -> bool:
    """Commit one snapshot. Returns False when this draft was already saved."""
    already_saved = False

    def change(data: dict) -> None:
        nonlocal already_saved

        # A rerun or a second tab must not append the same workout twice.
        if any(workout["id"] == workout_id for workout in data["workouts"]):
            already_saved = True
            return

        # Re-read the plan inside the update: the Planner may have changed it.
        routine = next(
            (item for item in data["routines"] if item["id"] == routine_id), None
        )
        if routine is None:
            raise StaleRoutineError("This routine was deleted while you were logging.")
        if _plan_signature(routine) != signature:
            raise StaleRoutineError("This routine's plan changed while you were logging.")

        data["workouts"].append(
            _build_snapshot(workout_id, workout_date, routine, completed)
        )

    update_data(change)
    return not already_saved


# --------------------------------------------------------------------------
# page
# --------------------------------------------------------------------------

def render() -> None:
    st.title("Workout Logger")

    if flash := st.session_state.pop(FLASH_KEY, None):
        st.success(flash)

    try:
        data = load_data()
    except StorageError as error:
        st.error(f"Saved data could not be read: {error}")
        st.caption("The previous file is preserved. Fix or remove it, then reload.")
        return

    routines = data["routines"]
    if not routines:
        st.info("No routines yet. Create one on the **Workout Planner** page first.")
        return

    # The routine selector sits OUTSIDE the form: picking a routine has to
    # rerun the script so the set rows below can be rebuilt from its plan.
    labels = {routine["id"]: normalize_name(routine["name"]) for routine in routines}
    selected_id = st.selectbox(
        "Routine",
        options=list(labels),
        format_func=lambda routine_id: labels[routine_id],
        key="logger_routine_select",
    )
    _reset_draft_if_routine_changed(selected_id)

    routine = next(item for item in routines if item["id"] == selected_id)
    signature = _plan_signature(routine)
    rows = _plan_rows(routine)
    draft_id = _draft_id()

    with st.form(f"logger_form_{draft_id}"):
        workout_date = st.date_input(
            "Workout date",
            value=date.today(),
            max_value=date.today(),
            format="YYYY-MM-DD",
        )

        header = st.columns([3, 1.2, 1.4, 0.8])
        header[0].markdown("**Exercise / set**")
        header[1].markdown("**Reps**")
        header[2].markdown("**Weight (kg)**")
        header[3].markdown("**Done**")

        entries = []
        for index, row in enumerate(rows):
            # draft_id in the key means a new draft gets fresh, empty widgets,
            # while a failed save keeps everything the user typed.
            cells = st.columns([3, 1.2, 1.4, 0.8])
            cells[0].write(row["label"])
            reps = cells[1].number_input(
                row["label"] + " reps",
                min_value=1,
                step=1,
                value=row["target_reps"],
                key=f"reps_{draft_id}_{index}",
                label_visibility="collapsed",
            )
            weight = cells[2].number_input(
                row["label"] + " weight",
                min_value=0.0,
                step=0.5,
                value=0.0,
                format="%.1f",
                key=f"weight_{draft_id}_{index}",
                label_visibility="collapsed",
            )
            done = cells[3].checkbox(
                row["label"] + " done",
                value=False,
                key=f"done_{draft_id}_{index}",
                label_visibility="collapsed",
            )
            entries.append({**row, "reps": reps, "weight": weight, "done": done})

        submitted = st.form_submit_button("Save workout", type="primary")

    if not submitted:
        return

    if workout_date > date.today():
        st.error("A workout cannot be dated in the future.")
        return

    completed = [entry for entry in entries if entry["done"]]
    if not completed:
        st.error("Check **Done** on at least one set before saving.")
        return

    invalid = [
        entry["label"]
        for entry in completed
        if int(entry["reps"]) <= 0 or float(entry["weight"]) < 0
    ]
    if invalid:
        st.error("Fix these rows: " + ", ".join(invalid))
        return

    try:
        saved = _save(draft_id, workout_date, selected_id, signature, completed)
    except StaleRoutineError as error:
        st.warning(f"{error} Pick the routine again to reload its plan.")
        st.session_state.pop(ROUTINE_KEY, None)
        return
    except StorageError as error:
        st.error(f"The workout was not saved: {error}")
        return

    if not saved:
        st.info("This workout was already saved. Nothing was added.")
        return

    # Success: clear the draft by minting a new ID, which gives the form a
    # fresh set of widget keys on the next run.
    _new_draft()
    st.session_state[FLASH_KEY] = "Workout saved."
    st.rerun()


render()
