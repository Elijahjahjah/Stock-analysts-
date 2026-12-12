import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="Stock Analyzer",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom styling for a cleaner look
st.markdown("""
<style>
    .main > div {padding-top: 1rem;}
    .stTextInput > div > div > input {font-size: 1.2rem; padding: 0.6rem;}
    .disclaimer {background-color: #fff3cd; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem;}
</style>
""", unsafe_allow_html=True)

st.title("📈 Stock Analyzer")
st.caption("Educational tool only — not financial advice")

# Prominent search bar
col1, col2 = st.columns([4, 1])
with col1:
    ticker = st.text_input("Enter stock ticker", value="AAPL", placeholder="e.g. AAPL, MSFT, TSLA, GOOGL", label_visibility="collapsed").upper().strip()
with col2:
    search = st.button("Search", type="primary", use_container_width=True)

# Always show disclaimer
st.markdown("""
<div class="disclaimer">
<strong>⚠️ Educational Use Only</strong><br>
This tool shows technical charts and common indicators for learning.  
It does <strong>not</strong> tell you when to buy, sell, or short.  
Stock trading can lead to large losses. Short selling is especially risky.  
You are under 18 — do not trade real money without parents and professional advice.
</div>
""", unsafe_allow_html=True)

if ticker and (search or True):  # Analyze when ticker is entered
    try:
        with st.spinner(f"Loading {ticker}..."):
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1y", interval="1d")

        if hist.empty:
            st.error(f"No data found for **{ticker}**. Check the ticker symbol and try again.")
        else:
            # Calculate indicators
            hist = hist.copy()
            hist['SMA20'] = hist['Close'].rolling(20).mean()
            hist['SMA50'] = hist['Close'].rolling(50).mean()
            hist['SMA200'] = hist['Close'].rolling(200).mean()

            delta = hist['Close'].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            hist['RSI'] = 100 - (100 / (1 + rs))

            ema12 = hist['Close'].ewm(span=12, adjust=False).mean()
            ema26 = hist['Close'].ewm(span=26, adjust=False).mean()
            hist['MACD'] = ema12 - ema26
            hist['MACD_Signal'] = hist['MACD'].ewm(span=9, adjust=False).mean()
            hist['MACD_Hist'] = hist['MACD'] - hist['MACD_Signal']

            hist['BB_Middle'] = hist['Close'].rolling(20).mean()
            bb_std = hist['Close'].rolling(20).std()
            hist['BB_Upper'] = hist['BB_Middle'] + 2 * bb_std
            hist['BB_Lower'] = hist['BB_Middle'] - 2 * bb_std

            latest = hist.iloc[-1]
            prev = hist.iloc[-2]

            # Key metrics
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Price", f"${latest['Close']:.2f}", f"{latest['Close'] - prev['Close']:+.2f}")
            m2.metric("RSI", f"{latest['RSI']:.1f}" if pd.notna(latest['RSI']) else "—")
            m3.metric("SMA 50", f"${latest['SMA50']:.2f}" if pd.notna(latest['SMA50']) else "—")
            m4.metric("Volume", f"{latest['Volume']:,.0f}")

            # Educational notes (clearly labeled)
            st.subheader("Educational Observations")
            notes = []
            if pd.notna(latest['RSI']):
                if latest['RSI'] < 30:
                    notes.append("RSI is in the oversold zone (< 30). Some people study this area for potential bounces.")
                elif latest['RSI'] > 70:
                    notes.append("RSI is in the overbought zone (> 70). Some people study this area for potential pullbacks.")
                else:
                    notes.append(f"RSI is neutral ({latest['RSI']:.1f}).")
            if pd.notna(latest['SMA50']):
                if latest['Close'] > latest['SMA50']:
                    notes.append("Price is above the 50-day moving average.")
                else:
                    notes.append("Price is below the 50-day moving average.")
            if pd.notna(latest['MACD']) and pd.notna(latest['MACD_Signal']):
                if latest['MACD'] > latest['MACD_Signal']:
                    notes.append("MACD is above its signal line.")
                else:
                    notes.append("MACD is below its signal line.")

            for note in notes:
                st.write("• " + note)
            st.caption("These are common technical patterns studied in charts. They are not recommendations to buy, sell, or short.")

            # Chart
            st.subheader("Chart")
            fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04,
                                subplot_titles=("Price & Moving Averages", "RSI", "MACD"),
                                row_heights=[0.55, 0.22, 0.23])

            fig.add_trace(go.Candlestick(x=hist.index, open=hist['Open'], high=hist['High'],
                                         low=hist['Low'], close=hist['Close'], name="Price"), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist['SMA20'], name="SMA 20", line=dict(color="#ff7f0e")), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist['SMA50'], name="SMA 50", line=dict(color="#1f77b4")), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist['SMA200'], name="SMA 200", line=dict(color="#9467bd")), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist['BB_Upper'], name="BB Upper", line=dict(color="gray", dash="dot")), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist['BB_Lower'], name="BB Lower", line=dict(color="gray", dash="dot")), row=1, col=1)

            fig.add_trace(go.Scatter(x=hist.index, y=hist['RSI'], name="RSI", line=dict(color="#9467bd")), row=2, col=1)
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

            fig.add_trace(go.Scatter(x=hist.index, y=hist['MACD'], name="MACD", line=dict(color="#1f77b4")), row=3, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist['MACD_Signal'], name="Signal", line=dict(color="#ff7f0e")), row=3, col=1)
            fig.add_trace(go.Bar(x=hist.index, y=hist['MACD_Hist'], name="Histogram"), row=3, col=1)

            fig.update_layout(height=750, xaxis_rangeslider_visible=False, legend=dict(orientation="h", yanchor="bottom", y=1.02))
            fig.update_yaxes(title_text="Price", row=1, col=1)
            st.plotly_chart(fig, use_container_width=True)

            # Company info + recent data
            with st.expander("Company Info & Recent Data"):
                info = stock.info
                st.write(f"**{info.get('longName', ticker)}**")
                st.write(f"Sector: {info.get('sector', 'N/A')}  |  Industry: {info.get('industry', 'N/A')}")
                if info.get('marketCap'):
                    st.write(f"Market Cap: ${info.get('marketCap'):,}")
                st.dataframe(hist[['Open', 'High', 'Low', 'Close', 'Volume', 'SMA20', 'SMA50', 'RSI']].tail(10).round(2))

    except Exception as e:
        st.error(f"Could not load data for {ticker}. Error: {e}")

st.markdown("---")
st.caption("Data from Yahoo Finance. For educational purposes only. Not investment advice.")
