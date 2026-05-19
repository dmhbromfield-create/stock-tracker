# Stock Trading Dashboard

A single-file [Streamlit](https://streamlit.io/) app that turns any stock
ticker into an interactive dashboard with a Plotly price chart, key
fundamentals (P/E, market cap, volume), and a switchable table of recent news
or historical OHLCV data. Data is pulled live from Yahoo Finance via
[`yfinance`](https://pypi.org/project/yfinance/).

## Features

- Sidebar controls: ticker symbol, start/end date, chart type, table view
- Live price chart (line or candlestick) rendered with Plotly
- Key fundamental stats: trailing P/E, market cap, latest volume
- Recent news headlines (with links) or recent historical data
- One-click CSV download of the full price history
- Responses cached for 5 minutes so the app stays fast

## Run it locally (no IDE required)

You only need Python 3.9+ and a terminal. Steps below work on macOS, Linux,
and Windows.

### 1. Get the code

```bash
git clone https://github.com/dbromfield73-blip/stock-tracker.git
cd stock-tracker
```

### 2. Create a virtual environment (recommended)

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

# Windows (PowerShell)
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Launch the dashboard

```bash
streamlit run app.py
```

Streamlit will print a local URL (usually `http://localhost:8501`). Open it in
any browser. Type a ticker like `AAPL`, `MSFT`, or `TSLA` in the sidebar and
explore.

To stop the server, press `Ctrl+C` in the terminal.

## Notes

- Yahoo Finance is the data source. Tickers follow Yahoo's conventions
  (e.g. `BRK-B`, `RELIANCE.NS`, `TSCO.L`).
- Some fundamentals (like P/E) may be `N/A` for ETFs, indices, or new listings.
- If `yfinance` ever returns no data, double-check the ticker spelling and the
  selected date range.
