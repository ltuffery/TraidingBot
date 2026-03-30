import yfinance as yf
import json
import os
from datetime import datetime, timezone

CONFIG = {
    "symbols":   ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN", "AXTI", "V"],
    "period":    "6mo",   # 7d / 1mo / 3mo / 6mo / 1y / 2y
    "interval":  "1h",    # 1m / 5m / 15m / 30m / 1h / 1d
    "cash":      100,   # Capital de depart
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
    stop_loss   = buy_price * 0.95   # -5%
    
    return close >= take_profit or close <= stop_loss


def run_backtest_multi_symbol(symbols_data, cash, stake_pct):
    portfolio_cash    = cash
    positions         = {s: None for s in symbols_data}  # {"AAPL": df, "MSFT": None, ...}
    trades            = {s: [] for s in symbols_data}
    equity_curve      = []

    max_len = max(len(df) for df in symbols_data.values())
    symbols_list = list(symbols_data.keys())

    for i in range(max_len):
        timestamp = None
        capital_in_positions = 0
        
        for symbol in symbols_list:
            df = symbols_data[symbol]
            if i >= len(df):
                continue
                
            row   = df.iloc[i]
            close = float(row["Close"])
            if timestamp is None:
                timestamp = str(df.index[i])
            
            position = positions[symbol]
            if position:
                capital_in_positions += position["shares"] * close

        equity = portfolio_cash + capital_in_positions
        if timestamp:
            equity_curve.append({"time": timestamp, "equity": round(equity, 2)})

        for symbol in symbols_list:
            df = symbols_data[symbol]
            if i >= len(df):
                continue
                
            row   = df.iloc[i]
            close = float(row["Close"])
            timestamp = str(df.index[i])
            position = positions[symbol]

            if position is None:
                if should_buy(df, i):
                    amount  = (portfolio_cash / len(symbols_list)) * stake_pct
                    shares  = amount / close
                    portfolio_cash -= amount
                    positions[symbol] = {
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

                    trades[symbol].append({
                        "buy_time":  position["buy_time"],
                        "sell_time": timestamp,
                        "buy_price": round(position["buy_price"], 4),
                        "sell_price": round(close, 4),
                        "shares":    round(position["shares"], 6),
                        "pnl":       round(pnl, 2),
                        "pnl_pct":   round(pnl_pct, 2),
                        "result":    "win" if pnl > 0 else "loss"
                    })
                    positions[symbol] = None

    for symbol in symbols_list:
        df = symbols_data[symbol]
        position = positions[symbol]
        if position:
            close      = float(df["Close"].iloc[-1])
            sell_value = position["shares"] * close
            portfolio_cash += sell_value
            pnl        = sell_value - (position["shares"] * position["buy_price"])
            pnl_pct    = (close - position["buy_price"]) / position["buy_price"] * 100
            trades[symbol].append({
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

    final_equity  = portfolio_cash

    results = {}
    for symbol in symbols_list:
        symbol_trades = trades[symbol]
        total_return  = (final_equity - cash) / cash * 100
        wins          = [t for t in symbol_trades if t["result"] == "win"]
        losses        = [t for t in symbol_trades if t["result"] == "loss"]
        win_rate      = len(wins) / len(symbol_trades) * 100 if symbol_trades else 0
        avg_win       = sum(t["pnl_pct"] for t in wins)   / len(wins)   if wins   else 0
        avg_loss      = sum(t["pnl_pct"] for t in losses) / len(losses) if losses else 0

        results[symbol] = {
            "symbol":         symbol,
            "total_trades":   len(symbol_trades),
            "wins":           len(wins),
            "losses":         len(losses),
            "win_rate":       round(win_rate, 2),
            "avg_win_pct":    round(avg_win, 2),
            "avg_loss_pct":   round(avg_loss, 2),
            "trades":         symbol_trades
        }

    peak     = cash
    max_dd   = 0
    for point in equity_curve:
        if point["equity"] > peak:
            peak = point["equity"]
        dd = (peak - point["equity"]) / peak * 100
        if dd > max_dd:
            max_dd = dd

    return {
        "initial_cash":   cash,
        "final_equity":   round(final_equity, 2),
        "total_return":   round((final_equity - cash) / cash * 100, 2),
        "max_drawdown":   round(max_dd, 2),
        "results_by_symbol": results,
        "equity_curve":   equity_curve
    }


def main():
    print(f"Backtest demarre — {CONFIG['period']} / {CONFIG['interval']}")
    print(f"   Symboles : {CONFIG['symbols']}\n")

    symbols_data = {}
    errors       = []

    # Charger les donnees pour TOUS les symboles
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

            # Fix col multi-index yfinance
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            if df.empty:
                print("donnees vides")
                errors.append({"symbol": symbol, "error": "Donnees vides"})
                continue

            print(f"{len(df)} bougies")
            symbols_data[symbol] = df

        except Exception as e:
            print(f"Erreur : {e}")
            errors.append({"symbol": symbol, "error": str(e)})

    if not symbols_data:
        print("Aucune donnee disponible")
        return

    print("\nExecution du backtest multi-symbole...\n")
    
    backtest_result = run_backtest_multi_symbol(
        symbols_data,
        CONFIG["cash"],
        CONFIG["stake_pct"]
    )

    results_list = []
    for symbol, symbol_result in backtest_result["results_by_symbol"].items():
        results_list.append(symbol_result)
        print(f"{symbol:6} | "
              f"Trades: {symbol_result['total_trades']:3} | "
              f"Win: {symbol_result['wins']:2} | "
              f"Loss: {symbol_result['losses']:2} | "
              f"WinRate: {symbol_result['win_rate']:6.1f}%")

    if results_list:
        avg_trades  = sum(r["total_trades"] for r in results_list) / len(results_list)
        avg_winrate = sum(r["win_rate"]     for r in results_list) / len(results_list)
    else:
        avg_trades = avg_winrate = 0

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": CONFIG,
        "summary": {
            "symbols_tested":      len(symbols_data),
            "final_equity":        backtest_result["final_equity"],
            "total_return_pct":    backtest_result["total_return"],
            "avg_trades_per_symbol": round(avg_trades, 2),
            "avg_win_rate":        round(avg_winrate, 2),
            "max_drawdown":        backtest_result["max_drawdown"],
        },
        "backtest": backtest_result,
        "errors":  errors
    }

    with open(CONFIG["report_path"], "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nRapport sauvegarde : {CONFIG['report_path']}")
    print(f"   Return total : {backtest_result['total_return']:+.2f}% | "
          f"Equity finale : ${backtest_result['final_equity']:.2f} | "
          f"MaxDD : {backtest_result['max_drawdown']:.1f}%")


if __name__ == "__main__":
    import pandas as pd
    main()

