"""Single-file interactive HTML report: embedded charts + sortable/filterable tables."""
import base64
import html as _html

import pandas as pd

from insights import build_insights

CAPTIONS = {
    1: "Sector return heatmap", 2: "Sector rotation quadrant (1W vs 1M)",
    3: "Top 15 / bottom 15 weekly movers", 4: "Sector returns (1D · 1W · 1M · 3M)",
    5: "12-month sector seasonality", 6: "Next-month seasonality scatter",
    7: "Momentum vs volatility", 8: "RSI distribution", 9: "1W market breadth",
    10: "Sector volume ratio", 11: "Beta distribution by sector",
    12: "Expected move vs actual 1W", 13: "HV Rank vs HV (options premium map)",
    14: "ATM straddle cost vs expected move",
}

CSS = """
:root{--navy:#0b2545;--ink:#1f2937;--muted:#64748b;--line:#dbe3ec;--bg:#eef2f7;--card:#fff;--green:#1e8e5a;--red:#c0392b;--gold:#b7791f}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{background:var(--navy);color:#fff;padding:28px 24px 20px}header h1{margin:0 0 6px;font-size:28px;letter-spacing:.02em}
header p{margin:2px 0;color:#c7d4e6}nav{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:10px 24px;z-index:5;display:flex;gap:16px;flex-wrap:wrap}
nav a{color:var(--navy);text-decoration:none;font-weight:600}nav a:hover{text-decoration:underline}
main{max-width:1180px;margin:0 auto;padding:20px 16px 48px}section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin:18px 0}
section h2{margin:0 0 4px;color:var(--navy);border-bottom:3px solid #00c872;padding-bottom:8px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:14px 0}
.kpi{background:#f8fafc;border:1px solid var(--line);border-radius:8px;padding:12px}.kpi b{display:block;font-size:11px;letter-spacing:.06em;color:var(--muted)}
.kpi span{font-size:22px;font-weight:700;color:var(--navy)}.kpi small{display:block;color:var(--muted)}
.pos{color:var(--green);font-weight:600}.neg{color:var(--red);font-weight:600}.muted{color:var(--muted)}
figure{margin:14px 0;text-align:center}figure img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px}
figcaption{color:var(--muted);font-size:13px;margin-top:6px}.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:760px){.charts{grid-template-columns:1fr}}
table{border-collapse:collapse;width:100%;font-size:13px;margin:12px 0}th{background:var(--navy);color:#fff;padding:8px;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
tbody tr:nth-child(even){background:#f5f8fb}.wrap{overflow-x:auto}th.sortable{cursor:pointer}th.sortable:hover{background:#143a66}
.controls{display:flex;gap:10px;flex-wrap:wrap;margin:12px 0}.controls input,.controls select{padding:8px;border:1px solid var(--line);border-radius:6px;font-size:14px}
button.print{padding:8px 14px;border:0;border-radius:6px;background:#00c872;color:#fff;font-weight:700;cursor:pointer}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;background:#eef2f7;font-weight:700}
footer{color:var(--muted);font-size:12px;text-align:center;padding:0 16px 28px}
@media print{nav,.controls,button.print{display:none}body{background:#fff}section{border:0;page-break-inside:avoid}}
"""


def _esc(v):
    return _html.escape("" if v is None else str(v))


def _isna(v):
    try:
        return bool(pd.isna(v))
    except Exception:
        return v is None


def _cell(v, kind="txt"):
    """Returns (display_text, css_class, sort_value_or_None)."""
    if _isna(v):
        return "—", "muted", None
    if kind == "pct":
        x = float(v)
        return f"{x:+.2f}%", "pos" if x > 0 else "neg" if x < 0 else "", x
    if kind == "pct1":
        x = float(v)
        return f"{x:+.1f}%", "pos" if x > 0 else "neg" if x < 0 else "", x
    if kind == "ltp":
        return f"₹{float(v):,.2f}", "", float(v)
    if kind == "num1":
        return f"{float(v):.1f}", "", float(v)
    if kind == "num2":
        return f"{float(v):.2f}", "", float(v)
    if kind == "num0":
        return f"{float(v):.0f}", "", float(v)
    if kind == "rsi":
        x = float(v)
        return f"{x:.1f}", "neg" if x >= 70 else "pos" if x <= 30 else "", x
    if kind == "mom":
        x = float(v)
        return f"{x:.0f}", "pos" if x > 70 else "neg" if x <= 40 else "", x
    return str(v), "", None


KINDS = {"LTP": "ltp", "1D%": "pct", "1W%": "pct", "1M%": "pct", "3M%": "pct", "6M%": "pct", "1Y%": "pct",
         "SeaAvg%": "pct", "52WH%": "pct1", "52WL%": "pct1", "RSI": "rsi", "HV%": "num1", "IV_Rank": "num1",
         "MomScore": "mom", "Signals": "num0", "Beta": "num2", "Sharpe": "num2", "SeaWR%": "pct1",
         "SeaSharpe": "num2", "SeaYrs": "num0", "Straddle%": "num1", "ExpMove%": "num1", "Count": "num0",
         "Breadth%": "pct1", "VolRatio": "num2"}


def _table(headers, rows, sortable=True):
    th = "".join(f'<th class="{"sortable" if sortable else ""}">{_esc(h)}</th>' for h in headers)
    body = []
    for row in rows:
        tds = []
        for v, kind in row:
            txt, cls, sv = _cell(v, kind)
            attr = f' data-v="{sv}"' if sv is not None else ""
            tds.append(f'<td{attr} class="{cls}">{_esc(txt)}</td>')
        body.append("<tr>" + "".join(tds) + "</tr>")
    cls = ' class="sortable-table"' if sortable else ""
    return f'<div class="wrap"><table{cls}><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def _df_rows(d, cols):
    rows = []
    for _, r in d.reset_index(drop=True).iterrows():
        rows.append([(r[c], KINDS.get(c, "txt")) for c in cols])
    return rows


def _img(CH, n):
    if not CH.get(n):
        return ""
    b64 = base64.b64encode(CH[n]).decode()
    return (f'<figure><img loading="lazy" src="data:image/png;base64,{b64}" '
            f'alt="{_esc(CAPTIONS.get(n, ""))}"><figcaption>{_esc(CAPTIONS.get(n, ""))}</figcaption></figure>')


def build_html(ctx, CH):
    """Returns the interactive report as UTF-8 bytes (single self-contained file)."""
    ins = ctx.get("insights") or build_insights(ctx)
    df, sect = ctx["df"], ctx["sect_agg"]
    sg = lambda v: "pos" if v > 0 else "neg" if v < 0 else ""
    kpis = [
        ("Nifty 50", f"{ctx['nifty_ltp']:,.0f}", f"{ctx['nifty_1w']:+.2f}% 1W"),
        ("Breadth (1W)", f"{ctx['breadth_pct']:.1f}%", f"{ctx['gainers_1w']}↑ / {ctx['losers_1w']}↓"),
        ("Avg 1W", f"{ctx['avg_1w']:+.2f}%", f"{ctx['avg_1m']:+.2f}% 1M"),
        ("RSI ≥70 / ≤30", f"{ctx['ob_count']} / {ctx['os_count']}", "overbought / oversold"),
        ("MACD bull · Golden X", f"{ctx['macd_bull_c']} · {ctx['golden_c']}", "tickers"),
        ("Avg HV Rank", f"{ctx['avg_iv_rank']:.1f}", f"HV {ctx['avg_hv']:.1f}%"),
        ("Expiry in", f"{ctx['days_to_expiry']}d", f"{ctx['expiry_date']:%d %b %Y}"),
        ("Best 1W", str(ctx["best_tk"]), f"{ctx['best_val']:+.2f}%"),
    ]
    kpi_html = "".join(f'<div class="kpi"><b>{_esc(k)}</b><span>{_esc(v)}</span><small>{_esc(s)}</small></div>'
                       for k, v, s in kpis)

    def df_table(d, cols):
        return _table(cols, _df_rows(d, cols))

    sect_cols = ["Sector", "Count", "1D%", "1W%", "1M%", "3M%", "6M%", "RSI", "HV%", "IV_Rank", "Beta", "Sharpe", "Breadth%"]
    risk_rows = [[(r.get("sev", "—"), "txt"), (r.get("title", "—"), "txt"), (r.get("detail", "—"), "txt"),
                  (r.get("category", "—"), "txt")] for r in ins["risk_alerts"]]
    wl_rows = [[(w.get("ticker", "—"), "txt"), (w.get("sector", "—"), "txt"), (w.get("thesis", "—"), "txt"),
                (w.get("catalyst", "—"), "txt"), (w.get("timeframe", "—"), "txt")] for w in ins["watchlist"]]
    sp_rows = [[(p.get("sector", "—"), "txt"), (p.get("outlook", "—"), "txt"), (p.get("signal", "—"), "txt"),
                (p.get("top_pick", "—"), "txt"), (p.get("reason", "—"), "txt")] for p in ins["sector_picks"]]
    oi_rows = [[(p.get("ticker", "—"), "txt"), (p.get("strategy", "—"), "txt"), (p.get("direction", "—"), "txt"),
                (p.get("risk", "—"), "txt"), (p.get("rationale", "—"), "txt")] for p in ins["options_ideas"]]
    summary_paras = "".join(f"<p>{_esc(p)}</p>" for p in str(ins["market_summary"]).split("\n\n") if p.strip())
    sea_paras = "".join(f"<p>{_esc(p)}</p>" for p in str(ins["sea_reasoning"]).split("\n\n") if p.strip())

    screen_cols = ["Ticker", "Sector", "LTP", "1D%", "1W%", "1M%", "3M%", "6M%", "1Y%", "RSI", "HV%", "IV_Rank",
                   "MomScore", "Signals", "Beta", "Sharpe", "SeaAvg%", "SeaWR%", "Straddle%", "ExpMove%"]
    sector_opts = "".join(f'<option value="{_esc(s)}">{_esc(s)}</option>' for s in sorted(df["Sector"].unique()))
    screen = _df_rows(df.sort_values("MomScore", ascending=False), screen_cols)

    JS = """
document.querySelectorAll('th.sortable').forEach(function(th){
 th.addEventListener('click',function(){
  var table=th.closest('table'),idx=th.cellIndex,dir=th.dataset.dir==='asc'?'desc':'asc';
  table.querySelectorAll('th').forEach(function(h){delete h.dataset.dir});
  th.dataset.dir=dir;
  var rows=Array.from(table.tBodies[0].rows);
  rows.sort(function(a,b){
   var av=a.cells[idx].dataset.v||a.cells[idx].textContent.trim(),bv=b.cells[idx].dataset.v||b.cells[idx].textContent.trim();
   var an=parseFloat(av),bn=parseFloat(bv),cmp;
   cmp=(!isNaN(an)&&!isNaN(bn))?(an-bn):String(av).localeCompare(String(bv));
   return dir==='asc'?cmp:-cmp;});
  rows.forEach(function(r){table.tBodies[0].appendChild(r);});
 });});
var q=document.getElementById('tickerSearch'),sf=document.getElementById('sectorFilter');
function applyFilters(){if(!q)return;var needle=q.value.trim().toLowerCase();
 document.querySelectorAll('#screenerTable tbody tr').forEach(function(tr){
  var okSector=!sf.value||tr.cells[1].textContent.trim()===sf.value;
  tr.style.display=(okSector&&tr.textContent.toLowerCase().includes(needle))?'':'none';});}
if(q){q.addEventListener('input',applyFilters);sf.addEventListener('change',applyFilters);}
"""

    def screen_rows():
        out = []
        for row in screen:
            tds = []
            for v, kind in row:
                txt, cls, sv = _cell(v, kind)
                attr = (" data-v='" + str(sv) + "'") if sv is not None else ""
                tds.append('<td' + attr + ' class="' + cls + '">' + _esc(txt) + '</td>')
            out.append("<tr>" + "".join(tds) + "</tr>")
        return "".join(out)

    expiry_str = ctx['expiry_date'].strftime('%d %b %Y')
    parts = [
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">",
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
        f"<title>NSE Market Intelligence — {_esc(ctx['report_dt'])}</title><style>{CSS}</style></head><body>",
        f"<header><h1>NSE Market Intelligence</h1><p>{_esc(ctx['week_str'])} · generated {_esc(ctx['gen_ts'])} · "
        f"{_esc(ctx['total'])} tickers · {_esc(len(sect))} sectors · next expiry {_esc(expiry_str)} "
        f"({_esc(ctx['days_to_expiry'])}d)</p><p>Interactive report — click any column header to sort. "
        f"<button class=\"print\" onclick=\"window.print()\">Print / save PDF</button></p></header>",
        '<nav><a href="#overview">Overview</a><a href="#sectors">Sectors</a><a href="#movers">Movers</a>'
        '<a href="#momentum">Momentum</a><a href="#options">Options</a><a href="#seasonality">Seasonality</a>'
        '<a href="#insights">Insights</a><a href="#screener">Screener</a></nav><main>',
        f'<section id="overview"><h2>Overview</h2><div class="kpis">{kpi_html}</div>'
        f'<div class="charts">{_img(CH, 1)}{_img(CH, 9)}{_img(CH, 8)}</div><h3>Sector overview</h3>{df_table(sect, sect_cols)}</section>',
        f'<section id="sectors"><h2>Sectors</h2>{_img(CH, 2)}{_img(CH, 4)}<div class="charts">{_img(CH, 10)}{_img(CH, 11)}</div></section>',
        f'<section id="movers"><h2>Movers</h2>{_img(CH, 3)}<h3>Near 52-week high</h3>'
        f'{df_table(df.nlargest(12, "52WH%"), ["Ticker", "Sector", "LTP", "52WH%", "RSI", "MomScore"])}'
        f'<h3>Near 52-week low</h3>{df_table(df.nsmallest(12, "52WL%"), ["Ticker", "Sector", "LTP", "52WL%", "RSI", "MomScore"])}'
        f'<h3>Golden-cross stocks</h3>{df_table(df[df["GoldenX"].fillna(False).astype(bool)].nlargest(12, "MomScore"), ["Ticker", "Sector", "LTP", "MomScore", "RSI", "1W%", "1M%", "Beta"])}</section>',
        f'<section id="momentum"><h2>Momentum</h2>{_img(CH, 7)}<h3>Top 20 momentum leaders</h3>'
        f'{df_table(ctx["top_mom"], ["Ticker", "Sector", "LTP", "MomScore", "1M%", "3M%", "RSI", "Beta", "Signals"])}'
        f'<h3>Overbought (RSI ≥ 70) — {_esc(ctx["ob_count"])}</h3>'
        f'{df_table(ctx["ob_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "IV_Rank"])}'
        f'<h3>Oversold (RSI ≤ 30) — {_esc(ctx["os_count"])}</h3>'
        f'{df_table(ctx["os_tickers"], ["Ticker", "Sector", "LTP", "RSI", "1W%", "HV%", "SeaAvg%"])}</section>',
        f'<section id="options"><h2>Options</h2><p class="muted">No IV feed is used. HV Rank = where 20-day historical '
        f'volatility sits in its own 1-year range; straddle / expected move are Black-Scholes with HV as input — proxies, not quotes.</p>'
        f'{_img(CH, 13)}{_img(CH, 14)}<h3>Options candidates (rule-based)</h3>'
        f'{_table(["Ticker", "Strategy", "Direction", "Risk", "Rationale"], oi_rows)}'
        f'<h3>High HV Rank</h3>{df_table(df.dropna(subset=["IV_Rank"]).nlargest(15, "IV_Rank"), ["Ticker", "Sector", "LTP", "IV_Rank", "HV%", "Straddle%", "RSI"])}'
        f'<h3>Highest straddle cost</h3>{df_table(df.dropna(subset=["Straddle%"]).nlargest(15, "Straddle%"), ["Ticker", "Sector", "LTP", "Straddle%", "HV%", "ExpMove%", "RSI"])}</section>',
        f'<section id="seasonality"><h2>Seasonality — {_esc(ctx["next_m_name"])}</h2>{_img(CH, 5)}'
        f'<h3>Top 15 by seasonal Sharpe</h3>{df_table(ctx["top_sea"], ["Ticker", "Sector", "LTP", "SeaAvg%", "SeaWR%", "SeaSharpe", "SeaYrs"])}'
        f'<div class="charts">{_img(CH, 6)}</div>{sea_paras}</section>',
        f'<section id="insights"><h2>Insights (rule-based)</h2>{summary_paras}'
        f'<h3>Risk flags</h3>{_table(["Severity", "Title", "Detail", "Category"], risk_rows)}'
        f'<h3>Weekly watchlist</h3>{_table(["Ticker", "Sector", "Thesis", "Catalyst", "Horizon"], wl_rows)}'
        f'<h3>Sector picks</h3>{_table(["Sector", "Outlook", "Signal", "Top pick", "Reason"], sp_rows)}</section>',
        f'<section id="screener"><h2>Screener — all tickers</h2><div class="controls">'
        f'<input id="tickerSearch" type="search" placeholder="Search ticker or sector…">'
        f'<select id="sectorFilter"><option value="">All sectors</option>{sector_opts}</select></div>'
        f'<div class="wrap"><table class="sortable-table" id="screenerTable"><thead><tr>'
        + "".join(f'<th class="sortable">{_esc(c)}</th>' for c in screen_cols)
        + "</tr></thead><tbody>"
        + screen_rows()
        + "</tbody></table></div></section>",
        "</main><footer>Data: Yahoo Finance via yfinance · metrics and insights computed locally (rule-based). "
        "Informational only — not investment advice.</footer>",
        f"<script>{JS}</script></body></html>",
    ]
    return "".join(parts).encode("utf-8")
