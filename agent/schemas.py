TOOL_SCHEMAS = [
    {
        "name": "get_stock_quote",
        "description": (
            "Get the current stock quote and key fundamental metrics for a NYSE-listed stock. "
            "Returns price, daily change, volume, market cap, P/E ratio, EPS, dividend yield, "
            "52-week high/low, moving averages (50d/200d), beta, sector, and industry."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "NYSE stock ticker symbol, e.g. AAPL, MSFT, JPM, GS, BAC, NVDA",
                }
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "get_historical_prices",
        "description": (
            "Get historical price data for a NYSE stock. Returns summary stats (high, low, return) "
            "and the 10 most recent daily closes. Use this to understand price trends over time."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "NYSE stock ticker symbol",
                },
                "period": {
                    "type": "string",
                    "enum": ["1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd"],
                    "description": "Time period for historical data. Default: 1y",
                },
                "interval": {
                    "type": "string",
                    "enum": ["1d", "1wk", "1mo"],
                    "description": "Data frequency. Default: 1d (daily)",
                },
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "calculate_technical_indicators",
        "description": (
            "Calculate technical analysis indicators for a NYSE stock. Returns: RSI-14, MACD (line, "
            "signal, histogram), SMA-20/50/200, EMA-12/26, Bollinger Bands (upper/middle/lower, "
            "bandwidth, price position), and a list of buy/sell signals with explanations."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "NYSE stock ticker symbol",
                },
                "period": {
                    "type": "string",
                    "enum": ["3mo", "6mo", "1y", "2y"],
                    "description": "Lookback period for indicator calculation. Default: 1y",
                },
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "simulate_portfolio",
        "description": (
            "Simulate historical portfolio performance for a custom allocation of NYSE stocks. "
            "Returns: total return, annualized return, annualized volatility, Sharpe ratio, "
            "max drawdown, best/worst month, final portfolio value, and comparison vs S&P 500. "
            "Weights must sum to approximately 1.0."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "allocations": {
                    "type": "object",
                    "description": (
                        "Ticker-to-weight mapping where weights sum to ~1.0. "
                        'Example: {"AAPL": 0.3, "MSFT": 0.3, "JPM": 0.4}'
                    ),
                    "additionalProperties": {"type": "number"},
                },
                "start_date": {
                    "type": "string",
                    "description": "Portfolio start date in YYYY-MM-DD format",
                },
                "end_date": {
                    "type": "string",
                    "description": "Portfolio end date in YYYY-MM-DD format. Defaults to today.",
                },
                "initial_investment": {
                    "type": "number",
                    "description": "Starting investment amount in USD. Default: 10000",
                },
            },
            "required": ["allocations", "start_date"],
        },
    },
    {
        "name": "compare_stocks",
        "description": (
            "Compare 2 to 6 NYSE stocks side by side. Returns: normalized price performance "
            "(rebased to 100), annualized volatility per stock, correlation matrix, and "
            "fundamental metrics (P/E ratio, market cap, dividend yield)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tickers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of 2-6 NYSE ticker symbols to compare",
                },
                "period": {
                    "type": "string",
                    "enum": ["1mo", "3mo", "6mo", "1y", "2y", "5y"],
                    "description": "Time period for comparison. Default: 1y",
                },
            },
            "required": ["tickers"],
        },
    },
    {
        "name": "get_market_overview",
        "description": (
            "Get the current US stock market overview. Returns: major index levels and daily changes "
            "(S&P 500, Dow Jones, NASDAQ, Russell 2000, VIX), and 5-day sector performance "
            "for key NYSE sectors (Technology, Financials, Energy, Healthcare, Industrials, etc.)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "search_stock",
        "description": (
            "Search for NYSE-listed stocks by company name or partial ticker. "
            "Use this when the user provides a company name instead of a ticker symbol. "
            "Returns matching stocks with their ticker, exchange, and sector."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Company name or partial ticker, e.g. 'Apple', 'Goldman Sachs', 'JPM'",
                }
            },
            "required": ["query"],
        },
    },
]
