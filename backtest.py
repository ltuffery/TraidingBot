import yfinance as yf
import json
import os
from datetime import datetime, timezone

CONFIG = {
    "symbols":   ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN"],
    "period":    "6mo",   # 7d / 1mo / 3mo / 6mo / 1y / 2y
    "interval":  "1h",    # 1m / 5m / 15m / 30m / 1h / 1d
    "cash":      1000,   # Capital de depart
    "stake_pct": 0.10,    # % du capital par trade (10%)
    "report_path": "backtest_report.json"
}

def should_buy(df, i):
    # TODO: remplace par vraie stratégie
    if i < 20:
        return False
    
    close   = df["Close"].iloc[i]
    ma20    = df["Close"].iloc[i-20:i].mean()
    
    return close > ma20


def should_sell(df, i, buy_price):
    # TODO: remplace par vraie stratégie
    close = df["Close"].iloc[i]
    
    take_profit = buy_price * 1.03   # +3%
    stop_loss   = buy_price * 0.98   # -2%
    
    return close >= take_profit or close <= stop_loss


def run_backtest_symbol(symbol, df, cash, stake_pct):
    portfolio_cash    = cash
    position          = None   # {"shares": x, "buy_price": y, "buy_time": z}
    trades            = []
    equity_curve      = []

    for i in range(len(df)):
        row        = df.iloc[i]
        close      = float(row["Close"])
        timestamp  = str(df.index[i])

        equity = portfolio_cash
        if position:
            equity += position["shares"] * close
        equity_curve.append({"time": timestamp, "equity": round(equity, 2)})

        if position is None:
            if should_buy(df, i):
                amount  = portfolio_cash * stake_pct
                shares  = amount / close
                portfolio_cash -= amount
                position = {
                    "shares":    shares,
                    "buy_price": close,
                    "buy_time":  timestamp
                }

        else:
            if should_sell(df, i, position["buy_price"]):
                sell_value     = position["shares"] * close
                portfolio_cash += sell_value
                pnl            = sell_value - (position["shares"] * position["buy_price"])
                pnl_pct        = (close - position["buy_price"]) / position["buy_price"] * 100

                trades.append({
                    "buy_time":  position["buy_time"],
                    "sell_time": timestamp,
                    "buy_price": round(position["buy_price"], 4),
                    "sell_price": round(close, 4),
                    "shares":    round(position["shares"], 6),
                    "pnl":       round(pnl, 2),
                    "pnl_pct":   round(pnl_pct, 2),
                    "result":    "win" if pnl > 0 else "loss"
                })
                position = None

    if position:
        close      = float(df["Close"].iloc[-1])
        sell_value = position["shares"] * close
        portfolio_cash += sell_value
        pnl        = sell_value - (position["shares"] * position["buy_price"])
        pnl_pct    = (close - position["buy_price"]) / position["buy_price"] * 100
        trades.append({
            "buy_time":   position["buy_time"],
            "sell_time":  "end_of_period",
            "buy_price":  round(position["buy_price"], 4),
            "sell_price": round(close, 4),
            "shares":     round(position["shares"], 6),
            "pnl":        round(pnl, 2),
            "pnl_pct":    round(pnl_pct, 2),
            "result":     "win" if pnl > 0 else "loss"
        })

    final_equity  = portfolio_cash
    total_return  = (final_equity - cash) / cash * 100
    wins          = [t for t in trades if t["result"] == "win"]
    losses        = [t for t in trades if t["result"] == "loss"]
    win_rate      = len(wins) / len(trades) * 100 if trades else 0
    avg_win       = sum(t["pnl_pct"] for t in wins)   / len(wins)   if wins   else 0
    avg_loss      = sum(t["pnl_pct"] for t in losses) / len(losses) if losses else 0

    peak     = cash
    max_dd   = 0
    for point in equity_curve:
        if point["equity"] > peak:
            peak = point["equity"]
        dd = (peak - point["equity"]) / peak * 100
        if dd > max_dd:
            max_dd = dd

    return {
        "symbol":         symbol,
        "initial_cash":   cash,
        "final_equity":   round(final_equity, 2),
        "total_return":   round(total_return, 2),
        "total_trades":   len(trades),
        "wins":           len(wins),
        "losses":         len(losses),
        "win_rate":       round(win_rate, 2),
        "avg_win_pct":    round(avg_win, 2),
        "avg_loss_pct":   round(avg_loss, 2),
        "max_drawdown":   round(max_dd, 2),
        "trades":         trades,
        "equity_curve":   equity_curve
    }


def main():
    print(f"Backtest demarre — {CONFIG['period']} / {CONFIG['interval']}")
    print(f"   Symboles : {CONFIG['symbols']}\n")

    results   = []
    errors    = []

    for symbol in CONFIG["symbols"]:
        print(f"Telechargement {symbol}...", end=" ")
        try:
            df = yf.download(
                symbol,
                period=CONFIG["period"],
                interval=CONFIG["interval"],
                progress=False,
                auto_adjust=True
            )

            # Fix colonnes multi-index yfinance
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            if df.empty:
                print("donnees vides")
                errors.append({"symbol": symbol, "error": "Donnees vides"})
                continue

            print(f"{len(df)} bougies")

            result = run_backtest_symbol(
                symbol, df,
                CONFIG["cash"],
                CONFIG["stake_pct"]
            )
            results.append(result)

            print(f"     → Return: {result['total_return']:+.2f}% | "
                  f"Trades: {result['total_trades']} | "
                  f"WinRate: {result['win_rate']:.1f}% | "
                  f"MaxDD: {result['max_drawdown']:.1f}%")

        except Exception as e:
            print(f"Erreur : {e}")
            errors.append({"symbol": symbol, "error": str(e)})

    if results:
        avg_return  = sum(r["total_return"] for r in results) / len(results)
        avg_winrate = sum(r["win_rate"]     for r in results) / len(results)
        avg_dd      = sum(r["max_drawdown"] for r in results) / len(results)
    else:
        avg_return = avg_winrate = avg_dd = 0

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": CONFIG,
        "summary": {
            "symbols_tested":  len(results),
            "avg_return_pct":  round(avg_return,  2),
            "avg_win_rate":    round(avg_winrate, 2),
            "avg_drawdown":    round(avg_dd,      2),
        },
        "results": results,
        "errors":  errors
    }

    with open(CONFIG["report_path"], "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nRapport sauvegarde : {CONFIG['report_path']}")
    print(f"   Moyenne return : {avg_return:+.2f}% | "
          f"WinRate : {avg_winrate:.1f}% | "
          f"MaxDD : {avg_dd:.1f}%")


if __name__ == "__main__":
    import pandas as pd
    main()

