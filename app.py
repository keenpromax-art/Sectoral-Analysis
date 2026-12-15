"""NSE Market Intelligence — Streamlit app.

Run locally:   streamlit run app.py
Deploy:        push this folder to GitHub → share.streamlit.io → main file = app.py
"""
import datetime
import threading
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from pipeline import run_analysis
from insights import build_insights
from charts import build_charts
from pdf_builder import build_pdf
from html_builder import build_html

st.set_page_config(page_title="NSE Market Intelligence", page_icon="📈", layout="wide")

_RENDER_LOCK = threading.Lock()          # matplotlib / ReportLab are not thread-safe
EXPIRY_CHOICES = {"Tuesday (NSE, since Sep-2025)": 1, "Thursday (legacy)": 3}

@st.cache_data(ttl=3600, show_spinner=False)
def cached_analysis(min_years: int, expiry_weekday: int, day_key: str):
    # day_key only busts the cache when the date changes
    return run_analysis(min_years=min_years, expiry_weekday=expiry_weekday)


# ───────────────────────── sidebar ─────────────────────────
with st.sidebar:
    st.title("📈 NSE Intelligence")
    st.caption("F&O universe · 28 metrics · 14 charts · PDF + HTML + CSV downloads")

    expiry_label = st.selectbox("Monthly expiry weekday", list(EXPIRY_CHOICES))
    min_years = st.slider("Min. years of history for seasonality", 2, 8, 3)

    st.divider()
    run = st.button("▶ Generate report", type="primary", width="stretch")
    if st.button("Clear cached market data", width="stretch"):
        st.cache_data.clear()
        st.session_state.pop("rep", None)
        st.toast("Cache cleared")

# ───────────────────────── run pipeline ─────────────────────────
if run:
    day_key = datetime.datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    try:
        with st.status("Generating report …", expanded=True) as status:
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
    except Exception as e:
        st.error(f"Could not generate the report: {e}")
        st.info("Yahoo Finance sometimes rate-limits shared cloud IPs. Wait a few minutes, "
                "click *Clear cached market data*, and try again.")

rep = st.session_state.get("rep")
if not rep:
    st.header("NSE Market Intelligence")
    st.write("Click **Generate report** in the sidebar. The first run downloads ~1 year of daily and 10 years of "
             "monthly prices for the F&O universe, computes 28 indicators per stock, and builds the dashboard "
             "plus downloadable PDF, interactive HTML and CSV reports.")
    st.stop()

if not rep:  # bare mode: st.stop() above is a no-op outside `streamlit run`
    raise SystemExit(0)

c = rep["ctx"]; CH = rep["CH"]; df = c["df"]; sect = c["sect_agg"]

# ───────────────────────── header + KPIs ─────────────────────────
st.header("NSE Market Intelligence")
st.caption(f"{c['week_str']} · generated {c['gen_ts']} · {c['total']} tickers · {len(sect)} sectors · "
           f"next expiry {c['expiry_date']:%d %b %Y} ({c['days_to_expiry']}d)")

k = st.columns(6)
k[0].metric("Nifty 50", f"{c['nifty_ltp']:,.0f}", f"{c['nifty_1w']:+.2f}% 1W")
k[1].metric("Breadth (1W)", f"{c['breadth_pct']:.1f}%", f"{c['gainers_1w']}↑ / {c['losers_1w']}↓", delta_color="off")
k[2].metric("Avg 1W return", f"{c['avg_1w']:+.2f}%", f"{c['avg_1m']:+.2f}% 1M")
k[3].metric("RSI ≥70 / ≤30", f"{c['ob_count']} / {c['os_count']}")
k[4].metric("MACD bull · Golden X", f"{c['macd_bull_c']} · {c['golden_c']}")
k[5].metric("Avg HV Rank", f"{c['avg_iv_rank']:.1f}", f"HV {c['avg_hv']:.1f}%", delta_color="off")

st.subheader("⬇ Downloads")
d1, d2, d3 = st.columns(3)
d1.download_button("📄 PDF report", rep["pdf"],
                   file_name=f"NSE_Intelligence_{c['report_dt']}.pdf",
                   mime="application/pdf", width="stretch",
                   help="Styled, print-ready multi-page report (landscape A4).")
d1.caption("Best for sharing / printing.")
d2.download_button("🌐 Interactive HTML", rep["html"],
                   file_name=f"NSE_Intelligence_{c['report_dt']}.html",
                   mime="text/html", width="stretch",
                   help="Single self-contained file: sortable tables, screener search/filter, embedded charts.")
d2.caption("Best for exploring on screen — works offline.")
d3.download_button("📊 All metrics (.csv)", rep["csv"],
                   file_name=f"nse_metrics_{c['report_dt']}.csv",
                   mime="text/csv", width="stretch",
                   help="Every metric for every ticker — for Excel / your own analysis.")
d3.caption("Best for spreadsheets and analysis.")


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
    st.dataframe(d[cols], hide_index=True, width="stretch",
                 column_config={k_: v for k_, v in CFG.items() if k_ in cols},
                 height=height or "auto")


# ───────────────────────── tabs ─────────────────────────
tabs = st.tabs(["Overview", "Sectors", "Movers", "Momentum", "Options", "Seasonality", "Screener", "Insights"])

with tabs[0]:
    a, b = st.columns(2)
    with a: img(1)
    with b:
        img(9); img(8)
    st.subheader("Sector overview")
    table(sect, ["Sector", "Count", "1D%", "1W%", "1M%", "3M%", "6M%", "RSI", "HV%", "IV_Rank",
                 "Beta", "Sharpe", "Breadth%"])

with tabs[1]:
    img(2); img(4)
    a, b = st.columns(2)
    with a: img(10)
    with b: img(11)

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
    img(13); img(14)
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
    with b: img(6)

with tabs[6]:
    st.subheader("Screener — all tickers")
    f1, f2, f3, f4 = st.columns(4)
    secs = f1.multiselect("Sector", sorted(df["Sector"].unique()))
    rsi_lo, rsi_hi = f2.slider("RSI range", 0, 100, (0, 100))
    min_sig = f3.slider("Min. signals (of 6)", 0, 6, 0)
    q = f4.text_input("Ticker contains")
    v = df.copy()
    if secs: v = v[v["Sector"].isin(secs)]
    v = v[v["RSI"].between(rsi_lo, rsi_hi) | v["RSI"].isna()] if (rsi_lo, rsi_hi) != (0, 100) else v
    v = v[v["Signals"] >= min_sig]
    if q: v = v[v["Ticker"].str.contains(q.strip(), case=False, na=False)]
    st.caption(f"{len(v)} of {len(df)} tickers")
    allcols = [c_ for c_ in df.columns if c_ not in ("MACD_Bull", "GoldenX", "A_SMA20", "A_SMA50", "A_SMA200")] \
        + ["MACD_Bull", "GoldenX"]
    st.dataframe(v.sort_values("MomScore", ascending=False)[allcols], hide_index=True, width="stretch",
                 height=620, column_config={k_: x for k_, x in CFG.items() if k_ in allcols})

ins = c["insights"]
with tabs[7]:
    st.caption("Rule-based only — every line below is derived directly from the metrics on this page.")
    st.subheader("Market summary")
    st.write(ins["market_summary"])
    st.subheader(f"{c['next_m_name']} seasonality")
    st.write(ins["sea_reasoning"])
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

st.divider()
st.caption("Data: Yahoo Finance via yfinance · metrics and insights computed locally (rule-based). "
           "Informational only — not investment advice.")
