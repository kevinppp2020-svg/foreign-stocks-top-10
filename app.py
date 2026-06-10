import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="글로벌 시총 TOP 10",
    page_icon="📈",
    layout="wide",
)

# 시총 상위 10개 종목 (2025년 기준)
TOP10_TICKERS = {
    "AAPL": "Apple",
    "NVDA": "NVIDIA",
    "MSFT": "Microsoft",
    "AMZN": "Amazon",
    "GOOGL": "Alphabet",
    "META": "Meta",
    "TSLA": "Tesla",
    "AVGO": "Broadcom",
    "TSM": "TSMC",
    "WMT": "Walmart",
}

st.title("🌐 글로벌 시총 TOP 10 대시보드")
st.caption("데이터 출처: Yahoo Finance (yfinance)")

@st.cache_data(ttl=300, show_spinner=False)
def fetch_stock_data(tickers: dict) -> pd.DataFrame:
    rows = []
    for ticker, name in tickers.items():
        try:
            info = yf.Ticker(ticker).info
            market_cap = info.get("marketCap")
            price = info.get("currentPrice") or info.get("regularMarketPrice")
            prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
            change_pct = ((price - prev_close) / prev_close * 100) if price and prev_close else None
            pe_ratio = info.get("trailingPE")
            sector = info.get("sector", "-")
            currency = info.get("currency", "USD")
            rows.append({
                "티커": ticker,
                "기업명": name,
                "섹터": sector,
                "통화": currency,
                "현재가": price,
                "전일대비(%)": change_pct,
                "시가총액($)": market_cap,
                "PER": pe_ratio,
            })
        except Exception as e:
            rows.append({"티커": ticker, "기업명": name, "시가총액($)": None})
    df = pd.DataFrame(rows)
    df = df.sort_values("시가총액($)", ascending=False).reset_index(drop=True)
    df.index += 1
    return df

with st.spinner("📡 데이터를 불러오는 중..."):
    df = fetch_stock_data(TOP10_TICKERS)

valid = df.dropna(subset=["시가총액($)"])

# ── KPI 카드 ──────────────────────────────────────────────
st.subheader("📊 핵심 지표")
cols = st.columns(5)
for i, row in valid.head(5).iterrows():
    with cols[(i - 1) % 5]:
        cap_t = row["시가총액($)"] / 1e12
        delta = f"{row['전일대비(%)']:+.2f}%" if pd.notna(row["전일대비(%)"]) else "N/A"
        st.metric(
            label=f"{row['기업명']} ({row['티커']})",
            value=f"${cap_t:.2f}T",
            delta=delta,
        )

# ── 차트 ─────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("시가총액 비교 (조 달러)")
    fig_bar = px.bar(
        valid,
        x="기업명",
        y=valid["시가총액($)"] / 1e12,
        color="기업명",
        labels={"y": "시가총액 (T$)"},
        text_auto=".2f",
    )
    fig_bar.update_layout(showlegend=False, xaxis_title="", yaxis_title="시가총액 (조 달러)")
    st.plotly_chart(fig_bar, use_container_width=True)

with col2:
    st.subheader("시가총액 점유율")
    fig_pie = px.pie(
        valid,
        names="기업명",
        values="시가총액($)",
        hole=0.4,
    )
    fig_pie.update_traces(textinfo="percent+label")
    st.plotly_chart(fig_pie, use_container_width=True)

# ── 전일 대비 등락 차트 ───────────────────────────────────
st.subheader("📉 전일 대비 등락률 (%)")
change_df = valid.dropna(subset=["전일대비(%)"])
colors = ["#ef4444" if v < 0 else "#22c55e" for v in change_df["전일대비(%)"]]
fig_change = go.Figure(go.Bar(
    x=change_df["기업명"],
    y=change_df["전일대비(%)"],
    marker_color=colors,
    text=[f"{v:+.2f}%" for v in change_df["전일대비(%)"]],
    textposition="outside",
))
fig_change.update_layout(xaxis_title="", yaxis_title="등락률 (%)", showlegend=False)
st.plotly_chart(fig_change, use_container_width=True)

# ── 상세 테이블 ───────────────────────────────────────────
st.subheader("📋 상세 데이터")

display_df = df.copy()
display_df["시가총액"] = display_df["시가총액($)"].apply(
    lambda x: f"${x/1e12:.2f}T" if pd.notna(x) else "N/A"
)
display_df["현재가"] = display_df.apply(
    lambda r: f"{r['통화']} {r['현재가']:,.2f}" if pd.notna(r["현재가"]) else "N/A", axis=1
)
display_df["전일대비(%)"] = display_df["전일대비(%)"].apply(
    lambda x: f"{x:+.2f}%" if pd.notna(x) else "N/A"
)
display_df["PER"] = display_df["PER"].apply(
    lambda x: f"{x:.1f}" if pd.notna(x) else "N/A"
)

st.dataframe(
    display_df[["티커", "기업명", "섹터", "현재가", "전일대비(%)", "시가총액", "PER"]],
    use_container_width=True,
    height=420,
)

st.caption(f"⏱ 데이터는 5분마다 자동 갱신됩니다. | 마지막 갱신 시각은 캐시 기준입니다.")
if st.button("🔄 데이터 새로고침"):
    st.cache_data.clear()
    st.rerun()
