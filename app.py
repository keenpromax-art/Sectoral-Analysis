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
    --gold-soft: rgba(200, 169, 110, 0.14);
    --up: #4ADE80;
    --down: #F87171;
}

/* Pure obsidian ground — no neon blobs, no gradients */
html, body, .stApp {
    background-color: var(--bg) !important;
    background-image: none !important;
    color: var(--text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

header[data-testid="stHeader"] {
    background: rgba(10, 11, 13, 0.85) !important;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
}

.block-container {
    padding-top: 2.2rem !important;
    padding-bottom: 4rem !important;
    max-width: 1280px !important;
}

/* Sidebar — matte architectural rail */
section[data-testid="stSidebar"] {
    background-color: #0D0E12 !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] > div {
    padding-top: 1.5rem;
}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label {
    color: #D4D4D8 !important;
}

.sb-wordmark {
    padding-bottom: 18px;
    margin-bottom: 20px;
    border-bottom: 1px solid var(--border);
}
.sb-kicker {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.66rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 6px;
}
.sb-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.65rem;
    font-weight: 600;
    line-height: 1.1;
    color: var(--text);
    letter-spacing: -0.01em;
}
.sb-meta {
    font-size: 0.78rem;
    color: var(--text-3);
    margin-top: 6px;
    line-height: 1.45;
}

/* Headings */
h1, h2, h3, h4 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: var(--text) !important;
    font-weight: 600 !important;
    letter-spacing: -0.015em !important;
}
h2 { font-size: 1.85rem !important; }
h3 { font-size: 1.38rem !important; }
p, li, [data-testid="stCaptionContainer"] {
    color: var(--text-2);
}

/* =====================================================================
   EDITORIAL MASTHEAD (GRAND THROUGH PROPORTION & TYPOGRAPHY)
   ===================================================================== */
.masthead {
    border-top: 1px solid var(--border-strong);
    border-bottom: 1px solid var(--border);
    padding: 34px 0 30px;
    margin-bottom: 28px;
}
.masthead-eyebrow {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 16px;
}
.masthead-eyebrow span.muted {
    color: var(--text-3);
    letter-spacing: 0.10em;
}
.masthead-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: clamp(2.4rem, 4.6vw, 4.1rem);
    font-weight: 600;
    line-height: 1.02;
    letter-spacing: -0.025em;
    color: #FAFAFA;
    margin: 0 0 14px 0;
}
.masthead-deck {
    font-size: 1.02rem;
    line-height: 1.62;
    color: var(--text-2);
    max-width: 64ch;
    margin: 0;
}

/* =====================================================================
   LANDING SPECIFICATION LEDGER (ZERO EMOJIS, SWISS PRECISION)
   ===================================================================== */
.spec-section-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: var(--text-3);
    margin: 28px 0 12px;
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
.spec-cell:hover {
    background: var(--surface-2);
}
.spec-num {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.70rem;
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
   REPORT KPI STRIP (SHARED HAIRLINE GRID, LIKE A PRIVATE TERMINAL)
   ===================================================================== */
.meta-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px 0;
    margin-bottom: 18px;
    border-bottom: 1px solid var(--border);
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.74rem;
    color: var(--text-2);
}
.meta-bar b {
    color: var(--text);
    font-weight: 500;
}
.meta-bar .gold {
    color: var(--gold);
}

.kpi-ledger {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    border-top: 1px solid var(--border-strong);
    border-left: 1px solid var(--border);
    margin-bottom: 26px;
}
.kpi-item {
    padding: 16px 18px;
    background: var(--surface);
    border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
}
.kpi-lbl {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.66rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--text-3);
    margin-bottom: 8px;
}
.kpi-val {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.32rem;
    font-weight: 600;
    color: #FAFAFA;
    line-height: 1.15;
}
.kpi-sub {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.74rem;
    color: var(--text-2);
    margin-top: 6px;
}
.kpi-sub.up { color: var(--up); }
.kpi-sub.down { color: var(--down); }

/* Editorial Insight Block */
.editorial-note {
    padding: 20px 24px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 2px solid var(--gold);
    color: #E4E4E7;
    font-size: 0.96rem;
    line-height: 1.7;
    margin-bottom: 20px;
}

/* =====================================================================
   CLEAN CONTROLS, BUTTONS, TABS, CHARTS & TABLES
   ===================================================================== */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    box-shadow: none !important;
}

/* Primary button: crisp ivory paper on obsidian */
button[kind="primary"] {
    background: #F4F4F5 !important;
    color: #09090B !important;
    border: 1px solid #F4F4F5 !important;
    border-radius: 4px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    letter-spacing: 0.01em;
    min-height: 44px !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, border-color 0.15s ease !important;
}
button[kind="primary"]:hover {
    background: var(--gold) !important;
    border-color: var(--gold) !important;
    color: #09090B !important;
}

/* Secondary & Download buttons: quiet hairline ghost */
button[kind="secondary"],
div[data-testid="stDownloadButton"] button {
    background: transparent !important;
    color: #E4E4E7 !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 4px !important;
    font-weight: 500 !important;
    font-size: 0.86rem !important;
    min-height: 42px !important;
    box-shadow: none !important;
    transition: border-color 0.15s ease, color 0.15s ease, background-color 0.15s ease !important;
}
button[kind="secondary"]:hover,
div[data-testid="stDownloadButton"] button:hover {
    border-color: var(--gold) !important;
    color: var(--gold) !important;
    background: var(--gold-soft) !important;
}

/* Inputs & selects */
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: var(--surface) !important;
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
    margin-bottom: 22px;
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
.stTabs [data-baseweb="tab"]:hover {
    color: var(--text) !important;
}
.stTabs [aria-selected="true"] {
    color: #FAFAFA !important;
    border-bottom: 2px solid var(--gold) !important;
}
.stTabs [data-baseweb="tab-highlight"] {
    display: none !important;
}

/* Charts & Tables */
div[data-testid="stImage"] img {
    border-radius: 4px;
    border: 1px solid var(--border);
}
.stDataFrame {
    border: 1px solid var(--border);
    border-radius: 4px;
}
hr {
    border-color: var(--border) !important;
}

/* Footer */
.colophon {
    margin-top: 44px;
    padding-top: 18px;
    border-top: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: var(--text-3);
}

/* =====================================================================
   TABLET & ANDROID MOBILE RESPONSIVENESS
   ===================================================================== */
@media (max-width: 1024px) {
    .kpi-ledger { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .spec-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 768px) {
    .block-container {
        padding-top: 1rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }
    .masthead { padding: 20px 0 18px; margin-bottom: 18px; }
    .masthead-title { font-size: 2.1rem; }
    .masthead-deck { font-size: 0.92rem; }

    /* 2-column ledger on Android */
    .kpi-ledger { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .kpi-item { padding: 13px 14px; }
    .kpi-val { font-size: 1.12rem; }

    /* 1-column spec list on Android */
    .spec-grid { grid-template-columns: 1fr; }
    .spec-cell { padding: 16px 18px; }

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


def kpi_cell(label: str, value: str, sub: str = "", sub_cls: str = "") -> str:
    sub_html = f'<div class="kpi-sub {sub_cls}">{html.escape(sub)}</div>' if sub else ""
    return (
        f'<div class="kpi-item">'
        f'<div class="kpi-lbl">{html.escape(label)}</div>'
        f'<div class="kpi-val">{html.escape(str(value))}</div>'
        f'{sub_html}</div>'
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


# ───────────────────────── masthead ─────────────────────────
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

# On-page action strip when no report is loaded (smooth on both laptop & Android)
run_main = False
if not st.session_state.get("rep"):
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

c = rep["ctx"]; CH = rep["CH"]; df = c["df"]; sect = c["sect_agg"]

# ───────────────────────── report meta bar + hairline KPI ledger ─────────────────────────
st.markdown(f"""
<div class="meta-bar">
    <div>
        <b>{html.escape(str(c['week_str']))}</b> &nbsp;·&nbsp;
        {c['total']} Tickers &nbsp;·&nbsp;
        {len(sect)} Sectors &nbsp;·&nbsp;
        <span class="gold">Next Expiry {c['expiry_date']:%d %b %Y} ({c['days_to_expiry']}d)</span>
    </div>
    <div>Generated {html.escape(str(c['gen_ts']))}</div>
</div>
""", unsafe_allow_html=True)

nifty_cls = "up" if c["nifty_1w"] >= 0 else "down"
avg1w_cls = "up" if c["avg_1w"] >= 0 else "down"
breadth_cls = "up" if c["breadth_pct"] >= 50 else "down"

kpi_html = "".join([
    kpi_cell("Nifty 50", f"{c['nifty_ltp']:,.0f}", f"{c['nifty_1w']:+.2f}% 1W", nifty_cls),
    kpi_cell("Breadth (1W)", f"{c['breadth_pct']:.1f}%", f"{c['gainers_1w']} up / {c['losers_1w']} down", breadth_cls),
    kpi_cell("Avg 1W Return", f"{c['avg_1w']:+.2f}%", f"{c['avg_1m']:+.2f}% 1M", avg1w_cls),
    kpi_cell("RSI ≥70 / ≤30", f"{c['ob_count']} / {c['os_count']}", "Overbought / Oversold"),
    kpi_cell("MACD · Golden X", f"{c['macd_bull_c']} · {c['golden_c']}", "Trend Confirmations"),
    kpi_cell("Avg HV Rank", f"{c['avg_iv_rank']:.1f}", f"HV {c['avg_hv']:.1f}%"),
])
st.markdown(f'<div class="kpi-ledger">{kpi_html}</div>', unsafe_allow_html=True)

# ───────────────────────── downloads strip ─────────────────────────
st.markdown('<div class="spec-section-label" style="margin-top:0;">Downloads &amp; Portable Editions</div>', unsafe_allow_html=True)
d1, d2, d3 = st.columns(3, gap="medium")
with d1:
    with st.container(border=True):
        st.markdown("**PDF Report**  \n<span style='font-size:0.8rem;color:#A1A1AA;'>Landscape A4 print-ready edition for distribution.</span>", unsafe_allow_html=True)
        st.download_button(
            "Download PDF", rep["pdf"],
            file_name=f"NSE_Intelligence_{c['report_dt']}.pdf",
            mime="application/pdf", width="stretch", type="primary",
            help="Styled, print-ready multi-page report (landscape A4).",
        )
with d2:
    with st.container(border=True):
        st.markdown("**Interactive HTML**  \n<span style='font-size:0.8rem;color:#A1A1AA;'>Self-contained offline dashboard with sortable tables.</span>", unsafe_allow_html=True)
        st.download_button(
            "Download HTML", rep["html"],
            file_name=f"NSE_Intelligence_{c['report_dt']}.html",
            mime="text/html", width="stretch",
            help="Single self-contained file: sortable tables, screener search/filter, embedded charts.",
        )
with d3:
    with st.container(border=True):
        st.markdown("**Metrics Dataset (.csv)**  \n<span style='font-size:0.8rem;color:#A1A1AA;'>Complete 28-indicator dataset for Excel or Python.</span>", unsafe_allow_html=True)
        st.download_button(
            "Download CSV", rep["csv"],
            file_name=f"nse_metrics_{c['report_dt']}.csv",
            mime="text/csv", width="stretch",
            help="Every metric for every ticker — for Excel / your own analysis.",
        )

st.write("")


# ───────────────────────── helpers ─────────────────────────
def img(n, caption=None):
    if CH.get(n):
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


def table(d, cols, height=None):
    st.dataframe(
        d[cols], hide_index=True, width="stretch",
        column_config={k_: v for k_, v in CFG.items() if k_ in cols},
        height=height or "auto",
    )


# ───────────────────────── tabs ─────────────────────────
tabs = st.tabs([
    "Overview", "Sectors", "Movers", "Momentum",
    "Options", "Seasonality", "Screener", "Insights",
])

with tabs[0]:
    a, b = st.columns(2)
    with a:
        img(1)
    with b:
        img(9)
        img(8)
    st.subheader("Sector Overview")
    table(sect, ["Sector", "Count", "1D%", "1W%", "1M%", "3M%", "6M%", "RSI", "HV%", "IV_Rank",
                 "Beta", "Sharpe", "Breadth%"])

with tabs[1]:
    img(2)
    img(4)
    a, b = st.columns(2)
    with a:
        img(10)
    with b:
        img(11)

with tabs[2]:
    img(3)
    a, b = st.columns(2)
    with a:
        st.subheader("Near 52-Week High")
        table(df.nlargest(12, "52WH%"), ["Ticker", "Sector", "LTP", "52WH%", "RSI", "MomScore"])
    with b:
        st.subheader("Near 52-Week Low")
        table(df.nsmallest(12, "52WL%"), ["Ticker", "Sector", "LTP", "52WL%", "RSI", "MomScore"])
    st.subheader("Golden-Cross Constituents (SMA50 > SMA200)")
    table(df[df["GoldenX"].fillna(False).astype(bool)].nlargest(12, "MomScore"),
          ["Ticker", "Sector", "LTP", "MomScore", "RSI", "1W%", "1M%", "Beta"])
    img(12)

with tabs[3]:
    img(7)
    st.subheader("Top 20 Momentum Leaders")
    table(c["top_mom"], ["Ticker", "Sector", "LTP", "MomScore", "1M%", "3M%", "RSI", "Beta", "Signals"])
    a, b = st.columns(2)
    with a:
        st.subheader(f"Overbought (RSI ≥ 70) — {c['ob_count']}")
        table(c["ob_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "IV_Rank"])
    with b:
        st.subheader(f"Oversold (RSI ≤ 30) — {c['os_count']}")
        table(c["os_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "SeaAvg%"])

with tabs[4]:
    st.caption("No IV feed is used. HV Rank measures where 20-day historical volatility sits in its 1-year range; "
               "straddle and expected-move figures are Black-Scholes proxies using HV as volatility input, not live quotes.")
    img(13)
    img(14)
    a, b = st.columns(2)
    with a:
        st.subheader("High HV Rank — Premium-Selling Candidates")
        table(df.dropna(subset=["IV_Rank"]).nlargest(15, "IV_Rank"),
              ["Ticker", "Sector", "LTP", "IV_Rank", "HV%", "Straddle%", "RSI"])
    with b:
        st.subheader("Highest Straddle Cost")
        table(df.dropna(subset=["Straddle%"]).nlargest(15, "Straddle%"),
              ["Ticker", "Sector", "LTP", "Straddle%", "HV%", "ExpMove%", "RSI"])

with tabs[5]:
    st.subheader(f"Seasonality — {c['next_m_name']}")
    img(5)
    a, b = st.columns([3, 2])
    with a:
        st.markdown(f"**Top 15 {c['next_m_name']} picks by seasonal Sharpe**")
        table(c["top_sea"], ["Ticker", "Sector", "LTP", "SeaAvg%", "SeaWR%", "SeaSharpe", "SeaYrs"])
    with b:
        img(6)

with tabs[6]:
    st.subheader("Universe Screener")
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
    st.caption(f"Showing {len(v)} of {len(df)} tickers")
    allcols = [c_ for c_ in df.columns if c_ not in ("MACD_Bull", "GoldenX", "A_SMA20", "A_SMA50", "A_SMA200")] \
        + ["MACD_Bull", "GoldenX"]
    st.dataframe(v.sort_values("MomScore", ascending=False)[allcols], hide_index=True, width="stretch",
                 height=620, column_config={k_: x for k_, x in CFG.items() if k_ in allcols})

ins = c["insights"]
with tabs[7]:
    st.caption("Rule-based synthesis derived directly from the metrics in this run.")
    st.subheader("Market Summary")
    st.markdown(f'<div class="editorial-note">{html.escape(str(ins["market_summary"]))}</div>', unsafe_allow_html=True)
    st.subheader(f"{c['next_m_name']} Seasonality")
    st.markdown(f'<div class="editorial-note">{html.escape(str(ins["sea_reasoning"]))}</div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    with a:
        st.subheader("Sector Picks")
        st.dataframe(pd.DataFrame(ins["sector_picks"]), hide_index=True, width="stretch")
        st.subheader("Options Candidates")
        st.dataframe(pd.DataFrame(ins["options_ideas"]), hide_index=True, width="stretch")
    with b:
        st.subheader("Risk Flags")
        st.dataframe(pd.DataFrame(ins["risk_alerts"]), hide_index=True, width="stretch")
        st.subheader("Watchlist")
        st.dataframe(pd.DataFrame(ins["watchlist"]), hide_index=True, width="stretch")

st.markdown("""
<div class="colophon">
    <span>NSE Market Intelligence</span>
    <span>Data: Yahoo Finance via yfinance · Rule-based local computation · Informational only — not investment advice.</span>
</div>
""", unsafe_allow_html=True)
