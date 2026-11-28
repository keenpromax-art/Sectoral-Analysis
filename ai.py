"""OpenRouter AI commentary (6 calls)."""
import json, re, time
import requests
import pandas as pd

OR_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


def _make_ai_call(api_key, model):
    def ai_call(prompt, max_tokens=800, temp=0.65):
        if not api_key:
            return "[AI commentary skipped — no OpenRouter API key supplied]"
        try:
            r = requests.post(OR_ENDPOINT,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
                         "HTTP-Referer": "https://nse-intelligence.streamlit.app",
                         "X-Title": "NSE Intelligence Report"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}],
                      "max_tokens": max_tokens, "temperature": temp},
                timeout=55)
            if r.status_code == 200:
                content = r.json()["choices"][0]["message"].get("content")
                return (content or "").strip() or "[API returned empty content]"
            return f"[API {r.status_code}: {r.text[:100]}]"
        except Exception as e:
            return f"[Error: {str(e)[:100]}]"
    return ai_call


def run_ai(ctx, api_key, model, progress=None):
    """Returns dict of AI outputs."""
    week_str = ctx['week_str']
    nifty_ltp = ctx['nifty_ltp']
    nifty_1w = ctx['nifty_1w']
    nifty_1m = ctx['nifty_1m']
    total = ctx['total']
    breadth_pct = ctx['breadth_pct']
    avg_1w = ctx['avg_1w']
    avg_hv = ctx['avg_hv']
    avg_iv_rank = ctx['avg_iv_rank']
    macd_bull_c = ctx['macd_bull_c']
    golden_c = ctx['golden_c']
    ob_count = ctx['ob_count']
    os_count = ctx['os_count']
    sect_agg = ctx['sect_agg']
    ob_tickers = ctx['ob_tickers']
    os_tickers = ctx['os_tickers']
    top_sea = ctx['top_sea']
    top_mom = ctx['top_mom']
    df = ctx['df']
    best_tk = ctx['best_tk']
    worst_tk = ctx['worst_tk']
    best_val = ctx['best_val']
    worst_val = ctx['worst_val']
    days_to_expiry = ctx['days_to_expiry']
    next_m_name = ctx['next_m_name']
    ai_call = _make_ai_call(api_key, model)
    _p = progress or (lambda *_: None)
    top_secs_str  = ", ".join(sect_agg.head(5)["Sector"].tolist())
    bot_secs_str  = ", ".join(sect_agg.tail(5)["Sector"].tolist())
    ob_names      = ", ".join(ob_tickers["Ticker"].head(6).tolist())
    os_names      = ", ".join(os_tickers["Ticker"].head(6).tolist())
    sea_str       = "\n".join([f"{r['Ticker']} ({r['Sector']}) WR:{r['SeaWR%']}% Avg:{r['SeaAvg%']}% Sh:{r['SeaSharpe']}"
                                for _,r in top_sea.head(8).iterrows() if not pd.isna(r["SeaAvg%"])])
    sect_perf_str = "\n".join([f"{r['Sector']}: 1W={r['1W%']:+.2f}% 1M={r['1M%']:+.2f}% RSI={r['RSI']:.1f} HVRank={r['IV_Rank']:.1f} Breadth={r['Breadth%']}%"
                                for _,r in sect_agg.iterrows()])
    top_ivr_tbl   = df.dropna(subset=["IV_Rank"]).nlargest(6,"IV_Rank")[["Ticker","IV_Rank","HV%","Straddle%"]].to_string(index=False)
    top_str_tbl   = df.dropna(subset=["Straddle%"]).nlargest(6,"Straddle%")[["Ticker","Straddle%","HV%","IV_Rank"]].to_string(index=False)
    high_beta_str = ", ".join(df.dropna(subset=["Beta"]).nlargest(5,"Beta")["Ticker"].tolist())

    ai_market_summary = ai_call(
        f"Expert NSE India F&O quantitative analyst. Weekly report ({week_str}):\n"
        f"Nifty: {nifty_ltp:,.0f} | 1W: {nifty_1w:+.2f}% | 1M: {nifty_1m:+.2f}%\n"
        f"Universe: {total} tickers | Breadth: {breadth_pct}% | Avg 1W: {avg_1w:+.2f}%\n"
        f"Avg HV: {avg_hv}% | Avg HV Rank: {avg_iv_rank} | MACD Bull: {macd_bull_c} | Golden X: {golden_c}\n"
        f"RSI OB≥70: {ob_count} [{ob_names}]\nRSI OS≤30: {os_count} [{os_names}]\n"
        f"Top sectors: {top_secs_str} | Lagging: {bot_secs_str}\n"
        f"Best 1W: {best_tk} {best_val:+.2f}% | Worst: {worst_tk} {worst_val:+.2f}%\n\n"
        f"Write 3 sharp paragraphs for professional F&O traders: "
        f"(1) Broad market tone and breadth analysis "
        f"(2) Sector rotation — who leads, who lags, what it signals "
        f"(3) Technical overview + actionable watch-list for next week. "
        f"No disclaimers. Be specific and cite actual tickers/sectors.", 800)
    time.sleep(1)

    ai_sector_raw = ai_call(
        f"NSE sector data:\n{sect_perf_str}\nNifty 1W: {nifty_1w:+.2f}%\n"
        f"Reply ONLY with JSON array of top 4 sector picks. "
        f'Format: [{{"sector":"...","outlook":"Bullish","signal":"one line data-driven signal","top_pick":"TICKER","reason":"10 words max"}}] '
        f"Pure JSON, no markdown.", 400, 0.3)
    time.sleep(1)

    ai_sea_reasoning = ai_call(
        f"NSE {next_m_name} seasonality leaders (10Y history):\n{sea_str}\n"
        f"Expiry in {days_to_expiry} days.\n"
        f"Write 2 focused paragraphs: WHY these stocks outperform in {next_m_name}. "
        f"Cover earnings cycle, macro seasonality, FII patterns, sector catalysts. Professional, specific.", 600)
    time.sleep(1)

    ai_options_raw = ai_call(
        f"NSE F&O options data (expiry in {days_to_expiry} days):\n"
        f"Avg HV Rank: {avg_iv_rank} | Avg HV: {avg_hv}%\n"
        f"High HV Rank (sellers):\n{top_ivr_tbl}\n"
        f"High straddle cost:\n{top_str_tbl}\n"
        f"RSI OB: {ob_count} | RSI OS: {os_count}\n\n"
        f'Reply ONLY with JSON array of 4 options trade ideas: '
        f'[{{"ticker":"...","strategy":"Bull Call Spread/Bear Put Spread/Short Straddle/Long Straddle/Iron Condor",'
        f'"rationale":"15 words","direction":"Bullish/Bearish/Neutral","risk":"Low/Med/High"}}] '
        f"Pure JSON only.", 450, 0.4)
    time.sleep(1)

    ai_risk_raw = ai_call(
        f"NSE risk scan ({week_str}): "
        f"OB stocks (RSI≥70): {ob_count} [{ob_names}], "
        f"high beta: {high_beta_str}, breadth: {breadth_pct}%, avg 1W: {avg_1w:+.2f}%\n"
        f'Reply ONLY with JSON array of 4 risks: '
        f'[{{"title":"...","detail":"20 words max","sev":"HIGH","category":"Technical/Macro/Options/Market"}}] '
        f"Pure JSON.", 350, 0.35)
    time.sleep(1)

    ai_watchlist_raw = ai_call(
        f"NSE weekly watchlist. Breadth {breadth_pct}%, avg 1W {avg_1w:+.2f}%.\n"
        f"Top momentum: {', '.join(top_mom['Ticker'].head(8).tolist())}\n"
        f"Oversold: {os_names}\n"
        f"Best {next_m_name} seasonality: {', '.join(top_sea['Ticker'].head(6).tolist())}\n"
        f'Reply ONLY with JSON array of 6 watchlist stocks: '
        f'[{{"ticker":"...","sector":"...","thesis":"15 words","catalyst":"5 words","timeframe":"1W/2W/1M"}}] '
        f"Pure JSON.", 400, 0.45)

    def safe_json(raw, fallback):
        """Find the first parseable JSON array of objects, tolerating code fences and stray [..] text."""
        try:
            txt = re.sub(r"```(?:json)?", "", str(raw))
            dec = json.JSONDecoder()
            i = txt.find("[")
            while i != -1:
                try:
                    p, _ = dec.raw_decode(txt[i:])
                    if isinstance(p, list) and p and all(isinstance(x, dict) for x in p):
                        return p
                except Exception:
                    pass
                i = txt.find("[", i + 1)
        except Exception:
            pass
        return fallback

    ai_sector_picks  = safe_json(ai_sector_raw,  [{"sector":"—","outlook":"N/A","signal":"—","top_pick":"—","reason":"AI unavailable"}])
    ai_options_ideas = safe_json(ai_options_raw, [{"ticker":"—","strategy":"—","rationale":"AI unavailable","direction":"Neutral","risk":"Med"}])
    ai_risk_alerts   = safe_json(ai_risk_raw,    [{"title":"Risk Data Unavailable","detail":"Could not parse risk alerts.","sev":"LOW","category":"Technical"}])
    ai_watchlist     = safe_json(ai_watchlist_raw,[{"ticker":"—","sector":"—","thesis":"AI unavailable","catalyst":"—","timeframe":"1W"}])

    return {"ai_market_summary": ai_market_summary, "ai_sea_reasoning": ai_sea_reasoning, "ai_sector_picks": ai_sector_picks, "ai_options_ideas": ai_options_ideas, "ai_risk_alerts": ai_risk_alerts, "ai_watchlist": ai_watchlist}
