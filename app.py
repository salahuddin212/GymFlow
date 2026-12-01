"""GymFlow entry point. Run with: python -m streamlit run app.py

Registers the five pages in views/ and hands control to Streamlit's router.
"""

import streamlit as st

st.set_page_config(page_title="GymFlow", page_icon="🏋️", layout="wide")

# The theme cannot set button text color, so give the lime primary buttons
# dark text.
st.html(
    "<style>[data-testid^='stBaseButton-primary'] p,"
    "[data-testid^='stBaseButton-primary']{color:#1E2925;font-weight:600}</style>"
)

pages = [
    st.Page("views/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    st.Page("views/routines.py", title="Workout Planner", icon=":material/edit_note:"),
    st.Page("views/workouts.py", title="Workout Logger", icon=":material/fitness_center:"),
    st.Page("views/history.py", title="Workout History", icon=":material/history:"),
    st.Page("views/records.py", title="Progress & Goals", icon=":material/trending_up:"),
]

# The dictionary key shows as the "GYMFLOW" heading above the page links.
st.navigation({"GYMFLOW": pages}).run()
