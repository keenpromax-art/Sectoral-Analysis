# NSE Market Intelligence (Streamlit)

F&O universe (~209 stocks) · 28 metrics per ticker · 14 charts · options analytics (HV-based Black-Scholes) ·
seasonality · rule-based insights computed locally · downloadable reports: **PDF**, **interactive HTML**, and **CSV**.

No API key or external service is needed — all metrics and insights are computed in this repo from Yahoo Finance data.

## Run locally
    pip install -r requirements.txt
    streamlit run app.py

Then click **Generate report** in the sidebar. First run takes ~1–2 min; market data is cached for 1 hour.

## Downloads
| Format | What it is |
|---|---|
| 📄 PDF report | Styled, print-ready multi-page report (landscape A4) — best for sharing/printing |
| 🌐 Interactive HTML | Single self-contained file: embedded charts, clickable-to-sort tables, searchable/filterable screener — works offline |
| 📊 CSV | All 28 metrics for every ticker — for Excel / further analysis |

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repo.
2. Go to https://share.streamlit.io → **New app** → pick the repo, branch, main file `app.py`.
3. Deploy. First report takes ~1–2 min; market data is cached for 1 hour.

## Files
| File | Purpose |
|---|---|
| `app.py` | Streamlit UI (sidebar, tabs, screener, downloads) |
| `pipeline.py` | Yahoo Finance download + all per-ticker metrics |
| `quant.py` | Indicator / Black-Scholes maths |
| `insights.py` | Rule-based summaries, picks, risk flags and watchlist (pure local computation) |
| `charts.py` | 14 matplotlib charts → PNG |
| `pdf_builder.py` | PDF report assembly (ReportLab) |
| `html_builder.py` | Interactive single-file HTML report (inline CSS/JS, no dependencies) |
| `universe.py` | Ticker list, sector map, colours |

## Notes
- Expiry weekday defaults to Tuesday (NSE rule since Sep-2025); switch in the sidebar. Holiday shifts aren't modelled.
- "HV Rank"/straddle/expected move use historical volatility, not real implied volatility.
- Yahoo can rate-limit shared cloud IPs; the app retries, and *Clear cached market data* + re-run helps if it still fails.
- Ticker symbols (e.g. new listings) change over time; tickers Yahoo can't resolve are skipped automatically.
