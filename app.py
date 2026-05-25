"""
Stock Trading Dashboard
-----------------------
A single-file Streamlit app that lets you look up any stock ticker, view a
live price chart with optional SMA-20 and RSI overlays, key fundamental
stats, and recent news / historical data.

Run locally:
    pip install -r requirements.txt
    streamlit run app.py
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import yfinance as yf

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Stock Trading Dashboard",
    page_icon="📈",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Data helpers (cached so the app stays snappy)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def load_history(ticker: str, start: date, end: date) -> pd.DataFrame:
    """Fetch OHLCV history for `ticker` between `start` and `end`."""
    df = yf.download(
        ticker,
        start=start,
        end=end + timedelta(days=1),  # yfinance `end` is exclusive
        progress=False,
        auto_adjust=False,
    )
    # yfinance sometimes returns a MultiIndex; flatten it for convenience.
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


@st.cache_data(ttl=300, show_spinner=False)
def load_info(ticker: str) -> dict:
    """Fetch fundamentals / metadata for `ticker`."""
    try:
        return yf.Ticker(ticker).info or {}
    except Exception:
        return {}


@st.cache_data(ttl=300, show_spinner=False)
def load_news(ticker: str) -> list:
    """Fetch recent news headlines for `ticker`."""
    try:
        return yf.Ticker(ticker).news or []
    except Exception:
        return []


def fmt_number(n) -> str:
    """Format large numbers as 1.23B / 4.56M / 7.89K."""
    if n is None or pd.isna(n):
        return "N/A"
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "N/A"
    for unit, size in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= size:
            return f"{n / size:,.2f}{unit}"
    return f"{n:,.2f}"


# ---------------------------------------------------------------------------
# Sidebar — user inputs
# ---------------------------------------------------------------------------
st.sidebar.title("Dashboard Controls")

ticker = st.sidebar.text_input("Stock ticker", value="AAPL").strip().upper()

today = date.today()
default_start = today - timedelta(days=365)

start_date = st.sidebar.date_input("Start date", value=default_start, max_value=today)
end_date = st.sidebar.date_input("End date", value=today, max_value=today)

chart_type = st.sidebar.radio("Chart type", ("Line", "Candlestick"), horizontal=True)

st.sidebar.markdown("---")
st.sidebar.markdown("#### Technical indicators")
show_sma20 = st.sidebar.checkbox("SMA 20", value=False, help="20-day Simple Moving Average")
show_rsi = st.sidebar.checkbox("RSI (14)", value=False, help="14-period Relative Strength Index")

st.sidebar.markdown("---")
table_view = st.sidebar.radio("Table view", ("Recent news", "Historical data"))

st.sidebar.markdown("---")
st.sidebar.caption("Data: Yahoo Finance via `yfinance`. Cached for 5 minutes.")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
st.title("📈 Stock Trading Dashboard")

if not ticker:
    st.info("Enter a ticker symbol in the sidebar to get started.")
    st.stop()

if start_date >= end_date:
    st.error("Start date must be earlier than end date.")
    st.stop()

with st.spinner(f"Loading data for {ticker}…"):
    history = load_history(ticker, start_date, end_date)
    info = load_info(ticker)

if history.empty:
    st.error(
        f"No price data found for **{ticker}**. "
        "Double-check the ticker symbol and selected date range."
    )
    st.stop()


# ---------------------------------------------------------------------------
# Header — name + latest price
# ---------------------------------------------------------------------------
long_name = info.get("longName") or info.get("shortName") or ticker
last_close = float(history["Close"].iloc[-1])
prev_close = float(history["Close"].iloc[-2]) if len(history) > 1 else last_close
delta = last_close - prev_close
pct = (delta / prev_close * 100) if prev_close else 0.0

header_cols = st.columns([3, 1])
header_cols[0].subheader(f"{long_name} ({ticker})")
header_cols[1].metric(
    label="Last close",
    value=f"${last_close:,.2f}",
    delta=f"{delta:+.2f} ({pct:+.2f}%)",
)


# ---------------------------------------------------------------------------
# Key fundamental statistics
# ---------------------------------------------------------------------------
pe_ratio = info.get("trailingPE")
market_cap = info.get("marketCap")
latest_volume = float(history["Volume"].iloc[-1]) if "Volume" in history else None

stat_cols = st.columns(3)
stat_cols[0].metric("P/E ratio (TTM)", f"{pe_ratio:.2f}" if pe_ratio else "N/A")
stat_cols[1].metric("Market cap", fmt_number(market_cap))
stat_cols[2].metric("Volume (latest)", fmt_number(latest_volume))


# ---------------------------------------------------------------------------
# Technical indicator calculations
# ---------------------------------------------------------------------------
def calc_sma(series: pd.Series, window: int = 20) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(window=window).mean()


def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index."""
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


# ---------------------------------------------------------------------------
# Price chart (with optional SMA-20 and RSI overlays, dark background)
# ---------------------------------------------------------------------------
st.markdown("### Price chart")

# Determine layout: if RSI is on, use subplots
if show_rsi:
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.7, 0.3],
        subplot_titles=("", "RSI (14)"),
    )
else:
    fig = make_subplots(rows=1, cols=1)

# Main price trace
if chart_type == "Candlestick":
    fig.add_trace(
        go.Candlestick(
            x=history.index,
            open=history["Open"],
            high=history["High"],
            low=history["Low"],
            close=history["Close"],
            name=ticker,
            increasing_line_color="#00e676",
            decreasing_line_color="#ff1744",
        ),
        row=1,
        col=1,
    )
else:
    fig.add_trace(
        go.Scatter(
            x=history.index,
            y=history["Close"],
            mode="lines",
            name=f"{ticker} close",
            line=dict(width=2, color="#42a5f5"),
        ),
        row=1,
        col=1,
    )

# SMA 20 overlay
if show_sma20:
    sma20 = calc_sma(history["Close"], 20)
    fig.add_trace(
        go.Scatter(
            x=history.index,
            y=sma20,
            mode="lines",
            name="SMA 20",
            line=dict(width=2, color="#ffa726", dash="dot"),
        ),
        row=1,
        col=1,
    )

# RSI subplot
if show_rsi:
    rsi = calc_rsi(history["Close"], 14)
    fig.add_trace(
        go.Scatter(
            x=history.index,
            y=rsi,
            mode="lines",
            name="RSI (14)",
            line=dict(width=2, color="#26c6da"),
        ),
        row=2,
        col=1,
    )
    # Overbought / oversold reference lines
    fig.add_hline(y=70, line_dash="dash", line_color="#ff5252", line_width=1, row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#69f0ae", line_width=1, row=2, col=1)
    fig.update_yaxes(range=[0, 100], row=2, col=1)

# Dark theme styling
chart_height = 600 if show_rsi else 480
fig.update_layout(
    height=chart_height,
    margin=dict(l=10, r=10, t=30, b=10),
    xaxis_rangeslider_visible=False,
    template="plotly_dark",
    paper_bgcolor="#0e1117",
    plot_bgcolor="#0e1117",
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="left",
        x=0,
        font=dict(color="white"),
    ),
    hovermode="x unified",
)
fig.update_xaxes(title_text="Date", row=1 if not show_rsi else 2, col=1)
fig.update_yaxes(title_text="Price (USD)", row=1, col=1)

st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# News / historical data table
# ---------------------------------------------------------------------------
st.markdown(f"### {table_view}")

if table_view == "Recent news":
    news = load_news(ticker)
    if not news:
        st.info("No recent news available for this ticker.")
    else:
        rows = []
        for item in news[:15]:
            # yfinance has shipped two different shapes for news items;
            # handle both gracefully.
            content = item.get("content", item)
            title = content.get("title") or item.get("title", "")
            publisher = (
                (content.get("provider") or {}).get("displayName")
                or item.get("publisher", "")
            )
            published = content.get("pubDate") or item.get("providerPublishTime", "")
            if isinstance(published, (int, float)):
                published = pd.to_datetime(published, unit="s").strftime(
                    "%Y-%m-%d %H:%M"
                )
            elif isinstance(published, str) and published:
                try:
                    published = pd.to_datetime(published).strftime("%Y-%m-%d %H:%M")
                except Exception:
                    pass
            link = (
                (content.get("canonicalUrl") or {}).get("url")
                or content.get("link")
                or item.get("link", "")
            )
            rows.append(
                {
                    "Published": published,
                    "Publisher": publisher,
                    "Headline": f"[{title}]({link})" if link else title,
                }
            )
        news_df = pd.DataFrame(rows)
        st.write(news_df.to_markdown(index=False), unsafe_allow_html=True)
else:
    display = history.tail(50).iloc[::-1].copy()
    display.index = display.index.strftime("%Y-%m-%d")
    st.dataframe(
        display.style.format(
            {
                "Open": "${:,.2f}",
                "High": "${:,.2f}",
                "Low": "${:,.2f}",
                "Close": "${:,.2f}",
                "Adj Close": "${:,.2f}",
                "Volume": "{:,.0f}",
            }
        ),
        use_container_width=True,
    )

    st.download_button(
        "Download full history as CSV",
        data=history.to_csv().encode("utf-8"),
        file_name=f"{ticker}_{start_date}_{end_date}.csv",
        mime="text/csv",
    )
