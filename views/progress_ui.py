"""Shared look for Student 3's pages (Dashboard and Progress & Goals).

Holds the card styling, the strength chart and two small text helpers, so
both pages look the same without copying code. Calculations stay in
analytics.py; this module only decides how things are drawn.
"""

import math
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

# Colors come from the team theme (.streamlit/config.toml) with fallbacks.
ACCENT = st.get_option("theme.primaryColor") or "#BBF246"
CARD = st.get_option("theme.secondaryBackgroundColor") or "#1B1B1B"


def _text_on(hex_color: str) -> str:
    """Dark or light text, whichever reads better on the given color."""
    value = hex_color.lstrip("#")
    if len(value) != 6:
        return "#111111"
    red, green, blue = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    brightness = 0.299 * red + 0.587 * green + 0.114 * blue
    return "#16200A" if brightness > 150 else "#FFFFFF"


ON_ACCENT = _text_on(ACCENT)

# Cards are st.container(key="gf-card-..."); Streamlit gives each keyed
# container the CSS class "st-key-<key>", which these rules target.
# Muted text and lines mix the theme text color (currentColor) with
# transparency, so they follow whatever theme is set.
STYLE = f"""
<style>
[class*="st-key-gf-card"] {{
  background: {CARD};
  border-radius: 14px;
  padding: 1.1rem 1.25rem 1.25rem;
}}
.gf-title {{
  font-size: 2.1rem; font-weight: 700; font-style: italic;
  letter-spacing: -0.02em; line-height: 1.2; margin: 0 0 0.75rem;
}}
[class*="st-key-gf-card"] button[kind^="primary"],
[class*="st-key-gf-card"] button[kind^="primary"] p {{ color: {ON_ACCENT}; font-weight: 600; }}
.gf-heading {{ font-size: 1.25rem; font-weight: 700; font-style: italic; letter-spacing: -0.01em; }}
.gf-label {{ font-size: 0.85rem; color: color-mix(in srgb, currentColor 60%, transparent); }}
.gf-split {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; }}
.gf-stats {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin-top: 0.6rem; }}
.gf-num {{
  font-size: 2rem; font-weight: 700; font-style: italic; line-height: 1.15;
  font-variant-numeric: tabular-nums;
}}
.gf-unit {{
  font-size: 0.85rem; font-weight: 400; font-style: normal; margin-left: 0.2rem;
  color: color-mix(in srgb, currentColor 60%, transparent);
}}
.gf-accent {{ color: {ACCENT}; }}
.gf-bar {{
  height: 6px; border-radius: 3px; margin-top: 0.9rem;
  background: color-mix(in srgb, currentColor 14%, transparent);
}}
.gf-bar > div {{ height: 6px; border-radius: 3px; background: {ACCENT}; }}
.gf-days {{ display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 0.4rem; margin-top: 1rem; }}
.gf-day {{
  border-radius: 10px; padding: 0.45rem 0.2rem; text-align: center; line-height: 1.35;
  background: color-mix(in srgb, currentColor 7%, transparent);
  border: 1px solid transparent;
}}
.gf-day small {{ display: block; font-size: 0.72rem; color: color-mix(in srgb, currentColor 60%, transparent); }}
.gf-day b {{ display: block; font-size: 1.05rem; font-style: italic; }}
.gf-day em {{
  display: block; font-style: normal; font-size: 0.72rem;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: color-mix(in srgb, currentColor 40%, transparent);
}}
.gf-day.gf-today {{ border-color: color-mix(in srgb, currentColor 35%, transparent); }}
.gf-day.gf-on {{ background: {ACCENT}; color: {ON_ACCENT}; }}
.gf-day.gf-on small, .gf-day.gf-on em {{ color: {ON_ACCENT}; }}
.gf-row {{
  display: grid; grid-template-columns: 4rem minmax(0, 1fr) auto; gap: 0.75rem;
  align-items: center; padding: 0.65rem 0;
  border-top: 1px solid color-mix(in srgb, currentColor 12%, transparent);
}}
.gf-row-sub {{ font-size: 0.8rem; color: color-mix(in srgb, currentColor 50%, transparent); }}
.gf-row .gf-num {{ font-size: 1.1rem; }}
.gf-note {{ color: color-mix(in srgb, currentColor 65%, transparent); margin: 0.25rem 0 0; }}
.gf-summary {{ display: flex; align-items: center; gap: 1.5rem; margin-top: 0.75rem; }}
.gf-ring {{ position: relative; width: 132px; height: 132px; flex: none; }}
.gf-ring svg {{ width: 132px; height: 132px; transform: rotate(-90deg); }}
.gf-ring-text {{
  position: absolute; inset: 0; display: flex; flex-direction: column;
  align-items: center; justify-content: center; text-align: center; line-height: 1.1;
}}
.gf-ring-text .gf-num {{ font-size: 1.9rem; }}
.gf-facts {{ flex: 1; min-width: 0; }}
.gf-fact {{
  display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;
  padding: 0.55rem 0;
  border-bottom: 1px solid color-mix(in srgb, currentColor 10%, transparent);
}}
.gf-fact:last-child {{ border-bottom: none; }}
.gf-fact .gf-num {{ font-size: 1.35rem; }}
[class*="st-key-gf-card"] [data-testid="stColumn"]:has([data-testid="stPageLink"]) [data-testid="stVerticalBlock"] {{
  align-items: flex-end;
}}
[class*="st-key-gf-card"] [data-testid="stHorizontalBlock"]:has([data-testid="stPageLink"]) {{
  flex-wrap: nowrap; align-items: center;
}}
[class*="st-key-gf-card"] [data-testid="stHorizontalBlock"]:has([data-testid="stPageLink"]) > div {{
  min-width: 0;
}}
[class*="st-key-gf-card"] [data-testid="stPageLink"] p {{ color: {ACCENT}; font-size: 0.85rem; }}

/* Tablets and small laptops */
@media (max-width: 900px) {{
  .gf-num {{ font-size: 1.7rem; }}
  .gf-day em {{ display: none; }}
}}
/* Phones */
@media (max-width: 640px) {{
  [class*="st-key-gf-card"] {{ padding: 0.9rem 0.9rem 1rem; border-radius: 12px; }}
  .gf-title {{ font-size: 1.7rem; }}
  .gf-heading {{ font-size: 1.1rem; }}
  .gf-stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.75rem 1rem; }}
  .gf-stats > div:first-child {{ grid-column: 1 / -1; }}
  .gf-num {{ font-size: 1.6rem; }}
  .gf-days {{ gap: 0.25rem; }}
  .gf-day {{ border-radius: 8px; padding: 0.35rem 0; }}
  .gf-day small {{ font-size: 0.65rem; }}
  .gf-day b {{ font-size: 0.95rem; }}
  .gf-split {{ flex-wrap: wrap; }}
  .gf-row {{ grid-template-columns: 3.2rem minmax(0, 1fr) auto; gap: 0.5rem; }}
  .gf-row .gf-unit {{ display: block; margin-left: 0; text-align: right; }}
  .gf-summary {{ gap: 1rem; }}
  .gf-ring, .gf-ring svg {{ width: 108px; height: 108px; }}
  .gf-ring-text .gf-num {{ font-size: 1.5rem; }}
}}
</style>
"""


def inject_style() -> None:
    """Add the shared CSS to the current page."""
    st.markdown(STYLE, unsafe_allow_html=True)


def page_title(text: str) -> None:
    """Bold italic page title, as in the GymFlow mockups."""
    st.markdown(f'<div class="gf-title">{text}</div>', unsafe_allow_html=True)


def html(markup: str) -> None:
    """Render a piece of the page's own HTML."""
    st.markdown(markup, unsafe_allow_html=True)


def short_date(day: date) -> str:
    """date(2026, 11, 23) -> "Nov 23"."""
    return f"{day:%b} {day.day}"


def goal_bar(fraction: float) -> str:
    """HTML for a thin progress bar; fraction is already capped at 1.0."""
    return f'<div class="gf-bar"><div style="width:{fraction * 100:.0f}%"></div></div>'


def goal_ring(fraction: float, center: str, caption: str) -> str:
    """HTML for a circular goal gauge; fraction is already capped at 1.0."""
    circumference = 2 * math.pi * 52
    filled = circumference * fraction
    # A zero-length arc with round ends would still draw a dot, so skip it.
    arc = (
        f'<circle cx="60" cy="60" r="52" fill="none" stroke="{ACCENT}" stroke-width="10" '
        f'stroke-linecap="round" stroke-dasharray="{filled:.1f} {circumference:.1f}"/>'
        if fraction > 0
        else ""
    )
    return (
        '<div class="gf-ring"><svg viewBox="0 0 120 120" aria-hidden="true">'
        '<circle cx="60" cy="60" r="52" fill="none" stroke="currentColor" '
        f'stroke-opacity="0.12" stroke-width="10"/>{arc}'
        "</svg>"
        f'<div class="gf-ring-text"><span class="gf-num">{center}</span>'
        f'<span class="gf-label">{caption}</span></div></div>'
    )


def strength_chart(points: list, record_kg: float | None = None) -> alt.LayerChart:
    """One dot per day (x = date, y = best set in kg) and a dashed PR line.

    The y axis moves in 10 kg steps with room below the data, so a 2.5 kg
    gain looks like the small step it is instead of filling the chart.
    """
    frame = pd.DataFrame(points, columns=["date", "weight_kg"])
    frame["date"] = pd.to_datetime(frame["date"])
    lightest, heaviest = frame["weight_kg"].min(), frame["weight_kg"].max()
    low = max(0, math.floor(lightest / 10) * 10 - 20)
    high = math.ceil(heaviest / 10) * 10
    if high == heaviest:
        high += 10

    base = alt.Chart(frame).encode(
        x=alt.X(
            "date:T",
            title=None,
            axis=alt.Axis(
                format="%b %d", values=list(frame["date"]), grid=False, ticks=False,
                labelPadding=8,
            ),
        ),
        y=alt.Y(
            "weight_kg:Q",
            title=None,
            scale=alt.Scale(domain=[low, high]),
            axis=alt.Axis(tickMinStep=10, ticks=False, domain=False, labelPadding=8),
        ),
        tooltip=[
            alt.Tooltip("date:T", title="Date", format="%b %d, %Y"),
            alt.Tooltip("weight_kg:Q", title="Best set (kg)"),
        ],
    )
    layers = [
        base.mark_area(color=ACCENT, opacity=0.07, interpolate="monotone").encode(
            y2=alt.datum(low)
        ),
        base.mark_line(color=ACCENT, strokeWidth=2.5, interpolate="monotone"),
        base.mark_point(color=ACCENT, filled=True, size=90, opacity=1),
    ]
    if record_kg is not None:
        rule = alt.Chart(pd.DataFrame({"weight_kg": [record_kg]}))
        layers.append(
            rule.mark_rule(color=ACCENT, strokeDash=[4, 4], opacity=0.75).encode(y="weight_kg:Q")
        )
    return (
        alt.layer(*layers)
        .properties(height=220, background="transparent")
        .configure_view(stroke=None)
    )
