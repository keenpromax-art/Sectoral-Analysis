"""NSE Market Intelligence — Streamlit app.

Run locally:   streamlit run app.py
Deploy:        push this folder to GitHub → share.streamlit.io → main file = app.py
"""
import datetime
import html
import threading
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from pipeline import run_analysis
from insights import build_insights
from charts import build_charts
from pdf_builder import build_pdf
from html_builder import build_html

st.set_page_config(
    page_title="NSE Market Intelligence",
    page_icon="▪",
    layout="wide",
    initial_sidebar_state="auto",
)

# ───────────────────────── Editorial Dark-Mode Design System ─────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600&display=swap');

:root {
    --bg: #0A0B0D;
    --surface: #111317;
    --surface-2: #16191F;
    --border: rgba(255, 255, 255, 0.08);
    --border-strong: rgba(255, 255, 255, 0.16);
    --text: #F4F4F5;
    --text-2: #A1A1AA;
    --text-3: #71717A;
    --gold: #C8A96E;
    --gold-soft: rgba(200, 169, 110, 0.13);
    --up: #4ADE80;
    --down: #F87171;
}

/* Matte obsidian ground */
html, body, .stApp {
    background-color: var(--bg) !important;
    background-image: none !important;
    color: var(--text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

header[data-testid="stHeader"] {
    background: rgba(10, 11, 13, 0.88) !important;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
}

.block-container {
    padding-top: 1.9rem !important;
    padding-bottom: 4rem !important;
    max-width: 1300px !important;
}

/* Sidebar — matte architectural rail */
section[data-testid="stSidebar"] {
    background-color: #0D0E12 !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] > div {
    padding-top: 1.4rem;
}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label {
    color: #D4D4D8 !important;
}

.sb-wordmark {
    padding-bottom: 16px;
    margin-bottom: 18px;
    border-bottom: 1px solid var(--border);
}
.sb-kicker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 6px;
}
.sb-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.65rem;
    font-weight: 600;
    line-height: 1.08;
    color: var(--text);
}
.sb-meta {
    font-size: 0.77rem;
    color: var(--text-3);
    margin-top: 6px;
    line-height: 1.45;
}

/* Typography */
h1, h2, h3, h4 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: var(--text) !important;
    font-weight: 600 !important;
    letter-spacing: -0.015em !important;
}
p, li, [data-testid="stCaptionContainer"] {
    color: var(--text-2);
}

/* =====================================================================
   LANDING MASTHEAD (PRE-REPORT)
   ===================================================================== */
.masthead {
    border-top: 1px solid var(--border-strong);
    border-bottom: 1px solid var(--border);
    padding: 34px 0 30px;
    margin-bottom: 26px;
}
.masthead-eyebrow {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.71rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 14px;
}
.masthead-eyebrow span.muted {
    color: var(--text-3);
    letter-spacing: 0.10em;
}
.masthead-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: clamp(2.4rem, 4.5vw, 4.0rem);
    font-weight: 600;
    line-height: 1.02;
    letter-spacing: -0.025em;
    color: #FAFAFA;
    margin: 0 0 14px 0;
}
.masthead-deck {
    font-size: 1.0rem;
    line-height: 1.62;
    color: var(--text-2);
    max-width: 64ch;
    margin: 0;
}

/* =====================================================================
   FINAL REPORT EDITION HEADER (COMPACT & AUTHORITATIVE)
   ===================================================================== */
.report-header {
    border-top: 2px solid var(--gold);
    border-bottom: 1px solid var(--border);
    padding: 20px 0 18px;
    margin-bottom: 18px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 16px;
}
.rh-kicker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 6px;
}
.rh-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: clamp(1.9rem, 3.2vw, 2.75rem);
    font-weight: 600;
    line-height: 1.05;
    color: #FAFAFA;
    margin: 0;
    letter-spacing: -0.02em;
}
.rh-meta {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 6px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: var(--text-2);
}
.rh-meta b { color: var(--text); font-weight: 500; }
.regime-tag {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 3px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    font-weight: 600;
    border: 1px solid var(--border-strong);
}
.regime-bull { color: var(--up); border-color: rgba(74, 222, 128, 0.32); background: rgba(74, 222, 128, 0.08); }
.regime-bear { color: var(--down); border-color: rgba(248, 113, 113, 0.32); background: rgba(248, 113, 113, 0.08); }
.regime-mix  { color: var(--gold); border-color: rgba(200, 169, 110, 0.36); background: rgba(200, 169, 110, 0.09); }

/* =====================================================================
   EDITORIAL SECTION HEADERS & DIVIDERS
   ===================================================================== */
.sec-head {
    margin: 24px 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 8px;
}
.sec-head.tight { margin-top: 8px; }
.sec-kicker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--gold);
    display: block;
    margin-bottom: 2px;
}
.sec-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.5rem;
    font-weight: 600;
    color: var(--text);
    line-height: 1.15;
    margin: 0;
}
.sec-count {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: var(--text-3);
}

/* =====================================================================
   SHARED-HAIRLINE KPI LEDGER & HIGHLIGHT STRIP
   ===================================================================== */
.kpi-ledger {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    border-top: 1px solid var(--border-strong);
    border-left: 1px solid var(--border);
    margin-bottom: 18px;
}
.kpi-item {
    padding: 15px 17px;
    background: var(--surface);
    border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
}
.kpi-lbl {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.64rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--text-3);
    margin-bottom: 7px;
}
.kpi-val {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.3rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: #FAFAFA;
    line-height: 1.15;
}
.kpi-sub {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.73rem;
    color: var(--text-2);
    margin-top: 5px;
    font-variant-numeric: tabular-nums;
}
.kpi-sub.up { color: var(--up); }
.kpi-sub.down { color: var(--down); }
.kpi-meter {
    height: 3px;
    width: 100%;
    background: rgba(255, 255, 255, 0.08);
    margin-top: 9px;
    overflow: hidden;
}
.kpi-meter-fill {
    height: 100%;
    background: var(--gold);
}
.kpi-meter-fill.up { background: var(--up); }
.kpi-meter-fill.down { background: var(--down); }

/* 4-Column Executive Highlights Ledger */
.hi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    border-top: 1px solid var(--border);
    border-left: 1px solid var(--border);
    margin-bottom: 20px;
}
.hi-cell {
    padding: 14px 16px;
    background: var(--surface);
    border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
}
.hi-lbl {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.63rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--text-3);
    margin-bottom: 5px;
}
.hi-main {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.24rem;
    font-weight: 600;
    color: #FAFAFA;
    line-height: 1.2;
}
.hi-stat {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
    color: var(--text-2);
    margin-top: 4px;
}
.hi-stat.up { color: var(--up); }
.hi-stat.down { color: var(--down); }
.hi-stat.gold { color: var(--gold); }

/* =====================================================================
   LANDING SPECIFICATION GRID
   ===================================================================== */
.spec-section-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--text-3);
    margin: 26px 0 12px;
}
.spec-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    border-top: 1px solid var(--border);
    border-left: 1px solid var(--border);
}
.spec-cell {
    padding: 22px 24px;
    background: var(--surface);
    border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
    transition: background-color 0.2s ease;
}
.spec-cell:hover { background: var(--surface-2); }
.spec-num {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.69rem;
    color: var(--gold);
    letter-spacing: 0.10em;
    margin-bottom: 10px;
}
.spec-name {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.32rem;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 6px;
    line-height: 1.2;
}
.spec-desc {
    font-size: 0.85rem;
    line-height: 1.55;
    color: var(--text-2);
}

/* =====================================================================
   EDITORIAL BRIEF & METHODOLOGY CALLOUTS
   ===================================================================== */
.editorial-brief {
    padding: 20px 24px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 2px solid var(--gold);
    margin-bottom: 20px;
}
.editorial-brief-lbl {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.64rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 8px;
}
.editorial-brief-body {
    color: #E4E4E7;
    font-size: 0.95rem;
    line-height: 1.72;
}

.method-note {
    padding: 13px 18px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 2px solid var(--text-3);
    font-size: 0.83rem;
    line-height: 1.58;
    color: var(--text-2);
    margin-bottom: 18px;
}

/* Gallery Plate Header for Charts */
.plate-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 8px;
    margin-bottom: 10px;
    border-bottom: 1px solid var(--border);
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--text-3);
}
.plate-bar b {
    color: var(--gold);
    font-weight: 600;
}

/* =====================================================================
   CONTROLS, BUTTONS, TABS, FRAMES & TABLES
   ===================================================================== */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 5px !important;
    box-shadow: none !important;
}

button[kind="primary"] {
    background: #F4F4F5 !important;
    color: #09090B !important;
    border: 1px solid #F4F4F5 !important;
    border-radius: 4px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    min-height: 42px !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, border-color 0.15s ease !important;
}
button[kind="primary"]:hover {
    background: var(--gold) !important;
    border-color: var(--gold) !important;
    color: #09090B !important;
}

button[kind="secondary"],
div[data-testid="stDownloadButton"] button {
    background: transparent !important;
    color: #E4E4E7 !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 4px !important;
    font-weight: 500 !important;
    font-size: 0.84rem !important;
    min-height: 40px !important;
    box-shadow: none !important;
    transition: border-color 0.15s ease, color 0.15s ease, background-color 0.15s ease !important;
}
button[kind="secondary"]:hover,
div[data-testid="stDownloadButton"] button:hover {
    border-color: var(--gold) !important;
    color: var(--gold) !important;
    background: var(--gold-soft) !important;
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: var(--bg) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 4px !important;
    color: var(--text) !important;
}
div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: var(--gold) !important;
    box-shadow: none !important;
}
input, textarea { color: var(--text) !important; }

/* Architectural Underline Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 24px;
    background: transparent;
    border-bottom: 1px solid var(--border);
    padding: 0;
    margin-top: 8px;
    margin-bottom: 20px;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    padding: 10px 2px 12px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.86rem !important;
    font-weight: 500 !important;
    color: var(--text-3) !important;
    transition: color 0.15s ease, border-color 0.15s ease;
}
.stTabs [data-baseweb="tab"]:hover { color: var(--text) !important; }
.stTabs [aria-selected="true"] {
    color: #FAFAFA !important;
    border-bottom: 2px solid var(--gold) !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

/* Framed charts look deliberate even if PNGs have a light canvas */
div[data-testid="stImage"] img {
    border-radius: 3px;
    border: 1px solid var(--border);
}
.stDataFrame {
    border: 1px solid var(--border);
    border-radius: 4px;
}
hr { border-color: var(--border) !important; }

/* Colophon Footer */
.colophon {
    margin-top: 44px;
    padding-top: 16px;
    border-top: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.71rem;
    color: var(--text-3);
}

/* =====================================================================
   TABLET & ANDROID MOBILE RESPONSIVENESS
   ===================================================================== */
@media (max-width: 1080px) {
    .kpi-ledger { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .hi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .spec-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 768px) {
    .block-container {
        padding-top: 0.9rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
    .masthead { padding: 18px 0 16px; margin-bottom: 18px; }
    .masthead-title { font-size: 2.05rem; }
    .masthead-deck { font-size: 0.9rem; }

    .report-header { padding: 14px 0 14px; }
    .rh-title { font-size: 1.75rem; }
    .rh-meta { align-items: flex-start; }

    /* 2-Column Ledgers on Android */
    .kpi-ledger { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .kpi-item { padding: 12px 13px; }
    .kpi-val { font-size: 1.1rem; }

    .hi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .hi-cell { padding: 11px 12px; }
    .hi-main { font-size: 1.08rem; }

    .spec-grid { grid-template-columns: 1fr; }
    .spec-cell { padding: 16px 18px; }

    .sec-title { font-size: 1.32rem; }
    .editorial-brief { padding: 15px 16px; }

    /* Prevent Android auto-zoom on text input */
    input[type="text"] { font-size: 16px !important; min-height: 44px; }

    /* Swipeable underline tabs on Android */
    .stTabs [data-baseweb="tab-list"] {
        gap: 18px;
        overflow-x: auto;
        flex-wrap: nowrap;
        scrollbar-width: none;
        -webkit-overflow-scrolling: touch;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { display: none; }
    .stTabs [data-baseweb="tab"] { white-space: nowrap; font-size: 0.84rem !important; }
}
</style>
""", unsafe_allow_html=True)

_RENDER_LOCK = threading.Lock()          # matplotlib / ReportLab are not thread-safe
EXPIRY_CHOICES = {"Tuesday (NSE, since Sep-2025)": 1, "Thursday (legacy)": 3}


@st.cache_data(ttl=3600, show_spinner=False)
def cached_analysis(min_years: int, expiry_weekday: int, day_key: str):
    # day_key only busts the cache when the date changes
    return run_analysis(min_years=min_years, expiry_weekday=expiry_weekday)


def kpi_cell(label: str, value: str, sub: str = "", sub_cls: str = "", meter_pct: float = None, meter_cls: str = "") -> str:
    sub_html = f'<div class="kpi-sub {sub_cls}">{html.escape(sub)}</div>' if sub else ""
    meter_html = ""
    if meter_pct is not None:
        clamped = max(0.0, min(100.0, float(meter_pct)))
        meter_html = f'<div class="kpi-meter"><div class="kpi-meter-fill {meter_cls}" style="width:{clamped:.1f}%"></div></div>'
    return (
        f'<div class="kpi-item">'
        f'<div class="kpi-lbl">{html.escape(label)}</div>'
        f'<div class="kpi-val">{html.escape(str(value))}</div>'
        f'{sub_html}{meter_html}</div>'
    )


def sec_head(kicker: str, title: str, count: str = "", tight: bool = False):
    cls = "sec-head tight" if tight else "sec-head"
    cnt_html = f'<div class="sec-count">{html.escape(count)}</div>' if count else ""
    st.markdown(
        f'<div class="{cls}"><div><span class="sec-kicker">{html.escape(kicker)}</span>'
        f'<h3 class="sec-title">{html.escape(title)}</h3></div>{cnt_html}</div>',
        unsafe_allow_html=True,
    )


def editorial_brief(label: str, body: str):
    st.markdown(
        f'<div class="editorial-brief">'
        f'<div class="editorial-brief-lbl">{html.escape(label)}</div>'
        f'<div class="editorial-brief-body">{html.escape(str(body))}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ───────────────────────── sidebar ─────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sb-wordmark">
        <div class="sb-kicker">Equities &amp; Derivatives Desk</div>
        <div class="sb-title">NSE Intelligence</div>
        <div class="sb-meta">F&amp;O Universe · 28 Indicators · 14 Charts<br>PDF, Interactive HTML &amp; CSV Pack</div>
    </div>
    """, unsafe_allow_html=True)

    expiry_label = st.selectbox("Monthly expiry weekday", list(EXPIRY_CHOICES))
    min_years = st.slider("Min. years of history for seasonality", 2, 8, 3)

    st.divider()
    run_sidebar = st.button("Generate Report", type="primary", width="stretch", key="run_sidebar_btn")
    if st.button("Clear cached market data", width="stretch", key="clear_cache_btn"):
        st.cache_data.clear()
        st.session_state.pop("rep", None)
        st.toast("Cache cleared")


# ───────────────────────── pre-report landing state ─────────────────────────
run_main = False
if not st.session_state.get("rep"):
    ist_today = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y")
    st.markdown(f"""
    <div class="masthead">
        <div class="masthead-eyebrow">
            <span>NSE F&amp;O Research &amp; Sectoral Brief</span>
            <span class="muted">{ist_today} · IST</span>
        </div>
        <h1 class="masthead-title">NSE Market Intelligence</h1>
        <p class="masthead-deck">
            Systematic breadth, sectoral rotation, momentum leadership, historical volatility rank,
            and multi-year monthly seasonality across India's listed F&amp;O universe — compiled into
            an interactive workspace and downloadable executive reports.
        </p>
    </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):
        c1, c2 = st.columns([3.4, 1], vertical_alignment="center")
        c1.markdown(
            f"<div style='font-size:0.95rem;color:#F4F4F5;font-weight:500;margin-bottom:4px;'>Compile Today's Market Intelligence Pack</div>"
            f"<div style='font-size:0.83rem;color:#A1A1AA;'>Expiry schedule: <span style='color:#E4E4E7;'>{html.escape(expiry_label)}</span> · "
            f"Seasonality floor: <span style='color:#E4E4E7;'>{min_years} years</span> · First run pulls 1Y daily &amp; 10Y monthly history (~1–2 min).</div>",
            unsafe_allow_html=True,
        )
        run_main = c2.button("Generate Report", type="primary", width="stretch", key="run_main_btn")

run = run_sidebar or run_main

# ───────────────────────── run pipeline ─────────────────────────
if run:
    day_key = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    try:
        with st.status("Compiling NSE Market Intelligence …", expanded=True) as status:
            st.write("Downloading price history and computing 28 indicators per stock …")
            ctx = cached_analysis(min_years, EXPIRY_CHOICES[expiry_label], day_key)

            st.write("Generating rule-based market insights …")
            full = {**ctx, "insights": build_insights(ctx)}

            st.write("Rendering 14 analytical charts …")
            with _RENDER_LOCK:
                CH = build_charts(full)
                st.write("Assembling PDF and interactive HTML editions …")
                pdf_bytes = build_pdf(full, CH)
                html_bytes = build_html(full, CH)

            st.session_state["rep"] = {
                "ctx": full, "CH": CH, "pdf": pdf_bytes, "html": html_bytes,
                "csv": ctx["df"].to_csv(index=False).encode("utf-8"),
            }
            status.update(label="Report compiled", state="complete", expanded=False)
            st.rerun()
    except Exception as e:
        st.error(f"Could not generate the report: {e}")
        st.info("Yahoo Finance sometimes rate-limits shared cloud IPs. Wait a few minutes, "
                "click Clear cached market data, and try again.")

rep = st.session_state.get("rep")
if not rep:
    st.markdown('<div class="spec-section-label">Report Architecture · Six Analytical Modules</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="spec-grid">
        <div class="spec-cell">
            <div class="spec-num">01 / ROTATION</div>
            <div class="spec-name">Sectoral Breadth &amp; Leadership</div>
            <div class="spec-desc">Multi-horizon returns from 1D to 6M, sector breadth percentages, beta, Sharpe ratios, and relative strength tables.</div>
        </div>
        <div class="spec-cell">
            <div class="spec-num">02 / TECHNICALS</div>
            <div class="spec-name">Momentum &amp; Trend Regime</div>
            <div class="spec-desc">Top 20 momentum leaders, Golden Cross signals (SMA50 above SMA200), 52-week extremes, and RSI overbought/oversold scans.</div>
        </div>
        <div class="spec-cell">
            <div class="spec-num">03 / VOLATILITY</div>
            <div class="spec-name">Options &amp; HV Rank Desk</div>
            <div class="spec-desc">20-day Historical Volatility Rank within 1-year bands alongside Black-Scholes straddle cost and expected-move proxies.</div>
        </div>
        <div class="spec-cell">
            <div class="spec-num">04 / CYCLES</div>
            <div class="spec-name">Ten-Year Seasonality</div>
            <div class="spec-desc">Upcoming calendar month return distributions, historical win rates, and seasonal Sharpe rankings across F&amp;O constituents.</div>
        </div>
        <div class="spec-cell">
            <div class="spec-num">05 / DISCOVERY</div>
            <div class="spec-name">Live Universe Screener</div>
            <div class="spec-desc">Filter all F&amp;O stocks interactively by sector, RSI band, 6-factor composite signal score, or ticker substring.</div>
        </div>
        <div class="spec-cell">
            <div class="spec-num">06 / DISTRIBUTION</div>
            <div class="spec-name">Portable Research Pack</div>
            <div class="spec-desc">Export a print-ready landscape A4 PDF, a single-file offline interactive HTML dashboard, and complete raw CSV metrics.</div>
        </div>
    </div>
    <div class="colophon">
        <span>NSE Market Intelligence</span>
        <span>Data via Yahoo Finance (yfinance) · Computed locally · Informational only, not investment advice.</span>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

if not rep:  # bare mode: st.stop() above is a no-op outside `streamlit run`
    raise SystemExit(0)

c = rep["ctx"]
CH = rep["CH"]
df = c["df"]
sect = c["sect_agg"]
ins = c["insights"]

# ───────────────────────── Final Report Edition Banner ─────────────────────────
breadth_val = float(c["breadth_pct"])
if breadth_val >= 60:
    reg_label, reg_cls = "Constructive Breadth", "regime-bull"
elif breadth_val <= 40:
    reg_label, reg_cls = "Defensive Breadth", "regime-bear"
else:
    reg_label, reg_cls = "Selective Rotation", "regime-mix"

st.markdown(f"""
<div class="report-header">
    <div>
        <div class="rh-kicker">NSE Market Intelligence · {html.escape(str(c['week_str']))}</div>
        <h1 class="rh-title">Weekly F&amp;O &amp; Sectoral Edition</h1>
    </div>
    <div class="rh-meta">
        <span class="regime-tag {reg_cls}">{reg_label}</span>
        <div><b>{c['total']}</b> Tickers · <b>{len(sect)}</b> Sectors · Expiry <b>{c['expiry_date']:%d %b %Y}</b> ({c['days_to_expiry']}d)</div>
        <div style="color:#71717A;">Compiled {html.escape(str(c['gen_ts']))}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ───────────────────────── Hairline 6-KPI Ledger ─────────────────────────
nifty_cls = "up" if c["nifty_1w"] >= 0 else "down"
avg1w_cls = "up" if c["avg_1w"] >= 0 else "down"
breadth_cls = "up" if breadth_val >= 50 else "down"

kpi_html = "".join([
    kpi_cell("Nifty 50", f"{c['nifty_ltp']:,.0f}", f"{c['nifty_1w']:+.2f}% (1W)", nifty_cls),
    kpi_cell("Breadth (1W)", f"{breadth_val:.1f}%", f"{c['gainers_1w']} up / {c['losers_1w']} down", breadth_cls,
             meter_pct=breadth_val, meter_cls=breadth_cls),
    kpi_cell("Avg 1W Return", f"{c['avg_1w']:+.2f}%", f"{c['avg_1m']:+.2f}% (1M)", avg1w_cls),
    kpi_cell("RSI ≥70 / ≤30", f"{c['ob_count']} / {c['os_count']}", "Overbought / Oversold"),
    kpi_cell("MACD · Golden X", f"{c['macd_bull_c']} · {c['golden_c']}", "Trend Confirmations"),
    kpi_cell("Avg HV Rank", f"{c['avg_iv_rank']:.1f}", f"HV {c['avg_hv']:.1f}%",
             meter_pct=c["avg_iv_rank"]),
])
st.markdown(f'<div class="kpi-ledger">{kpi_html}</div>', unsafe_allow_html=True)

# ───────────────────────── Compact Export Rail ─────────────────────────
dl1, dl2, dl3 = st.columns(3, gap="small")
dl1.download_button(
    "Download Executive PDF (A4)", rep["pdf"],
    file_name=f"NSE_Intelligence_{c['report_dt']}.pdf",
    mime="application/pdf", width="stretch", type="primary",
    help="Print-ready landscape A4 report.",
)
dl2.download_button(
    "Download Interactive HTML", rep["html"],
    file_name=f"NSE_Intelligence_{c['report_dt']}.html",
    mime="text/html", width="stretch",
    help="Single offline file with sortable tables, screener & embedded charts.",
)
dl3.download_button(
    "Download Full Metrics (.csv)", rep["csv"],
    file_name=f"nse_metrics_{c['report_dt']}.csv",
    mime="text/csv", width="stretch",
    help="Complete 28-indicator dataset for Excel / Python.",
)


# ───────────────────────── Report Helpers (Gallery Plates + Styled Tables) ─────────────────────────
def plate(n: int, fig_no: str, label: str, caption: str = None):
    if CH.get(n):
        with st.container(border=True):
            st.markdown(
                f'<div class="plate-bar"><b>FIG. {fig_no}</b><span>{html.escape(label)}</span></div>',
                unsafe_allow_html=True,
            )
            st.image(CH[n], caption=caption, width="stretch")


PCT = st.column_config.NumberColumn(format="%+.2f%%")
CFG = {
    "LTP": st.column_config.NumberColumn("LTP ₹", format="₹%.2f"),
    "1D%": PCT, "1W%": PCT, "1M%": PCT, "3M%": PCT, "6M%": PCT, "1Y%": PCT, "SeaAvg%": PCT,
    "52WH%": PCT, "52WL%": PCT, "CurDD%": PCT, "MaxDD%": PCT,
    "RSI": st.column_config.NumberColumn(format="%.1f"),
    "HV%": st.column_config.NumberColumn(format="%.1f%%"),
    "IV_Rank": st.column_config.ProgressColumn("HV Rank", min_value=0, max_value=100, format="%.0f"),
    "MomScore": st.column_config.ProgressColumn("Momentum", min_value=0, max_value=100, format="%.0f"),
    "SeaWR%": st.column_config.NumberColumn("Win %", format="%.1f%%"),
    "Straddle%": st.column_config.NumberColumn(format="%.1f%%"),
    "ExpMove%": st.column_config.NumberColumn("Exp move ±%", format="%.1f%%"),
    "Signals": st.column_config.ProgressColumn("Signals /6", min_value=0, max_value=6, format="%d"),
}

SIGNED_COLS = {"1D%", "1W%", "1M%", "3M%", "6M%", "1Y%", "SeaAvg%", "52WH%", "52WL%", "CurDD%", "MaxDD%"}


def _color_signed(val):
    if pd.isna(val) or not isinstance(val, (int, float)):
        return ""
    if val > 0:
        return "color: #4ADE80;"
    if val < 0:
        return "color: #F87171;"
    return ""


def _color_rsi(val):
    if pd.isna(val) or not isinstance(val, (int, float)):
        return ""
    if val >= 70:
        return "color: #F87171; font-weight: 600;"
    if val <= 30:
        return "color: #4ADE80; font-weight: 600;"
    return ""


def table(d: pd.DataFrame, cols: list, height=None):
    sub = d[cols]
    col_cfg = {k_: v for k_, v in CFG.items() if k_ in cols}
    try:
        styler = sub.style
        map_fn = getattr(styler, "map", styler.applymap)
        signed_present = [col for col in cols if col in SIGNED_COLS]
        if signed_present:
            styler = map_fn(_color_signed, subset=signed_present)
        if "RSI" in cols:
            styler = map_fn(_color_rsi, subset=["RSI"])
        st.dataframe(styler, hide_index=True, width="stretch", column_config=col_cfg, height=height or "auto")
    except Exception:
        st.dataframe(sub, hide_index=True, width="stretch", column_config=col_cfg, height=height or "auto")


def _build_highlights():
    cards = []
    # 1 & 2. Leading & Lagging Sector (1W)
    if isinstance(sect, pd.DataFrame) and not sect.empty and "1W%" in sect.columns and "Sector" in sect.columns:
        valid_s = sect.dropna(subset=["1W%"])
        if not valid_s.empty:
            top_s = valid_s.loc[valid_s["1W%"].idxmax()]
            bot_s = valid_s.loc[valid_s["1W%"].idxmin()]
            cards.append(("Leading Sector · 1W", str(top_s["Sector"]), f"{float(top_s['1W%']):+.2f}%", "up"))
            cards.append(("Lagging Sector · 1W", str(bot_s["Sector"]), f"{float(bot_s['1W%']):+.2f}%", "down"))
    # 3. Top Momentum Leader
    tm = c.get("top_mom")
    if isinstance(tm, pd.DataFrame) and not tm.empty and "Ticker" in tm.columns:
        r0 = tm.iloc[0]
        score = f"Score {float(r0['MomScore']):.0f}" if "MomScore" in tm.columns and pd.notna(r0["MomScore"]) else ""
        ret1m = f" · {float(r0['1M%']):+.1f}% 1M" if "1M%" in tm.columns and pd.notna(r0["1M%"]) else ""
        cards.append(("Momentum Leader", str(r0["Ticker"]), f"{score}{ret1m}".strip(" ·"), "gold"))
    # 4. Top Seasonal Pick
    ts = c.get("top_sea")
    if isinstance(ts, pd.DataFrame) and not ts.empty and "Ticker" in ts.columns:
        r0 = ts.iloc[0]
        avg_s = f"{float(r0['SeaAvg%']):+.1f}% avg" if "SeaAvg%" in ts.columns and pd.notna(r0["SeaAvg%"]) else ""
        wr_s = f" · {float(r0['SeaWR%']):.0f}% win" if "SeaWR%" in ts.columns and pd.notna(r0["SeaWR%"]) else ""
        cards.append((f"{c['next_m_name']} Seasonal #1", str(r0["Ticker"]), f"{avg_s}{wr_s}".strip(" ·"), "up"))
    return cards


# ───────────────────────── Report Navigation Tabs ─────────────────────────
tabs = st.tabs([
    "Overview", "Sectors", "Movers", "Momentum",
    "Options", "Seasonality", "Screener", "Insights",
])

# ── TAB 0: OVERVIEW ──
with tabs[0]:
    editorial_brief("Executive Market Brief", ins["market_summary"])

    hi_cards = _build_highlights()
    if hi_cards:
        hi_html = "".join(
            f'<div class="hi-cell">'
            f'<div class="hi-lbl">{html.escape(lbl)}</div>'
            f'<div class="hi-main">{html.escape(main)}</div>'
            f'<div class="hi-stat {cls}">{html.escape(stat)}</div>'
            f'</div>'
            for lbl, main, stat, cls in hi_cards
        )
        st.markdown(f'<div class="hi-grid">{hi_html}</div>', unsafe_allow_html=True)

    sec_head("Visual Summary", "Market Structure & Cross-Section", tight=True)
    a, b = st.columns(2, gap="medium")
    with a:
        plate(1, "01", "Market Overview")
    with b:
        plate(9, "02", "Breadth & Participation")
        plate(8, "03", "Return Distribution")

    sec_head("Sector Matrix", "All NSE Sectors — Multi-Horizon Scorecard", f"{len(sect)} sectors")
    table(sect, ["Sector", "Count", "1D%", "1W%", "1M%", "3M%", "6M%", "RSI", "HV%", "IV_Rank",
                 "Beta", "Sharpe", "Breadth%"])

# ── TAB 1: SECTORS ──
with tabs[1]:
    sec_head("Rotation & Relative Strength", "Sectoral Performance Profile", f"{len(sect)} sectors", tight=True)
    plate(2, "04", "Sector Performance")
    plate(4, "05", "Multi-Horizon Sector Comparison")
    a, b = st.columns(2, gap="medium")
    with a:
        plate(10, "06", "Risk-Return & Dispersion")
    with b:
        plate(11, "07", "Sectoral Diagnostics")

# ── TAB 2: MOVERS ──
with tabs[2]:
    sec_head("Price Extremes & Breakouts", "Weekly Movers & 52-Week Positioning", tight=True)
    plate(3, "08", "Top Gainers & Losers")

    a, b = st.columns(2, gap="medium")
    with a:
        sec_head("Upper Band", "Near 52-Week High", "Top 12")
        table(df.nlargest(12, "52WH%"), ["Ticker", "Sector", "LTP", "52WH%", "RSI", "MomScore"])
    with b:
        sec_head("Lower Band", "Near 52-Week Low", "Top 12")
        table(df.nsmallest(12, "52WL%"), ["Ticker", "Sector", "LTP", "52WL%", "RSI", "MomScore"])

    gc_df = df[df["GoldenX"].fillna(False).astype(bool)]
    sec_head("Structural Trend", "Golden-Cross Constituents (SMA50 > SMA200)", f"{len(gc_df)} active · top 12 shown")
    table(gc_df.nlargest(12, "MomScore"),
          ["Ticker", "Sector", "LTP", "MomScore", "RSI", "1W%", "1M%", "Beta"])
    plate(12, "09", "Trend & Moving-Average Regime")

# ── TAB 3: MOMENTUM ──
with tabs[3]:
    sec_head("Factor Leadership", "Momentum Rankings & RSI Extremes", tight=True)
    plate(7, "10", "Momentum Distribution")

    sec_head("Leaders", "Top 20 Momentum Constituents", "Ranked by composite score")
    table(c["top_mom"], ["Ticker", "Sector", "LTP", "MomScore", "1M%", "3M%", "RSI", "Beta", "Signals"])

    a, b = st.columns(2, gap="medium")
    with a:
        sec_head("Stretched", "Overbought (RSI ≥ 70)", f"{c['ob_count']} tickers")
        table(c["ob_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "IV_Rank"])
    with b:
        sec_head("Compressed", "Oversold (RSI ≤ 30)", f"{c['os_count']} tickers")
        table(c["os_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "SeaAvg%"])

# ── TAB 4: OPTIONS ──
with tabs[4]:
    sec_head("Volatility Desk", "Historical Volatility Rank & Straddle Proxies", tight=True)
    st.markdown(
        '<div class="method-note"><b>Methodology:</b> No live IV feed is used. HV Rank measures where 20-day '
        'historical volatility sits within its 1-year range; straddle cost and expected-move figures are '
        'Black-Scholes proxies using HV as volatility input, not live option quotes.</div>',
        unsafe_allow_html=True,
    )
    a_c, b_c = st.columns(2, gap="medium")
    with a_c:
        plate(13, "11", "HV Rank Landscape")
    with b_c:
        plate(14, "12", "Straddle & Expected-Move Profile")

    a, b = st.columns(2, gap="medium")
    with a:
        sec_head("Rich Volatility", "High HV Rank — Premium-Selling Candidates", "Top 15")
        table(df.dropna(subset=["IV_Rank"]).nlargest(15, "IV_Rank"),
              ["Ticker", "Sector", "LTP", "IV_Rank", "HV%", "Straddle%", "RSI"])
    with b:
        sec_head("Event / Move Pricing", "Highest Straddle Cost", "Top 15")
        table(df.dropna(subset=["Straddle%"]).nlargest(15, "Straddle%"),
              ["Ticker", "Sector", "LTP", "Straddle%", "HV%", "ExpMove%", "RSI"])

# ── TAB 5: SEASONALITY ──
with tabs[5]:
    sec_head("Calendar Cycles", f"Multi-Year Seasonality — {c['next_m_name']}", f"Min. {min_years}Y history", tight=True)
    editorial_brief(f"{c['next_m_name']} Seasonal Read", ins["sea_reasoning"])

    plate(5, "13", f"{c['next_m_name']} Seasonal Return Profile")
    a, b = st.columns([3, 2], gap="medium")
    with a:
        sec_head("Top Picks", f"Top 15 {c['next_m_name']} Constituents by Seasonal Sharpe", tight=True)
        table(c["top_sea"], ["Ticker", "Sector", "LTP", "SeaAvg%", "SeaWR%", "SeaSharpe", "SeaYrs"])
    with b:
        plate(6, "14", "Win Rate & Consistency")

# ── TAB 6: SCREENER ──
with tabs[6]:
    sec_head("Discovery", "F&O Universe Screener", f"{len(df)} total constituents", tight=True)
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        secs = f1.multiselect("Sector", sorted(df["Sector"].unique()))
        rsi_lo, rsi_hi = f2.slider("RSI range", 0, 100, (0, 100))
        min_sig = f3.slider("Min. signals (of 6)", 0, 6, 0)
        q = f4.text_input("Ticker contains", placeholder="e.g. RELIANCE, HDFCBANK")

    v = df.copy()
    if secs:
        v = v[v["Sector"].isin(secs)]
    v = v[v["RSI"].between(rsi_lo, rsi_hi) | v["RSI"].isna()] if (rsi_lo, rsi_hi) != (0, 100) else v
    v = v[v["Signals"] >= min_sig]
    if q:
        v = v[v["Ticker"].str.contains(q.strip(), case=False, na=False)]

    allcols = [c_ for c_ in df.columns if c_ not in ("MACD_Bull", "GoldenX", "A_SMA20", "A_SMA50", "A_SMA200")] \
        + ["MACD_Bull", "GoldenX"]
    v_sorted = v.sort_values("MomScore", ascending=False)[allcols]

    sc1, sc2 = st.columns([3, 1], vertical_alignment="center")
    sc1.markdown(
        f"<div style='font-family:\"IBM Plex Mono\",monospace;font-size:0.74rem;color:#A1A1AA;letter-spacing:0.06em;'>"
        f"MATCHED <b style='color:#F4F4F5;'>{len(v_sorted)}</b> OF {len(df)} CONSTITUENTS</div>",
        unsafe_allow_html=True,
    )
    sc2.download_button(
        "Export Filtered CSV", v_sorted.to_csv(index=False).encode("utf-8"),
        file_name=f"nse_screener_{c['report_dt']}.csv", mime="text/csv", width="stretch",
    )
    table(v_sorted, allcols, height=620)

# ── TAB 7: INSIGHTS ──
with tabs[7]:
    sec_head("Rule-Based Research Memo", "Automated Synthesis & Desk Watchlist", "Derived directly from run metrics", tight=True)
    n1, n2 = st.columns(2, gap="medium")
    with n1:
        editorial_brief("Market Summary", ins["market_summary"])
    with n2:
        editorial_brief(f"{c['next_m_name']} Seasonality Thesis", ins["sea_reasoning"])

    a, b = st.columns(2, gap="medium")
    with a:
        sec_head("Allocation", "Sector Picks", tight=True)
        sp = pd.DataFrame(ins["sector_picks"])
        if not sp.empty:
            st.dataframe(sp, hide_index=True, width="stretch")
        else:
            st.caption("No sector picks triggered under current thresholds.")

        sec_head("Derivatives", "Options Candidates")
        oi = pd.DataFrame(ins["options_ideas"])
        if not oi.empty:
            st.dataframe(oi, hide_index=True, width="stretch")
        else:
            st.caption("No options candidates triggered under current thresholds.")
    with b:
        sec_head("Risk Management", "Risk Flags", tight=True)
        ra = pd.DataFrame(ins["risk_alerts"])
        if not ra.empty:
            st.dataframe(ra, hide_index=True, width="stretch")
        else:
            st.caption("No elevated risk flags triggered.")

        sec_head("Focus List", "Actionable Watchlist")
        wl = pd.DataFrame(ins["watchlist"])
        if not wl.empty:
            st.dataframe(wl, hide_index=True, width="stretch")
        else:
            st.caption("No watchlist entries generated.")

st.markdown("""
<div class="colophon">
    <span>NSE Market Intelligence</span>
    <span>Data: Yahoo Finance via yfinance · Rule-based local computation · Informational only — not investment advice.</span>
</div>
""", unsafe_allow_html=True)
