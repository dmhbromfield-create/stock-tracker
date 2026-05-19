"""
Multi-Ticker Comparison Dashboard
----------------------------------
A single-file Streamlit app that lets you compare up to 5 stock tickers
simultaneously on the same interactive Plotly chart.

Run locally:
    pip install -r requirements.txt
    streamlit run app_multi.py
"""

from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Multi-Ticker Comparison",
    page_icon="📊",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

@st.cache_data(ttl=300, show_spinner=False)
def load_history(ticker: str, start: date, end: date) -> pd.DataFrame:
    """Fetch OHLCV history for a single ticker."""
    df = yf.download(
        ticker,
        start=start,
        end=end + timedelta(days=1),
        progress=False,
        auto_adjust=False,
    )
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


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
st.sidebar.title("📊 Comparison Controls")

st.sidebar.markdown("#### Enter up to 5 tickers")

# Five text inputs so the user can type any tickers they want
default_tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
ticker_inputs = []
for i in range(5):
    val = st.sidebar.text_input(
        f"Ticker {i + 1}",
        value=default_tickers[i],
        key=f"ticker_{i}",
    )
    ticker_inputs.append(val.strip().upper())

# Remove blanks / duplicates while preserving order
tickers: list[str] = list(dict.fromkeys(t for t in ticker_inputs if t))

st.sidebar.markdown("---")
st.sidebar.markdown("#### Date range")

today = date.today()
default_start = today - timedelta(days=365)

start_date = st.sidebar.date_input("Start date", value=default_start, max_value=today)
end_date = st.sidebar.date_input("End date", value=today, max_value=today)

st.sidebar.markdown("---")
st.sidebar.markdown("#### Display options")

normalize = st.sidebar.checkbox(
    "Normalize prices (% change from start)",
    value=True,
    help="Useful when comparing stocks with very different price levels.",
)

show_volume = st.sidebar.checkbox("Show volume subplot", value=False)

st.sidebar.markdown("---")
st.sidebar.caption("Data: Yahoo Finance via `yfinance`. Cached for 5 minutes.")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
st.title("📊 Multi-Ticker Comparison Dashboard")

if not tickers:
    st.info("Enter at least one ticker in the sidebar to get started.")
    st.stop()

if start_date >= end_date:
    st.error("Start date must be earlier than end date.")
    st.stop()

# ---------------------------------------------------------------------------
# Fetch data for all tickers
# ---------------------------------------------------------------------------
all_data: dict[str, pd.DataFrame] = {}
failed: list[str] = []

with st.spinner(f"Loading data for {', '.join(tickers)}…"):
    for t in tickers:
        df = load_history(t, start_date, end_date)
        if df.empty:
            failed.append(t)
        else:
            all_data[t] = df

if failed:
    st.warning(
        f"No data found for: **{', '.join(failed)}**. "
        "Check ticker symbols and date range."
    )

if not all_data:
    st.error("No valid data to display.")
    st.stop()


# ---------------------------------------------------------------------------
# Build the comparison chart
# ---------------------------------------------------------------------------
st.markdown("### Price comparison")

if show_volume:
    from plotly.subplots import make_subplots

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.75, 0.25],
        subplot_titles=("Price", "Volume"),
    )
else:
    fig = go.Figure()

colors = ["#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A"]

for idx, (ticker, df) in enumerate(all_data.items()):
    color = colors[idx % len(colors)]
    close = df["Close"].copy()

    if normalize:
        # Percent change from first available close
        first_val = close.iloc[0]
        if first_val and first_val != 0:
            close = (close / first_val - 1) * 100
        y_label = "% Change from start"
    else:
        y_label = "Price (USD)"

    trace = go.Scatter(
        x=df.index,
        y=close,
        mode="lines",
        name=ticker,
        line=dict(width=2, color=color),
    )

    if show_volume:
        fig.add_trace(trace, row=1, col=1)
        fig.add_trace(
            go.Bar(
                x=df.index,
                y=df["Volume"],
                name=f"{ticker} vol",
                marker_color=color,
                opacity=0.45,
                showlegend=False,
            ),
            row=2,
            col=1,
        )
    else:
        fig.add_trace(trace)

layout_kwargs = dict(
    height=560 if show_volume else 480,
    margin=dict(l=10, r=10, t=40, b=10),
    xaxis_rangeslider_visible=False,
    template="plotly_white",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    hovermode="x unified",
)

if not show_volume:
    layout_kwargs["yaxis_title"] = y_label
    layout_kwargs["xaxis_title"] = "Date"
else:
    layout_kwargs["yaxis_title"] = y_label
    layout_kwargs["yaxis2_title"] = "Volume"

fig.update_layout(**layout_kwargs)
st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# Summary statistics table
# ---------------------------------------------------------------------------
st.markdown("### Summary statistics")

rows = []
for ticker, df in all_data.items():
    close = df["Close"]
    first_close = float(close.iloc[0])
    last_close = float(close.iloc[-1])
    pct_change = ((last_close - first_close) / first_close * 100) if first_close else 0

    rows.append(
        {
            "Ticker": ticker,
            "Start price": f"${first_close:,.2f}",
            "End price": f"${last_close:,.2f}",
            "Change (%)": f"{pct_change:+.2f}%",
            "High": f"${float(df['High'].max()):,.2f}",
            "Low": f"${float(df['Low'].min()):,.2f}",
            "Avg volume": fmt_number(df["Volume"].mean()),
        }
    )

summary_df = pd.DataFrame(rows)
st.dataframe(summary_df, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Correlation matrix (when normalized)
# ---------------------------------------------------------------------------
if normalize and len(all_data) > 1:
    st.markdown("### Daily return correlation")

    returns = pd.DataFrame()
    for ticker, df in all_data.items():
        returns[ticker] = df["Close"].pct_change()

    corr = returns.corr()

    fig_corr = go.Figure(
        data=go.Heatmap(
            z=corr.values,
            x=corr.columns.tolist(),
            y=corr.index.tolist(),
            colorscale="RdBu_r",
            zmin=-1,
            zmax=1,
            text=corr.round(2).values,
            texttemplate="%{text}",
        )
    )
    fig_corr.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=30, b=10),
        template="plotly_white",
    )
    st.plotly_chart(fig_corr, use_container_width=True)


# ---------------------------------------------------------------------------
# Raw data download
# ---------------------------------------------------------------------------
st.markdown("### Download data")

combined = pd.DataFrame()
for ticker, df in all_data.items():
    combined[f"{ticker}_Close"] = df["Close"]
    combined[f"{ticker}_Volume"] = df["Volume"]

st.download_button(
    "Download combined CSV",
    data=combined.to_csv().encode("utf-8"),
    file_name=f"comparison_{'_'.join(all_data.keys())}_{start_date}_{end_date}.csv",
    mime="text/csv",
)
