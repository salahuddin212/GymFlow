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
