"""GymFlow storage layer.

This is the only module that reads or writes the data file. Every page calls
these functions instead of touching the disk directly:

    load_data() -> dict                              read the current state
    update_data(change: Callable[[dict], None]) -> dict   change it safely
    save_data(data: dict) -> None                    internal write path
    StorageError                                     anything went wrong

The file lives at data/workouts.json next to this module. Its shape is the
shared JSON contract in the Developer Handbook (page 05).
"""

from __future__ import annotations

import json
import math
import os
import tempfile
import threading
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Callable

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_FILE = DATA_DIR / "workouts.json"

# Streamlit serves every browser tab from the same Python process, so one
# in-process lock is enough to stop two tabs from interleaving load -> save.
# RLock lets update_data() call save_data() while already holding the lock.
_lock = threading.RLock()


class StorageError(Exception):
    """The data file could not be read, validated or written."""


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def empty_data() -> dict:
    """Fresh state: two empty lists and no weekly target."""
    return {"routines": [], "workouts": [], "weekly_goal": None}


def clean_name(text: str) -> str:
    """Trim the ends and collapse inner whitespace: '  Push   Day ' -> 'Push Day'."""
    return " ".join(str(text).split())


def name_key(text: str) -> str:
    """Comparison key for names: 'Push Day' and ' push  DAY' give the same key."""
    return clean_name(text).casefold()


def new_id() -> str:
    """A new unique ID for a routine or workout."""
    return str(uuid.uuid4())


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Return the saved data, or empty state if no file exists yet.

    Raises StorageError for unreadable files, invalid JSON or data that breaks
    the contract. The file itself is never modified here.
    """
    with _lock:
        try:
            text = DATA_FILE.read_text(encoding="utf-8")
        except FileNotFoundError:
            return empty_data()
        except (OSError, UnicodeDecodeError) as exc:
            raise StorageError(f"Could not read {DATA_FILE.name}: {exc}") from exc

        try:
            data = json.loads(text, parse_constant=_reject_constant)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"{DATA_FILE.name} is not valid JSON (line {exc.lineno}, "
                f"column {exc.colno}). The file was left unchanged."
            ) from exc

        validate_data(data)
        return data


def update_data(change: Callable[[dict], None]) -> dict:
    """Apply one change to the saved data and write it back.

    `change` receives the freshly loaded data and edits it in place. If it
    raises, nothing is saved and the exception reaches the caller (pages raise
    ValueError for user mistakes). The result is validated before writing.
    Returns the data that was saved.
    """
    with _lock:
        data = load_data()
        change(data)
        save_data(data)
        return data


def save_data(data: dict) -> None:
    """Validate and atomically write `data`. Prefer update_data() in pages.

    Writes to a temporary file in the same folder, then swaps it in with
    os.replace. If anything fails, the previous file is left exactly as it was.
    """
    validate_data(data)
    with _lock:
        tmp_path = None
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                prefix=".workouts-", suffix=".tmp", dir=DATA_DIR
            )
            tmp_path = Path(tmp_name)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, DATA_FILE)
            tmp_path = None  # now owned by DATA_FILE, nothing to clean up
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(
                f"Could not save {DATA_FILE.name}: {exc}. "
                "The previous file was left unchanged."
            ) from exc
        finally:
            if tmp_path is not None:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass


# ---------------------------------------------------------------------------
# Validation of the JSON contract
# ---------------------------------------------------------------------------

def validate_data(data: Any) -> None:
    """Raise StorageError if `data` does not follow the shared contract."""
    _require(isinstance(data, dict), "root", "must be a JSON object")
    for key in ("routines", "workouts", "weekly_goal"):
        _require(key in data, "root", f"is missing '{key}'")

    goal = data["weekly_goal"]
    _require(goal is None or _is_positive_int(goal), "weekly_goal",
             "must be null or a positive whole number")

    _require(isinstance(data["routines"], list), "routines", "must be a list")
    _require(isinstance(data["workouts"], list), "workouts", "must be a list")

    routine_ids: set[str] = set()
    routine_names: set[str] = set()
    for i, routine in enumerate(data["routines"]):
        where = f"routines[{i}]"
        _require(isinstance(routine, dict), where, "must be an object")
        _check_id(routine.get("id"), where, routine_ids)
        name = routine.get("name")
        _check_name(name, f"{where}.name")
        _require(name_key(name) not in routine_names, f"{where}.name",
                 f"duplicates another routine name ('{name}')")
        routine_names.add(name_key(name))

        exercises = routine.get("exercises")
        _require(isinstance(exercises, list) and exercises, f"{where}.exercises",
                 "must be a list with at least one exercise")
        exercise_names: set[str] = set()
        for j, exercise in enumerate(exercises):
            ewhere = f"{where}.exercises[{j}]"
            _require(isinstance(exercise, dict), ewhere, "must be an object")
            ename = exercise.get("name")
            _check_name(ename, f"{ewhere}.name")
            _require(name_key(ename) not in exercise_names, f"{ewhere}.name",
                     f"duplicates another exercise in this routine ('{ename}')")
            exercise_names.add(name_key(ename))
            for field in ("sets", "reps"):
                _require(_is_positive_int(exercise.get(field)), f"{ewhere}.{field}",
                         "must be a positive whole number")

    workout_ids: set[str] = set()
    for i, workout in enumerate(data["workouts"]):
        where = f"workouts[{i}]"
        _require(isinstance(workout, dict), where, "must be an object")
        _check_id(workout.get("id"), where, workout_ids)
        _require(_is_iso_date(workout.get("date")), f"{where}.date",
                 "must be a real date written as YYYY-MM-DD")
        _require(isinstance(workout.get("routine_id"), str) and workout["routine_id"],
                 f"{where}.routine_id", "must be a non-empty string")
        _check_name(workout.get("routine_name"), f"{where}.routine_name")

        exercises = workout.get("exercises")
        _require(isinstance(exercises, list) and exercises, f"{where}.exercises",
                 "must contain at least one exercise with a completed set")
        for j, exercise in enumerate(exercises):
            ewhere = f"{where}.exercises[{j}]"
            _require(isinstance(exercise, dict), ewhere, "must be an object")
            _check_name(exercise.get("name"), f"{ewhere}.name")
            sets = exercise.get("sets")
            _require(isinstance(sets, list) and sets, f"{ewhere}.sets",
                     "must contain at least one completed set")
            for k, logged in enumerate(sets):
                swhere = f"{ewhere}.sets[{k}]"
                _require(isinstance(logged, dict), swhere, "must be an object")
                _require(_is_positive_int(logged.get("reps")), f"{swhere}.reps",
                         "must be a positive whole number")
                _require(_is_weight(logged.get("weight_kg")), f"{swhere}.weight_kg",
                         "must be a finite number of zero or more")


def _require(condition: bool, where: str, problem: str) -> None:
    if not condition:
        raise StorageError(f"Invalid data: {where} {problem}.")


def _is_positive_int(value: Any) -> bool:
    # bool is a subclass of int in Python, so True would otherwise count as 1.
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _is_weight(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value >= 0)


def _is_iso_date(value: Any) -> bool:
    # The round trip rejects other formats that fromisoformat accepts, e.g. '20261122'.
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _check_id(value: Any, where: str, seen: set[str]) -> None:
    _require(isinstance(value, str) and value.strip() != "", f"{where}.id",
             "must be a non-empty string")
    _require(value not in seen, f"{where}.id", f"duplicates another ID ('{value}')")
    seen.add(value)


def _check_name(value: Any, where: str) -> None:
    _require(isinstance(value, str) and clean_name(value) != "", where,
             "must be a non-blank string")


def _reject_constant(token: str) -> None:
    # Python's json accepts NaN and Infinity by default; the contract does not.
    raise StorageError(f"Invalid data: {token} is not allowed in {DATA_FILE.name}.")
