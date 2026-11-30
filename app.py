"""GymFlow entry point: run with `python -m streamlit run app.py`.

Registers the three page scripts and hands control to Streamlit's router.
Each page lives in views/ and is owned by one student.
"""

import streamlit as st

st.set_page_config(page_title="GymFlow", page_icon="🏋️", layout="wide")

# The theme has no setting for button text, so give the lime primary buttons
# dark text (as in the handbook mockups) with one small style rule.
st.html(
    "<style>[data-testid='stBaseButton-primary'] p,"
    "[data-testid='stBaseButton-primary']{color:#1E2925;font-weight:600}</style>"
)

pages = [
    st.Page("views/dashboard.py", title="Dashboard", default=True),  # Student 3
    st.Page("views/routines.py", title="Workout Planner"),           # Student 1
    st.Page("views/workouts.py", title="Workout Logger"),            # Student 2
    st.Page("views/history.py", title="Workout History"),            # Student 2
    st.Page("views/records.py", title="Progress & Goals"),           # Student 3
]

# The section label renders as the "GYMFLOW" heading above the page links.
st.navigation({"GYMFLOW": pages}).run()
