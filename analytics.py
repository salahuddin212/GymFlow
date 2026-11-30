"""Pure calculations for GymFlow.

Every function here works on plain Python values (the dicts and lists that
storage.load_data() returns). Nothing here imports Streamlit or touches the
disk, so each function can be tested on its own with the JSON fixture.
"""

from datetime import date, timedelta


def normalize_name(name: str) -> str:
    """Trim, collapse inner whitespace and casefold, so names compare equal.

    "  bench   Press " and "Bench Press" both become "bench press".
    """
    return " ".join(name.split()).casefold()


def workout_date(workout: dict) -> date:
    """Turn the saved "YYYY-MM-DD" string into a Python date."""
    return date.fromisoformat(workout["date"])


def session_volume(workout: dict) -> float:
    """Sum reps x weight_kg for every completed set in one workout."""
    return sum(
        completed["reps"] * completed["weight_kg"]
        for exercise in workout["exercises"]
        for completed in exercise["sets"]
    )


def week_bounds(today: date) -> tuple[date, date]:
    """Return (Monday of this week, next Monday)."""
    monday = today - timedelta(days=today.weekday())
    return monday, monday + timedelta(days=7)


def week_workouts(workouts: list, today: date) -> list:
    """Sessions from Monday (inclusive) to the next Monday (exclusive)."""
    start, end = week_bounds(today)
    return [w for w in workouts if start <= workout_date(w) < end]


def week_label(today: date) -> str:
    """Short label for the current week, for example "Nov 23–29"."""
    start, end = week_bounds(today)
    sunday = end - timedelta(days=1)
    if start.month == sunday.month:
        return f"{start:%b} {start.day}–{sunday.day}"
    return f"{start:%b} {start.day}–{sunday:%b} {sunday.day}"


def week_days(workouts: list, today: date) -> list[tuple[date, list]]:
    """Seven (day, workouts on that day) pairs, Monday to Sunday of this week."""
    monday, _ = week_bounds(today)
    days = [monday + timedelta(days=offset) for offset in range(7)]
    by_day = {day: [] for day in days}
    for workout in week_workouts(workouts, today):
        by_day[workout_date(workout)].append(workout)
    return [(day, by_day[day]) for day in days]


def goal_fraction(count: int, goal: int | None) -> float:
    """Share of the weekly goal reached, capped at 1.0 (a full bar)."""
    if not goal:
        return 0.0
    return min(count / goal, 1.0)


def personal_records(workouts: list) -> dict:
    """Heaviest set per exercise, keyed by normalized exercise name.

    Each value is {"name", "weight_kg", "date"}. Zero loads (bodyweight)
    are not records. On a tie, the earliest date wins.
    """
    records = {}
    for workout in workouts:
        day = workout_date(workout)
        for exercise in workout["exercises"]:
            key = normalize_name(exercise["name"])
            for completed in exercise["sets"]:
                weight = completed["weight_kg"]
                if weight <= 0:
                    continue
                best = records.get(key)
                heavier = best is None or weight > best["weight_kg"]
                earlier_tie = (
                    best is not None
                    and weight == best["weight_kg"]
                    and day < best["date"]
                )
                if heavier or earlier_tie:
                    records[key] = {
                        "name": exercise["name"],
                        "weight_kg": weight,
                        "date": day,
                    }
    return records


def strength_by_day(workouts: list, name: str) -> list[tuple[date, float]]:
    """Ascending (date, weight_kg) pairs: the daily maximum for one exercise.

    Zero loads are left out, so a bodyweight-only exercise returns [].
    """
    key = normalize_name(name)
    daily_max = {}
    for workout in workouts:
        day = workout_date(workout)
        for exercise in workout["exercises"]:
            if normalize_name(exercise["name"]) != key:
                continue
            for completed in exercise["sets"]:
                weight = completed["weight_kg"]
                if weight > 0 and weight > daily_max.get(day, 0):
                    daily_max[day] = weight
    return sorted(daily_max.items())


def exercise_names(workouts: list) -> dict:
    """Every logged exercise, {normalized key: display name}, sorted by key."""
    names = {}
    for workout in workouts:
        for exercise in workout["exercises"]:
            names.setdefault(normalize_name(exercise["name"]), exercise["name"])
    return dict(sorted(names.items()))


def newest_first(workouts: list) -> list:
    """Newest date first; on the same date, the most recently saved first."""
    indexed = list(enumerate(workouts))
    indexed.sort(key=lambda pair: (workout_date(pair[1]), pair[0]), reverse=True)
    return [workout for _, workout in indexed]


def format_number(value: float) -> str:
    """1180.0 -> "1,180", 62.5 -> "62.5"."""
    text = f"{value:,.2f}".rstrip("0").rstrip(".")
    return text
