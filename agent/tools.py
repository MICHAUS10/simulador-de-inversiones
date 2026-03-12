"""
Tool implementations for the NYSE Stock Analyzer agent.
All functions return plain dicts that are JSON-serializable.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_round(value, decimals: int = 2):
    """Round a numeric value, returning None if value is NaN/None."""
    if value is None:
        return None
    try:
        f = float(value)
        if np.isnan(f):
            return None
        return round(f, decimals)
    except (TypeError, ValueError):
        return None


def _download_prices(tickers: list[str], start: str, end: str | None = None) -> pd.DataFrame:
    """Download adjusted close prices per ticker, returning a clean DataFrame."""
    series: dict[str, pd.Series] = {}
    for ticker in tickers:
        try:
            hist = yf.Ticker(ticker).history(
                start=start,
                end=end,
                auto_adjust=True,
            )
            if not hist.empty:
                series[ticker] = hist["Close"]
        except Exception:
            pass
    if not series:
        return pd.DataFrame()
    return pd.DataFrame(series).dropna()


# ---------------------------------------------------------------------------
# Tool: get_stock_quote
# ---------------------------------------------------------------------------

def get_stock_quote(ticker: str) -> dict[str, Any]:
    """Return current quote and fundamental metrics for a NYSE stock."""
    ticker = ticker.upper().strip()
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if price is None:
            return {"error": f"Could not fetch data for '{ticker}'. Check the ticker symbol."}

        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose", price)
        change = price - prev_close
        change_pct = (change / prev_close * 100) if prev_close else 0

        return {
            "ticker": ticker,
            "company_name": info.get("longName", "N/A"),
            "exchange": info.get("exchange", "N/A"),
            "current_price": _safe_round(price),
            "change": _safe_round(change),
            "change_percent": _safe_round(change_pct),
            "volume": info.get("volume"),
            "average_volume_10d": info.get("averageVolume10days"),
            "market_cap": info.get("marketCap"),
            "pe_ratio_ttm": _safe_round(info.get("trailingPE")),
            "forward_pe": _safe_round(info.get("forwardPE")),
            "eps_ttm": _safe_round(info.get("trailingEps")),
            "dividend_yield_pct": _safe_round((info.get("dividendYield") or 0) * 100),
            "52_week_high": _safe_round(info.get("fiftyTwoWeekHigh")),
            "52_week_low": _safe_round(info.get("fiftyTwoWeekLow")),
            "sma_50d": _safe_round(info.get("fiftyDayAverage")),
            "sma_200d": _safe_round(info.get("twoHundredDayAverage")),
            "beta": _safe_round(info.get("beta")),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "description": (info.get("longBusinessSummary") or "")[:400] or "N/A",
        }
    except Exception as exc:
        return {"error": f"Failed to fetch quote for '{ticker}': {exc}"}


# ---------------------------------------------------------------------------
# Tool: get_historical_prices
# ---------------------------------------------------------------------------

def get_historical_prices(
    ticker: str,
    period: str = "1y",
    interval: str = "1d",
) -> dict[str, Any]:
    """Return historical price summary and recent closes."""
    ticker = ticker.upper().strip()
    try:
        hist = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=True)
        if hist.empty:
            return {"error": f"No historical data found for '{ticker}'."}

        closes = hist["Close"]
        period_return = (closes.iloc[-1] / closes.iloc[0] - 1) * 100

        return {
            "ticker": ticker,
            "period": period,
            "interval": interval,
            "data_points": len(hist),
            "start_date": str(hist.index[0].date()),
            "end_date": str(hist.index[-1].date()),
            "latest_close": _safe_round(closes.iloc[-1]),
            "period_high": _safe_round(closes.max()),
            "period_low": _safe_round(closes.min()),
            "period_return_pct": _safe_round(period_return),
            "average_daily_volume": int(hist["Volume"].mean()),
            "recent_10_closes": {
                str(date.date()): _safe_round(price)
                for date, price in closes.tail(10).items()
            },
        }
    except Exception as exc:
        return {"error": f"Failed to fetch historical data for '{ticker}': {exc}"}


# ---------------------------------------------------------------------------
# Tool: calculate_technical_indicators
# ---------------------------------------------------------------------------

def calculate_technical_indicators(
    ticker: str,
    period: str = "1y",
) -> dict[str, Any]:
    """Calculate RSI, MACD, SMA/EMA, and Bollinger Bands for a stock."""
    ticker = ticker.upper().strip()
    try:
        hist = yf.Ticker(ticker).history(period=period, auto_adjust=True)
        if hist.empty or len(hist) < 26:
            return {"error": f"Insufficient data for technical analysis of '{ticker}'. Need at least 26 data points."}

        closes = hist["Close"]
        current_price = float(closes.iloc[-1])

        # --- Moving Averages ---
        sma_20 = closes.rolling(20).mean()
        sma_50 = closes.rolling(50).mean()
        sma_200 = closes.rolling(200).mean() if len(closes) >= 200 else None

        ema_12 = closes.ewm(span=12, adjust=False).mean()
        ema_26 = closes.ewm(span=26, adjust=False).mean()

        # --- MACD ---
        macd_line = ema_12 - ema_26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        macd_histogram = macd_line - signal_line

        # --- RSI-14 ---
        delta = closes.diff()
        gain = delta.where(delta > 0, 0.0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else None

        # --- Bollinger Bands (20-period, 2σ) ---
        bb_mid = closes.rolling(20).mean()
        bb_std = closes.rolling(20).std()
        bb_upper = bb_mid + 2 * bb_std
        bb_lower = bb_mid - 2 * bb_std

        cur_bb_upper = float(bb_upper.iloc[-1])
        cur_bb_lower = float(bb_lower.iloc[-1])
        cur_bb_mid = float(bb_mid.iloc[-1])
        bb_bw = (cur_bb_upper - cur_bb_lower) / cur_bb_mid * 100
        bb_pos = (current_price - cur_bb_lower) / (cur_bb_upper - cur_bb_lower) * 100

        cur_sma_20 = float(sma_20.iloc[-1])
        cur_sma_50 = float(sma_50.iloc[-1])
        cur_macd = float(macd_line.iloc[-1])
        cur_signal = float(signal_line.iloc[-1])

        # --- Signal synthesis ---
        signals: list[str] = []

        if current_rsi:
            if current_rsi > 70:
                signals.append(f"RSI {current_rsi:.1f} → Overbought: consider trimming or waiting for pullback")
            elif current_rsi < 30:
                signals.append(f"RSI {current_rsi:.1f} → Oversold: potential buying opportunity")
            else:
                signals.append(f"RSI {current_rsi:.1f} → Neutral (30–70 range)")

        if current_price > cur_sma_20 > cur_sma_50:
            signals.append("Price > SMA20 > SMA50 → Short and medium-term bullish trend")
        elif current_price < cur_sma_20 < cur_sma_50:
            signals.append("Price < SMA20 < SMA50 → Short and medium-term bearish trend")
        else:
            signals.append("Mixed SMA alignment → No clear directional trend from moving averages")

        if cur_macd > cur_signal:
            signals.append("MACD above signal line → Bullish momentum")
        else:
            signals.append("MACD below signal line → Bearish momentum")

        if bb_pos > 80:
            signals.append(f"Price at {bb_pos:.0f}% of Bollinger Band range → Near upper band, potentially overbought")
        elif bb_pos < 20:
            signals.append(f"Price at {bb_pos:.0f}% of Bollinger Band range → Near lower band, potentially oversold")

        # --- Chart data (weekly-sampled for manageable payload) ---
        weekly_idx = closes.resample("W").last().index
        def _sample(series: pd.Series) -> list:
            return [_safe_round(v) for v in series.reindex(weekly_idx, method="nearest").values]

        chart_data = {
            "type": "technical",
            "ticker": ticker,
            "dates": [str(d.date()) for d in weekly_idx],
            "prices": _sample(closes),
            "sma_20": _sample(sma_20),
            "sma_50": _sample(sma_50),
            "bb_upper": _sample(bb_upper),
            "bb_lower": _sample(bb_lower),
        }

        result: dict[str, Any] = {
            "ticker": ticker,
            "period_analyzed": period,
            "current_price": _safe_round(current_price),
            "moving_averages": {
                "sma_20": _safe_round(cur_sma_20),
                "sma_50": _safe_round(cur_sma_50),
                "ema_12": _safe_round(float(ema_12.iloc[-1])),
                "ema_26": _safe_round(float(ema_26.iloc[-1])),
            },
            "macd": {
                "macd_line": _safe_round(cur_macd, 4),
                "signal_line": _safe_round(float(signal_line.iloc[-1]), 4),
                "histogram": _safe_round(float(macd_histogram.iloc[-1]), 4),
                "bullish": cur_macd > cur_signal,
            },
            "rsi_14": _safe_round(current_rsi),
            "bollinger_bands": {
                "upper": _safe_round(cur_bb_upper),
                "middle": _safe_round(cur_bb_mid),
                "lower": _safe_round(cur_bb_lower),
                "bandwidth_pct": _safe_round(bb_bw),
                "price_position_pct": _safe_round(bb_pos),
            },
            "signals": signals,
            "chart_data": chart_data,
        }

        if sma_200 is not None and not pd.isna(sma_200.iloc[-1]):
            result["moving_averages"]["sma_200"] = _safe_round(float(sma_200.iloc[-1]))

        return result

    except Exception as exc:
        return {"error": f"Technical analysis failed for '{ticker}': {exc}"}


# ---------------------------------------------------------------------------
# Tool: simulate_portfolio
# ---------------------------------------------------------------------------

def simulate_portfolio(
    allocations: dict[str, float],
    start_date: str,
    end_date: str | None = None,
    initial_investment: float = 10_000.0,
) -> dict[str, Any]:
    """Simulate historical portfolio performance vs the S&P 500 benchmark."""
    try:
        if not allocations:
            return {"error": "No allocations provided."}

        tickers = [t.upper().strip() for t in allocations]
        weights_raw = np.array([allocations[t] for t in allocations])
        weight_sum = float(weights_raw.sum())

        if abs(weight_sum - 1.0) > 0.05:
            return {
                "error": f"Portfolio weights sum to {weight_sum:.3f}. They must sum to approximately 1.0."
            }
        weights = weights_raw / weight_sum  # normalize

        end = end_date or datetime.now().strftime("%Y-%m-%d")

        # Download portfolio stocks + S&P 500 benchmark
        all_tickers = tickers + ["^GSPC"]
        price_df = _download_prices(all_tickers, start_date, end)

        if price_df.empty:
            return {"error": "No price data downloaded. Verify tickers and date range."}

        missing = [t for t in tickers if t not in price_df.columns]
        if missing:
            return {"error": f"Could not download data for: {', '.join(missing)}"}

        portfolio_prices = price_df[tickers]
        portfolio_returns = portfolio_prices.pct_change().dropna()

        # Align weights to available tickers
        aligned_weights = np.array([weights[tickers.index(t)] for t in portfolio_prices.columns])
        aligned_weights /= aligned_weights.sum()

        port_ret = (portfolio_returns * aligned_weights).sum(axis=1)
        port_cum = (1 + port_ret).cumprod()

        # Benchmark
        bench_cum = None
        bench_total = None
        if "^GSPC" in price_df.columns:
            bench_ret = price_df["^GSPC"].pct_change().dropna()
            bench_ret = bench_ret.reindex(port_ret.index).fillna(0)
            bench_cum = (1 + bench_ret).cumprod()
            bench_total = float(bench_cum.iloc[-1]) - 1

        # Metrics
        trading_days = len(port_ret)
        years = trading_days / 252
        total_return = float(port_cum.iloc[-1]) - 1
        ann_return = (1 + total_return) ** (1 / years) - 1 if years >= 1 else total_return
        volatility = float(port_ret.std()) * np.sqrt(252)
        sharpe = (ann_return - 0.05) / volatility if volatility > 0 else 0.0

        rolling_max = port_cum.expanding().max()
        drawdowns = port_cum / rolling_max - 1
        max_drawdown = float(drawdowns.min())

        monthly = port_ret.resample("ME").apply(lambda x: float((1 + x).prod() - 1))
        best_month = float(monthly.max()) if not monthly.empty else 0.0
        worst_month = float(monthly.min()) if not monthly.empty else 0.0

        # Chart data (weekly samples)
        port_weekly = port_cum.resample("W").last()
        chart_data: dict[str, Any] = {
            "type": "portfolio_performance",
            "dates": [str(d.date()) for d in port_weekly.index],
            "portfolio": [round(float(v) * initial_investment, 2) for v in port_weekly.values],
            "portfolio_label": "My Portfolio",
        }
        if bench_cum is not None:
            bench_weekly = bench_cum.resample("W").last().reindex(port_weekly.index).ffill()
            chart_data["benchmark"] = [round(float(v) * initial_investment, 2) for v in bench_weekly.values]
            chart_data["benchmark_label"] = "S&P 500"

        result: dict[str, Any] = {
            "portfolio_metrics": {
                "total_return": f"{total_return:.2%}",
                "annualized_return": f"{ann_return:.2%}",
                "annualized_volatility": f"{volatility:.2%}",
                "sharpe_ratio": round(sharpe, 2),
                "max_drawdown": f"{max_drawdown:.2%}",
                "best_month": f"{best_month:.2%}",
                "worst_month": f"{worst_month:.2%}",
                "initial_investment": f"${initial_investment:,.2f}",
                "final_value": f"${initial_investment * (1 + total_return):,.2f}",
            },
            "period": {
                "start_date": start_date,
                "end_date": end,
                "trading_days": trading_days,
                "years": round(years, 1),
            },
            "allocations": {t: f"{w:.1%}" for t, w in zip(tickers, aligned_weights)},
            "chart_data": chart_data,
        }

        if bench_total is not None:
            result["vs_sp500"] = {
                "sp500_total_return": f"{bench_total:.2%}",
                "portfolio_alpha": f"{total_return - bench_total:.2%}",
                "outperformed": bool(total_return > bench_total),
            }

        return result

    except Exception as exc:
        return {"error": f"Portfolio simulation failed: {exc}"}


# ---------------------------------------------------------------------------
# Tool: compare_stocks
# ---------------------------------------------------------------------------

def compare_stocks(tickers: list[str], period: str = "1y") -> dict[str, Any]:
    """Compare 2–6 NYSE stocks by performance, volatility, correlation, and fundamentals."""
    tickers = [t.upper().strip() for t in tickers[:6]]
    try:
        # Price data
        price_df = _download_prices(tickers, _period_to_start(period))
        if price_df.empty:
            return {"error": "No price data available for comparison."}

        available = [t for t in tickers if t in price_df.columns]
        if len(available) < 2:
            return {"error": "Need at least 2 valid tickers for comparison."}

        price_df = price_df[available]
        normalized = price_df / price_df.iloc[0] * 100

        returns = price_df.pct_change().dropna()
        total_returns = {
            t: f"{float(price_df[t].iloc[-1] / price_df[t].iloc[0] - 1):.2%}"
            for t in available
        }
        volatilities = {
            t: f"{float(returns[t].std() * np.sqrt(252)):.2%}"
            for t in available
        }

        # Correlation matrix
        corr = returns.corr()
        correlation: dict[str, dict[str, float]] = {
            row: {col: round(float(corr.loc[row, col]), 3) for col in available}
            for row in available
        }

        # Fundamentals per ticker
        fundamentals: dict[str, dict] = {}
        for t in available:
            try:
                info = yf.Ticker(t).info
                fundamentals[t] = {
                    "company": info.get("longName", t),
                    "pe_ratio": _safe_round(info.get("trailingPE")),
                    "market_cap_B": _safe_round((info.get("marketCap") or 0) / 1e9, 1),
                    "dividend_yield_pct": _safe_round((info.get("dividendYield") or 0) * 100),
                    "beta": _safe_round(info.get("beta")),
                    "sector": info.get("sector", "N/A"),
                }
            except Exception:
                fundamentals[t] = {}

        # Chart data (weekly)
        weekly = normalized.resample("W").last()
        chart_data: dict[str, Any] = {
            "type": "stock_comparison",
            "dates": [str(d.date()) for d in weekly.index],
            "tickers": {
                t: [_safe_round(v) for v in weekly[t].values]
                for t in available
                if t in weekly.columns
            },
        }

        return {
            "period": period,
            "tickers_compared": available,
            "total_returns": total_returns,
            "annualized_volatility": volatilities,
            "correlation_matrix": correlation,
            "fundamentals": fundamentals,
            "chart_data": chart_data,
        }

    except Exception as exc:
        return {"error": f"Comparison failed: {exc}"}


def _period_to_start(period: str) -> str:
    """Convert yfinance period string to a start date."""
    from dateutil.relativedelta import relativedelta

    today = datetime.now()
    mapping = {
        "1mo": relativedelta(months=1),
        "3mo": relativedelta(months=3),
        "6mo": relativedelta(months=6),
        "1y": relativedelta(years=1),
        "2y": relativedelta(years=2),
        "5y": relativedelta(years=5),
    }
    delta = mapping.get(period, relativedelta(years=1))
    return (today - delta).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Tool: get_market_overview
# ---------------------------------------------------------------------------

def get_market_overview() -> dict[str, Any]:
    """Return US market indices and sector ETF performance."""
    indices = {
        "^GSPC": "S&P 500",
        "^DJI": "Dow Jones Industrial",
        "^IXIC": "NASDAQ Composite",
        "^RUT": "Russell 2000",
        "^VIX": "VIX (Fear Index)",
    }
    sectors = {
        "XLK": "Technology",
        "XLF": "Financials",
        "XLE": "Energy",
        "XLV": "Healthcare",
        "XLI": "Industrials",
        "XLY": "Consumer Discretionary",
        "XLP": "Consumer Staples",
        "XLB": "Materials",
        "XLRE": "Real Estate",
    }

    overview: dict[str, Any] = {}
    for symbol, name in indices.items():
        try:
            hist = yf.Ticker(symbol).history(period="5d")
            if len(hist) >= 2:
                cur = float(hist["Close"].iloc[-1])
                prev = float(hist["Close"].iloc[-2])
                chg = cur - prev
                overview[name] = {
                    "value": round(cur, 2),
                    "change": round(chg, 2),
                    "change_pct": f"{chg / prev * 100:+.2f}%",
                    "direction": "▲" if chg > 0 else "▼",
                }
        except Exception:
            pass

    sector_perf: dict[str, str] = {}
    for symbol, name in sectors.items():
        try:
            hist = yf.Ticker(symbol).history(period="5d")
            if len(hist) >= 2:
                ret = float(hist["Close"].iloc[-1]) / float(hist["Close"].iloc[0]) - 1
                sector_perf[name] = f"{ret * 100:+.2f}%"
        except Exception:
            pass

    return {
        "major_indices": overview,
        "sector_performance_5d": sector_perf,
        "data_as_of": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "note": "Data sourced from Yahoo Finance. May be delayed 15–20 minutes.",
    }


# ---------------------------------------------------------------------------
# Tool: search_stock
# ---------------------------------------------------------------------------

def search_stock(query: str) -> dict[str, Any]:
    """Search NYSE-listed stocks by company name or partial ticker."""
    try:
        search = yf.Search(query, max_results=10)
        quotes = getattr(search, "quotes", []) or []

        stocks = []
        for q in quotes:
            exchange = q.get("exchange", "")
            quote_type = q.get("quoteType", "")
            # Filter for US equity listings
            if exchange in ("NYQ", "NMS", "NGM", "PCX", "BTS") or quote_type == "EQUITY":
                stocks.append({
                    "ticker": q.get("symbol", ""),
                    "company_name": q.get("longname") or q.get("shortname", ""),
                    "exchange": exchange,
                    "sector": q.get("sector", ""),
                    "industry": q.get("industry", ""),
                })

        if not stocks:
            # Fallback: treat query as a direct ticker
            try:
                info = yf.Ticker(query.upper()).info
                if info and info.get("longName"):
                    stocks = [{
                        "ticker": query.upper(),
                        "company_name": info.get("longName", ""),
                        "exchange": info.get("exchange", ""),
                        "sector": info.get("sector", ""),
                        "industry": info.get("industry", ""),
                    }]
            except Exception:
                pass

        return {
            "query": query,
            "results": stocks[:6],
            "count": len(stocks),
        }

    except Exception as exc:
        return {"error": f"Search failed: {exc}"}


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def execute_tool(name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
    """Route a tool call by name to the appropriate implementation."""
    dispatch = {
        "get_stock_quote": lambda i: get_stock_quote(i["ticker"]),
        "get_historical_prices": lambda i: get_historical_prices(
            i["ticker"],
            i.get("period", "1y"),
            i.get("interval", "1d"),
        ),
        "calculate_technical_indicators": lambda i: calculate_technical_indicators(
            i["ticker"],
            i.get("period", "1y"),
        ),
        "simulate_portfolio": lambda i: simulate_portfolio(
            i["allocations"],
            i["start_date"],
            i.get("end_date"),
            float(i.get("initial_investment", 10_000)),
        ),
        "compare_stocks": lambda i: compare_stocks(
            i["tickers"],
            i.get("period", "1y"),
        ),
        "get_market_overview": lambda _: get_market_overview(),
        "search_stock": lambda i: search_stock(i["query"]),
    }
    handler = dispatch.get(name)
    if handler is None:
        return {"error": f"Unknown tool: '{name}'"}
    return handler(tool_input)
