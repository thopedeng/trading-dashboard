import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import numpy as np

st.set_page_config(page_title="Quant Dashboard", layout="wide")
st.title("📊 Quant Trading Dashboard")

# Tickers
tickers = st.sidebar.multiselect(
    "Velg tickers",
    ["SPY", "AAPL", "TSLA", "NVDA", "QQQ", "IWM", "AMD", "GOOGL"],
    default=["SPY", "AAPL", "NVDA"]
)

periode = st.sidebar.selectbox("Periode", ["1mo", "3mo", "6mo", "1y"], index=0)

@st.cache_data(ttl=300)
def last_data(ticker, periode):
    data = yf.download(ticker, period=periode, interval="1d")
    return data

for ticker in tickers:
    st.subheader(f"### {ticker}")
    data = last_data(ticker, periode)
    
    if data.empty:
        st.warning(f"Ingen data for {ticker}")
        continue
    
    # Beregn indikatorer
    data["SMA20"] = data["Close"].rolling(20).mean()
    data["SMA50"] = data["Close"].rolling(50).mean()
    data["RSI"] = 100 - (100 / (1 + data["Close"].pct_change().rolling(14).mean() / 
                               data["Close"].pct_change().rolling(14).std()))
    
    # MACD
    ema12 = data["Close"].ewm(span=12).mean()
    ema26 = data["Close"].ewm(span=26).mean()
    data["MACD"] = ema12 - ema26
    data["MACD_Signal"] = data["MACD"].ewm(span=9).mean()
    
    # Signal
    siste = data.iloc[-1]
    signal = "✅ Kjøp" if siste["RSI"] < 50 and siste["Close"] > siste["SMA20"] else \
             "❌ Selg" if siste["RSI"] > 70 and siste["Close"] < siste["SMA20"] else \
             "⚖️ Nøytral"
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pris", f"${siste['Close']:.2f}", 
                f"{((siste['Close']/data.iloc[-2]['Close'])-1)*100:.2f}%")
    col2.metric("RSI", f"{siste['RSI']:.1f}")
    col3.metric("Signal", signal)
    col4.metric("Volum", f"{siste['Volume']:,.0f}")
    
    # Chart
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True,
                        vertical_spacing=0.05, row_heights=[0.6, 0.2, 0.2])
    
    fig.add_trace(go.Candlestick(x=data.index,
                                  open=data["Open"],
                                  high=data["High"],
                                  low=data["Low"],
                                  close=data["Close"],
                                  name="Pris"), row=1, col=1)
    
    fig.add_trace(go.Scatter(x=data.index, y=data["SMA20"],
                             name="SMA20", line=dict(color="orange")), row=1, col=1)
    fig.add_trace(go.Scatter(x=data.index, y=data["SMA50"],
                             name="SMA50", line=dict(color="blue")), row=1, col=1)
    
    fig.add_trace(go.Bar(x=data.index, y=data["Volume"],
                         name="Volum", marker_color="gray"), row=2, col=1)
    
    fig.add_trace(go.Scatter(x=data.index, y=data["MACD"],
                             name="MACD", line=dict(color="purple")), row=3, col=1)
    fig.add_trace(go.Scatter(x=data.index, y=data["MACD_Signal"],
                             name="Signal", line=dict(color="red")), row=3, col=1)
    
    fig.update_layout(height=500, showlegend=False,
                      xaxis_rangeslider_visible=False)
    
    st.plotly_chart(fig, use_container_width=True)
    
st.sidebar.markdown("---")
st.sidebar.info("Oppdateres hvert 5. minutt")
