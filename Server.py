from mcp.server import MCPServer  # mcp 2.x (was FastMCP in 1.x)
import yfinance as yf
from tradingview_ta import TA_Handler

mcp = MCPServer("Trading Assistant")

VALID_INTERVALS = ["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1W", "1M"]

# Raw indicator values worth returning (the full set is very large).
KEY_INDICATORS = [
    "open", "high", "low", "close", "volume", "change",
    "RSI", "MACD.macd", "MACD.signal", "Stoch.K", "Stoch.D", "ADX", "CCI20",
    "EMA20", "EMA50", "EMA200", "SMA20", "SMA50", "SMA200",
    "BB.upper", "BB.lower", "Pivot.M.Classic.Middle",
]


@mcp.tool()
def market_data(symbol: str) -> str:
    """Get historical market prices from Yahoo Finance (Yahoo symbols, e.g. AAPL, BTC-USD, EURUSD=X)."""
    data = yf.Ticker(symbol).history(period="1mo")
    return data.tail(10).to_string()


@mcp.tool()
def tradingview_analysis(symbol: str, exchange: str, screener: str, interval: str = "1d") -> str:
    """Get TradingView technical analysis (Buy/Sell/Neutral rating, oscillators,
    moving averages and key indicator values) for a symbol.

    Args:
        symbol: TradingView ticker, e.g. "AAPL", "BTCUSDT", "EURUSD".
        exchange: TradingView exchange, e.g. "NASDAQ", "NYSE", "BINANCE", "FX_IDC".
        screener: Market screener, e.g. "america", "crypto", "forex", "india", "malaysia".
        interval: One of 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1W, 1M.
    """
    if interval not in VALID_INTERVALS:
        return f"Invalid interval '{interval}'. Use one of: {', '.join(VALID_INTERVALS)}"

    try:
        handler = TA_Handler(
            symbol=symbol.upper(),
            exchange=exchange.upper(),
            screener=screener.lower(),
            interval=interval,
            timeout=10,
        )
        analysis = handler.get_analysis()
    except Exception as e:
        return f"TradingView request failed for {exchange}:{symbol}: {e}"

    if analysis is None:
        return f"No analysis available for {exchange}:{symbol}."

    def counts(d):
        return f"{d['RECOMMENDATION']} (buy {d['BUY']}, neutral {d['NEUTRAL']}, sell {d['SELL']})"

    lines = [
        f"{analysis.exchange}:{analysis.symbol} [{analysis.screener}] interval {analysis.interval}",
        f"Summary:         {counts(analysis.summary)}",
        f"Oscillators:     {counts(analysis.oscillators)}",
        f"Moving averages: {counts(analysis.moving_averages)}",
        "",
        "Oscillator signals:",
    ]
    lines += [f"  {k}: {v}" for k, v in analysis.oscillators["COMPUTE"].items()]
    lines.append("Moving average signals:")
    lines += [f"  {k}: {v}" for k, v in analysis.moving_averages["COMPUTE"].items()]
    lines.append("Indicator values:")
    lines += [
        f"  {k}: {analysis.indicators[k]}"
        for k in KEY_INDICATORS
        if analysis.indicators.get(k) is not None
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
