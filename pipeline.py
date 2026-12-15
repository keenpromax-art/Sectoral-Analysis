"""Download prices from Yahoo Finance and compute all metrics."""
import calendar, datetime, math, time
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import yfinance as yf
from quant import *
from universe import UNIVERSE, SECTOR_MAP


def _dl(*a, retries=3, **k):
    """yf.download with retries (Yahoo rate-limits shared cloud IPs)."""
    last = None
    for i in range(retries):
        try:
            d = yf.download(*a, **k)
            if d is not None and len(d):
                return d
        except Exception as e:
            last = e
        time.sleep(2 * (i + 1))
    if last:
        raise last
    raise RuntimeError("Yahoo Finance returned no data (rate-limited?). Try again in a few minutes.")


def run_analysis(min_years=3, expiry_weekday=1, progress=None):
    _p = progress or (lambda *_: None)
    _now_ist    = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
    today       = _now_ist.date()
    next_m_num  = (today.month % 12) + 1
    next_m_name = calendar.month_name[next_m_num]
    next_m_abbr = calendar.month_abbr[next_m_num]
    report_dt   = today.strftime("%Y-%m-%d")
    week_str    = today.strftime("%A, %B %d, %Y")
    gen_ts      = _now_ist.strftime("%H:%M IST")

    def last_weekday_of_month(y, m, wd):
        d = datetime.date(y, m, calendar.monthrange(y, m)[1])
        while d.weekday() != wd:
            d -= datetime.timedelta(days=1)
        return d

    # Next monthly expiry; rolls to next month once this month's expiry has passed.
    expiry_date = last_weekday_of_month(today.year, today.month, expiry_weekday)
    if expiry_date < today:
        ny, nm = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        expiry_date = last_weekday_of_month(ny, nm, expiry_weekday)
    days_to_expiry = max(1, (expiry_date - today).days)


    _p(0.05, 'Fetching 1Y daily prices …')
    daily_raw = _dl(UNIVERSE, period="1y", interval="1d",
                             auto_adjust=True, progress=False, threads=True)
    close_d  = daily_raw["Close"].copy()
    try:
        high_d   = daily_raw["High"].copy()
        low_d    = daily_raw["Low"].copy()
        volume_d = daily_raw["Volume"].copy()
    except Exception:
        high_d = low_d = volume_d = pd.DataFrame()

    _p(0.35, 'Fetching 10Y monthly prices …')
    monthly_raw = _dl(UNIVERSE, period="10y", interval="1mo",
                               auto_adjust=True, progress=False, threads=True)
    close_m = monthly_raw["Close"].copy()
    # drop the in-progress current month (and any duplicate rows yfinance adds for it)
    close_m = close_m[~((close_m.index.year == today.year) & (close_m.index.month == today.month))]
    close_m = close_m[~close_m.index.duplicated(keep="last")]
    returns_m = close_m.pct_change() * 100

    _p(0.55, 'Fetching Nifty 50 …')
    nifty_raw   = _dl("^NSEI", period="1y", interval="1d",
                               auto_adjust=True, progress=False)
    nifty_cl    = nifty_raw["Close"].squeeze()
    nifty_ret   = np.log(nifty_cl/nifty_cl.shift(1)).dropna()
    nifty_1w    = safe_ret(nifty_cl, 5)
    nifty_1m    = safe_ret(nifty_cl, 21)
    nifty_ltp   = float(nifty_cl.dropna().iloc[-1])

    # ══════════════════════════════════════════════════════════════════
    #  COMPUTE 28 METRICS PER TICKER
    # ══════════════════════════════════════════════════════════════════
    _p(0.65, 'Computing metrics …')
    records = []

    for ticker in close_d.columns:
        s = close_d[ticker].dropna()
        if len(s) < 21: continue
        sect    = SECTOR_MAP.get(ticker, "Others")
        t_short = ticker.replace(".NS","")
        ltp     = float(round(s.iloc[-1], 2))

        r1d=safe_ret(s,1); r1w=safe_ret(s,5)
        r1m=safe_ret(s,21); r3m=safe_ret(s,63)
        r6m=safe_ret(s,126)
        # "1y" yields ~245-250 NSE sessions, so the old `len(s)>252` test was never true.
        r1y=safe_ret(s, len(s)-1) if len(s) >= 230 else np.nan

        try: rsi=compute_rsi(s)
        except: rsi=np.nan

        hv_series = compute_hv_series(s)
        hv20 = round(float(hv_series.iloc[-1]), 2) if not np.isnan(hv_series.iloc[-1]) else np.nan
        try: iv_rank, iv_pct = compute_iv_rank(hv_series, hv20)
        except: iv_rank=iv_pct=np.nan

        h_s = high_d[ticker].dropna() if not high_d.empty and ticker in high_d.columns else pd.Series(dtype=float)
        l_s = low_d[ticker].dropna()  if not low_d.empty  and ticker in low_d.columns  else pd.Series(dtype=float)
        try: atr=compute_atr(h_s,l_s,s) if len(h_s)>20 else np.nan
        except: atr=np.nan
        try: bb_pos,bb_w=compute_bb(s)
        except: bb_pos=bb_w=np.nan
        try: macd_bull,macd_hist=compute_macd(s)
        except: macd_bull=None; macd_hist=np.nan
        try: stk,std_=compute_stoch(h_s,l_s,s) if len(h_s)>20 else (np.nan,np.nan)
        except: stk=std_=np.nan
        try: a20,a50,a200,golden=compute_sma_flags(s)
        except: a20=a50=a200=golden=None

        w52=min(len(s),252)
        h52=float(s.rolling(w52,min_periods=20).max().iloc[-1])
        l52=float(s.rolling(w52,min_periods=20).min().iloc[-1])
        p52h=round((ltp/h52-1)*100,1) if h52>0 else np.nan
        p52l=round((ltp/l52-1)*100,1) if l52>0 else np.nan
        try: cur_dd,max_dd=compute_drawdown(s)
        except: cur_dd=max_dd=np.nan

        vol_r=np.nan
        if not volume_d.empty and ticker in volume_d.columns:
            vs=volume_d[ticker].dropna()
            if len(vs)>=22:
                avg20 = vs.iloc[-21:-1].mean()
                if avg20 > 0: vol_r=round(float(vs.iloc[-1]/avg20),2)

        try:
            sr=np.log(s/s.shift(1)).dropna()
            al=pd.concat([sr,nifty_ret],axis=1,join="inner").dropna(); al.columns=["s","n"]
            beta=round(float(np.cov(al["s"],al["n"])[0,1]/np.var(al["n"],ddof=1)),2) if len(al)>30 else np.nan
        except: beta=np.nan

        try: sharpe=compute_sharpe(s)
        except: sharpe=np.nan
        try: sortino=compute_sortino(s)
        except: sortino=np.nan
        try: calmar=compute_calmar(s)
        except: calmar=np.nan
        z=compute_z(s)

        try: strdl,strdl_p,em_abs,em_pct=compute_options(ltp,hv20,days_to_expiry)
        except: strdl=strdl_p=em_abs=em_pct=np.nan

        if ticker in close_m.columns:
            m_s=returns_m[ticker][returns_m.index.month==next_m_num].dropna()
        else:
            m_s=pd.Series(dtype=float)
        if len(m_s)>=min_years:
            sea_avg=round(float(m_s.mean()),2); sea_wr=round(float((m_s>0).mean()*100),1)
            sea_std=float(m_s.std())
            sea_sh=round(sea_avg/sea_std,3) if sea_std>0 else np.nan
            sea_max=round(float(m_s.max()),2); sea_min=round(float(m_s.min()),2); sea_yrs=len(m_s)
        else:
            sea_avg=sea_wr=sea_sh=sea_max=sea_min=np.nan; sea_yrs=0

        records.append({
            "Ticker":t_short,"Sector":sect,"LTP":ltp,
            "1D%":r1d,"1W%":r1w,"1M%":r1m,"3M%":r3m,"6M%":r6m,"1Y%":r1y,
            "RSI":rsi,"HV%":hv20,"IV_Rank":iv_rank,"IV_Pct":iv_pct,
            "ATR":atr,"BB%":bb_pos,"BBW%":bb_w,
            "MACD_Bull":macd_bull,"MACD_Hist":macd_hist,
            "Stoch_K":stk,"Stoch_D":std_,
            "A_SMA20":a20,"A_SMA50":a50,"A_SMA200":a200,"GoldenX":golden,
            "52WH%":p52h,"52WL%":p52l,"CurDD%":cur_dd,"MaxDD%":max_dd,
            "VolRatio":vol_r,"Beta":beta,
            "Sharpe":sharpe,"Sortino":sortino,"Calmar":calmar,"ZScore":z,
            "Straddle":strdl,"Straddle%":strdl_p,"ExpMove":em_abs,"ExpMove%":em_pct,
            "SeaAvg%":sea_avg,"SeaWR%":sea_wr,"SeaSharpe":sea_sh,
            "SeaMax%":sea_max,"SeaMin%":sea_min,"SeaYrs":sea_yrs,
        })

    if not records:
        raise RuntimeError("Yahoo Finance returned usable price history for no tickers in the universe. "
                           "The source may be rate-limiting this IP — wait a few minutes and retry.")
    df = pd.DataFrame(records).reset_index(drop=True)

    # Momentum score: missing horizons get a neutral rank (0.5). The old na_option="bottom"
    # gave NaNs the HIGHEST rank, so new listings were wrongly scored as top momentum.
    for col,w in [("1M%",0.20),("3M%",0.30),("6M%",0.35),("1Y%",0.15)]:
        df[f"_r_{col}"] = df[col].rank(pct=True).fillna(0.5)*100*w
    df["MomScore"] = df[[f"_r_{c}" for c in ["1M%","3M%","6M%","1Y%"]]].sum(axis=1).round(1)
    df.drop(columns=[c for c in df.columns if c.startswith("_r_")], inplace=True)
    df["Signals"] = df.apply(signal_count, axis=1)


    # Sector aggregation
    sect_agg = (df.groupby("Sector")[
        ["1D%","1W%","1M%","3M%","6M%","RSI","HV%","MomScore","Beta","Sharpe","IV_Rank"]]
        .mean().round(2).reset_index())
    sect_agg["Count"]    = sect_agg["Sector"].map(df.groupby("Sector").size())
    sect_agg["Gainers"]  = df[df["1W%"]>0].groupby("Sector")["Ticker"].count().reindex(sect_agg["Sector"],fill_value=0).values
    sect_agg["Breadth%"] = (sect_agg["Gainers"]/sect_agg["Count"]*100).round(1)
    sect_agg = sect_agg.sort_values("1W%", ascending=False).reset_index(drop=True)

    # 12-month seasonality
    sea_recs=[]
    for ticker in close_m.columns:
        for mn in range(1,13):
            md=returns_m[ticker][returns_m.index.month==mn].dropna()
            if len(md)>=2:
                sea_recs.append({"Sector":SECTOR_MAP.get(ticker,"Others"),
                                 "MA":calendar.month_abbr[mn],"mn":mn,
                                 "Avg":round(float(md.mean()),2)})

    sea_grid_df=pd.DataFrame(sea_recs)
    month_order=[calendar.month_abbr[i] for i in range(1,13)]
    pivot=pd.DataFrame()
    if not sea_grid_df.empty:
        pivot=(sea_grid_df.groupby(["Sector","MA"])["Avg"].mean().round(2)
               .unstack("MA").reindex(columns=[m for m in month_order if m in sea_grid_df["MA"].unique()]))

    # KPIs
    total=len(df); gainers_1w=int((df["1W%"]>0).sum()); losers_1w=int((df["1W%"]<0).sum())
    flat_1w=total-gainers_1w-losers_1w; avg_1w=round(float(df["1W%"].mean()),2)
    avg_1m=round(float(df["1M%"].mean()),2); ob_count=int((df["RSI"]>=70).sum())
    os_count=int((df["RSI"]<=30).sum()); macd_bull_c=int(df["MACD_Bull"].fillna(False).astype(bool).sum())
    golden_c=int(df["GoldenX"].fillna(False).astype(bool).sum())
    avg_iv_rank=round(float(df["IV_Rank"].dropna().mean()),1)
    avg_hv=round(float(df["HV%"].dropna().mean()),1)
    best_tk =df.loc[df["1W%"].idxmax(),"Ticker"] if df["1W%"].notna().any() else "—"
    worst_tk=df.loc[df["1W%"].idxmin(),"Ticker"] if df["1W%"].notna().any() else "—"
    best_val=round(float(df["1W%"].max()),2); worst_val=round(float(df["1W%"].min()),2)
    breadth_pct=round(gainers_1w/total*100,1)
    top_sea =df.dropna(subset=["SeaSharpe"]).nlargest(15,"SeaSharpe")
    top_mom =df.nlargest(20,"MomScore")
    ob_tickers=df[df["RSI"]>=70].nlargest(12,"RSI")
    os_tickers=df[df["RSI"]<=30].nsmallest(12,"RSI")

    return {"today": today, "next_m_num": next_m_num, "next_m_name": next_m_name, "next_m_abbr": next_m_abbr, "report_dt": report_dt, "week_str": week_str, "gen_ts": gen_ts, "expiry_date": expiry_date, "days_to_expiry": days_to_expiry, "df": df, "sect_agg": sect_agg, "pivot": pivot, "total": total, "gainers_1w": gainers_1w, "losers_1w": losers_1w, "flat_1w": flat_1w, "avg_1w": avg_1w, "avg_1m": avg_1m, "ob_count": ob_count, "os_count": os_count, "macd_bull_c": macd_bull_c, "golden_c": golden_c, "avg_iv_rank": avg_iv_rank, "avg_hv": avg_hv, "best_tk": best_tk, "worst_tk": worst_tk, "best_val": best_val, "worst_val": worst_val, "breadth_pct": breadth_pct, "top_sea": top_sea, "top_mom": top_mom, "ob_tickers": ob_tickers, "os_tickers": os_tickers, "nifty_ltp": nifty_ltp, "nifty_1w": nifty_1w, "nifty_1m": nifty_1m}
