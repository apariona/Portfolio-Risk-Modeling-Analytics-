"""Black Swan visual system: colours, Plotly template, CSS and small layout components.

Colours are the validated dark-mode steps of the reference data-viz palette
(categorical slots in fixed order, status colours reserved for state).
Every model keeps its colour on every page.
"""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

PAGE = "#0b0b0b"
SURFACE = "#191919"
INK = "#efefef"
INK_2 = "#9c9c9c"
GRID = "#303030"
AXIS = "#474747"
BORDER = "rgba(255,255,255,0.10)"
ACCENT = "#9887ef"

# Categorical slots (dark steps), fixed order: blue, orange, aqua, yellow, magenta, green, violet, red.
SLOTS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
MODEL_COLORS = {"Gaussian": SLOTS[0], "Historical": SLOTS[1], "EWMA Gaussian": SLOTS[2]}
MODEL_LABELS = {"Gaussian": "Rolling Gaussian", "Historical": "Historical simulation", "EWMA Gaussian": "EWMA Gaussian"}
LOSS_COLOR = "#6f6f6f"
STATUS = {"good": "#0aac23", "warning": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d"}
ZONE_COLORS = {"green": STATUS["good"], "yellow": STATUS["warning"], "red": STATUS["critical"]}
DIVERGING = [[0.0, "#1757ac"], [0.25, "#519ced"], [0.5, "#383838"], [0.75, "#eb6263"], [1.0, "#b0272a"]]
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'

pio.templates["blackswan"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, color=INK, size=13),
    paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
    colorway=SLOTS,
    margin=dict(l=56, r=24, t=48, b=44),
    title=dict(font=dict(size=15, color=INK), x=0, xanchor="left", y=0.97),
    xaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, tickfont=dict(color=INK_2), title_font=dict(color=INK_2),
               showspikes=True, spikecolor=AXIS, spikethickness=1, spikedash="solid", spikemode="across"),
    yaxis=dict(gridcolor=GRID, linecolor=AXIS, zerolinecolor=AXIS, tickfont=dict(color=INK_2), title_font=dict(color=INK_2)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color=INK_2),
                bgcolor="rgba(0,0,0,0)"),
    hoverlabel=dict(bgcolor="#262626", bordercolor=BORDER, font=dict(family=FONT, color=INK)),
    hovermode="x unified",
))
pio.templates.default = "blackswan"

CSS = f"""
<style>
html, body, [class*="css"], .stMarkdown, .stText {{ font-family: {FONT}; }}
.block-container {{ padding-top: 2.2rem; max-width: 1400px; }}
h1, h2, h3 {{ letter-spacing: -0.01em; }}
.bs-eyebrow {{ color: {INK_2}; font-size: 0.78rem; letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 0.1rem; }}
.bs-title {{ font-size: 1.9rem; font-weight: 650; margin: 0 0 0.2rem 0; color: {INK}; }}
.bs-sub {{ color: {INK_2}; font-size: 0.98rem; margin-bottom: 1.2rem; max-width: 70ch; }}
.bs-card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px; padding: 14px 16px; height: 100%; }}
.bs-card .label {{ color: {INK_2}; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; }}
.bs-card .value {{ color: {INK}; font-size: 1.55rem; font-weight: 600; margin-top: 4px; }}
.bs-card .note {{ color: {INK_2}; font-size: 0.8rem; margin-top: 2px; }}
.bs-badge {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.75rem; border: 1px solid {BORDER};
            color: {INK}; background: #222; margin-left: 8px; vertical-align: middle; }}
.bs-note {{ border-left: 3px solid {ACCENT}; background: {SURFACE}; padding: 10px 14px; border-radius: 0 8px 8px 0;
           color: {INK_2}; font-size: 0.88rem; margin: 0.4rem 0 1rem 0; }}
.bs-note b {{ color: {INK}; }}
.bs-lock {{ color: {INK_2}; font-size: 0.78rem; border-top: 1px solid {BORDER}; padding-top: 10px; margin-top: 8px; }}
.bs-dot {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; vertical-align: baseline; }}
[data-testid="stSidebar"] {{ border-right: 1px solid {BORDER}; }}
</style>
"""


def apply():
    st.markdown(CSS, unsafe_allow_html=True)


def header(eyebrow, title, subtitle):
    st.markdown(f'<div class="bs-eyebrow">{eyebrow}</div><div class="bs-title">{title}</div>'
                f'<div class="bs-sub">{subtitle}</div>', unsafe_allow_html=True)


def cards(items):
    """items: list of (label, value, note)."""
    columns = st.columns(len(items))
    for column, (label, value, note) in zip(columns, items):
        column.markdown(f'<div class="bs-card"><div class="label">{label}</div><div class="value">{value}</div>'
                        f'<div class="note">{note}</div></div>', unsafe_allow_html=True)


def note(html):
    st.markdown(f'<div class="bs-note">{html}</div>', unsafe_allow_html=True)


def zone_chip(zone):
    return f'<span class="bs-dot" style="background:{ZONE_COLORS[zone]}"></span>{zone.title()}'


def pct(value, digits=2):
    return f"{100 * value:.{digits}f}%"


def chart(fig, height=380):
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
