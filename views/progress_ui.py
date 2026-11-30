"""Shared look for Student 3's pages (Dashboard and Progress & Goals).

Holds the card styling, the goal visuals, the strength chart and small
text helpers, so both pages look the same without copying code.
Calculations stay in analytics.py; this module only decides how things
are drawn.
"""

import math
from datetime import date

import altair as alt
import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitAPIException

# Colors come from the team theme (.streamlit/config.toml) with fallbacks.
ACCENT = st.get_option("theme.primaryColor") or "#D7F75B"
CARD = st.get_option("theme.secondaryBackgroundColor") or "#2B2D31"


def _text_on(hex_color: str) -> str:
    """Dark or light text, whichever reads better on the given color."""
    value = hex_color.lstrip("#")
    if len(value) != 6:
        return "#111111"
    red, green, blue = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    brightness = 0.299 * red + 0.587 * green + 0.114 * blue
    return "#1A1C10" if brightness > 150 else "#FFFFFF"


ON_ACCENT = _text_on(ACCENT)
TEXT = st.get_option("theme.textColor") or "#F4F4F5"
MUTED = f"color-mix(in srgb, {TEXT} 55%, transparent)"
TRACK = "color-mix(in srgb, currentColor 12%, transparent)"
TILE = "color-mix(in srgb, black 22%, transparent)"

# Cards are st.container(key="gf-card-..."); Streamlit gives each keyed
# container the CSS class "st-key-<key>", which these rules target.
STYLE = f"""
<style>
[class*="st-key-gf-card"] {{
  background: {CARD};
  border-radius: 24px;
  padding: 1.25rem 1.4rem 1.4rem;
  gap: 0.75rem;
}}
.gf-title {{ font-size: 2rem; font-weight: 700; letter-spacing: -0.02em; line-height: 1.2; }}
.gf-sub {{ color: {MUTED}; margin: 0.1rem 0 0.9rem; }}
.gf-heading {{ font-size: 1.15rem; font-weight: 600; }}
.gf-label {{ font-size: 0.85rem; color: {MUTED}; }}
.gf-note {{ color: {MUTED}; margin: 0; }}
.gf-foot {{ border-top: 1px solid {TRACK}; padding-top: 0.75rem; margin-top: 0.85rem; }}
.gf-accent {{ color: {ACCENT}; }}
.gf-split {{ display: flex; justify-content: space-between; align-items: center; gap: 1rem; }}
.gf-big {{ font-size: 1.65rem; font-weight: 700; line-height: 1.2; font-variant-numeric: tabular-nums; }}
.gf-of {{ font-size: 0.9rem; font-weight: 400; color: {MUTED}; margin-left: 0.15rem; }}

/* Thick rounded progress bar with its percentage above the right end */
.gf-capsule {{ width: 46%; min-width: 9rem; }}
.gf-capsule .gf-label {{ display: block; text-align: right; margin-bottom: 0.3rem; }}
.gf-capsule-track {{ height: 14px; border-radius: 7px; background: {TRACK}; overflow: hidden; }}
.gf-capsule-fill {{ height: 14px; border-radius: 7px; background: {ACCENT}; }}

/* Stats on the left, three rings inside each other on the right */
.gf-activity {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 1rem; align-items: center; }}
.gf-stat {{ margin-bottom: 0.55rem; }}
.gf-stat:last-child {{ margin-bottom: 0; }}
.gf-stat .gf-label {{ display: flex; align-items: center; gap: 0.4rem; }}
.gf-dot {{ width: 8px; height: 8px; border-radius: 50%; background: {ACCENT}; flex: none; }}
.gf-stat .gf-big {{ color: {ACCENT}; font-size: 1.45rem; }}
.gf-rings {{ width: 150px; height: 150px; }}

/* Tall rounded day shapes, Monday to Sunday */
.gf-days {{
  display: grid; grid-template-columns: repeat(7, minmax(0, 58px)); justify-content: space-between;
  gap: 0.3rem; margin-top: 0.75rem;
}}
.gf-day {{
  border-radius: 999px; padding: 1.15rem 0 1.05rem; text-align: center; line-height: 1.3;
  background: {TILE}; border: 1.5px solid transparent;
}}
.gf-day small {{ display: block; font-size: 0.72rem; color: {MUTED}; }}
.gf-day b {{ display: block; font-size: 1.05rem; }}
.gf-day.gf-today {{ border-color: color-mix(in srgb, currentColor 40%, transparent); }}
.gf-day.gf-on {{ background: {ACCENT}; color: {ON_ACCENT}; }}
.gf-day.gf-on small {{ color: {ON_ACCENT}; }}

/* Workout rows: darker rounded tile, lime icon square, value, date */
.gf-item {{
  display: grid; grid-template-columns: 44px minmax(0, 1fr) auto; gap: 0.85rem; align-items: center;
  background: {TILE}; border-radius: 18px; padding: 0.7rem 0.9rem 0.7rem 0.7rem; margin-top: 0.5rem;
}}
.gf-icon {{
  width: 44px; height: 44px; border-radius: 13px; background: {ACCENT}; color: {ON_ACCENT};
  display: flex; align-items: center; justify-content: center;
}}
.gf-icon svg {{ width: 22px; height: 22px; }}
.gf-item .gf-big {{ font-size: 1.2rem; }}
.gf-item-sub {{ font-size: 0.8rem; color: {MUTED}; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.gf-when {{ font-size: 0.85rem; color: {MUTED}; white-space: nowrap; }}

/* "See all" links in card headers */
[class*="st-key-gf-card"] [data-testid="stHorizontalBlock"]:has([data-testid="stPageLink"]) {{
  flex-wrap: nowrap; align-items: center;
}}
[class*="st-key-gf-card"] [data-testid="stHorizontalBlock"]:has([data-testid="stPageLink"]) > div {{ min-width: 0; }}
[class*="st-key-gf-card"] [data-testid="stColumn"]:has([data-testid="stPageLink"]) [data-testid="stVerticalBlock"] {{
  align-items: flex-end;
}}
[class*="st-key-gf-card"] [data-testid="stPageLink"] a {{ padding: 0; }}
[class*="st-key-gf-card"] [data-testid="stPageLink"] p {{ color: {ACCENT}; font-size: 0.85rem; font-weight: 600; }}
[class*="st-key-gf-card"] button[kind^="primary"],
[class*="st-key-gf-card"] button[kind^="primary"] p {{ color: {ON_ACCENT}; font-weight: 600; }}

/* Tablets and small laptops */
@media (max-width: 900px) {{
  .gf-rings {{ width: 128px; height: 128px; }}
}}
/* Phones */
@media (max-width: 640px) {{
  [class*="st-key-gf-card"] {{ border-radius: 20px; padding: 1rem 1rem 1.1rem; }}
  .gf-title {{ font-size: 1.65rem; }}
  .gf-big {{ font-size: 1.4rem; }}
  .gf-stat .gf-big {{ font-size: 1.2rem; }}
  .gf-rings {{ width: 104px; height: 104px; }}
  .gf-days {{ gap: 0.25rem; }}
  .gf-day {{ padding: 0.8rem 0 0.75rem; }}
  .gf-day small {{ font-size: 0.65rem; }}
  .gf-day b {{ font-size: 0.95rem; }}
  .gf-split.gf-wrap {{ flex-wrap: wrap; }}
  .gf-split.gf-wrap .gf-capsule {{ width: 100%; }}
  .gf-item {{ grid-template-columns: 38px minmax(0, 1fr) auto; gap: 0.6rem; }}
  .gf-icon {{ width: 38px; height: 38px; border-radius: 11px; }}
}}
</style>
"""

DUMBBELL = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" aria-hidden="true">'
    '<path d="M6 7v10M3.5 9.5v5M18 7v10M20.5 9.5v5M6 12h12"/></svg>'
)


def inject_style() -> None:
    """Add the shared CSS to the current page."""
    st.markdown(STYLE, unsafe_allow_html=True)


def html(markup: str) -> None:
    """Render a piece of the page's own HTML."""
    st.markdown(markup, unsafe_allow_html=True)


def page_header(title: str, subtitle: str) -> None:
    """Large page title with a short line under it."""
    html(f'<div class="gf-title">{title}</div><p class="gf-sub">{subtitle}</p>')


def card_header(title: str, link_page: str | None = None, link_label: str = "See all") -> None:
    """Card title on the left and an optional lime link to another page."""
    title_col, link_col = st.columns([3, 1], vertical_alignment="center")
    title_col.markdown(f'<div class="gf-heading">{title}</div>', unsafe_allow_html=True)
    if link_page:
        with link_col:
            try:
                st.page_link(link_page, label=link_label)
            except StreamlitAPIException:
                pass  # That page is not registered, e.g. a page opened alone in a test


def short_date(day: date) -> str:
    """date(2026, 11, 23) -> "Nov 23"."""
    return f"{day:%b} {day.day}"


def capsule(fraction: float) -> str:
    """Thick rounded progress bar; fraction is already capped at 1.0."""
    percent = round(fraction * 100)
    return (
        f'<div class="gf-capsule"><span class="gf-label">{percent}%</span>'
        f'<div class="gf-capsule-track"><div class="gf-capsule-fill" style="width:{percent}%"></div></div></div>'
    )


def rings(fractions: list[float]) -> str:
    """Rings inside each other, outermost first; each fraction capped at 1.0.

    Each ring gets a slightly dimmer lime so it can be matched to the
    stat with the same dot color next to it.
    """
    parts = []
    for index, fraction in enumerate(fractions):
        radius = 52 - index * 15
        length = 2 * math.pi * radius
        opacity = ring_opacity(index)
        parts.append(
            f'<circle cx="60" cy="60" r="{radius}" fill="none" stroke="currentColor" '
            'stroke-opacity="0.1" stroke-width="10"/>'
        )
        if fraction > 0:  # a zero-length arc with round ends would still draw a dot
            parts.append(
                f'<circle cx="60" cy="60" r="{radius}" fill="none" stroke="{ACCENT}" '
                f'stroke-opacity="{opacity}" stroke-width="10" stroke-linecap="round" '
                f'stroke-dasharray="{length * fraction:.1f} {length:.1f}" '
                'transform="rotate(-90 60 60)"/>'
            )
    return f'<svg class="gf-rings" viewBox="0 0 120 120" aria-hidden="true">{"".join(parts)}</svg>'


def ring_opacity(index: int) -> float:
    """Outer ring full lime, inner rings a little dimmer."""
    return [1.0, 0.7, 0.45][index]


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
                domain=False, labelPadding=8,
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
        base.mark_line(color=ACCENT, strokeWidth=3, interpolate="monotone"),
        base.mark_point(color=ACCENT, filled=True, size=110, opacity=1),
    ]
    if record_kg is not None:
        rule = alt.Chart(pd.DataFrame({"weight_kg": [record_kg]}))
        layers.append(
            rule.mark_rule(color=ACCENT, strokeDash=[4, 4], opacity=0.7).encode(y="weight_kg:Q")
        )
    return (
        alt.layer(*layers)
        .properties(height=210, background="transparent")
        .configure_view(stroke=None)
    )
