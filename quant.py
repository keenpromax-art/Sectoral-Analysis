"""Per-ticker indicator maths (28 metrics) and Black-Scholes helpers."""
import math
import numpy as np
import pandas as pd
from scipy.stats import norm as spnorm

def safe_ret(s, n):
    c = s.dropna()
    return round((c.iloc[-1]/c.iloc[-1-n]-1)*100, 2) if len(c) > n else np.nan

def compute_rsi(s, p=14):
    # Wilder smoothing (matches charting platforms)
    d = s.diff()
    g = d.clip(lower=0).ewm(alpha=1/p, adjust=False, min_periods=p).mean()
    l = (-d.clip(upper=0)).ewm(alpha=1/p, adjust=False, min_periods=p).mean()
    return round(float((100 - 100/(1+g/(l+1e-10))).iloc[-1]), 1)

def compute_hv_series(s, w=20):
    return np.log(s/s.shift(1)).rolling(w).std() * math.sqrt(252) * 100

def compute_hv(s, w=20):
    v = compute_hv_series(s, w).iloc[-1]
    return round(float(v), 2) if not np.isnan(v) else np.nan

def compute_atr(h, l, c, w=14):
    tr = pd.concat([(h-l),(h-c.shift(1)).abs(),(l-c.shift(1)).abs()], axis=1).max(axis=1)
    return round(float(tr.rolling(w).mean().iloc[-1]), 2)

def compute_bb(s, w=20):
    ma = s.rolling(w).mean(); std = s.rolling(w).std()
    upper = ma + 2*std; lower = ma - 2*std
    pos   = (s.iloc[-1] - lower.iloc[-1]) / (upper.iloc[-1] - lower.iloc[-1] + 1e-10) * 100
    width = (upper.iloc[-1] - lower.iloc[-1]) / (ma.iloc[-1] + 1e-10) * 100
    return round(float(pos), 1), round(float(width), 1)

def compute_macd(s):
    e12 = s.ewm(span=12, adjust=False).mean()
    e26 = s.ewm(span=26, adjust=False).mean()
    macd = e12 - e26; sig = macd.ewm(span=9, adjust=False).mean()
    return bool(macd.iloc[-1] > sig.iloc[-1]), round(float(macd.iloc[-1]-sig.iloc[-1]), 4)

def compute_stoch(h, l, c, k=14, d=3):
    ll = l.rolling(k).min(); hh = h.rolling(k).max()
    kp = (c - ll)/(hh - ll + 1e-10)*100
    return round(float(kp.iloc[-1]), 1), round(float(kp.rolling(d).mean().iloc[-1]), 1)

def compute_sma_flags(s):
    ltp = float(s.iloc[-1])
    def above(p): return bool(ltp > s.rolling(p).mean().iloc[-1]) if len(s) >= p else None
    a20, a50, a200 = above(20), above(50), above(200)
    if len(s) >= 200:
        gx = bool(s.rolling(50).mean().iloc[-1] > s.rolling(200).mean().iloc[-1])
    else:
        gx = None
    return a20, a50, a200, gx

def compute_drawdown(s):
    peak = s.expanding().max()
    dd = (s/peak - 1)*100
    return round(float(dd.iloc[-1]), 2), round(float(dd.min()), 2)

def compute_sharpe(s, rf=0.065):
    ret = s.pct_change().dropna()
    ex  = ret.mean() - rf/252
    return round(float(ex/ret.std()*math.sqrt(252)), 3) if ret.std()>0 else np.nan

def compute_sortino(s, rf=0.065):
    ret = s.pct_change().dropna()
    ex  = ret.mean() - rf/252
    ds  = ret[ret<0].std()
    return round(float(ex/ds*math.sqrt(252)), 3) if ds>0 else np.nan

def compute_calmar(s):
    if len(s) < 20: return np.nan
    ann = (s.iloc[-1]/s.iloc[0])**(252/len(s)) - 1
    peak = s.expanding().max()
    mdd  = abs(float((s/peak-1).min()))
    return round(ann/mdd, 3) if mdd > 0 else np.nan

def compute_iv_rank(hv_series, cur_hv, window=252):
    """No IV feed is used, so this is an HV-based proxy.
    Rank = (cur-min)/(max-min); Pct = share of days with lower HV."""
    h = hv_series.dropna().iloc[-window:]
    if len(h) < 20 or np.isnan(cur_hv): return np.nan, np.nan
    lo, hi = float(h.min()), float(h.max())
    rank = (cur_hv - lo)/(hi - lo)*100 if hi > lo else np.nan
    pct  = float((h < cur_hv).mean()*100)
    return (round(rank, 1) if not np.isnan(rank) else np.nan), round(pct, 1)

def compute_z(s, w=20):
    ma = s.rolling(w).mean().iloc[-1]; std = s.rolling(w).std().iloc[-1]
    return round((float(s.iloc[-1]) - float(ma))/float(std), 2) if float(std)>0 else np.nan

def bs_call(S, K, T, r, sigma):
    if T<=0 or sigma<=0: return np.nan
    d1 = (math.log(S/K)+(r+.5*sigma**2)*T)/(sigma*math.sqrt(T))
    d2 = d1 - sigma*math.sqrt(T)
    return S*spnorm.cdf(d1) - K*math.exp(-r*T)*spnorm.cdf(d2)

def compute_options(ltp, hv_pct, dte=21, rf=0.065):
    if np.isnan(hv_pct) or ltp<=0: return np.nan, np.nan, np.nan, np.nan
    sig = hv_pct/100; T = dte/365
    atm_c = bs_call(ltp, ltp, T, rf, sig)
    if np.isnan(atm_c): return np.nan, np.nan, np.nan, np.nan
    atm_p = atm_c - ltp + ltp*math.exp(-rf*T)        # put-call parity (not simply 2×call)
    strdl = round(atm_c + atm_p, 2)
    strdl_pct = round(strdl/ltp*100, 2)
    em_abs = round(sig*math.sqrt(T)*ltp, 2)
    em_pct = round(em_abs/ltp*100, 2)
    return strdl, strdl_pct, em_abs, em_pct

def _t(x):
    """True only for a real True (handles numpy bool, None and NaN)."""
    return x is not None and not (isinstance(x, float) and np.isnan(x)) and bool(x)

def signal_count(row):
    rsi = row.get("RSI"); stk = row.get("Stoch_K")
    s = [
        pd.notna(rsi) and 40 <= rsi <= 60,
        _t(row.get("MACD_Bull")),
        _t(row.get("A_SMA50")),
        _t(row.get("A_SMA200")),
        _t(row.get("GoldenX")),
        pd.notna(stk) and stk > 50,
    ]
    return sum(1 for x in s if x)

