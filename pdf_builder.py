"""Assemble the PDF report with ReportLab (pure Python — no Word / LibreOffice needed)."""
import io
import math
import os
import re
from types import SimpleNamespace
from xml.sax.saxutils import escape

import matplotlib
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (HRFlowable, Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from universe import SECTOR_COLOR

# DejaVu ships with matplotlib and covers ₹ ▲ ▼ — Helvetica does not.
_FD = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
if "DV" not in pdfmetrics.getRegisteredFontNames():
    pdfmetrics.registerFont(TTFont("DV", os.path.join(_FD, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DV-B", os.path.join(_FD, "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DV-I", os.path.join(_FD, "DejaVuSans-Oblique.ttf")))
    registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-B")

NAVY, INK, MUTED = "0B2545", "1F2937", "64748B"
POS_C, NEG_C, GOLD_C = "1E8E5A", "C0392B", "B7791F"
PURP, BLUE = "7C3AED", "2563EB"
PAGE_W, PAGE_H = landscape(A4)
MARGIN = 0.6 * inch
CONTENT_W = (PAGE_W - 2 * MARGIN) / inch          # inches
NA = ("—", "9CA3AF", False)

_hx = lambda c: colors.HexColor("#" + str(c).lstrip("#"))
esc = lambda s: escape(str(s))
_styles = {}


def pstyle(size=9, color=INK, bold=False, italic=False, align=TA_LEFT, lead=None, after=0, before=0, keep=False):
    key = (size, color, bold, italic, align, lead, after, before, keep)
    if key not in _styles:
        _styles[key] = ParagraphStyle(
            f"s{len(_styles)}", fontName="DV-B" if bold else "DV-I" if italic else "DV",
            fontSize=size, leading=lead or size * 1.3, textColor=_hx(color), alignment=align,
            spaceAfter=after, spaceBefore=before, keepWithNext=keep)
    return _styles[key]


def isn(v): return v is None or (isinstance(v, float) and np.isnan(v)) or (v is pd.NA)


def f_pct(v):  return NA if isn(v) else (f"{v:+.2f}%", POS_C if v > 0 else NEG_C if v < 0 else MUTED, False)
def f_ltp(v):  return NA if isn(v) else (f"₹{v:,.2f}", INK, True)
def f_n(d):    return lambda v: NA if isn(v) else (f"{v:.{d}f}", INK, False)
def f_np(d):   return lambda v: NA if isn(v) else (f"{v:.{d}f}%", INK, False)
def f_em(v):   return NA if isn(v) else (f"±{v:.1f}%", INK, False)
def f_rsi(v):
    if isn(v): return NA
    return (f"{v:.1f}", NEG_C if v >= 70 else POS_C if v <= 30 else GOLD_C if v >= 55 else INK, v >= 70 or v <= 30)
def f_ivr(v):
    if isn(v): return NA
    return (f"{v:.1f}", NEG_C if v >= 80 else GOLD_C if v >= 50 else INK, v >= 80)
def f_macd(v): return NA if v is None or isn(v) else (("▲ Bull", POS_C, False) if v else ("▼ Bear", NEG_C, False))
def f_gx(v):   return NA if v is None or isn(v) else (("GX", POS_C, False) if v else ("DX", NEG_C, False))
def f_sig(v):  return NA if isn(v) else (f"{int(v)}/6", POS_C if v >= 5 else GOLD_C if v >= 3 else NEG_C, False)
def f_int(v):  return NA if isn(v) or v == 0 else (str(int(v)), INK, False)
def f_mom(v):  return NA if isn(v) else (f"{v:.0f}", POS_C if v > 70 else GOLD_C if v > 40 else NEG_C, True)
def f_vol(v):  return NA if isn(v) else (f"{v:.2f}x", POS_C if v >= 1.5 else INK, False)
def f_strd(v): return NA if isn(v) else (f"₹{v:,.0f}", INK, False)


KIND = {"LTP": f_ltp, "1D%": f_pct, "1W%": f_pct, "1M%": f_pct, "3M%": f_pct, "6M%": f_pct, "1Y%": f_pct,
        "52WH%": f_pct, "52WL%": f_pct, "CurDD%": f_pct, "MaxDD%": f_pct, "SeaAvg%": f_pct,
        "RSI": f_rsi, "HV%": f_n(1), "IV_Rank": f_ivr, "BB%": f_np(1), "Stoch_K": f_n(0),
        "MACD_Bull": f_macd, "GoldenX": f_gx, "VolRatio": f_vol, "Beta": f_n(2), "Sharpe": f_n(2),
        "Sortino": f_n(2), "ZScore": f_n(2), "Straddle": f_strd, "Straddle%": f_np(1), "ExpMove%": f_em,
        "Signals": f_sig, "MomScore": f_mom, "SeaWR%": f_np(1), "SeaSharpe": f_n(3), "SeaYrs": f_int}


def fv(x, fmt="{:.1f}", dash="—"):
    try:
        return dash if isn(x) else fmt.format(float(x))
    except Exception:
        return dash


def sect_color(s): return SECTOR_COLOR.get(str(s), "#475569")


def clean_text(text):
    text = re.sub(r"\*\*|__|`", "", str(text))
    text = re.sub(r"^\s*#{1,6}\s*", "", text, flags=re.M)
    return [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]


def im(png, w, maxh=5.7, align="CENTER"):
    """PNG bytes → Image of width w inches, shrunk if taller than maxh."""
    iw, ih = ImageReader(io.BytesIO(png)).getSize()
    h = w * ih / iw
    if h > maxh:
        w, h = w * maxh / h, maxh
    i = Image(io.BytesIO(png), width=w * inch, height=h * inch)
    i.hAlign = align
    return i


def build_pdf(ctx, CH):
    """Returns the report as PDF bytes."""
    if not ctx.get("insights"):
        from insights import build_insights
        ctx = {**ctx, "insights": build_insights(ctx)}
    c = SimpleNamespace(**ctx)
    ins = c.insights
    df, sect = c.df, c.sect_agg
    LABEL = {"IV_Rank": "HV Rank", "MomScore": "Mom", "Stoch_K": "Stoch", "MACD_Bull": "MACD", "GoldenX": "GX/DX",
             "SeaAvg%": f"{c.next_m_abbr} Avg%", "SeaWR%": "Win%", "SeaSharpe": "Sea Sharpe", "SeaYrs": "Yrs",
             "VolRatio": "Vol Ratio", "ExpMove%": "Exp Move"}
    S = []

    # ── building blocks ────────────────────────────────────────
    def H1(text, new_page=True):
        if new_page: S.append(PageBreak())
        t = Table([[Paragraph(esc(text), pstyle(13, "FFFFFF", True))]], colWidths=[CONTENT_W * inch])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hx(NAVY)),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        S.append(t); gap(8)

    def H2(text):
        S.append(Paragraph(esc(text), pstyle(11.5, "1F3A5F", True, before=8, after=4, keep=True)))

    def gap(h=6): S.append(Spacer(1, h))

    def tbl(headers, rows, widths=None, size=7.5, aligns=None, hdr="1F3A5F"):
        n = len(headers)
        widths = [1] * n if widths is None else widths
        k = CONTENT_W / sum(widths); widths = [w * k for w in widths]
        al = lambda i: TA_LEFT if (aligns and aligns[i] == "l") else TA_CENTER
        data = [[Paragraph(esc(h), pstyle(size, "FFFFFF", True, align=al(i))) for i, h in enumerate(headers)]]
        for row in rows:
            data.append([Paragraph(esc((v if isinstance(v, tuple) else (v, INK, False))[0]),
                                   pstyle(size, (v if isinstance(v, tuple) else (v, INK, False))[1],
                                          (v if isinstance(v, tuple) else (v, INK, False))[2], align=al(i)))
                         for i, v in enumerate(row)])
        t = Table(data, colWidths=[w * inch for w in widths], repeatRows=1)
        st = [("BACKGROUND", (0, 0), (-1, 0), _hx(hdr)), ("GRID", (0, 0), (-1, -1), .4, _hx("D0D7DE")),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
              ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LEFTPADDING", (0, 0), (-1, -1), 3),
              ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
        st += [("BACKGROUND", (0, i), (-1, i), _hx("F5F8FB")) for i in range(2, len(data), 2)]
        t.setStyle(TableStyle(st))
        S.append(t); gap(8)

    def df_rows(d, cols):
        rows = []
        for _, r in d.reset_index(drop=True).iterrows():
            row = []
            for col in cols:
                if col == "Ticker": row.append((r["Ticker"], NAVY, True))
                elif col == "Sector": row.append((r["Sector"], sect_color(r["Sector"]), False))
                else: row.append(KIND[col](r[col]) if col in KIND else (f"{r[col]:.2f}", INK, False))
            rows.append(row)
        return rows

    def df_table(d, cols, widths=None, size=7.5):
        aligns = ["l" if x in ("Ticker", "Sector") else "c" for x in cols]
        tbl([LABEL.get(x, x) for x in cols], df_rows(d, cols), widths=widths, size=size, aligns=aligns)

    def note_box(text, label):
        paras = [Paragraph(esc(label), pstyle(7.5, NAVY, True, after=4))]
        paras += [Paragraph(esc(b), pstyle(9, INK, lead=12.5, after=5)) for b in clean_text(text)]
        t = Table([[paras]], colWidths=[CONTENT_W * inch])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hx("EFF4FA")),
                               ("BOX", (0, 0), (-1, -1), .6, _hx("9FB3C8")),
                               ("LINEBELOW", (0, 0), (-1, -1), 2, _hx("00C872")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                               ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        S.append(t); gap(8)

    def kpi_grid(items, ncols=5):
        nrows = math.ceil(len(items) / ncols)
        data = [[""] * ncols for _ in range(nrows)]
        for i, (lbl, val, sub, col) in enumerate(items):
            data[i // ncols][i % ncols] = [Paragraph(esc(lbl.upper()), pstyle(6.5, MUTED, True)),
                                           Paragraph(esc(val), pstyle(17, col, True, lead=21)),
                                           Paragraph(esc(sub), pstyle(6.5, MUTED))]
        t = Table(data, colWidths=[CONTENT_W / ncols * inch] * ncols)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hx("F8FAFC")),
                               ("GRID", (0, 0), (-1, -1), .5, _hx("D0D7DE")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        S.append(t); gap(8)

    def full(n, w=9.4, maxh=5.4):
        if CH.get(n): S.append(im(CH[n], w, maxh)); gap(6)

    def side_by_side(a, b, wa=4.85, wb=4.85, maxh=4.6):
        cells = [im(CH[x], w, maxh) if CH.get(x) else "" for x, w in ((a, wa), (b, wb))]
        t = Table([cells], colWidths=[CONTENT_W / 2 * inch] * 2)
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
        S.append(t); gap(6)

    # ── cover ──────────────────────────────────────────────────
    banner = Table([[Paragraph("NSE MARKET INTELLIGENCE REPORT", pstyle(24, "FFFFFF", True, lead=28, after=4))],
                    [Paragraph(esc(f"{c.week_str}  ·  Generated {c.gen_ts}  ·  F&O universe: {c.total} tickers · "
                                   f"{len(sect)} sectors · 28 metrics per ticker"), pstyle(10, "C7D4E6", after=2))],
                    [Paragraph(esc(f"Nifty 50: {c.nifty_ltp:,.0f}  ({c.nifty_1w:+.2f}% 1W · {c.nifty_1m:+.2f}% 1M)   |   "
                                   f"Next monthly expiry: {c.expiry_date.strftime('%d %b %Y')} ({c.days_to_expiry} days)   |   "
                                   f"Seasonality month: {c.next_m_name}"), pstyle(9, "FFFFFF", True))]],
                   colWidths=[CONTENT_W * inch])
    banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hx(NAVY)),
                                ("LEFTPADDING", (0, 0), (-1, -1), 14), ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                                ("TOPPADDING", (0, 0), (0, 0), 12), ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
                                ("LINEBELOW", (0, -1), (-1, -1), 3, _hx("00C872"))]))
    S.append(banner); gap(10)
    S.append(Paragraph(esc("Contents — 1 Market Overview · 2 Sector Analysis · 3 Movers · 4 Momentum · "
                           "5 Options Analytics · 6 Seasonality · Appendix: all tickers"),
                       pstyle(8.5, MUTED, after=8)))
    H2("Market Snapshot")
    sg = lambda v: POS_C if v >= 0 else NEG_C
    kpi_grid([
        ("Universe", c.total, "F&O tickers", INK),
        ("1W Gainers", c.gainers_1w, f"{c.breadth_pct:.1f}% of universe", POS_C),
        ("1W Losers", c.losers_1w, f"{c.losers_1w / c.total * 100:.1f}% of universe", NEG_C),
        ("Avg 1W Return", f"{c.avg_1w:+.2f}%", "equal-weight", sg(c.avg_1w)),
        ("Avg 1M Return", f"{c.avg_1m:+.2f}%", "equal-weight", sg(c.avg_1m)),
        ("Best 1W", c.best_tk, f"{c.best_val:+.2f}%", POS_C),
        ("Worst 1W", c.worst_tk, f"{c.worst_val:+.2f}%", NEG_C),
        ("RSI Overbought", c.ob_count, "RSI ≥ 70", NEG_C),
        ("RSI Oversold", c.os_count, "RSI ≤ 30", POS_C),
        ("Avg HV Rank", f"{c.avg_iv_rank:.1f}", "0 = calm vs 1Y · 100 = peak", "0E7490"),
        ("MACD Bullish", c.macd_bull_c, f"of {c.total} tickers", PURP),
        ("Golden Cross", c.golden_c, "SMA50 > SMA200", GOLD_C),
        ("Nifty 50 · 1W", f"{c.nifty_1w:+.2f}%", f"{c.nifty_ltp:,.0f} pts", sg(c.nifty_1w)),
        ("Monthly expiry", f"{c.days_to_expiry}d", c.expiry_date.strftime("%d %b %Y"), GOLD_C),
        ("Avg HV 20D", f"{c.avg_hv:.1f}%", "annualised universe avg", BLUE),
    ])
    H2("Market Summary")
    note_box(ins["market_summary"], "MARKET SUMMARY · RULE-BASED (derived from the metrics in this report)")

    # ── 1 overview ─────────────────────────────────────────────
    H1("1 · Market Overview")
    _im_or_blank = lambda n, w, h: im(CH[n], w, h) if CH.get(n) else Spacer(1, 1)
    right = [_im_or_blank(9, 3.3, 2.6), Spacer(1, 6), _im_or_blank(8, 4.3, 3.0)]
    t = Table([[_im_or_blank(1, 4.5, 5.3), right]], colWidths=[CONTENT_W / 2 * inch] * 2)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    S.append(t); gap(6)

    S.append(PageBreak())
    H2("Sector Overview")
    rows = []
    for _, r in sect.iterrows():
        br = round(r["Breadth%"])
        rows.append([(r["Sector"], sect_color(r["Sector"]), True), str(int(r["Count"])), f_pct(r["1D%"]),
                     f_pct(r["1W%"]), f_pct(r["1M%"]), f_pct(r["3M%"]), f_pct(r["6M%"]), f_rsi(r["RSI"]),
                     (fv(r["HV%"]) + "%", INK, False), f_ivr(r["IV_Rank"]), (fv(r["Beta"], "{:.2f}"), INK, False),
                     (fv(r["Sharpe"], "{:.2f}"), INK, False),
                     (f"{br}%", POS_C if br >= 60 else GOLD_C if br >= 40 else NEG_C, True)])
    tbl(["Sector", "#", "1D%", "1W%", "1M%", "3M%", "6M%", "RSI", "HV%", "HV Rank", "Beta", "Sharpe", "Breadth"],
        rows, widths=[1.8, .5, .9, .9, .9, .9, .9, .7, .8, .7, .7, .8, .9], aligns=["l"] + ["c"] * 12)

    H2("Risk Flags (rule-based)")
    rk = []
    for r in ins["risk_alerts"][:5]:
        sev = str(r.get("sev", "MED")).upper()
        rk.append([(sev, NEG_C if sev == "HIGH" else GOLD_C if sev == "MED" else POS_C, True),
                   (str(r.get("title", "Risk")), INK, True), str(r.get("detail", "—")), str(r.get("category", "—"))])
    tbl(["Severity", "Risk", "Detail", "Category"], rk, widths=[.8, 2.4, 5.6, 1.2], aligns=["c", "l", "l", "c"], size=8)

    H2("Weekly Watchlist (rule-based)")
    wl = []
    for w in ins["watchlist"][:6]:
        tk = str(w.get("ticker", "—")); row = df[df["Ticker"] == tk]
        if not row.empty:
            r0 = row.iloc[0]; m = [f_ltp(r0["LTP"]), f_pct(r0["1W%"]), f_rsi(r0["RSI"]), f_mom(r0["MomScore"])]
        else: m = [NA] * 4
        wl.append([(tk, NAVY, True), (str(w.get("sector", "—")), sect_color(w.get("sector")), False), *m,
                   str(w.get("thesis", "—")), str(w.get("catalyst", "—")), str(w.get("timeframe", "—"))])
    tbl(["Ticker", "Sector", "LTP", "1W%", "RSI", "Mom", "Thesis", "Catalyst", "Horizon"], wl,
        widths=[.9, 1.0, 1.0, .8, .6, .6, 3.2, 1.5, .7], aligns=["l", "l", "c", "c", "c", "c", "l", "l", "c"])

    # ── 2 sectors ──────────────────────────────────────────────
    H1("2 · Sector Analysis")
    H2("Sector Picks — next week (rule-based)")
    sp = []
    for p in ins["sector_picks"][:4]:
        s_ = str(p.get("sector", "—")); out = str(p.get("outlook", "N/A"))
        oc = POS_C if "Bull" in out else NEG_C if "Bear" in out else GOLD_C
        row = sect[sect["Sector"] == s_]
        if not row.empty:
            r0 = row.iloc[0]; m = [f_pct(r0["1W%"]), f_rsi(r0["RSI"]), (f"{r0['Breadth%']:.0f}%", INK, False), f_ivr(r0["IV_Rank"])]
        else: m = [NA] * 4
        sp.append([(s_, sect_color(s_), True), (out, oc, True), *m, (str(p.get("top_pick", "—")), NAVY, True),
                   str(p.get("signal", "—")), str(p.get("reason", "—"))])
    tbl(["Sector", "Outlook", "1W%", "RSI", "Breadth", "HV Rank", "Top pick", "Signal", "Reason"], sp,
        widths=[1.1, .8, .7, .6, .7, .6, .9, 2.6, 2.0], aligns=["l", "c", "c", "c", "c", "c", "c", "l", "l"])
    full(2, 9.4, 3.9)
    S.append(PageBreak())
    H2("Sector Returns, Volume & Beta")
    full(4, 9.0, 3.4)
    side_by_side(10, 11, 4.6, 4.6, 3.4)

    # ── 3 movers ───────────────────────────────────────────────
    H1("3 · Movers")
    full(3, 8.4, 5.3)
    S.append(PageBreak())
    H2("Near 52-Week High  /  Near 52-Week Low")
    c52 = ["Ticker", "Sector", "LTP", "52WH%", "RSI", "MomScore"]
    df_table(df.nlargest(12, "52WH%")[c52], c52, widths=[1.1, 1.3, 1.2, 1, .8, .8])
    c52l = ["Ticker", "Sector", "LTP", "52WL%", "RSI", "MomScore"]
    df_table(df.nsmallest(12, "52WL%")[c52l], c52l, widths=[1.1, 1.3, 1.2, 1, .8, .8])
    S.append(PageBreak())
    H2("Golden Cross Stocks — SMA50 > SMA200, sorted by momentum")
    cg = ["Ticker", "Sector", "LTP", "MomScore", "RSI", "1W%", "1M%", "Beta"]
    df_table(df[df["GoldenX"].fillna(False).astype(bool)].nlargest(12, "MomScore")[cg], cg)
    H2("Expected Move vs Actual 1W")
    full(12, 5.2, 3.3)

    # ── 4 momentum ─────────────────────────────────────────────
    H1("4 · Momentum")
    full(7, 9.0, 3.0)
    H2("Top 20 Momentum Leaders")
    cm = ["Ticker", "Sector", "LTP", "MomScore", "1M%", "3M%", "RSI", "Beta", "Signals"]
    df_table(c.top_mom[cm], cm)
    H2(f"RSI Overbought ≥ 70  ({c.ob_count} tickers)")
    if len(c.ob_tickers):
        co = ["Ticker", "Sector", "LTP", "RSI", "Stoch_K", "1W%", "HV%", "IV_Rank"]
        df_table(c.ob_tickers[co], co)
    else: S.append(Paragraph("No tickers currently overbought.", pstyle(9, MUTED)))
    H2(f"RSI Oversold ≤ 30  ({c.os_count} tickers)")
    if len(c.os_tickers):
        cs = ["Ticker", "Sector", "LTP", "RSI", "Stoch_K", "1W%", "HV%", "SeaAvg%"]
        df_table(c.os_tickers[cs], cs)
    else: S.append(Paragraph("No tickers currently oversold.", pstyle(9, MUTED)))

    # ── 5 options ──────────────────────────────────────────────
    H1(f"5 · Options Analytics  ({c.days_to_expiry} days to expiry · Black-Scholes, HV-based)")
    S.append(Paragraph("No implied-volatility feed is used: 'HV Rank' is where current 20-day historical volatility sits "
                       "within its own 1-year range, and straddle / expected-move figures use HV as the volatility input. "
                       "Treat them as proxies, not market quotes.", pstyle(8, MUTED, italic=True, after=6)))
    H2("Options Candidates (rule-based)")
    oi = []
    for p in ins["options_ideas"][:4]:
        tk = str(p.get("ticker", "—")); dire = str(p.get("direction", "Neutral")); risk = str(p.get("risk", "Med"))
        dc = POS_C if dire == "Bullish" else NEG_C if dire == "Bearish" else GOLD_C
        rc = NEG_C if risk == "High" else GOLD_C if risk == "Med" else POS_C
        row = df[df["Ticker"] == tk]
        if not row.empty:
            r0 = row.iloc[0]; m = [f_ltp(r0["LTP"]), f_ivr(r0["IV_Rank"]), (fv(r0["HV%"]) + "%", INK, False), f_np(1)(r0["Straddle%"])]
        else: m = [NA] * 4
        oi.append([(tk, NAVY, True), (str(p.get("strategy", "—")), PURP, True), (dire, dc, True), (risk, rc, True), *m,
                   str(p.get("rationale", "—"))])
    tbl(["Ticker", "Strategy", "Direction", "Risk", "LTP", "HV Rank", "HV", "Straddle%", "Rationale"], oi,
        widths=[.8, 1.4, .8, .6, .9, .6, .6, .8, 3.1], aligns=["l", "l", "c", "c", "c", "c", "c", "c", "l"])
    full(13, 9.0, 3.6)
    S.append(PageBreak())
    full(14, 9.4, 3.0)
    H2("High HV Rank — premium-selling candidates (top 12)")
    ch_ = ["Ticker", "Sector", "LTP", "IV_Rank", "HV%", "Straddle%", "RSI", "MACD_Bull"]
    df_table(df.dropna(subset=["IV_Rank"]).nlargest(12, "IV_Rank")[ch_], ch_)
    H2("High Straddle Cost — expensive options (top 15)")
    cx = ["Ticker", "Sector", "LTP", "Straddle%", "HV%", "IV_Rank", "ExpMove%", "RSI"]
    df_table(df.dropna(subset=["Straddle%"]).nlargest(15, "Straddle%")[cx], cx)

    # ── 6 seasonality ──────────────────────────────────────────
    H1(f"6 · Seasonality  (next month: {c.next_m_name})")
    full(5, 9.4, 4.4)
    S.append(PageBreak())
    H2(f"Top 15 {c.next_m_name} Picks — by seasonal Sharpe")
    ct = ["Ticker", "Sector", "LTP", "SeaAvg%", "SeaWR%", "SeaSharpe", "SeaYrs"]
    df_table(c.top_sea[ct], ct)
    full(6, 5.2, 3.6)
    S.append(PageBreak())
    H2("Seasonality Notes (rule-based)")
    note_box(ins["sea_reasoning"], f"{c.next_m_name.upper()} SEASONALITY · FROM 10Y MONTHLY HISTORY")

    # ── appendix ───────────────────────────────────────────────
    H1("Appendix · All Tickers  (sorted by momentum score)")
    S.append(Paragraph("Key metrics for every ticker. The CSV export contains all 28 metrics (ATR, Bollinger, Stochastic, SMA "
                       "flags, drawdowns, Sortino, Calmar, Z-score, straddle ₹ and more).", pstyle(8, MUTED, after=6)))
    APP = ["Ticker", "Sector", "LTP", "1D%", "1W%", "1M%", "3M%", "6M%", "1Y%", "RSI", "HV%", "IV_Rank", "MACD_Bull",
           "Beta", "Sharpe", "Signals", "MomScore", "SeaAvg%", "SeaWR%"]
    df_table(df.sort_values("MomScore", ascending=False)[APP], APP, size=6,
             widths=[1.0, 1.15, 1.1, .85, .85, .85, .85, .85, .85, .6, .6, .55, .8, .5, .55, .6, .55, .85, .65])
    S.append(Paragraph("Data: yfinance · Metrics and insights computed locally (rule-based). Informational purposes "
                       "only — not investment advice.", pstyle(7.5, MUTED, italic=True, before=8)))

    # ── render ─────────────────────────────────────────────────
    def decorate(canvas, doc_):
        canvas.saveState(); canvas.setFont("DV", 7.5); canvas.setFillColor(_hx(MUTED))
        canvas.drawString(MARGIN, PAGE_H - 0.42 * inch, f"NSE Intelligence Report  ·  {c.week_str}")
        canvas.drawRightString(PAGE_W - MARGIN, 0.38 * inch,
                               f"For informational purposes only · Not investment advice  ·  Page {doc_.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=(PAGE_W, PAGE_H), leftMargin=MARGIN, rightMargin=MARGIN,
                      topMargin=0.65 * inch, bottomMargin=0.6 * inch,
                      title=f"NSE Market Intelligence — {c.report_dt}", author="NSE Intelligence"
                      ).build(S, onFirstPage=decorate, onLaterPages=decorate)
    return buf.getvalue()
