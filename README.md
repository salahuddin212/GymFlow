# GymFlow

Workout planner and progress tracker. A local, single-user Python app built
with Streamlit and a JSON data file.

## Setup

You need **Git** and **Python 3.12**.

```bash
git clone https://github.com/salahuddin212/GymFlow.git GymFlow
cd GymFlow
```

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks `Activate.ps1`, skip activation and use
`.venv\Scripts\python.exe` in place of `python` on the last two lines.

### macOS or Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app opens in your browser at http://localhost:8501 on the Dashboard.
Stop it with `Ctrl+C` in the terminal.

### Your data

- Saved routines, workouts and the weekly target live in `data/workouts.json`.
  The app creates it on the first save. It is ignored by Git, so your own
  data never leaves your machine.
- With no file, the app starts empty.
- If the file is damaged, the app shows an error and leaves the file
  untouched. Fix or move it, then reload the page.

### Try the example data

`data/example.json` holds a fictional Push Day routine with two sessions
(22 and 23 November 2026). To load it, copy it to the live file:

```powershell
Copy-Item data\example.json data\workouts.json    # Windows
```

```bash
cp data/example.json data/workouts.json           # macOS or Linux
```

This replaces any data you have saved. Never edit `example.json` itself for
testing; use the copy.

### Updating a feature branch

Start with a clean working tree, then:

```bash
git fetch origin
git merge origin/main
```

Rerun your checks before pushing.

## Project layout

```
app.py              Streamlit entry point and page navigation
storage.py          Load, validate and save data/workouts.json
analytics.py        Calculations (Student 3)
views/              One script per page
data/example.json   Fictional fixture
```

<!-- The five pages, verification and contributions sections are added by the team. -->

## Contributions

### Student 3 · Hicham ([@KatanakiWorks](https://github.com/KatanakiWorks)): Dashboard, Analytics & Goals

- `analytics.py`: pure calculations shared by History, Dashboard and Progress & Goals:
  `session_volume`, `week_workouts`, `personal_records`, `strength_by_day`, plus helpers
  for the week label, goal completion and exercise names. No Streamlit, no file access.
- `views/dashboard.py`: weekly goal progress, this week's sessions, volume and active days,
  a Monday to Sunday overview, the strength chart for the first weighted exercise with its
  personal record, and recent workouts.
- `views/records.py`: weekly target saved through `update_data`, a completion bar capped at
  100% that still shows the true count, and an exercise picker with its personal record and
  best-set-per-day chart.
- `views/progress_ui.py`: shared card styling and strength chart for the two pages above.
- Checks: verified with the fixture and Monday 23 November 2026 as the reference date
  (2 workouts, 1/2, 855 kg·reps, 62.5 kg record; after logging Nov 24: 3, 2/2,
  1,180 kg·reps, 65 kg), plus an empty log, an unset goal, bodyweight-only exercises and a
  corrupt data file.
- AI assistance: built with Claude (Claude Code) as a coding agent. I directed the work,
  reviewed and tested every change, and can explain each function.
