"""Rule-based report insights computed locally from the metrics (no external service)."""
import numpy as np
import pandas as pd


def _num(v, spec="{:+.2f}%", fallback="—"):
    try:
        return fallback if pd.isna(v) else spec.format(float(v))
    except Exception:
        return fallback


def _names(d, col, n=3):
    if d is None or len(d) == 0 or col not in d:
        return []
    return [str(x) for x in d[col].head(n).tolist()]


def build_insights(ctx):
    """Deterministic summaries / picks / flags derived only from ctx metrics."""
    df = ctx["df"]
    sect = ctx["sect_agg"]
    top_sea = ctx.get("top_sea", df.iloc[0:0])

    # ── market summary ─────────────────────────────────────────
    if len(sect):
        leaders = ", ".join(f"{row['Sector']} ({_num(row['1W%'], '{:+.1f}%')})"
                            for _, row in sect.head(3).iterrows())
        laggers = ", ".join(f"{row['Sector']} ({_num(row['1W%'], '{:+.1f}%')})"
                            for _, row in sect.tail(3).iterrows())
    else:
        laggers = "—"
    p1 = (f"Nifty 50 at {ctx['nifty_ltp']:,.0f} ({_num(ctx['nifty_1w'], '{:+.2f}%')} 1W, "
          f"{_num(ctx['nifty_1m'], '{:+.2f}%')} 1M). Breadth was {ctx['breadth_pct']:.1f}% "
          f"({ctx['gainers_1w']} gainers vs {ctx['losers_1w']} losers over 1W) across "
          f"{ctx['total']} F&O tickers, with equal-weight average returns of "
          f"{_num(ctx['avg_1w'], '{:+.2f}%')} (1W) and {_num(ctx['avg_1m'], '{:+.2f}%')} (1M).")
    p2 = (f"Sector leaders over 1W: {leaders}. Lagging: {laggers}. "
          f"Best 1W mover {ctx['best_tk']} ({_num(ctx['best_val'])}), worst {ctx['worst_tk']} "
          f"({_num(ctx['worst_val'])}). RSI extremes: {ctx['ob_count']} tickers ≥70 (overbought), "
          f"{ctx['os_count']} ≤30 (oversold); {ctx['macd_bull_c']} MACD-bullish and "
          f"{ctx['golden_c']} in a golden cross. Average 20-day HV is {_num(ctx['avg_hv'], '{:.1f}%')} "
          f"(HV Rank {_num(ctx['avg_iv_rank'], '{:.1f}')}).")
    market_summary = p1 + "\n\n" + p2

    # ── seasonality note ───────────────────────────────────────
    if top_sea is not None and len(top_sea):
        picks = "; ".join(
            f"{row['Ticker']} (avg {_num(row['SeaAvg%'])}, win {_num(row['SeaWR%'], '{:.0f}%')}, "
            f"n={int(row['SeaYrs']) if pd.notna(row.get('SeaYrs')) else '—'})"
            for _, row in top_sea.head(5).iterrows())
        sea_reasoning = (
            f"By seasonal Sharpe, the strongest {ctx['next_m_name']} candidates are: {picks}. "
            f"These are averages over prior {ctx['next_m_name']} months (10Y monthly history), "
            f"not forecasts — check position size against current RSI and momentum before acting.")
    else:
        sea_reasoning = (f"No ticker has enough {ctx['next_m_name']} history at the current "
                         f"minimum-years setting.")

    # ── sector picks (top by 1W) ───────────────────────────────
    sector_picks = []
    for rank, (_, row) in enumerate(sect.head(4).iterrows()):
        members = df[df["Sector"] == row["Sector"]]
        top_pick = members.loc[members["MomScore"].idxmax(), "Ticker"] if len(members) else "—"
        one_w = float(row["1W%"]) if pd.notna(row["1W%"]) else 0.0
        breadth = float(row["Breadth%"]) if pd.notna(row["Breadth%"]) else 0.0
        outlook = "Bullish" if one_w > 0 and breadth >= 50 else \
            "Bearish" if one_w < 0 and breadth < 40 else "Neutral"
        sector_picks.append({
            "sector": str(row["Sector"]), "outlook": outlook,
            "signal": f"1W {_num(row['1W%'])} · Breadth {_num(row['Breadth%'], '{:.0f}%')} · RSI {_num(row['RSI'], '{:.0f}')}",
            "top_pick": str(top_pick),
            "reason": "Top 1W sector return" if rank == 0 else "Among top 1W sectors",
        })

    # ── risk flags ─────────────────────────────────────────────
    risk_alerts = []
    total = max(ctx["total"], 1)
    if ctx["breadth_pct"] < 40:
        risk_alerts.append({"title": "Weak breadth", "sev": "HIGH", "category": "Market",
                            "detail": f"Only {ctx['breadth_pct']:.1f}% of tickers rose over 1W "
                                      f"({ctx['gainers_1w']}/{ctx['total']})."})
    elif ctx["breadth_pct"] > 70:
        risk_alerts.append({"title": "Elevated breadth", "sev": "MED", "category": "Market",
                            "detail": f"{ctx['breadth_pct']:.1f}% of tickers rose over 1W — "
                                      f"extended breadth can reverse quickly."})
    ob_share = ctx["ob_count"] / total
    if ob_share >= 0.15:
        risk_alerts.append({"title": "Many overbought names", "sev": "HIGH" if ob_share >= 0.25 else "MED",
                            "category": "Technical",
                            "detail": f"{ctx['ob_count']} tickers ({ob_share:.0%}) have RSI ≥ 70: "
                                      f"{', '.join(_names(ctx.get('ob_tickers'), 'Ticker', 6))}."})
    if pd.notna(ctx.get("avg_iv_rank")) and ctx["avg_iv_rank"] >= 70:
        risk_alerts.append({"title": "Options premium elevated", "sev": "MED", "category": "Options",
                            "detail": f"Average HV Rank {ctx['avg_iv_rank']:.1f} — HV is high vs its own 1Y range."})
    hb = df.dropna(subset=["Beta"]).nlargest(3, "Beta")
    if len(hb) and float(hb.iloc[0]["Beta"]) >= 2.0:
        risk_alerts.append({"title": "High-beta movers", "sev": "MED", "category": "Technical",
                            "detail": f"Highest beta: {', '.join(_names(hb, 'Ticker', 3))} "
                                      f"(top Beta {float(hb.iloc[0]['Beta']):.2f})."})
    if ctx["os_count"] / total >= 0.15:
        risk_alerts.append({"title": "Oversold cluster", "sev": "LOW", "category": "Technical",
                            "detail": f"{ctx['os_count']} tickers have RSI ≤ 30 — bounce candidates, "
                                      f"but confirm with price action."})
    if not risk_alerts:
        risk_alerts.append({"title": "No elevated flags", "sev": "LOW", "category": "Market",
                            "detail": "Rule-based checks (breadth, RSI extremes, HV Rank, beta) show no elevated risk."})
    risk_alerts.sort(key=lambda r: {"HIGH": 0, "MED": 1, "LOW": 2}.get(r["sev"], 1))

    # ── watchlist ──────────────────────────────────────────────
    watchlist, seen = [], set()

    def add(row, thesis, catalyst, timeframe):
        tk = str(row["Ticker"])
        if tk not in seen:
            seen.add(tk)
            watchlist.append({"ticker": tk, "sector": str(row["Sector"]), "thesis": thesis,
                              "catalyst": catalyst, "timeframe": timeframe})

    for _, r in ctx.get("top_mom", df.iloc[0:0]).head(3).iterrows():
        add(r, f"Mom {_num(r.get('MomScore'), '{:.0f}')} · 1M {_num(r.get('1M%'))} · RSI {_num(r.get('RSI'), '{:.0f}')}",
            "Momentum leadership", "1W")
    if top_sea is not None:
        for _, r in top_sea.head(3).iterrows():
            add(r, f"{ctx['next_m_abbr']} avg {_num(r.get('SeaAvg%'))} · win {_num(r.get('SeaWR%'), '{:.0f}%')}",
                f"{ctx['next_m_name']} seasonality", "1M")
    for _, r in df[df["RSI"] <= 30].nsmallest(2, "RSI").iterrows() if len(df) else []:
        add(r, f"Oversold watch · RSI {_num(r.get('RSI'), '{:.0f}')}", "Oversold bounce?", "1-2W")

    # ── options candidates ─────────────────────────────────────
    options_ideas = []
    used = set()
    for _, r in df.dropna(subset=["IV_Rank"]).nlargest(2, "IV_Rank").iterrows():
        used.add(str(r["Ticker"]))
        options_ideas.append({"ticker": str(r["Ticker"]), "strategy": "Premium-selling candidate",
                              "rationale": f"HV Rank {_num(r.get('IV_Rank'), '{:.0f}')} · Straddle {_num(r.get('Straddle%'), '{:.1f}%')}",
                              "direction": "Neutral",
                              "risk": "High" if pd.notna(r.get("IV_Rank")) and r["IV_Rank"] >= 80 else "Med"})
    for _, r in df.dropna(subset=["Straddle%"]).nlargest(4, "Straddle%").iterrows():
        if str(r["Ticker"]) in used:
            continue
        used.add(str(r["Ticker"]))
        options_ideas.append({"ticker": str(r["Ticker"]), "strategy": "Long straddle watch",
                              "rationale": f"Straddle {_num(r.get('Straddle%'), '{:.1f}%')} · HV {_num(r.get('HV%'), '{:.1f}%')}",
                              "direction": "Neutral", "risk": "High"})
        if len(options_ideas) >= 4:
            break

    return {"market_summary": market_summary, "sea_reasoning": sea_reasoning,
            "sector_picks": sector_picks, "options_ideas": options_ideas,
            "risk_alerts": risk_alerts[:5], "watchlist": watchlist[:6]}
