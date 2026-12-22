from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
from scanner import run_scan

st.set_page_config(page_title="AI Stock Hunter V1", page_icon="📈", layout="wide")
st.title("📈 AI Stock Hunter V1")
st.caption("US + Europa · Regelgebaseerde koersscanner · Geen koopadvies")

out = Path(__file__).resolve().parent / "output" / "latest_scan.csv"
left, right = st.columns([1, 3])
with left:
    if st.button("🔄 Scan nu uitvoeren", type="primary"):
        with st.spinner("Koersgegevens ophalen en scores berekenen..."):
            try:
                run_scan()
                st.success("Scan afgerond")
            except Exception as e:
                st.error(str(e))

if out.exists():
    df = pd.read_csv(out)
    st.info("Dit is een technische V1-score op basis van koers en volume. Waardering, winstgroei en balanskwaliteit zijn nog niet opgenomen.")
    min_score = st.slider("Minimale score", 0, 100, 65)
    market = st.multiselect("Markt", sorted(df["market"].dropna().unique()), default=sorted(df["market"].dropna().unique()))
    view = df[(df.score >= min_score) & (df.market.isin(market))].copy()
    a, b, c = st.columns(3)
    a.metric("Gescreende aandelen", len(df))
    b.metric("Kandidaten boven drempel", len(view))
    c.metric("Hoogste score", f"{df.score.max():.1f}/100")
    st.subheader("Ranglijst")
    st.dataframe(view.sort_values("score", ascending=False), use_container_width=True, hide_index=True)
    if not view.empty:
        st.subheader("Score per aandeel")
        fig = px.bar(view.sort_values("score", ascending=True), x="score", y="ticker", color="market", orientation="h", range_x=[0,100])
        st.plotly_chart(fig, use_container_width=True)
    st.download_button("Download scan als CSV", df.to_csv(index=False), "stock_hunter_scan.csv", "text/csv")
else:
    st.warning("Nog geen scan gevonden. Klik links op ‘Scan nu uitvoeren’.")

st.divider()
st.caption("Let op: koersdata via Yahoo Finance kan vertraagd, onvolledig of gewijzigd zijn. Scores zijn relatieve rangschikkingen binnen de gescande aandelenlijst, geen voorspellingen of aanbevelingen.")
