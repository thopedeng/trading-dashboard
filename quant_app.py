import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

st.set_page_config(page_title="Trading Dashboard", layout="wide")
st.title("📈 Trading Dashboard")

# --- Sidebar ---
with st.sidebar:
    ticker = st.text_input("Ticker", value="SPY").upper()
    periode = st.selectbox("Periode", ["1mo", "3mo", "6mo", "1y"], index=0)
    oppdater = st.button("🔄 Oppdater")

# --- Hent data ---
@st.cache_data(ttl=300)
def hent_data(ticker, periode):
    data = yf.download(ticker, period=periode, interval="1d")
    return data

data = hent_data(ticker, periode)

if data.empty:
    st.error(f"Ingen data for {ticker}")
    st.stop()

# --- Beregn indikatorer ---
close = data["Close"].values.flatten()
high = data["High"].values.flatten()
low = data["Low"].values.flatten()

# SMA
sma_20 = pd.Series(close).rolling(20).mean().values
sma_50 = pd.Series(close).rolling(50).mean().values

# RSI
diff = np.diff(close)
gain = np.where(diff > 0, diff, 0)
loss = np.where(diff < 0, -diff, 0)
avg_gain = pd.Series(gain).rolling(14).mean().values
avg_loss = pd.Series(loss).rolling(14).mean().values
rs = avg_gain / (avg_loss + 1e-10)
rsi = 100 - (100 / (1 + rs))
rsi = np.concatenate([[np.nan], rsi])

# MACD
ema12 = pd.Series(close).ewm(span=12).mean().values
ema26 = pd.Series(close).ewm(span=26).mean().values
macd_line = ema12 - ema26
signal_line = pd.Series(macd_line).ewm(span=9).mean().values
macd_hist = macd_line - signal_line

# --- Siste verdi (SIKRET med .flatten() og float()) ---
siste_close = float(close[-1])
siste_rsi = float(rsi[~np.isnan(rsi)][-1]) if len(rsi[~np.isnan(rsi)]) > 0 else 50
siste_sma20 = float(sma_20[~np.isnan(sma_20)][-1]) if len(sma_20[~np.isnan(sma_20)]) > 0 else siste_close
siste_sma50 = float(sma_50[~np.isnan(sma_50)][-1]) if len(sma_50[~np.isnan(sma_50)]) > 0 else siste_close

# --- Key Metrics ---
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Pris", f"${siste_close:.2f}")
col2.metric("RSI (14)", f"{siste_rsi:.1f}")
col3.metric("SMA 20", f"${siste_sma20:.2f}")
col4.metric("SMA 50", f"${siste_sma50:.2f}")
col5.metric("Dato", data.index[-1].strftime("%Y-%m-%d"))

# --- Signal ---
signal = "🤷 Nøytral"
if siste_rsi < 35 and siste_close < siste_sma20:
    signal = "🟢 Kjøp-signal"
elif siste_rsi > 70 and siste_close > siste_sma20:
    signal = "🔴 Salg-signal"

st.subheader(f"Signal: {signal}")

# --- Candlestick Chart ---
fig = make_subplots(
    rows=3, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.05,
    row_heights=[0.6, 0.2, 0.2]
)

fig.add_trace(go.Candlestick(
    x=data.index,
    open=data["Open"].values.flatten(),
    high=high,
    low=low,
    close=close,
    name=ticker
), row=1, col=1)

# SMA
fig.add_trace(go.Scatter(x=data.index, y=sma_20, name="SMA 20", line=dict(color="orange")), row=1, col=1)
fig.add_trace(go.Scatter(x=data.index, y=sma_50, name="SMA 50", line=dict(color="purple")), row=1, col=1)

# RSI
fig.add_trace(go.Scatter(x=data.index, y=rsi, name="RSI", line=dict(color="blue")), row=2, col=1)
fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

# MACD
fig.add_trace(go.Bar(x=data.index, y=macd_hist, name="MACD Hist"), row=3, col=1)
fig.add_trace(go.Scatter(x=data.index, y=macd_line, name="MACD", line=dict(color="blue")), row=3, col=1)
fig.add_trace(go.Scatter(x=data.index, y=signal_line, name="Signal", line=dict(color="orange")), row=3, col=1)

fig.update_layout(height=800, title=f"{ticker} - Pris og indikatorer")
fig.update_xaxes(rangeslider_visible=False)

st.plotly_chart(fig, use_container_width=True)

# --- Data tabell ---
with st.expander("📋 Vis rådata"):
    vis_data = data.copy()
    vis_data.columns = [c[0] if isinstance(c, tuple) else c for c in vis_data.columns]
    st.dataframe(vis_data.tail(20))
