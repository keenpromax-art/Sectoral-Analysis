"""NSE Market Intelligence — Grand Neon Edition (Streamlit app).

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
    page_title="NSE Market Intelligence · Neon Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto",
)

# ───────────────────────── Grand Neon-Obsidian UI (Laptop + Android) ─────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&family=Space+Grotesk:wght@600;700;800&display=swap');

:root {
    --bg-void: #050814;
    --bg-card: rgba(14, 22, 44, 0.76);
    --bg-card-hover: rgba(20, 31, 60, 0.90);
    --border-subtle: rgba(148, 163, 184, 0.17);
    --neon-cyan: #00F0FF;
    --neon-violet: #9D4EDD;
    --neon-indigo: #6366F1;
    --neon-emerald: #00F5A0;
    --neon-rose: #FF3B6B;
    --neon-gold: #F5C542;
    --text-primary: #F8FAFC;
    --text-muted: #94A3B8;
}

/* Force obsidian aurora background across light/dark browser modes */
html, body, .stApp {
    background-color: var(--bg-void) !important;
    background-image:
        radial-gradient(950px 520px at 10% -8%, rgba(99, 102, 241, 0.18), transparent 60%),
        radial-gradient(820px 480px at 94% 4%, rgba(0, 240, 255, 0.13), transparent 56%),
        radial-gradient(760px 520px at 50% 106%, rgba(157, 78, 221, 0.14), transparent 60%) !important;
    background-attachment: fixed !important;
    color: var(--text-primary) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

header[data-testid="stHeader"] {
    background: rgba(5, 8, 20, 0.72) !important;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid rgba(0, 240, 255, 0.12);
}

.block-container {
    padding-top: 1.35rem !important;
    padding-bottom: 3.5rem !important;
    max-width: 1340px !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #070B1A 0%, #0A1128 55%, #070B18 100%) !important;
    border-right: 1px solid rgba(0, 240, 255, 0.16) !important;
}
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label {
    color: #E2E8F0 !important;
}
.sidebar-brand {
    padding: 15px 16px;
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(0, 240, 255, 0.11), rgba(157, 78, 221, 0.16));
    border: 1px solid rgba(0, 240, 255, 0.28);
    box-shadow: 0 0 26px rgba(0, 240, 255, 0.10);
    margin-bottom: 14px;
}
.sidebar-brand-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.24rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #FFFFFF, #7DD3FC, #D8B4FE);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.sidebar-brand-sub {
    font-size: 0.75rem;
    color: #94A3B8;
    margin-top: 4px;
    line-height: 1.4;
}

/* Typography */
h1, h2, h3, h4 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #F8FAFC !important;
    letter-spacing: -0.02em;
}
p, li, label, [data-testid="stCaptionContainer"] {
    color: #CBD5E1;
}

/* =====================================================================
   GRAND ARCHITECTURAL HERO MONUMENT
   ===================================================================== */
.grand-hero {
    position: relative;
    overflow: hidden;
    border-radius: 24px;
    margin-bottom: 20px;
    background:
        radial-gradient(860px 380px at 88% -24%, rgba(0, 240, 255, 0.30), transparent 60%),
        radial-gradient(760px 420px at -8% 120%, rgba(157, 78, 221, 0.38), transparent 58%),
        radial-gradient(500px 260px at 50% 0%, rgba(245, 197, 66, 0.11), transparent 65%),
        linear-gradient(135deg, #060B19 0%, #0D1633 48%, #14113D 100%);
    border: 1px solid rgba(0, 240, 255, 0.30);
    box-shadow:
        0 0 0 1px rgba(157, 78, 221, 0.18) inset,
        0 28px 65px -20px rgba(0, 0, 0, 0.88),
        0 0 46px -14px rgba(0, 240, 255, 0.24);
}
.grand-hero::before {
    content: "";
    position: absolute;
    inset: 0;
    background-image:
        linear-gradient(rgba(0, 240, 255, 0.05) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 240, 255, 0.05) 1px, transparent 1px);
    background-size: 36px 36px;
    mask-image: radial-gradient(ellipse at 72% 35%, #000 18%, transparent 76%);
    -webkit-mask-image: radial-gradient(ellipse at 72% 35%, #000 18%, transparent 76%);
    pointer-events: none;
}
.grand-hero-bar {
    height: 3px;
    width: 100%;
    background: linear-gradient(90deg, transparent 0%, #00F0FF 26%, #9D4EDD 54%, #F5C542 78%, transparent 100%);
}
.grand-hero-body {
    position: relative;
    z-index: 2;
    padding: 34px 40px 26px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 22px;
}
.grand-hero-left {
    max-width: 720px;
}
.live-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 5px 14px;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    color: #00F0FF;
    background: rgba(0, 240, 255, 0.10);
    border: 1px solid rgba(0, 240, 255, 0.36);
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.18);
    margin-bottom: 14px;
}
.live-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #00F5A0;
    box-shadow: 0 0 10px #00F5A0;
    animation: pulse-neon 2.2s infinite;
}
@keyframes pulse-neon {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.45; transform: scale(1.3); }
}
.grand-hero h1 {
    margin: 0 0 10px 0 !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 2.6rem !important;
    font-weight: 800 !important;
    line-height: 1.08 !important;
    letter-spacing: -0.035em !important;
    background: linear-gradient(95deg, #FFFFFF 0%, #E0F2FE 42%, #7DD3FC 72%, #D8B4FE 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.grand-hero p {
    margin: 0;
    font-size: 1.0rem;
    line-height: 1.58;
    color: #CBD5E1;
    max-width: 62ch;
}
.hero-stats {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
}
.hero-stat-pill {
    padding: 12px 16px;
    border-radius: 14px;
    background: rgba(5, 8, 20, 0.58);
    border: 1px solid rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(12px);
    min-width: 112px;
}
.hero-stat-num {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.22rem;
    font-weight: 700;
    color: #FFFFFF;
}
.hero-stat-num.cyan { color: #00F0FF; text-shadow: 0 0 14px rgba(0, 240, 255, 0.45); }
.hero-stat-num.gold { color: #F5C542; text-shadow: 0 0 14px rgba(245, 197, 66, 0.35); }
.hero-stat-num.emerald { color: #00F5A0; text-shadow: 0 0 14px rgba(0, 245, 160, 0.35); }
.hero-stat-num.violet { color: #C084FC; text-shadow: 0 0 14px rgba(192, 132, 252, 0.4); }
.hero-stat-lbl {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
    margin-top: 2px;
    font-weight: 600;
}

/* Marquee Ticker Tape */
.neon-tape {
    position: relative;
    border-top: 1px solid rgba(0, 240, 255, 0.16);
    background: rgba(4, 7, 18, 0.68);
    padding: 9px 0;
    overflow: hidden;
    -webkit-mask-image: linear-gradient(to right, transparent, #000 5%, #000 95%, transparent);
    mask-image: linear-gradient(to right, transparent, #000 5%, #000 95%, transparent);
}
.neon-tape-track {
    display: inline-flex;
    white-space: nowrap;
    animation: neon-scroll 70s linear infinite;
    will-change: transform;
}
.neon-tape span {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    color: rgba(148, 163, 184, 0.88);
    padding: 0 1rem;
}
.neon-tape b { color: #00F0FF; font-weight: 700; }
@keyframes neon-scroll {
    from { transform: translateX(0); }
    to { transform: translateX(-50%); }
}
@media (prefers-reduced-motion: reduce) {
    .neon-tape-track, .live-dot { animation: none; }
}

/* =====================================================================
   REPORT META RIBBON + 6-CARD LUMINOUS KPI STRIP
   ===================================================================== */
.meta-ribbon {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    padding: 14px 20px;
    border-radius: 16px;
    background: rgba(12, 19, 38, 0.82);
    border: 1px solid rgba(0, 240, 255, 0.22);
    margin-bottom: 16px;
}
.meta-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    align-items: center;
}
.chip {
    display: inline-flex;
    align-items: center;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    background: rgba(99, 102, 241, 0.16);
    color: #C7D2FE;
    border: 1px solid rgba(129, 140, 248, 0.30);
}
.chip.cyan {
    font-family: 'JetBrains Mono', monospace;
    background: rgba(0, 240, 255, 0.13);
    color: #00F0FF;
    border-color: rgba(0, 240, 255, 0.38);
}
.chip.gold {
    font-family: 'JetBrains Mono', monospace;
    background: rgba(245, 197, 66, 0.13);
    color: #FDE047;
    border-color: rgba(245, 197, 66, 0.36);
}

.kpi-strip {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 20px;
}
.kpi-card {
    position: relative;
    overflow: hidden;
    padding: 15px 16px;
    border-radius: 16px;
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    backdrop-filter: blur(14px);
    box-shadow: 0 10px 26px -14px rgba(0, 0, 0, 0.75);
    transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}
.kpi-card::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: var(--accent, #00F0FF);
}
.kpi-card:hover {
    transform: translateY(-3px);
    background: var(--bg-card-hover);
    border-color: rgba(0, 240, 255, 0.36);
    box-shadow: 0 16px 34px -14px rgba(0, 0, 0, 0.85), 0 0 22px -8px rgba(0, 240, 255, 0.24);
}
.kpi-lbl {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
    font-weight: 700;
    margin-bottom: 6px;
}
.kpi-val {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.28rem;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.2;
}
.kpi-sub {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: #94A3B8;
    margin-top: 5px;
}
.kpi-sub.up { color: #00F5A0; }
.kpi-sub.down { color: #FF3B6B; }

/* Feature Bento Grid (Landing Page) */
.bento-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin-top: 16px;
}
.bento-card {
    position: relative;
    overflow: hidden;
    padding: 20px 22px;
    border-radius: 18px;
    background: var(--bg-card);
    border: 1px solid rgba(148, 163, 184, 0.16);
    backdrop-filter: blur(12px);
    transition: transform 0.18s ease, border-color 0.18s ease;
}
.bento-card:hover {
    transform: translateY(-2px);
    border-color: rgba(0, 240, 255, 0.35);
}
.bento-card::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: var(--accent, #00F0FF);
    opacity: 0.75;
}
.bento-icon { font-size: 1.45rem; margin-bottom: 8px; }
.bento-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.04rem;
    font-weight: 700;
    color: #FFFFFF;
    margin-bottom: 6px;
}
.bento-desc {
    font-size: 0.85rem;
    color: #94A3B8;
    line-height: 1.5;
}

/* Insight Narrative Callout */
.insight-box {
    padding: 20px 24px;
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(0, 240, 255, 0.07), rgba(157, 78, 221, 0.09));
    border: 1px solid rgba(0, 240, 255, 0.24);
    color: #E2E8F0;
    line-height: 1.65;
    margin-bottom: 16px;
}

/* Glassmorphic Containers, Buttons, Inputs, Tabs, Charts */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--bg-card) !important;
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: 18px !important;
    backdrop-filter: blur(12px);
    box-shadow: 0 12px 30px -16px rgba(0, 0, 0, 0.75);
}

div[data-testid="stImage"] img {
    border-radius: 14px;
    border: 1px solid rgba(0, 240, 255, 0.18);
    box-shadow: 0 12px 32px -14px rgba(0, 0, 0, 0.8);
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: rgba(11, 17, 34, 0.92) !important;
    border: 1px solid rgba(0, 240, 255, 0.22) !important;
    border-radius: 12px !important;
    color: #F8FAFC !important;
}
div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: #00F0FF !important;
    box-shadow: 0 0 0 2px rgba(0, 240, 255, 0.20) !important;
}
input, textarea { color: #F8FAFC !important; }

button[kind="primary"] {
    background: linear-gradient(135deg, #00C6FF 0%, #6366F1 55%, #9D4EDD 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.20) !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
    min-height: 46px !important;
    box-shadow: 0 8px 26px -6px rgba(0, 198, 255, 0.48) !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease !important;
}
button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 12px 32px -4px rgba(0, 240, 255, 0.64) !important;
}

button[kind="secondary"],
div[data-testid="stDownloadButton"] button {
    background: rgba(15, 23, 46, 0.84) !important;
    color: #E2E8F0 !important;
    border: 1px solid rgba(0, 240, 255, 0.24) !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    min-height: 44px !important;
    transition: all 0.18s ease !important;
}
button[kind="secondary"]:hover,
div[data-testid="stDownloadButton"] button:hover {
    border-color: #00F0FF !important;
    color: #00F0FF !important;
    background: rgba(0, 240, 255, 0.10) !important;
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.24) !important;
}

/* Neon Pill Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(10, 15, 32, 0.68);
    padding: 6px;
    border-radius: 16px;
    border: 1px solid rgba(148, 163, 184, 0.15);
    margin-bottom: 14px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 11px !important;
    padding: 8px 16px !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    color: #94A3B8 !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    transition: all 0.18s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    color: #F8FAFC !important;
    background: rgba(255, 255, 255, 0.05) !important;
}
.stTabs [aria-selected="true"] {
    color: #00F0FF !important;
    background: linear-gradient(135deg, rgba(0, 240, 255, 0.14), rgba(157, 78, 221, 0.18)) !important;
    border: 1px solid rgba(0, 240, 255, 0.42) !important;
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.18) !important;
}
.stTabs [data-baseweb="tab-highlight"] { display: none !important; }

.stDataFrame {
    border-radius: 14px;
    overflow: hidden;
    border: 1px solid rgba(148, 163, 184, 0.18);
}

/* Grand Footer */
.grand-footer {
    margin-top: 28px;
    padding: 18px 24px;
    border-radius: 16px;
    background: rgba(10, 15, 32, 0.72);
    border: 1px solid rgba(0, 240, 255, 0.15);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 0.80rem;
    color: #94A3B8;
}

/* =====================================================================
   TABLET & ANDROID MOBILE RESPONSIVENESS
   ===================================================================== */
@media (max-width: 1024px) {
    .kpi-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .bento-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 768px) {
    .block-container {
        padding-top: 0.8rem !important;
        padding-left: 0.8rem !important;
        padding-right: 0.8rem !important;
    }
    .grand-hero { border-radius: 18px; margin-bottom: 14px; }
    .grand-hero-body { padding: 20px 18px 16px; gap: 14px; }
    .grand-hero h1 { font-size: 1.55rem !important; }
    .grand-hero p { font-size: 0.86rem; }
    .hero-stats { width: 100%; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
    .hero-stat-pill { min-width: 0; padding: 9px 10px; text-align: center; }
    .hero-stat-num { font-size: 1.04rem; }
    .hero-stat-lbl { font-size: 0.62rem; }

    /* 2-Column KPI Cards on Android */
    .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
    .kpi-card { padding: 12px 13px; border-radius: 13px; }
    .kpi-val { font-size: 1.12rem; }

    /* 1-Column Feature Cards on Android */
    .bento-grid { grid-template-columns: 1fr; gap: 10px; }

    /* Prevent Android Chrome auto-zoom on input focus */
    input[type="text"] { font-size: 16px !important; min-height: 44px; }

    /* Smooth horizontal swipe for Tabs */
    .stTabs [data-baseweb="tab-list"] {
        overflow-x: auto;
        flex-wrap: nowrap;
        scrollbar-width: none;
        -webkit-overflow-scrolling: touch;
        padding: 5px;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { display: none; }
    .stTabs [data-baseweb="tab"] { white-space: nowrap; font-size: 0.82rem !important; padding: 7px 12px !important; }
}
</style>
""", unsafe_allow_html=True)

_RENDER_LOCK = threading.Lock()          # matplotlib / ReportLab are not thread-safe
EXPIRY_CHOICES = {"Tuesday (NSE, since Sep-2025)": 1, "Thursday (legacy)": 3}


@st.cache_data(ttl=3600, show_spinner=False)
def cached_analysis(min_years: int, expiry_weekday: int, day_key: str):
    # day_key only busts the cache when the date changes
    return run_analysis(min_years=min_years, expiry_weekday=expiry_weekday)


def kpi_card(label: str, value: str, sub: str = "", accent: str = "#00F0FF", sub_cls: str = "") -> str:
    sub_html = f'<div class="kpi-sub {sub_cls}">{html.escape(sub)}</div>' if sub else ""
    return (
        f'<div class="kpi-card" style="--accent:{accent}">'
        f'<div class="kpi-lbl">{html.escape(label)}</div>'
        f'<div class="kpi-val">{html.escape(str(value))}</div>'
        f'{sub_html}</div>'
    )


# ───────────────────────── sidebar ─────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <div class="sidebar-brand-title">⚡ NSE INTELLIGENCE</div>
        <div class="sidebar-brand-sub">F&amp;O universe · 28 metrics · 14 charts<br>PDF · Interactive HTML · CSV exports</div>
    </div>
    """, unsafe_allow_html=True)

    expiry_label = st.selectbox("Monthly expiry weekday", list(EXPIRY_CHOICES))
    min_years = st.slider("Min. years of history for seasonality", 2, 8, 3)

    st.divider()
    run_sidebar = st.button("▶ Generate report", type="primary", width="stretch", key="run_sidebar_btn")
    if st.button("Clear cached market data", width="stretch", key="clear_cache_btn"):
        st.cache_data.clear()
        st.session_state.pop("rep", None)
        st.toast("Cache cleared")


# ───────────────────────── Grand Hero Monument ─────────────────────────
TAPE_ITEMS = [
    "<b>F&amp;O UNIVERSE</b> · Full NSE Derivatives Coverage",
    "<b>28 INDICATORS</b> · Momentum · RSI · MACD · Golden Cross",
    "<b>SECTOR ROTATION</b> · Breadth · Beta · Sharpe",
    "<b>OPTIONS ANALYTICS</b> · 20D HV Rank · Black-Scholes Straddles",
    "<b>10-YEAR SEASONALITY</b> · Monthly Win Rates &amp; Sharpe",
    "<b>ONE-CLICK EXPORTS</b> · Landscape PDF · Offline HTML · Raw CSV",
]
_tape_html = " &ensp;✦&ensp; ".join(TAPE_ITEMS) + " &ensp;✦&ensp; "

st.markdown(f"""
<div class="grand-hero">
    <div class="grand-hero-bar"></div>
    <div class="grand-hero-body">
        <div class="grand-hero-left">
            <div class="live-pill"><span class="live-dot"></span> NSE DERIVATIVES &amp; SECTORAL INTELLIGENCE</div>
            <h1>NSE Market Intelligence</h1>
            <p>Institutional-grade breadth, sectoral rotation, momentum leadership, volatility rank, multi-year seasonality, and automated PDF / HTML / CSV research packs for India's F&amp;O universe.</p>
        </div>
        <div class="hero-stats">
            <div class="hero-stat-pill">
                <div class="hero-stat-num cyan">28</div>
                <div class="hero-stat-lbl">Metrics / Stock</div>
            </div>
            <div class="hero-stat-pill">
                <div class="hero-stat-num violet">14</div>
                <div class="hero-stat-lbl">Visual Charts</div>
            </div>
            <div class="hero-stat-pill">
                <div class="hero-stat-num gold">10Y</div>
                <div class="hero-stat-lbl">Seasonality</div>
            </div>
            <div class="hero-stat-pill">
                <div class="hero-stat-num emerald">3</div>
                <div class="hero-stat-lbl">Export Formats</div>
            </div>
        </div>
    </div>
    <div class="neon-tape">
        <div class="neon-tape-track">
            <span>{_tape_html}</span><span>{_tape_html}</span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


# On-page launch button when no report exists yet (effortless on Android without opening sidebar)
run_main = False
if not st.session_state.get("rep"):
    with st.container(border=True):
        lc1, lc2 = st.columns([3, 1], vertical_alignment="center")
        lc1.markdown(
            f"**Ready to compile today's NSE F&O intelligence pack**  \n"
            f"<span style='color:#94A3B8;font-size:0.88rem;'>Expiry setting: <b>{html.escape(expiry_label)}</b> · "
            f"Min. seasonality history: <b>{min_years} years</b>. First run downloads ~1 year daily &amp; 10 years monthly prices (≈1–2 min).</span>",
            unsafe_allow_html=True,
        )
        run_main = lc2.button("⚡ Generate Report", type="primary", width="stretch", key="run_main_btn")

run = run_sidebar or run_main

# ───────────────────────── run pipeline ─────────────────────────
if run:
    day_key = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    try:
        with st.status("Generating NSE Market Intelligence report …", expanded=True) as status:
            st.write("📡 Downloading prices & computing metrics (≈1–2 min on first run) …")
            ctx = cached_analysis(min_years, EXPIRY_CHOICES[expiry_label], day_key)

            st.write("🧮 Computing rule-based insights …")
            full = {**ctx, "insights": build_insights(ctx)}

            st.write("📊 Rendering 14 charts …")
            with _RENDER_LOCK:
                CH = build_charts(full)
                st.write("📝 Assembling PDF + HTML reports …")
                pdf_bytes = build_pdf(full, CH)
                html_bytes = build_html(full, CH)

            st.session_state["rep"] = {
                "ctx": full, "CH": CH, "pdf": pdf_bytes, "html": html_bytes,
                "csv": ctx["df"].to_csv(index=False).encode("utf-8"),
            }
            status.update(label="Report ready", state="complete", expanded=False)
            st.rerun()
    except Exception as e:
        st.error(f"Could not generate the report: {e}")
        st.info("Yahoo Finance sometimes rate-limits shared cloud IPs. Wait a few minutes, "
                "click *Clear cached market data*, and try again.")

rep = st.session_state.get("rep")
if not rep:
    st.markdown("""
    <div class="bento-grid">
        <div class="bento-card" style="--accent:#00F0FF">
            <div class="bento-icon">🧭</div>
            <div class="bento-title">Sector Rotation &amp; Breadth</div>
            <div class="bento-desc">Multi-horizon returns (1D to 6M), sectoral breadth, beta, Sharpe ratios, and leadership heatmaps across NSE sectors.</div>
        </div>
        <div class="bento-card" style="--accent:#00F5A0">
            <div class="bento-icon">🚀</div>
            <div class="bento-title">Momentum &amp; Technical Scans</div>
            <div class="bento-desc">Top 20 momentum leaders, Golden Cross breakouts (SMA50 &gt; SMA200), 52-week high/low proximity, and RSI extremes.</div>
        </div>
        <div class="bento-card" style="--accent:#9D4EDD">
            <div class="bento-icon">⚡</div>
            <div class="bento-title">Options &amp; Volatility Desk</div>
            <div class="bento-desc">20-day Historical Volatility Rank, Black-Scholes straddle cost proxies, expected moves, and premium-selling candidates.</div>
        </div>
        <div class="bento-card" style="--accent:#F5C542">
            <div class="bento-icon">📅</div>
            <div class="bento-title">10-Year Monthly Seasonality</div>
            <div class="bento-desc">Historical average returns, win rates, and seasonal Sharpe rankings tailored to the upcoming calendar month.</div>
        </div>
        <div class="bento-card" style="--accent:#38BDF8">
            <div class="bento-icon">🔎</div>
            <div class="bento-title">Interactive F&amp;O Screener</div>
            <div class="bento-desc">Filter every ticker live by sector, RSI band, 6-signal composite score, or ticker query with full sortable columns.</div>
        </div>
        <div class="bento-card" style="--accent:#FF3B6B">
            <div class="bento-icon">📦</div>
            <div class="bento-title">Executive Report Pack</div>
            <div class="bento-desc">Instant downloads for a print-ready landscape A4 PDF, a self-contained offline interactive HTML file, and raw CSV metrics.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("""
    <div class="grand-footer">
        <div>⚡ <b>NSE Market Intelligence</b> · Grand Neon-Obsidian Edition</div>
        <div>Data via Yahoo Finance (yfinance) · Rule-based analytics computed locally · Informational only — not investment advice.</div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

if not rep:  # bare mode: st.stop() above is a no-op outside `streamlit run`
    raise SystemExit(0)

c = rep["ctx"]; CH = rep["CH"]; df = c["df"]; sect = c["sect_agg"]

# ───────────────────────── report meta ribbon + 6 KPI cards ─────────────────────────
st.markdown(f"""
<div class="meta-ribbon">
    <div class="meta-chips">
        <span class="chip cyan">{html.escape(str(c['week_str']))}</span>
        <span class="chip">{c['total']} F&amp;O Tickers</span>
        <span class="chip">{len(sect)} Sectors</span>
        <span class="chip gold">Next Expiry: {c['expiry_date']:%d %b %Y} ({c['days_to_expiry']}d)</span>
    </div>
    <div style="font-size:0.78rem; color:#94A3B8; font-family:'JetBrains Mono', monospace;">
        Generated {html.escape(str(c['gen_ts']))}
    </div>
</div>
""", unsafe_allow_html=True)

nifty_cls = "up" if c["nifty_1w"] >= 0 else "down"
avg1w_cls = "up" if c["avg_1w"] >= 0 else "down"
breadth_cls = "up" if c["breadth_pct"] >= 50 else "down"

kpis_html = "".join([
    kpi_card("Nifty 50", f"{c['nifty_ltp']:,.0f}", f"{c['nifty_1w']:+.2f}% (1W)", "#00F0FF", nifty_cls),
    kpi_card("Breadth (1W)", f"{c['breadth_pct']:.1f}%", f"{c['gainers_1w']}↑ / {c['losers_1w']}↓", "#00F5A0", breadth_cls),
    kpi_card("Avg 1W Return", f"{c['avg_1w']:+.2f}%", f"{c['avg_1m']:+.2f}% (1M)", "#6366F1", avg1w_cls),
    kpi_card("RSI ≥70 / ≤30", f"{c['ob_count']} / {c['os_count']}", "Overbought / Oversold", "#FF3B6B"),
    kpi_card("MACD Bull · Golden X", f"{c['macd_bull_c']} · {c['golden_c']}", "Trend Confirmations", "#F5C542"),
    kpi_card("Avg HV Rank", f"{c['avg_iv_rank']:.1f}", f"HV {c['avg_hv']:.1f}%", "#9D4EDD"),
])
st.markdown(f'<div class="kpi-strip">{kpis_html}</div>', unsafe_allow_html=True)

# ───────────────────────── downloads hub ─────────────────────────
st.subheader("⬇ Export Intelligence Pack")
d1, d2, d3 = st.columns(3, gap="medium")
with d1:
    with st.container(border=True):
        st.markdown("**📄 Executive PDF Report**")
        st.caption("Styled, print-ready multi-page report (landscape A4). Best for sharing & printing.")
        st.download_button(
            "Download PDF", rep["pdf"],
            file_name=f"NSE_Intelligence_{c['report_dt']}.pdf",
            mime="application/pdf", width="stretch", type="primary",
            help="Styled, print-ready multi-page report (landscape A4).",
        )
with d2:
    with st.container(border=True):
        st.markdown("**🌐 Interactive HTML**")
        st.caption("Single self-contained offline dashboard: sortable tables, screener & embedded charts.")
        st.download_button(
            "Download HTML", rep["html"],
            file_name=f"NSE_Intelligence_{c['report_dt']}.html",
            mime="text/html", width="stretch",
            help="Single self-contained file: sortable tables, screener search/filter, embedded charts.",
        )
with d3:
    with st.container(border=True):
        st.markdown("**📊 All Metrics (.csv)**")
        st.caption("Every indicator for every F&O ticker — ready for Excel, Python, or custom models.")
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
    "🧭 Overview", "🏭 Sectors", "🚀 Movers", "⚡ Momentum",
    "🎯 Options", "📅 Seasonality", "🔎 Screener", "🧠 Insights",
])

with tabs[0]:
    a, b = st.columns(2)
    with a:
        img(1)
    with b:
        img(9)
        img(8)
    st.subheader("Sector overview")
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
        st.subheader("Near 52-week high")
        table(df.nlargest(12, "52WH%"), ["Ticker", "Sector", "LTP", "52WH%", "RSI", "MomScore"])
    with b:
        st.subheader("Near 52-week low")
        table(df.nsmallest(12, "52WL%"), ["Ticker", "Sector", "LTP", "52WL%", "RSI", "MomScore"])
    st.subheader("Golden-cross stocks (SMA50 > SMA200)")
    table(df[df["GoldenX"].fillna(False).astype(bool)].nlargest(12, "MomScore"),
          ["Ticker", "Sector", "LTP", "MomScore", "RSI", "1W%", "1M%", "Beta"])
    img(12)

with tabs[3]:
    img(7)
    st.subheader("Top 20 momentum leaders")
    table(c["top_mom"], ["Ticker", "Sector", "LTP", "MomScore", "1M%", "3M%", "RSI", "Beta", "Signals"])
    a, b = st.columns(2)
    with a:
        st.subheader(f"Overbought (RSI ≥ 70) — {c['ob_count']}")
        table(c["ob_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "IV_Rank"])
    with b:
        st.subheader(f"Oversold (RSI ≤ 30) — {c['os_count']}")
        table(c["os_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "SeaAvg%"])

with tabs[4]:
    st.caption("No IV feed is used. HV Rank = where 20-day historical volatility sits in its own 1-year range; "
               "straddle and expected-move figures are Black-Scholes with HV as the volatility input — proxies, not quotes.")
    img(13)
    img(14)
    a, b = st.columns(2)
    with a:
        st.subheader("High HV Rank — premium-selling candidates")
        table(df.dropna(subset=["IV_Rank"]).nlargest(15, "IV_Rank"),
              ["Ticker", "Sector", "LTP", "IV_Rank", "HV%", "Straddle%", "RSI"])
    with b:
        st.subheader("Highest straddle cost")
        table(df.dropna(subset=["Straddle%"]).nlargest(15, "Straddle%"),
              ["Ticker", "Sector", "LTP", "Straddle%", "HV%", "ExpMove%", "RSI"])

with tabs[5]:
    st.subheader(f"Seasonality for {c['next_m_name']}")
    img(5)
    a, b = st.columns([3, 2])
    with a:
        st.markdown(f"**Top 15 {c['next_m_name']} picks by seasonal Sharpe**")
        table(c["top_sea"], ["Ticker", "Sector", "LTP", "SeaAvg%", "SeaWR%", "SeaSharpe", "SeaYrs"])
    with b:
        img(6)

with tabs[6]:
    st.subheader("Screener — all tickers")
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
    st.caption(f"Showing **{len(v)}** of **{len(df)}** F&O tickers")
    allcols = [c_ for c_ in df.columns if c_ not in ("MACD_Bull", "GoldenX", "A_SMA20", "A_SMA50", "A_SMA200")] \
        + ["MACD_Bull", "GoldenX"]
    st.dataframe(v.sort_values("MomScore", ascending=False)[allcols], hide_index=True, width="stretch",
                 height=620, column_config={k_: x for k_, x in CFG.items() if k_ in allcols})

ins = c["insights"]
with tabs[7]:
    st.caption("Rule-based only — every line below is derived directly from the metrics on this page.")
    st.subheader("Market summary")
    st.markdown(f'<div class="insight-box">{html.escape(str(ins["market_summary"]))}</div>', unsafe_allow_html=True)
    st.subheader(f"{c['next_m_name']} seasonality")
    st.markdown(f'<div class="insight-box">{html.escape(str(ins["sea_reasoning"]))}</div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    with a:
        st.subheader("Sector picks")
        st.dataframe(pd.DataFrame(ins["sector_picks"]), hide_index=True, width="stretch")
        st.subheader("Options candidates")
        st.dataframe(pd.DataFrame(ins["options_ideas"]), hide_index=True, width="stretch")
    with b:
        st.subheader("Risk flags")
        st.dataframe(pd.DataFrame(ins["risk_alerts"]), hide_index=True, width="stretch")
        st.subheader("Watchlist")
        st.dataframe(pd.DataFrame(ins["watchlist"]), hide_index=True, width="stretch")

st.markdown("""
<div class="grand-footer">
    <div>⚡ <b>NSE Market Intelligence</b> · Grand Neon-Obsidian Edition</div>
    <div>Data: Yahoo Finance via yfinance · Metrics &amp; insights computed locally (rule-based) · Informational only — not investment advice.</div>
</div>
""", unsafe_allow_html=True)
