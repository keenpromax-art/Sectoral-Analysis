# NSE Market Intelligence (Streamlit)

F&O universe (~209 stocks) · 28 metrics per ticker · 14 charts · options analytics (HV-based Black-Scholes) ·
seasonality · optional AI commentary · downloadable PDF report + CSV.

## Run locally
    pip install -r requirements.txt
    streamlit run app.py

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repo (the `.gitignore` keeps secrets out).
2. Go to https://share.streamlit.io → **New app** → pick the repo, branch, main file `app.py`.
3. (Optional AI) **Advanced settings → Secrets**, paste:
       OPENROUTER_API_KEY = "sk-or-..."
   Without it, users can still type a key in the sidebar (kept in session memory only), or turn AI off.
4. Deploy. First report takes ~1–2 min; market data is cached for 1 hour.

## Files
| File | Purpose |
|---|---|
| `app.py` | Streamlit UI (sidebar, tabs, screener, downloads) |
| `pipeline.py` | Yahoo Finance download + all per-ticker metrics |
| `quant.py` | Indicator / Black-Scholes maths |
| `ai.py` | 6 OpenRouter calls (skipped when no key) |
| `charts.py` | 14 matplotlib charts → PNG |
| `pdf_builder.py` | PDF report assembly (ReportLab) |
| `universe.py` | Ticker list, sector map, colours |

## Notes
- Expiry weekday defaults to Tuesday (NSE rule since Sep-2025); switch in the sidebar. Holiday shifts aren't modelled.
- "HV Rank"/straddle/expected move use historical volatility, not real implied volatility.
- Yahoo can rate-limit shared cloud IPs; the app retries, and *Clear cached market data* + re-run helps if it still fails.
- Ticker symbols (e.g. new listings) change over time; tickers Yahoo can't resolve are skipped automatically.
