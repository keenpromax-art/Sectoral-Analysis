"""14 matplotlib charts rendered to PNG bytes."""
import io
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from universe import SECTOR_COLOR


def build_charts(ctx):
    """Returns {1..14: PNG bytes or None}."""
    df = ctx['df']
    sect_agg = ctx['sect_agg']
    pivot = ctx['pivot']
    next_m_name = ctx['next_m_name']
    gainers_1w = ctx['gainers_1w']
    losers_1w = ctx['losers_1w']
    flat_1w = ctx['flat_1w']
    breadth_pct = ctx['breadth_pct']
    ob_count = ctx['ob_count']
    os_count = ctx['os_count']
    plt.rcParams.update({"font.size":8.5,"axes.titlesize":10,"axes.titleweight":"bold",
                         "axes.edgecolor":"#9aa5b1","axes.labelcolor":"#334155",
                         "xtick.color":"#334155","ytick.color":"#334155",
                         "figure.facecolor":"white","axes.facecolor":"white"})
    GREEN, RED, GOLD, BLUE, PURP = "#1e8e5a", "#c0392b", "#e0a100", "#2563eb", "#7c3aed"
    RDG = LinearSegmentedColormap.from_list("rdg", [RED, "#f5f5f5", GREEN])

    def to_png(fig, dpi=170):
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor="white")
        plt.close(fig); return buf.getvalue()

    def clean(ax):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(alpha=.25, lw=.5)

    def heat_png(mat, rows, cols, vmax, title, figsize):
        fig, ax = plt.subplots(figsize=figsize)
        mat = np.array(mat, dtype=float)
        im = ax.imshow(np.ma.masked_invalid(mat), cmap=RDG, norm=TwoSlopeNorm(0, -vmax, vmax), aspect="auto")
        ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols); ax.xaxis.tick_top()
        ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=8)
        for i in range(len(rows)):
            for j in range(len(cols)):
                if not np.isnan(mat[i, j]):
                    ax.text(j, i, f"{mat[i,j]:+.1f}%", ha="center", va="center", fontsize=7.2, color="#1f2937")
        ax.set_title(title, loc="left", pad=22)
        for s in ax.spines.values(): s.set_visible(False)
        fig.colorbar(im, ax=ax, fraction=.03, pad=.02)
        return to_png(fig)

    def sector_scatter(d, x, y, size, xl, yl, title, hline=None, vline=None, figsize=(10.5, 4.6)):
        fig, ax = plt.subplots(figsize=figsize)
        for sec, g in d.groupby("Sector"):
            ax.scatter(g[x], g[y], s=g[size].fillna(12), c=SECTOR_COLOR.get(sec, "#475569"),
                       alpha=.75, edgecolors="white", linewidths=.5, label=sec)
        if hline is not None: ax.axhline(hline, ls=":", c="#64748b", lw=1)
        if vline is not None: ax.axvline(vline, ls=":", c="#64748b", lw=1)
        ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(title, loc="left"); clean(ax)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.14), ncol=7, fontsize=6.8,
                  frameon=False, markerscale=.5)
        return to_png(fig)

    CH = {}

    # C1 — sector heatmap
    h_d = sect_agg.set_index("Sector")[["1D%","1W%","1M%","3M%","6M%"]].sort_values("1W%", ascending=False)
    CH[1] = heat_png(h_d.values, h_d.index.tolist(), ["1D","1W","1M","3M","6M"], 12,
                     "Sector Return Heatmap", (5.6, 6.2))

    # C2 — rotation quadrant
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    xm = max(abs(sect_agg["1W%"].max()), abs(sect_agg["1W%"].min()), 1)*1.3
    ym = max(abs(sect_agg["1M%"].max()), abs(sect_agg["1M%"].min()), 1)*1.3
    for x0,y0,w,h,c in [(0,0,xm,ym,"#1e8e5a"),(-xm,-ym,xm,ym,"#c0392b"),(0,-ym,xm,ym,"#e0a100"),(-xm,0,xm,ym,"#2563eb")]:
        ax.add_patch(plt.Rectangle((x0,y0), w, h, color=c, alpha=.05, lw=0))
    for lbl,(fx,fy) in {"LEADING":(.98,.95),"LAGGING":(.02,.05),"IMPROVING":(.98,.05),"WEAKENING":(.02,.95)}.items():
        ax.text(fx, fy, lbl, transform=ax.transAxes, ha="right" if fx > .5 else "left",
                va="top" if fy > .5 else "bottom", fontsize=8, color="#94a3b8", fontweight="bold")
    ax.scatter(sect_agg["1W%"], sect_agg["1M%"],
               s=(sect_agg["Count"]*7+40).clip(50, 260),
               c=[SECTOR_COLOR.get(s,"#475569") for s in sect_agg["Sector"]],
               edgecolors="white", linewidths=1, alpha=.9)
    for _, r in sect_agg.iterrows():
        ax.annotate(r["Sector"], (r["1W%"], r["1M%"]), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=7.5, color="#334155")
    ax.axhline(0, ls=":", c="#64748b", lw=1); ax.axvline(0, ls=":", c="#64748b", lw=1)
    ax.set_xlim(-xm, xm); ax.set_ylim(-ym, ym)
    ax.set_xlabel("1W %"); ax.set_ylabel("1M %"); ax.set_title("Sector Rotation Quadrant (1W vs 1M)", loc="left")
    CH[2] = to_png(fig)

    # C3 — top / bottom 15 movers
    tb = pd.concat([df.nlargest(15,"1W%"), df.nsmallest(15,"1W%")]).drop_duplicates(subset="Ticker").sort_values("1W%")
    fig, ax = plt.subplots(figsize=(10.5, 6.6))
    ax.barh(tb["Ticker"], tb["1W%"], color=[GREEN if v >= 0 else RED for v in tb["1W%"]])
    for i, v in enumerate(tb["1W%"]):
        ax.text(v, i, f" {v:+.2f}%", va="center", ha="left" if v >= 0 else "right", fontsize=7)
    ax.axvline(0, c="#64748b", lw=.8); ax.set_title("Top 15 / Bottom 15 Weekly Movers (1W return)", loc="left")
    ax.tick_params(axis="y", labelsize=7.5); clean(ax); ax.grid(axis="y", alpha=0)
    CH[3] = to_png(fig)

    # C4 — sector grouped bars
    sa_s = sect_agg.sort_values("1M%", ascending=False)
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    bw = .2; xs = np.arange(len(sa_s))
    for k, (col, color, nm) in enumerate([("1D%","#3b82f6","1D"),("1W%",GOLD,"1W"),("1M%",GREEN,"1M"),("3M%","#f97316","3M")]):
        ax.bar(xs + (k-1.5)*bw, sa_s[col], bw, color=color, label=nm)
    ax.axhline(0, c="#64748b", lw=.8); ax.set_xticks(xs); ax.set_xticklabels(sa_s["Sector"], rotation=35, ha="right")
    ax.set_ylabel("%"); ax.set_title("Sector Returns (1D · 1W · 1M · 3M)", loc="left"); ax.legend(ncol=4, frameon=False)
    clean(ax)
    CH[4] = to_png(fig)

    # C5 — 12-month sector seasonality heatmap
    if not pivot.empty:
        CH[5] = heat_png(pivot.values, pivot.index.tolist(), pivot.columns.tolist(), 8,
                         "12-Month Sector Seasonality — avg monthly return, 10Y history", (10.5, 5.6))
    else:
        CH[5] = None

    # C6 — next-month seasonality scatter
    df_s6 = df.dropna(subset=["SeaAvg%","SeaWR%"]).copy()
    df_s6["bub"] = df_s6["SeaSharpe"].abs().clip(0.01, 4)*28 + 10
    CH[6] = sector_scatter(df_s6, "SeaWR%", "SeaAvg%", "bub", "Win rate (%)",
                           f"Avg {next_m_name} return (%)",
                           f"{next_m_name} Seasonality — win rate vs avg return (bubble = Sharpe)",
                           hline=0, vline=50, figsize=(5.8, 4.9))

    # C7 — momentum vs HV
    df_m7 = df.dropna(subset=["MomScore","HV%","Beta"]).copy()
    df_m7["bub2"] = df_m7["Beta"].abs().clip(0.1, 3)*22 + 8
    CH[7] = sector_scatter(df_m7, "HV%", "MomScore", "bub2", "Historical volatility 20d (%)",
                           "Momentum score (0–100)", "Momentum vs Volatility (bubble = beta)")

    # C8 — RSI histogram
    r8 = df["RSI"].dropna()
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    _, bins, patches = ax.hist(r8, bins=30, edgecolor="white", linewidth=.4)
    for b, p in zip(bins[:-1], patches):
        p.set_facecolor(RED if b >= 70 else GREEN if b <= 30 else GOLD if b >= 55 else "#94a3b8")
    ax.axvline(30, ls=":", c=GREEN); ax.axvline(70, ls=":", c=RED)
    ax.set_xlabel("RSI"); ax.set_ylabel("Count")
    ax.set_title(f"RSI Distribution — OB {ob_count} · OS {os_count}", loc="left"); clean(ax)
    CH[8] = to_png(fig)

    # C9 — breadth donut
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    ax.pie([gainers_1w, losers_1w, flat_1w], labels=["Gainers","Losers","Flat"],
           colors=[GREEN, RED, "#cbd5e1"], startangle=90, counterclock=False,
           autopct=lambda p: f"{p:.0f}%" if p > 2 else "", pctdistance=.82,
           wedgeprops=dict(width=.36, edgecolor="white"), textprops=dict(fontsize=8))
    ax.text(0, 0, f"{breadth_pct}%\nbreadth", ha="center", va="center", fontsize=11, fontweight="bold", color=GREEN)
    ax.set_title("1W Market Breadth", loc="left")
    CH[9] = to_png(fig)

    # C10 — volume ratio by sector
    df_v = df.dropna(subset=["VolRatio"])
    vs_ = df_v.groupby("Sector")["VolRatio"].mean().round(2).reset_index().sort_values("VolRatio")
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    ax.barh(vs_["Sector"], vs_["VolRatio"], color=[GREEN if v >= 1.5 else GOLD if v >= 1 else RED for v in vs_["VolRatio"]])
    for i, v in enumerate(vs_["VolRatio"]): ax.text(v, i, f" {v:.2f}x", va="center", fontsize=7)
    ax.axvline(1, ls=":", c="#64748b"); ax.set_title("Sector Volume Ratio (vs 20D avg)", loc="left"); clean(ax)
    CH[10] = to_png(fig)

    # C11 — beta box plot by sector
    df_b = df.dropna(subset=["Beta"])
    secs_b = sorted(df_b["Sector"].unique())
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    bp = ax.boxplot([df_b.loc[df_b["Sector"] == s, "Beta"] for s in secs_b], patch_artist=True,
                    medianprops=dict(color="#111827"), flierprops=dict(markersize=2.5))
    for patch, s in zip(bp["boxes"], secs_b):
        patch.set_facecolor(SECTOR_COLOR.get(s, "#475569")); patch.set_alpha(.7)
    ax.set_xticks(range(1, len(secs_b)+1)); ax.set_xticklabels(secs_b, rotation=55, ha="right", fontsize=7)
    ax.axhline(1, ls=":", c="#64748b"); ax.set_ylabel("Beta")
    ax.set_title("Beta Distribution by Sector (vs Nifty 50)", loc="left"); clean(ax)
    CH[11] = to_png(fig)

    # C12 — expected move vs actual 1W
    df_e = df.dropna(subset=["ExpMove%","1W%"]).copy()
    fig, ax = plt.subplots(figsize=(5.8, 4.6))
    ax.scatter(df_e["ExpMove%"], df_e["1W%"], s=14, alpha=.75,
               c=[GREEN if v >= 0 else RED for v in df_e["1W%"]], edgecolors="none")
    xs_ = np.linspace(0, df_e["ExpMove%"].max(), 20)
    ax.plot(xs_, xs_, ls=":", c="#64748b", lw=1, label="+1σ"); ax.plot(xs_, -xs_, ls=":", c="#64748b", lw=1, label="−1σ")
    ax.axhline(0, ls=":", c="#cbd5e1"); ax.set_xlabel("Expected move % (to expiry)"); ax.set_ylabel("Actual 1W return %")
    ax.set_title("Expected Move vs Actual 1W (HV-based ±1σ)", loc="left"); ax.legend(frameon=False); clean(ax)
    CH[12] = to_png(fig)

    # C13 — HV rank vs HV
    df_iv = df.dropna(subset=["IV_Rank","HV%","Straddle%"]).copy()
    df_iv["bub3"] = df_iv["Straddle%"].clip(0.5, 15)*8 + 6
    CH[13] = sector_scatter(df_iv, "HV%", "IV_Rank", "bub3", "Historical volatility 20d (%)",
                            "HV Rank (0–100)", "HV Rank vs HV — options premium map (bubble = straddle cost %)",
                            hline=50)

    # C14 — straddle cost bars
    df_st = df.dropna(subset=["Straddle%"]).nlargest(25, "Straddle%")
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    xs = np.arange(len(df_st))
    ax.bar(xs, df_st["Straddle%"], .7, color=PURP, label="Straddle %")
    ax.bar(xs, df_st["ExpMove%"], .45, color=BLUE, alpha=.8, label="Expected move ±%")
    ax.set_xticks(xs); ax.set_xticklabels(df_st["Ticker"], rotation=55, ha="right", fontsize=7.5)
    ax.set_ylabel("%"); ax.set_title("ATM Straddle Cost vs Expected Move — top 25 (Black-Scholes)", loc="left")
    ax.legend(frameon=False); clean(ax)
    CH[14] = to_png(fig)

    return CH
