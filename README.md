# GymFlow

**Plan your workouts, log what you actually lifted, and watch your strength grow.**

GymFlow is a small web app that runs on your own computer. It is a digital
training notebook: you write down your routines, record every session, and the
app turns those records into a weekly summary, personal records and strength
charts. Everything is saved in one local file, so there is no account, no
server and no internet connection to set up.

It is a lightweight educational project built with Python and
[Streamlit](https://streamlit.io), developed by three students as part of the
BAU Nest Project Program.

![Dashboard](docs/screenshots/dashboard.png)

## What is it for?

Most people who lift weights want to answer three questions:

1. *What am I doing today?* → a **routine**
2. *What did I actually do?* → a **workout log**
3. *Am I getting stronger?* → **progress**

GymFlow covers all three, in that order. Each page of the app is one step of
that loop, and the pages share the same saved data, so a workout you log
immediately appears in your history, your dashboard and your progress charts.

## Words used in the app

| Term | Meaning |
| --- | --- |
| **Routine** | A reusable plan with a name, such as *Push Day*, and a list of exercises. |
| **Planned sets / target reps** | How many sets of an exercise you plan to do, and how many reps per set. |
| **Set** | One round of an exercise: some reps at some weight. |
| **Workout** | One saved session: a routine done on a date, with the sets you really completed. |
| **Volume** | Total work in a session: the sum of reps × weight (kg) over all completed sets. Shown as *kg·reps*. |
| **Personal record (PR)** | The heaviest single set you have logged for an exercise. |
| **Weekly goal** | How many workouts you want to do each week (Monday to Sunday). |

## The five pages

### 1. Workout Planner: decide what you will do

Create, rename and delete routines. Each routine is a list of exercises with
planned sets and target reps. Start here: the Logger needs at least one
routine.

![Workout Planner](docs/screenshots/planner.png)

### 2. Workout Logger: record what you did

Pick a routine and a date. The page shows one row per planned set. Enter the
reps and weight you really did, tick **Done** on the sets you completed and
save. Unticked sets are ignored. The saved workout keeps its own copy of the
routine name and sets, so editing or deleting the routine later never changes
old sessions.

![Workout Logger](docs/screenshots/logger.png)

### 3. Workout History: look back

Every saved workout, newest first. Filter by date range, open a session to see
its sets and total volume, or delete one that was entered by mistake.

![Workout History](docs/screenshots/history.png)

### 4. Dashboard: your week at a glance

The home page. It shows progress toward your weekly goal, this week's sessions,
volume and active days, a strength chart, and your most recent workouts with
any personal records they set. When you have no data yet it tells you how to
get started.

(Screenshot at the top of this page.)

### 5. Progress & Goals: set a target and follow each lift

Choose how many workouts you want per week and see how close you are. Then
pick any exercise to see your personal record and a chart of your best set on
each day.

![Progress & Goals](docs/screenshots/progress.png)

## Getting started

You need **Git** and **Python 3.12** or newer.

```bash
git clone https://github.com/salahuddin212/GymFlow.git
cd GymFlow
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks `Activate.ps1`, skip the activation line and use
`.venv\Scripts\python.exe` in place of `python` on the last two lines.

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app opens at <http://localhost:8501>. Stop it with `Ctrl+C`.

### A first five minutes

1. Open **Workout Planner**, click **New routine**, name it, add a few
   exercises and click **Save routine**.
2. Open **Workout Logger**, choose the routine, fill in your reps and weights,
   tick **Done** on each finished set and click **Save workout**.
3. Open **Progress & Goals** and set a weekly target.
4. Open the **Dashboard** to see it all come together.

### Try it with example data

`data/example.json` contains a fictional *Push Day* routine with two sessions.
To load it, copy it over the live data file. This replaces anything you have
saved.

```bash
cp data/example.json data/workouts.json                 # macOS or Linux
```

```powershell
Copy-Item data\example.json data\workouts.json          # Windows
```

## Where your data lives

Everything is stored in `data/workouts.json`, created on the first save. Git
ignores it, so your own training data never leaves your machine. If the file is
missing the app starts empty. If it is damaged the app shows an error and
leaves the file untouched so you can fix it.

The file has three parts:

```json
{
  "routines":    [ { "id": "...", "name": "Push Day", "exercises": [ { "name": "Bench Press", "sets": 3, "reps": 8 } ] } ],
  "workouts":    [ { "id": "...", "date": "2026-11-23", "routine_name": "Push Day",
                     "exercises": [ { "name": "Bench Press", "sets": [ { "reps": 8, "weight_kg": 60 } ] } ] } ],
  "weekly_goal": 3
}
```

## How the code is organised

```
app.py          Entry point: page setup and navigation
storage.py      The only code that reads or writes data/workouts.json
analytics.py    Pure calculations: volume, weekly counts, records, chart data
ui.py           Shared look: page headers, cards, rings and the strength chart
views/          One script per page
  dashboard.py    routines.py    workouts.py    history.py    records.py
data/           example.json (fictional sample data)
```

The rules that keep it easy to follow:

- **Pages never touch the file directly.** They call `load_data()` to read and
  `update_data()` to change. `storage.py` checks the data and saves it safely
  (write to a temporary file, then swap it in), so a crash cannot leave a
  half-written file.
- **Calculations live in `analytics.py`.** It does not import Streamlit, so each
  function takes plain Python data and returns a result.
- **Pages only decide how things look.** `ui.py` holds the shared styling.

## Team

The app was built by three students, each owning a part of it.

### Abdullahi Bala: Foundation and Workout Planner

- Set up the repository, project configuration and theme (`.streamlit/config.toml`,
  `requirements.txt`, `.gitignore`).
- Built `app.py`, the page navigation and the example data file.
- Wrote `storage.py`: loading, validation of the data format, safe saving and
  protection against two browser tabs saving at once.
- Built the **Workout Planner** page (`views/routines.py`): create, edit and
  delete routines, with validation for names and exercises.

### Abdoul Aliou Bah: Workout Logger and History

- Built the **Workout Logger** page (`views/workouts.py`): turns a routine into
  one row per planned set and saves the completed sets as a single workout,
  with protection against double saves and against routines that changed while
  logging.
- Built the **Workout History** page (`views/history.py`): date filtering,
  session details with volume, and confirmed deletion.

### Hicham: Dashboard, Analytics and Goals

- Wrote `analytics.py`: session volume, weekly workouts, personal records and
  best-set-per-day data.
- Built the **Dashboard** (`views/dashboard.py`): weekly goal, progress rings,
  Monday to Sunday overview, strength chart and recent workouts.
- Built **Progress & Goals** (`views/records.py`): saving the weekly target,
  completion bar and the per-exercise record and chart.
- Designed the card styling and strength chart shared by those pages (`ui.py`).
