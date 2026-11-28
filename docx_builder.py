"""Assemble the Word (.docx) report."""
import io, math, re
import numpy as np
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from universe import SECTOR_COLOR


def build_docx(ctx, CH):
    """Returns .docx bytes."""
    week_str = ctx['week_str']
    gen_ts = ctx['gen_ts']
    total = ctx['total']
    sect_agg = ctx['sect_agg']
    df = ctx['df']
    next_m_name = ctx['next_m_name']
    next_m_abbr = ctx['next_m_abbr']
    nifty_ltp = ctx['nifty_ltp']
    nifty_1w = ctx['nifty_1w']
    nifty_1m = ctx['nifty_1m']
    expiry_date = ctx['expiry_date']
    days_to_expiry = ctx['days_to_expiry']
    gainers_1w = ctx['gainers_1w']
    losers_1w = ctx['losers_1w']
    breadth_pct = ctx['breadth_pct']
    avg_1w = ctx['avg_1w']
    avg_1m = ctx['avg_1m']
    best_tk = ctx['best_tk']
    best_val = ctx['best_val']
    worst_tk = ctx['worst_tk']
    worst_val = ctx['worst_val']
    ob_count = ctx['ob_count']
    os_count = ctx['os_count']
    avg_iv_rank = ctx['avg_iv_rank']
    macd_bull_c = ctx['macd_bull_c']
    golden_c = ctx['golden_c']
    avg_hv = ctx['avg_hv']
    top_mom = ctx['top_mom']
    top_sea = ctx['top_sea']
    ob_tickers = ctx['ob_tickers']
    os_tickers = ctx['os_tickers']
    ai_market_summary = ctx['ai_market_summary']
    ai_sea_reasoning = ctx['ai_sea_reasoning']
    ai_sector_picks = ctx['ai_sector_picks']
    ai_options_ideas = ctx['ai_options_ideas']
    ai_risk_alerts = ctx['ai_risk_alerts']
    ai_watchlist = ctx['ai_watchlist']
    OR_MODEL = ctx['OR_MODEL']
    PURP, BLUE = '#7c3aed', '#2563eb'
    NAVY, INK, MUTED = "0B2545", "1F2937", "64748B"
    POS_C, NEG_C, GOLD_C = "1E8E5A", "C0392B", "B7791F"
    PAGE_W = 11.69; MARGIN = 0.6; CONTENT_W = PAGE_W - 2*MARGIN   # inches (A4 landscape)

    doc = Document()
    sec0 = doc.sections[0]
    sec0.orientation = WD_ORIENT.LANDSCAPE
    sec0.page_width, sec0.page_height = Inches(PAGE_W), Inches(8.27)
    sec0.left_margin = sec0.right_margin = Inches(MARGIN)
    sec0.top_margin = Inches(0.7); sec0.bottom_margin = Inches(0.65)

    def _strip_theme_fonts(style):
        rf = style.element.rPr.rFonts
        for a in ("w:asciiTheme","w:hAnsiTheme","w:eastAsiaTheme","w:cstheme"):
            if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]

    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st.paragraph_format.space_after = Pt(4)
    for name, sz, col, before, after in [("Title",30,NAVY,0,4),("Heading 1",20,NAVY,0,6),("Heading 2",13,"1F3A5F",10,4)]:
        s = doc.styles[name]; s.font.name = "Calibri"; s.font.size = Pt(sz); s.font.bold = True
        s.font.color.rgb = RGBColor.from_string(col); _strip_theme_fonts(s)
        s.paragraph_format.space_before = Pt(before); s.paragraph_format.space_after = Pt(after)
        s.paragraph_format.keep_with_next = True

    def _hex(c): return RGBColor.from_string(c.lstrip("#").upper())

    def para(text="", size=10, bold=False, italic=False, color=INK, align=None, after=4, before=0):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(after); p.paragraph_format.space_before = Pt(before)
        if align: p.alignment = align
        if text:
            r = p.add_run(text); r.font.size = Pt(size); r.bold = bold; r.italic = italic
            r.font.color.rgb = _hex(color)
        return p

    def H1(text, new_page=True):
        h = doc.add_heading(text, level=1)
        h.paragraph_format.page_break_before = new_page
        # thin accent rule under heading
        pPr = h._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
        for k, v in (("val","single"),("sz","8"),("space","2"),("color","00C872")): b.set(qn(f"w:{k}"), v)
        bd.append(b); pPr.append(bd)
        return h

    def H2(text): return doc.add_heading(text, level=2)

    def _before(parent, el, tags):
        for t in tags:
            found = parent.find(qn(t))
            if found is not None:
                found.addprevious(el); return
        parent.append(el)

    def shade(cell, hexfill):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexfill)
        tcPr.append(shd)

    def table_look(t, borders=True, color="D0D7DE", mar=(25, 60)):
        t.autofit = False
        tblPr = t._tbl.tblPr
        if borders:
            b = OxmlElement("w:tblBorders")
            for e in ("top","left","bottom","right","insideH","insideV"):
                x = OxmlElement(f"w:{e}")
                for k, v in (("val","single"),("sz","4"),("space","0"),("color",color)): x.set(qn(f"w:{k}"), v)
                b.append(x)
            _before(tblPr, b, ["w:shd","w:tblLayout","w:tblCellMar","w:tblLook"])
        m = OxmlElement("w:tblCellMar")
        for side, w in (("top",mar[0]),("left",mar[1]),("bottom",mar[0]),("right",mar[1])):
            x = OxmlElement(f"w:{side}"); x.set(qn("w:w"), str(w)); x.set(qn("w:type"), "dxa"); m.append(x)
        _before(tblPr, m, ["w:tblLook"])

    def set_widths(t, widths):
        for i, w in enumerate(widths):
            t.columns[i].width = Inches(w)
            for row in t.rows: row.cells[i].width = Inches(w)

    def write_cell(cell, text, size=8, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.LEFT):
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
        p.alignment = align
        r = p.add_run(str(text)); r.font.size = Pt(size); r.bold = bold; r.font.color.rgb = _hex(color)

    def header_row(row):
        trPr = row._tr.get_or_add_trPr()
        for tag in ("w:cantSplit", "w:tblHeader"):
            trPr.append(OxmlElement(tag))

    def add_table(headers, rows, widths=None, size=8, hdr_fill="1F3A5F", zebra=True, aligns=None):
        """rows: list of lists; each cell is str or (str, color_hex, bold)."""
        n = len(headers)
        if widths is None: widths = [CONTENT_W / n] * n
        else:
            k = CONTENT_W / sum(widths); widths = [w*k for w in widths]
        t = doc.add_table(rows=1, cols=n); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_look(t)
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]; shade(c, hdr_fill)
            write_cell(c, h, size=size, bold=True, color="FFFFFF",
                       align=WD_ALIGN_PARAGRAPH.LEFT if (aligns and aligns[i] == "l") else WD_ALIGN_PARAGRAPH.CENTER)
        header_row(t.rows[0])
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            trPr = t.rows[-1]._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:cantSplit"))
            for i, v in enumerate(row):
                txt, col, bld = (v if isinstance(v, tuple) else (v, INK, False))
                if zebra and ri % 2 == 1: shade(cells[i], "F5F8FB")
                write_cell(cells[i], txt, size=size, bold=bld, color=col,
                           align=WD_ALIGN_PARAGRAPH.LEFT if (aligns and aligns[i] == "l") else WD_ALIGN_PARAGRAPH.CENTER)
        set_widths(t, widths)
        para("", after=6)
        return t

    def images_row(bufs, widths):
        t = doc.add_table(rows=1, cols=len(bufs)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_look(t, borders=False, mar=(0, 40)); set_widths(t, [CONTENT_W/len(bufs)]*len(bufs))
        for cell, buf, w in zip(t.rows[0].cells, bufs, widths):
            p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            if buf is not None: p.add_run().add_picture(io.BytesIO(buf), width=Inches(w))
        para("", after=4)

    def full_image(buf, w=CONTENT_W - 0.2):
        if buf is None: return
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(6)
        p.add_run().add_picture(io.BytesIO(buf), width=Inches(w))

    def clean_ai(text):
        text = re.sub(r"\*\*|__|`", "", str(text))
        text = re.sub(r"^\s*#{1,6}\s*", "", text, flags=re.M)
        return [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]

    def ai_box(text, label="AI ANALYST"):
        t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_look(t, color="C9B6E8", mar=(90, 140)); set_widths(t, [CONTENT_W])
        c = t.rows[0].cells[0]; shade(c, "F5F0FC")
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(4)
        r = p.add_run(f"⬡ {label}"); r.font.size = Pt(8); r.bold = True; r.font.color.rgb = _hex("7C3AED")
        for blk in clean_ai(text):
            q = c.add_paragraph(); q.paragraph_format.space_after = Pt(6)
            rr = q.add_run(blk); rr.font.size = Pt(10); rr.font.color.rgb = _hex(INK)
        para("", after=6)

    def kpi_grid(items, ncols=5):
        nrows = math.ceil(len(items)/ncols)
        t = doc.add_table(rows=nrows, cols=ncols); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_look(t, color="D0D7DE", mar=(70, 100)); set_widths(t, [CONTENT_W/ncols]*ncols)
        for idx, (lbl, val, sub, col) in enumerate(items):
            c = t.rows[idx//ncols].cells[idx % ncols]; shade(c, "F8FAFC")
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            r = p.add_run(lbl.upper()); r.font.size = Pt(7.5); r.bold = True; r.font.color.rgb = _hex(MUTED)
            p2 = c.add_paragraph(); p2.paragraph_format.space_after = Pt(0)
            r = p2.add_run(str(val)); r.font.size = Pt(20); r.bold = True; r.font.color.rgb = _hex(col)
            p3 = c.add_paragraph(); p3.paragraph_format.space_after = Pt(0)
            r = p3.add_run(sub); r.font.size = Pt(7.5); r.font.color.rgb = _hex(MUTED)
        para("", after=6)

    def add_field(par, code):
        for kind in ("begin", None, "end"):
            r = par.add_run(); r.font.size = Pt(8); r.font.color.rgb = _hex(MUTED)
            if kind:
                f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind); r._r.append(f)
            else:
                it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = code; r._r.append(it)

    # header / footer
    hp = sec0.header.paragraphs[0]
    hr = hp.add_run(f"NSE Intelligence Report v5.1  ·  {week_str}"); hr.font.size = Pt(8); hr.font.color.rgb = _hex(MUTED)
    fp = sec0.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fr = fp.add_run("For informational purposes only · Not investment advice  ·  Page ")
    fr.font.size = Pt(8); fr.font.color.rgb = _hex(MUTED)
    add_field(fp, "PAGE")

    # ── cell formatting ─────────────────────────────────────────────
    def isn(v): return v is None or (isinstance(v, float) and np.isnan(v)) or (v is pd.NA)
    NA = ("—", "9CA3AF", False)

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

    KIND = {"LTP":f_ltp,"1D%":f_pct,"1W%":f_pct,"1M%":f_pct,"3M%":f_pct,"6M%":f_pct,"1Y%":f_pct,
            "52WH%":f_pct,"52WL%":f_pct,"CurDD%":f_pct,"MaxDD%":f_pct,"SeaAvg%":f_pct,
            "RSI":f_rsi,"HV%":f_n(1),"IV_Rank":f_ivr,"BB%":f_np(1),"Stoch_K":f_n(0),
            "MACD_Bull":f_macd,"GoldenX":f_gx,"VolRatio":f_vol,"Beta":f_n(2),"Sharpe":f_n(2),
            "Sortino":f_n(2),"ZScore":f_n(2),"Straddle":f_strd,"Straddle%":f_np(1),"ExpMove%":f_em,
            "Signals":f_sig,"MomScore":f_mom,"SeaWR%":f_np(1),"SeaSharpe":f_n(3),"SeaYrs":f_int}
    LABEL = {"IV_Rank":"HV Rank","MomScore":"Mom","Stoch_K":"Stoch","MACD_Bull":"MACD","GoldenX":"GX/DX",
             "SeaAvg%":f"{next_m_abbr} Avg%","SeaWR%":"Win%","SeaSharpe":"Sea Sharpe","SeaYrs":"Yrs",
             "VolRatio":"Vol Ratio","ExpMove%":"Exp Move","Straddle%":"Straddle%","Signals":"Signals"}

    def df_rows(d, cols):
        rows = []
        for _, r in d.reset_index(drop=True).iterrows():
            row = []
            for c in cols:
                if c == "Ticker":  row.append((r["Ticker"], NAVY, True))
                elif c == "Sector":
                    row.append((r["Sector"], "#" + SECTOR_COLOR.get(r["Sector"], "#475569").lstrip("#"), False))
                else: row.append(KIND[c](r[c]) if c in KIND else (f"{r[c]:.2f}", INK, False))
            rows.append(row)
        return rows

    def df_table(d, cols, widths=None, size=8):
        aligns = ["l" if c in ("Ticker","Sector") else "c" for c in cols]
        add_table([LABEL.get(c, c) for c in cols], df_rows(d, cols), widths=widths, size=size, aligns=aligns)

    def fv(x, fmt="{:.1f}", dash="—"):
        try:
            return dash if isn(x) else fmt.format(float(x))
        except Exception:
            return dash

    # ══════════ COVER / TITLE BLOCK ══════════
    tp = doc.add_paragraph(style="Title"); tp.add_run("NSE MARKET INTELLIGENCE REPORT")
    para(f"{week_str}  ·  Generated {gen_ts}  ·  F&O universe: {total} tickers · {len(sect_agg)} sectors · 28 metrics per ticker",
         size=10, color=MUTED, after=2)
    para(f"Nifty 50: {nifty_ltp:,.0f}  ({nifty_1w:+.2f}% 1W · {nifty_1m:+.2f}% 1M)   |   "
         f"Next monthly expiry: {expiry_date.strftime('%d %b %Y')} ({days_to_expiry} days)   |   "
         f"Seasonality month: {next_m_name}", size=10, bold=True, color=INK, after=10)

    H2("Market Snapshot")
    sg = lambda v: POS_C if v >= 0 else NEG_C
    kpi_grid([
        ("Universe", total, "F&O tickers", INK),
        ("1W Gainers", gainers_1w, f"{breadth_pct:.1f}% of universe", POS_C),
        ("1W Losers", losers_1w, f"{losers_1w/total*100:.1f}% of universe", NEG_C),
        ("Avg 1W Return", f"{avg_1w:+.2f}%", "equal-weight", sg(avg_1w)),
        ("Avg 1M Return", f"{avg_1m:+.2f}%", "equal-weight", sg(avg_1m)),
        ("Best 1W", best_tk, f"{best_val:+.2f}%", POS_C),
        ("Worst 1W", worst_tk, f"{worst_val:+.2f}%", NEG_C),
        ("RSI Overbought", ob_count, "RSI ≥ 70", NEG_C),
        ("RSI Oversold", os_count, "RSI ≤ 30", POS_C),
        ("Avg HV Rank", f"{avg_iv_rank:.1f}", "0 = calm vs 1Y · 100 = peak", "0E7490"),
        ("MACD Bullish", macd_bull_c, f"of {total} tickers", PURP),
        ("Golden Cross", golden_c, "SMA50 > SMA200", GOLD_C),
        ("Nifty 50 · 1W", f"{nifty_1w:+.2f}%", f"{nifty_ltp:,.0f} pts", sg(nifty_1w)),
        ("Monthly expiry", f"{days_to_expiry}d", expiry_date.strftime("%d %b %Y"), GOLD_C),
        ("Avg HV 20D", f"{avg_hv:.1f}%", "annualised universe avg", BLUE),
    ])

    H2("AI Market Commentary")
    ai_box(ai_market_summary, f"AI ANALYST · {OR_MODEL}")

    # ══════════ 2. OVERVIEW CHARTS + RISK / WATCHLIST ══════════
    H1("1 · Market Overview")
    t_imgs = doc.add_table(rows=1, cols=2); t_imgs.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_look(t_imgs, borders=False, mar=(0, 40)); set_widths(t_imgs, [CONTENT_W/2]*2)
    c_l, c_r = t_imgs.rows[0].cells
    pl = c_l.paragraphs[0]; pl.alignment = WD_ALIGN_PARAGRAPH.CENTER; pl.add_run().add_picture(io.BytesIO(CH[1]), width=Inches(4.5))
    pr = c_r.paragraphs[0]; pr.alignment = WD_ALIGN_PARAGRAPH.CENTER; pr.add_run().add_picture(io.BytesIO(CH[9]), width=Inches(3.3))
    pr2 = c_r.add_paragraph(); pr2.alignment = WD_ALIGN_PARAGRAPH.CENTER; pr2.add_run().add_picture(io.BytesIO(CH[8]), width=Inches(4.3))
    para("", after=4)

    H2("Sector Overview")
    sec_rows = []
    for _, r in sect_agg.iterrows():
        br = round(r["Breadth%"])
        sec_rows.append([(r["Sector"], "#" + SECTOR_COLOR.get(r["Sector"], "#475569").lstrip("#"), True),
                         str(int(r["Count"])), f_pct(r["1D%"]), f_pct(r["1W%"]), f_pct(r["1M%"]),
                         f_pct(r["3M%"]), f_pct(r["6M%"]), f_rsi(r["RSI"]), (fv(r["HV%"]) + "%", INK, False),
                         f_ivr(r["IV_Rank"]), (fv(r["Beta"], "{:.2f}"), INK, False), (fv(r["Sharpe"], "{:.2f}"), INK, False),
                         (f"{br}%", POS_C if br >= 60 else GOLD_C if br >= 40 else NEG_C, True)])
    add_table(["Sector","#","1D%","1W%","1M%","3M%","6M%","RSI","HV%","HV Rank","Beta","Sharpe","Breadth"],
              sec_rows, widths=[1.8,.5,.9,.9,.9,.9,.9,.7,.8,.7,.7,.8,.9], aligns=["l"]+["c"]*12)

    H2("AI Risk Alerts")
    rk = []
    for r in ai_risk_alerts[:4]:
        sev = str(r.get("sev", "MED")).upper()
        sc = NEG_C if sev == "HIGH" else GOLD_C if sev == "MED" else POS_C
        rk.append([(sev, sc, True), (str(r.get("title","Risk")), INK, True), str(r.get("detail","—")), str(r.get("category","—"))])
    add_table(["Severity","Risk","Detail","Category"], rk, widths=[.8,2.4,5.6,1.2], aligns=["c","l","l","c"], size=8.5)

    H2("AI Weekly Watchlist")
    wl = []
    for w in ai_watchlist[:6]:
        tk = str(w.get("ticker","—")); row = df[df["Ticker"] == tk]
        if not row.empty:
            r0 = row.iloc[0]; ltp, r1w_, rsi_, mom_ = f_ltp(r0["LTP"]), f_pct(r0["1W%"]), f_rsi(r0["RSI"]), f_mom(r0["MomScore"])
        else: ltp = r1w_ = rsi_ = mom_ = NA
        sc = "#" + SECTOR_COLOR.get(str(w.get("sector")), "#475569").lstrip("#")
        wl.append([(tk, NAVY, True), (str(w.get("sector","—")), sc, False), ltp, r1w_, rsi_, mom_,
                   str(w.get("thesis","—")), str(w.get("catalyst","—")), str(w.get("timeframe","—"))])
    add_table(["Ticker","Sector","LTP","1W%","RSI","Mom","Thesis","Catalyst","Horizon"], wl,
              widths=[.9,1.0,1.0,.8,.6,.6,3.2,1.5,.7], aligns=["l","l","c","c","c","c","l","l","c"])

    # ══════════ 3. SECTORS ══════════
    H1("2 · Sector Analysis")
    H2("AI Sector Picks — next week")
    sp = []
    for p in ai_sector_picks[:4]:
        s_ = str(p.get("sector","—")); out = str(p.get("outlook","N/A"))
        oc = POS_C if "Bull" in out else NEG_C if "Bear" in out else GOLD_C
        row = sect_agg[sect_agg["Sector"] == s_]
        if not row.empty:
            r0 = row.iloc[0]; m = [f_pct(r0["1W%"]), f_rsi(r0["RSI"]), (f"{r0['Breadth%']:.0f}%", INK, False), f_ivr(r0["IV_Rank"])]
        else: m = [NA]*4
        sp.append([(s_, "#" + SECTOR_COLOR.get(s_, "#475569").lstrip("#"), True), (out, oc, True), *m,
                   (str(p.get("top_pick","—")), NAVY, True), str(p.get("signal","—")), str(p.get("reason","—"))])
    add_table(["Sector","Outlook","1W%","RSI","Breadth","HV Rank","Top pick","Signal","Reason"], sp,
              widths=[1.1,.8,.7,.6,.7,.6,.9,2.6,2.0], aligns=["l","c","c","c","c","c","c","l","l"])
    full_image(CH[2], 9.4)
    H2("Sector Returns, Volume & Beta")
    full_image(CH[4], 9.6)
    images_row([CH[10], CH[11]], [4.85, 4.85])

    # ══════════ 4. MOVERS ══════════
    H1("3 · Movers")
    full_image(CH[3], 8.6)
    H2("Near 52-Week High  /  Near 52-Week Low")
    df_table(df.nlargest(12, "52WH%")[["Ticker","Sector","LTP","52WH%","RSI","MomScore"]],
             ["Ticker","Sector","LTP","52WH%","RSI","MomScore"], widths=[1.1,1.3,1.2,1,.8,.8])
    df_table(df.nsmallest(12, "52WL%")[["Ticker","Sector","LTP","52WL%","RSI","MomScore"]],
             ["Ticker","Sector","LTP","52WL%","RSI","MomScore"], widths=[1.1,1.3,1.2,1,.8,.8])
    H2("Golden Cross Stocks — SMA50 > SMA200, sorted by momentum")
    gdf = df[df["GoldenX"] == True].nlargest(12, "MomScore")
    df_table(gdf[["Ticker","Sector","LTP","MomScore","RSI","1W%","1M%","Beta"]],
             ["Ticker","Sector","LTP","MomScore","RSI","1W%","1M%","Beta"])
    H2("Expected Move vs Actual 1W")
    images_row([CH[12]], [5.8])

    # ══════════ 5. MOMENTUM ══════════
    H1("4 · Momentum")
    full_image(CH[7], 9.4)
    H2("Top 20 Momentum Leaders")
    df_table(top_mom[["Ticker","Sector","LTP","MomScore","1M%","3M%","RSI","Beta","Signals"]],
             ["Ticker","Sector","LTP","MomScore","1M%","3M%","RSI","Beta","Signals"])
    H2(f"RSI Overbought ≥ 70  ({ob_count} tickers)")
    if len(ob_tickers):
        df_table(ob_tickers[["Ticker","Sector","LTP","RSI","Stoch_K","1W%","HV%","IV_Rank"]],
                 ["Ticker","Sector","LTP","RSI","Stoch_K","1W%","HV%","IV_Rank"])
    else: para("No tickers currently overbought.", color=MUTED)
    H2(f"RSI Oversold ≤ 30  ({os_count} tickers)")
    if len(os_tickers):
        df_table(os_tickers[["Ticker","Sector","LTP","RSI","Stoch_K","1W%","HV%","SeaAvg%"]],
                 ["Ticker","Sector","LTP","RSI","Stoch_K","1W%","HV%","SeaAvg%"])
    else: para("No tickers currently oversold.", color=MUTED)

    # ══════════ 6. OPTIONS ══════════
    H1(f"5 · Options Analytics  ({days_to_expiry} days to expiry · Black-Scholes, HV-based)")
    para("No implied-volatility feed is used: 'HV Rank' is where current 20-day historical volatility sits within its own "
         "1-year range, and straddle / expected-move figures use HV as the volatility input. Treat them as proxies, not market quotes.",
         size=8.5, italic=True, color=MUTED, after=6)
    H2("AI Options Trade Ideas")
    oi = []
    for p in ai_options_ideas[:4]:
        tk = str(p.get("ticker","—")); dire = str(p.get("direction","Neutral")); risk = str(p.get("risk","Med"))
        dc = POS_C if dire == "Bullish" else NEG_C if dire == "Bearish" else GOLD_C
        rc = NEG_C if risk == "High" else GOLD_C if risk == "Med" else POS_C
        row = df[df["Ticker"] == tk]
        if not row.empty:
            r0 = row.iloc[0]; m = [f_ltp(r0["LTP"]), f_ivr(r0["IV_Rank"]), (fv(r0["HV%"]) + "%", INK, False), f_np(1)(r0["Straddle%"])]
        else: m = [NA]*4
        oi.append([(tk, NAVY, True), (str(p.get("strategy","—")), PURP, True), (dire, dc, True), (risk, rc, True), *m,
                   str(p.get("rationale","—"))])
    add_table(["Ticker","Strategy","Direction","Risk","LTP","HV Rank","HV","Straddle%","Rationale"], oi,
              widths=[.8,1.4,.8,.6,.9,.6,.6,.8,3.1], aligns=["l","l","c","c","c","c","c","c","l"])
    full_image(CH[13], 9.4)
    full_image(CH[14], 9.4)
    H2("High HV Rank — premium-selling candidates (top 15)")
    df_table(df.dropna(subset=["IV_Rank"]).nlargest(15, "IV_Rank")[["Ticker","Sector","LTP","IV_Rank","HV%","Straddle%","RSI","MACD_Bull"]],
             ["Ticker","Sector","LTP","IV_Rank","HV%","Straddle%","RSI","MACD_Bull"])
    H2("High Straddle Cost — expensive options (top 15)")
    df_table(df.dropna(subset=["Straddle%"]).nlargest(15, "Straddle%")[["Ticker","Sector","LTP","Straddle%","HV%","IV_Rank","ExpMove%","RSI"]],
             ["Ticker","Sector","LTP","Straddle%","HV%","IV_Rank","ExpMove%","RSI"])

    # ══════════ 7. SEASONALITY ══════════
    H1(f"6 · Seasonality  (next month: {next_m_name})")
    if CH[5] is not None: full_image(CH[5], 9.4)
    H2(f"Top 15 {next_m_name} Picks — by seasonal Sharpe")
    df_table(top_sea[["Ticker","Sector","LTP","SeaAvg%","SeaWR%","SeaSharpe","SeaYrs"]],
             ["Ticker","Sector","LTP","SeaAvg%","SeaWR%","SeaSharpe","SeaYrs"])
    images_row([CH[6]], [5.8])
    H2("AI Seasonality Analysis")
    ai_box(ai_sea_reasoning, f"AI ANALYST · {next_m_name.upper()} DEEP-DIVE")

    # ══════════ 8. APPENDIX ══════════
    H1("Appendix · All Tickers  (sorted by momentum score)")
    para("Key metrics for every ticker. The CSV export contains all 28 metrics (ATR, Bollinger, Stochastic, SMA flags, drawdowns, "
         "Sortino, Calmar, Z-score, straddle ₹ and more).", size=9, color=MUTED, after=6)
    APP = ["Ticker","Sector","LTP","1D%","1W%","1M%","3M%","6M%","1Y%","RSI","HV%","IV_Rank","MACD_Bull",
           "Beta","Sharpe","Signals","MomScore","SeaAvg%","SeaWR%"]
    df_table(df.sort_values("MomScore", ascending=False)[APP], APP,
             widths=[1.0,1.15,1.1,.85,.85,.85,.85,.85,.85,.6,.6,.55,.8,.5,.55,.6,.55,.85,.65], size=6.8)

    para("Data: yfinance · Metrics computed locally · AI commentary by OpenRouter. Informational purposes only — not investment advice.",
         size=8, italic=True, color=MUTED, before=8)

    buf_out = io.BytesIO()
    doc.save(buf_out)

    return buf_out.getvalue()
