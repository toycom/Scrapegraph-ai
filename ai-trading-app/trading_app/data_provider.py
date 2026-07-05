"""Historical and latest price data access via yfinance."""
from __future__ import annotations

import os

import pandas as pd
import yfinance as yf


def _session():
    """Build a yfinance-compatible session honoring HTTPS_PROXY/CA bundle env
    vars. yfinance's default browser-impersonation session can fail behind
    TLS-intercepting proxies that don't understand the impersonated TLS
    fingerprint; a plain curl_cffi session avoids that while still satisfying
    yfinance's requirement for a curl_cffi-based session."""
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if not proxy:
        return None
    from curl_cffi import requests as cf_requests

    verify = (
        os.environ.get("SSL_CERT_FILE")
        or os.environ.get("REQUESTS_CA_BUNDLE")
        or os.environ.get("CURL_CA_BUNDLE")
        or True
    )
    return cf_requests.Session(proxies={"https": proxy, "http": proxy}, verify=verify)


def get_history(ticker: str, start: str, end: str | None = None, interval: str = "1d") -> pd.DataFrame:
    df = yf.download(
        ticker, start=start, end=end, interval=interval, progress=False,
        auto_adjust=True, session=_session(),
    )
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    if df.empty:
        raise ValueError(f"no price data returned for {ticker} ({start} - {end})")
    return df.dropna()


def get_latest_price(ticker: str) -> float:
    df = yf.download(
        ticker, period="1d", interval="1m", progress=False,
        auto_adjust=True, session=_session(),
    )
    if df.empty:
        raise ValueError(f"no live price data available for {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return float(df["Close"].iloc[-1])
