import time
from datetime import datetime
from typing import Optional
import config
from core.portfolio import VirtualPortfolio
from core.market_data import MarketData
from strategies.base_strategy import BaseStrategy, DummyStrategy
from notifications.discord_notifier import DiscordNotifier
from utils.logger import logger


class TradingEngine:
    def __init__(
        self,
        strategy: Optional[BaseStrategy] = None,
        initial_balance: float = config.INITIAL_BALANCE,
        watchlist: list[str] = config.WATCHLIST,
    ):
        self.strategy = strategy or DummyStrategy()
        self.watchlist = watchlist
        self.running = False

        self.portfolio = VirtualPortfolio(initial_balance)
        self.market_data = MarketData()
        self.notifier = DiscordNotifier(config.DISCORD_WEBHOOK_URL)
        
        self.current_prices: dict[str, float] = {}
        self.cycle_count = 0

        logger.info(f"[ENGINE] Initialise avec la strategie: {self.strategy}")
        logger.info(f"[ENGINE] Capital de depart: ${initial_balance:.2f}")
        logger.info(f"[ENGINE] Watchlist: {watchlist}")

    def start(self):
        logger.info("=" * 60)
        logger.info("🚀 DEMARRAGE DU BOT DE TRADING : MODE SIMULATION")
        logger.info("=" * 60)

        self.running = True
        self.notifier.notify_bot_start(self.portfolio.initial_balance, self.watchlist)

        try:
            while self.running:
                self._run_cycle()
                self._wait(config.CHECK_INTERVAL)

        except KeyboardInterrupt:
            logger.info("[ENGINE] Ctrl+C")
        except Exception as e:
            logger.error(f"[ENGINE] Erreur critique: {e}")
            self.notifier.notify_error(str(e))
        finally:
            self.stop()

    def stop(self):
        self.running = False
        logger.info("[ENGINE] Arret du bot...")
        
        if self.current_prices:
            summary = self.portfolio.get_summary(self.current_prices)
            self._log_summary(summary)
            self.notifier.notify_portfolio_summary(summary, self.portfolio.positions)

    def _run_cycle(self):
        self.cycle_count += 1
        logger.info(f"\n[ENGINE] ── Cycle #{self.cycle_count} ── {datetime.now().strftime('%H:%M:%S')}")

        self.current_prices = self._fetch_prices()
        
        if not self.current_prices:
            logger.warning("[ENGINE] Aucun prix récupéré. Cycle ignoré.")
            return

        self._check_stop_loss_take_profit()
        self._check_buy_signals()
        self._check_sell_signals()

        if self.cycle_count % 10 == 0:
            self._periodic_summary()

    def _fetch_prices(self) -> dict[str, float]:
        prices = self.market_data.get_prices_bulk(self.watchlist)
        
        for symbol, price in prices.items():
            logger.debug(f"[PRICE] {symbol}: ${price:.2f}")
        
        return prices

    def _check_stop_loss_take_profit(self):
        for symbol, position in list(self.portfolio.positions.items()):
            current_price = self.current_prices.get(symbol)
            
            if not current_price:
                continue

            if position.stop_loss and current_price <= position.stop_loss:
                logger.info(f"[ENGINE] 🛑 Stop Loss déclenché pour {symbol} @ ${current_price:.2f}")
                result = self.portfolio.sell(symbol, current_price, reason="STOP_LOSS")
                
                if result:
                    self.notifier.notify_sell(
                        symbol, current_price,
                        result["pnl"], result["pnl_percent"],
                        "STOP_LOSS"
                    )
                continue

            if position.take_profit and current_price >= position.take_profit:
                logger.info(f"[ENGINE] 🎯 Take Profit déclenché pour {symbol} @ ${current_price:.2f}")
                result = self.portfolio.sell(symbol, current_price, reason="TAKE_PROFIT")
                
                if result:
                    self.notifier.notify_sell(
                        symbol, current_price,
                        result["pnl"], result["pnl_percent"],
                        "TAKE_PROFIT"
                    )

    def _check_buy_signals(self):
        for symbol in self.watchlist:
            if symbol in self.portfolio.positions:
                continue

            current_price = self.current_prices.get(symbol)
            if not current_price:
                continue

            historical_data = self.market_data.get_historical_data(symbol)
            
            if self.strategy.should_buy(symbol, current_price, historical_data=historical_data):
                self._execute_buy(symbol, current_price)

    def _check_sell_signals(self):
        for symbol in list(self.portfolio.positions.keys()):
            current_price = self.current_prices.get(symbol)
            
            if not current_price:
                continue

            historical_data = self.market_data.get_historical_data(symbol)
            
            if self.strategy.should_sell(symbol, current_price, historical_data=historical_data):
                self._execute_sell(symbol, current_price, reason="SIGNAL")

    def _execute_buy(self, symbol: str, current_price: float):
        amount = self.strategy.calculate_position_size(
            self.portfolio.cash_balance,
            max_percent=config.MAX_POSITION_SIZE
        )

        stop_loss = round(current_price * (1 - config.STOP_LOSS_PERCENT), 4)
        take_profit = round(current_price * (1 + config.TAKE_PROFIT_PERCENT), 4)

        position = self.portfolio.buy(
            symbol=symbol,
            current_price=current_price,
            amount_to_invest=amount,
            stop_loss=stop_loss,
            take_profit=take_profit,
        )

        if position:
            self.notifier.notify_buy(
                symbol=symbol,
                price=current_price,
                quantity=position.quantity,
                amount=amount,
                stop_loss=stop_loss,
                take_profit=take_profit,
            )

    def _execute_sell(self, symbol: str, current_price: float, reason: str):
        result = self.portfolio.sell(symbol, current_price, reason=reason)
        
        if result:
            self.notifier.notify_sell(
                symbol=symbol,
                price=current_price,
                pnl=result["pnl"],
                pnl_percent=result["pnl_percent"],
                reason=reason,
            )

    def _periodic_summary(self):
        summary = self.portfolio.get_summary(self.current_prices)
        self.portfolio.display_positions(self.current_prices)
        self._log_summary(summary)
        
        self.notifier.notify_portfolio_summary(summary, self.portfolio.positions)

    def _log_summary(self, summary: dict):
        pnl_emoji = "📈" if summary["total_pnl"] >= 0 else "📉"
        logger.info(
            f"{pnl_emoji} RESUME | "
            f"Cash: ${summary['cash_balance']:.2f} | "
            f"Valeur totale: ${summary['portfolio_value']:.2f} | "
            f"PnL: ${summary['total_pnl']:+.2f} ({summary['total_pnl_percent']:+.2f}%)"
        )

    def _wait(self, seconds: int):
        logger.info(f"[ENGINE] ⏳ Prochain cycle dans {seconds}s...")
        time.sleep(seconds)

