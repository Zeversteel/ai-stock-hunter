"""AI Stock Hunter V1 — rule-based US and European equity scanner.

This first version uses price/volume data only. It does NOT claim to score
valuation, earnings growth, debt or cash flow; those require a separate,
point-in-time fundamentals data source in a later version.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import argparse
import time
import numpy as np
import pandas as pd
import yfinance as yf

UNIVERSE = {
    # US large caps / liquid names
    "AAPL": "US", "MSFT": "US", "NVDA": "US", "AMZN": "US", "GOOGL": "US",
    "META": "US", "AVGO": "US", "JPM": "US", "LLY": "US", "V": "US",
    "XOM": "US", "COST": "US", "NFLX": "US", "AMD": "US", "ORCL": "US",
    "CRM": "US", "UBER": "US", "CAT": "US", "GE": "US", "KO": "US",
    # Europe — Yahoo Finance suffixes
    "ASML.AS": "NL", "ADYEN.AS": "NL", "INGA.AS": "NL", "PHIA.AS": "NL",
    "AIR.PA": "FR", "MC.PA": "FR", "OR.PA": "FR", "SAN.PA": "FR",
    "SAP.DE": "DE", "SIE.DE": "DE", "ALV.DE": "DE", "DTE.DE": "DE",
    "NOVO-B.CO": "DK", "DSV.CO": "DK", "NESN.SW": "CH", "ROG.SW": "CH",
    "AZN.L": "UK", "SHEL.L": "UK", "HSBA.L": "UK", "ULVR.L": "UK",
    "SU.PA": "FR", "RMS.PA": "FR", "ABI.BR": "BE", "UCB.BR": "BE",
}

OUT = Path(__file__).resolve().parent / "output"


def _score_percentile(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    s = series.rank(pct=True)
    return s if higher_is_better else 1 - s


def calculate_metrics(close: pd.Series, volume: pd.Series) -> dict:
    close = close.dropna().astype(float)
    volume = volume.reindex(close.index).dropna().astype(float)
    if len(close) < 205 or len(volume) < 30:
        raise ValueError("Te weinig historische gegevens")
    last = float(close.iloc[-1])
    ret_3m = float(last / close.iloc[-64] - 1) if close.iloc[-64] else np.nan
    ret_6m = float(last / close.iloc[-127] - 1) if close.iloc[-127] else np.nan
    sma50 = float(close.tail(50).mean())
    sma200 = float(close.tail(200).mean())
    avg_vol_20 = float(volume.tail(20).mean())
    avg_vol_60 = float(volume.tail(60).mean())
    rel_volume = avg_vol_20 / avg_vol_60 if avg_vol_60 > 0 else np.nan
    daily_returns = close.pct_change().dropna()
    vol_annual = float(daily_returns.tail(60).std() * np.sqrt(252))
    return {
        "price": last,
        "return_3m_pct": ret_3m * 100,
        "return_6m_pct": ret_6m * 100,
        "above_sma50": last > sma50,
        "above_sma200": last > sma200,
        "sma50_above_sma200": sma50 > sma200,
        "relative_volume": rel_volume,
        "annual_volatility_pct": vol_annual * 100,
    }


def score_universe(metrics: pd.DataFrame) -> pd.DataFrame:
    df = metrics.copy()
    # Cross-sectional ranks: avoid arbitrary absolute cutoffs dominating scores.
    mom3 = _score_percentile(df["return_3m_pct"])
    mom6 = _score_percentile(df["return_6m_pct"])
    trend = (
        df["above_sma50"].astype(float) * 0.35
        + df["above_sma200"].astype(float) * 0.40
        + df["sma50_above_sma200"].astype(float) * 0.25
    )
    volume = _score_percentile(df["relative_volume"].clip(upper=3))
    risk = _score_percentile(df["annual_volatility_pct"], higher_is_better=False)
    df["momentum_score"] = (mom3 * 0.45 + mom6 * 0.55) * 100
    df["trend_score"] = trend * 100
    df["volume_score"] = volume * 100
    df["risk_score"] = risk * 100
    # V1 weights: momentum 40, trend 30, volume 10, lower volatility 20.
    df["score"] = (
        df["momentum_score"] * 0.40
        + df["trend_score"] * 0.30
        + df["volume_score"] * 0.10
        + df["risk_score"] * 0.20
    ).round(1)
    df["signal"] = np.select(
        [df["score"] >= 80, df["score"] >= 65, df["score"] >= 50],
        ["Sterke kandidaat", "Watchlist", "Neutraal"],
        default="Overslaan",
    )
    # Do not label a stock a strong candidate if both medium/long trend are weak.
    weak_trend = ~(df["above_sma50"] & df["above_sma200"])
    df.loc[weak_trend & (df["signal"] == "Sterke kandidaat"), "signal"] = "Watchlist — trend controleren"
    return df.sort_values("score", ascending=False)


def download_prices(tickers: list[str], period: str = "2y") -> tuple[pd.DataFrame, pd.DataFrame]:
    data = yf.download(
        tickers=tickers, period=period, interval="1d", auto_adjust=True,
        group_by="ticker", progress=False, threads=True,
    )
    closes, volumes = {}, {}
    if data.empty:
        raise RuntimeError("Geen koersgegevens ontvangen. Controleer internet of databron.")
    if isinstance(data.columns, pd.MultiIndex):
        for ticker in tickers:
            if ticker not in data.columns.get_level_values(0):
                continue
            part = data[ticker]
            if "Close" in part and "Volume" in part:
                closes[ticker] = part["Close"]
                volumes[ticker] = part["Volume"]
    else:
        ticker = tickers[0]
        if "Close" in data and "Volume" in data:
            closes[ticker], volumes[ticker] = data["Close"], data["Volume"]
    return pd.DataFrame(closes), pd.DataFrame(volumes)


def run_scan(tickers: list[str] | None = None) -> pd.DataFrame:
    tickers = tickers or list(UNIVERSE)
    close, volume = download_prices(tickers)
    rows = []
    for ticker in tickers:
        if ticker not in close or ticker not in volume:
            continue
        try:
            m = calculate_metrics(close[ticker], volume[ticker])
            m.update({"ticker": ticker, "market": UNIVERSE.get(ticker, "Custom")})
            rows.append(m)
        except (ValueError, TypeError, KeyError):
            continue
    if not rows:
        raise RuntimeError("Geen aandelen met voldoende bruikbare koershistorie gevonden.")
    result = score_universe(pd.DataFrame(rows).set_index("ticker"))
    result.insert(0, "market", result.pop("market"))
    OUT.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    result.to_csv(OUT / f"scan_{stamp}.csv", index_label="ticker")
    result.to_csv(OUT / "latest_scan.csv", index_label="ticker")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Stock Hunter V1 scanner")
    parser.add_argument("--tickers", nargs="*", help="Optionele tickers, bijv. ASML.AS MSFT NVDA")
    args = parser.parse_args()
    print("AI Stock Hunter V1 — koersdata ophalen...")
    result = run_scan(args.tickers)
    cols = ["market", "score", "signal", "return_3m_pct", "return_6m_pct", "relative_volume", "annual_volatility_pct"]
    print(result[cols].head(20).to_string(float_format=lambda x: f"{x:.1f}"))
    print(f"\nCSV opgeslagen in: {OUT / 'latest_scan.csv'}")
