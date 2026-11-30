"""Workout Planner page (Student 1).

Create, edit and delete routines. Each routine has a name and a list of
exercises with planned sets and target reps.

How the page keeps its state:
- `planner_selected` holds the routine being edited (its ID, or NEW).
- The draft for that routine lives in widget keys that start with
  "planner:<routine id>:", so two routines never share a widget.
- Buttons use on_click callbacks. A callback runs before the page redraws,
  which is the only moment Streamlit lets us reset widget values.
- Nothing reaches the disk until Save or Delete calls storage.update_data.
"""

from __future__ import annotations

import uuid

import streamlit as st

from storage import StorageError, clean_name, load_data, name_key, new_id, update_data

NEW = "__new__"          # selection value meaning "a routine not saved yet"
SELECTED = "planner_selected"
LOADED = "planner_loaded"  # which selection the current draft was loaded for
FLASH = "planner_flash"    # (kind, message) shown once after a callback
CONFIRM = "planner_confirm_delete"


# ---------------------------------------------------------------------------
# Draft helpers: the unsaved copy of a routine, kept in session state
# ---------------------------------------------------------------------------

def _key(sel: str, *parts: str) -> str:
    return ":".join(("planner", sel, *parts))


def _row_id() -> str:
    return uuid.uuid4().hex[:8]


def _clear_draft(sel: str) -> None:
    prefix = _key(sel) + ":"
    for key in [k for k in st.session_state if str(k).startswith(prefix)]:
        del st.session_state[key]


def _set_row(sel: str, rid: str, name: str, sets: int, reps: int) -> None:
    st.session_state[_key(sel, rid, "name")] = name
    st.session_state[_key(sel, rid, "sets")] = sets
    st.session_state[_key(sel, rid, "reps")] = reps


def _load_draft(sel: str, routines: dict[str, dict]) -> None:
    """Fill the draft from the saved routine, or a blank one for NEW."""
    _clear_draft(sel)
    routine = routines.get(sel)
    exercises = routine["exercises"] if routine else [{"name": "", "sets": 3, "reps": 10}]
    st.session_state[_key(sel, "name")] = routine["name"] if routine else ""
    row_ids = []
    for exercise in exercises:
        rid = _row_id()
        row_ids.append(rid)
        _set_row(sel, rid, exercise["name"], exercise["sets"], exercise["reps"])
    st.session_state[_key(sel, "rows")] = row_ids
    st.session_state[LOADED] = sel


# ---------------------------------------------------------------------------
# Callbacks (run before the next redraw)
# ---------------------------------------------------------------------------

def _start_new_routine() -> None:
    st.session_state[SELECTED] = NEW
    st.session_state[LOADED] = None  # forces a fresh blank draft
    st.session_state.pop(CONFIRM, None)


def _selection_changed() -> None:
    st.session_state.pop(CONFIRM, None)


def _add_row(sel: str) -> None:
    rid = _row_id()
    _set_row(sel, rid, "", 3, 10)
    st.session_state[_key(sel, "rows")].append(rid)


def _remove_row(sel: str, rid: str) -> None:
    st.session_state[_key(sel, "rows")].remove(rid)
    for part in ("name", "sets", "reps"):
        st.session_state.pop(_key(sel, rid, part), None)


def _read_draft(sel: str) -> tuple[str, list[dict]]:
    """Check the draft and return (clean name, exercises), or raise ValueError."""
    name = clean_name(st.session_state.get(_key(sel, "name"), ""))
    if not name:
        raise ValueError("Give the routine a name.")

    exercises, seen = [], set()
    for rid in st.session_state[_key(sel, "rows")]:
        ex_name = clean_name(st.session_state.get(_key(sel, rid, "name"), ""))
        sets = st.session_state.get(_key(sel, rid, "sets"))
        reps = st.session_state.get(_key(sel, rid, "reps"))
        if not ex_name:
            raise ValueError("Every exercise needs a name. Remove empty rows with ×.")
        if name_key(ex_name) in seen:
            raise ValueError(f"'{ex_name}' appears twice. Each exercise can appear once.")
        if not (isinstance(sets, int) and sets >= 1 and isinstance(reps, int) and reps >= 1):
            raise ValueError(f"'{ex_name}' needs at least 1 set and 1 rep.")
        seen.add(name_key(ex_name))
        exercises.append({"name": ex_name, "sets": sets, "reps": reps})

    if not exercises:
        raise ValueError("Add at least one exercise.")
    return name, exercises


def _save(sel: str) -> None:
    try:
        name, exercises = _read_draft(sel)
    except ValueError as exc:
        st.session_state[FLASH] = ("error", str(exc))
        return

    routine_id = new_id() if sel == NEW else sel

    def change(data: dict) -> None:
        # Runs on freshly loaded data, so a routine added in another tab
        # still counts as a duplicate.
        for other in data["routines"]:
            if other["id"] != routine_id and name_key(other["name"]) == name_key(name):
                raise ValueError(f"A routine called '{other['name']}' already exists.")
        if sel == NEW:
            data["routines"].append({"id": routine_id, "name": name, "exercises": exercises})
            return
        for routine in data["routines"]:
            if routine["id"] == routine_id:
                routine["name"] = name          # the ID is never touched,
                routine["exercises"] = exercises  # so it stays stable on edit
                return
        raise ValueError("This routine was deleted in another tab. Reload the page.")

    try:
        update_data(change)
    except (ValueError, StorageError) as exc:
        st.session_state[FLASH] = ("error", str(exc))  # draft is kept for fixing
        return

    _clear_draft(sel)
    st.session_state[SELECTED] = routine_id
    st.session_state[LOADED] = None  # reload the draft from what was saved
    st.session_state[FLASH] = ("success", f"Saved {name}.")


def _ask_delete(sel: str) -> None:
    st.session_state[CONFIRM] = sel


def _cancel_delete() -> None:
    st.session_state.pop(CONFIRM, None)


def _delete(sel: str, name: str) -> None:
    st.session_state.pop(CONFIRM, None)

    def change(data: dict) -> None:
        # Workouts are left alone: each one keeps its own copy of the
        # routine name and its original routine_id.
        data["routines"] = [r for r in data["routines"] if r["id"] != sel]

    try:
        data = update_data(change)
    except StorageError as exc:
        st.session_state[FLASH] = ("error", str(exc))
        return

    _clear_draft(sel)
    st.session_state[SELECTED] = data["routines"][0]["id"] if data["routines"] else NEW
    st.session_state[LOADED] = None
    st.session_state[FLASH] = ("success", f"Deleted {name}. Saved workouts are unchanged.")


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.title("Workout Planner")

try:
    data = load_data()
except StorageError as exc:
    st.error(f"{exc}\n\nFix or move data/workouts.json, then reload the page.")
    st.stop()

routines = {r["id"]: r for r in data["routines"]}
options = list(routines) + [NEW]

# Fall back to a valid choice on first visit, or if the routine vanished.
if st.session_state.get(SELECTED) not in options:
    st.session_state[SELECTED] = options[0]

pick_col, new_col = st.columns([3, 1], vertical_alignment="bottom")
with pick_col:
    sel = st.selectbox(
        "Routine to edit",
        options,
        key=SELECTED,
        format_func=lambda rid: routines[rid]["name"] if rid in routines else "New routine",
        on_change=_selection_changed,
    )
with new_col:
    st.button("New routine", on_click=_start_new_routine, width="stretch")

# Picking a different routine resets the draft to that routine's saved plan.
if st.session_state.get(LOADED) != sel or _key(sel, "name") not in st.session_state:
    _load_draft(sel, routines)

st.text_input("Routine name", key=_key(sel, "name"), placeholder="e.g. Push Day")

header = st.columns([5, 2, 2, 0.6])
header[0].caption("Exercise")
header[1].caption("Planned sets")
header[2].caption("Target reps")

for rid in list(st.session_state[_key(sel, "rows")]):
    cols = st.columns([5, 2, 2, 0.6], vertical_alignment="center")
    cols[0].text_input("Exercise", key=_key(sel, rid, "name"),
                       label_visibility="collapsed", placeholder="Exercise name")
    cols[1].number_input("Planned sets", key=_key(sel, rid, "sets"), min_value=1,
                         step=1, format="%d", label_visibility="collapsed")
    cols[2].number_input("Target reps", key=_key(sel, rid, "reps"), min_value=1,
                         step=1, format="%d", label_visibility="collapsed")
    cols[3].button("×", key=_key(sel, rid, "remove"), help="Remove exercise",
                   type="tertiary", on_click=_remove_row, args=(sel, rid))

if not st.session_state[_key(sel, "rows")]:
    st.caption("No exercises yet. A routine needs at least one.")

st.button("+ Add exercise", key=_key(sel, "add"), type="tertiary",
          on_click=_add_row, args=(sel,))

save_col, delete_col, _ = st.columns([1.2, 1.2, 5])
save_col.button("Save routine", type="primary", key=_key(sel, "save"),
                on_click=_save, args=(sel,), width="stretch")
if sel != NEW:
    delete_col.button("Delete routine", key=_key(sel, "delete"),
                      on_click=_ask_delete, args=(sel,), width="stretch")

if sel != NEW and st.session_state.get(CONFIRM) == sel:
    name = routines[sel]["name"]
    st.warning(f"Delete **{name}**? Workouts you already logged with it are kept.")
    yes_col, no_col, _ = st.columns([1.2, 1.2, 5])
    yes_col.button("Yes, delete", type="primary", key=_key(sel, "confirm"),
                   on_click=_delete, args=(sel, name), width="stretch")
    no_col.button("Cancel", key=_key(sel, "cancel"), on_click=_cancel_delete,
                  width="stretch")

flash = st.session_state.pop(FLASH, None)
if flash:
    kind, message = flash
    (st.success if kind == "success" else st.error)(message)
