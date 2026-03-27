from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from utils.logger import logger

BROKER_FEE = 1.0 # Trade Republic

@dataclass
class Position:
    symbol: str
    quantity: float
    buy_price: float
    buy_time: datetime = field(default_factory=datetime.now)
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

    @property
    def total_invested(self) -> float:
        return self.quantity * self.buy_price

    def current_pnl(self, current_price: float) -> float:
        return (current_price - self.buy_price) * self.quantity

    def current_pnl_percent(self, current_price: float) -> float:
        return ((current_price - self.buy_price) / self.buy_price) * 100


class VirtualPortfolio:

    def __init__(self, initial_balance: float):
        self.initial_balance = initial_balance
        self.cash_balance = initial_balance
        self.positions: dict[str, Position] = {} # Positions ouvertes
        self.trade_history: list[dict] = []

    @property
    def total_invested(self) -> float:
        return sum(p.total_invested for p in self.positions.values())

    def portfolio_value(self, current_prices: dict[str, float]) -> float:
        positions_value = sum(
            pos.quantity * current_prices.get(symbol, pos.buy_price)
            for symbol, pos in self.positions.items()
        )
        return self.cash_balance + positions_value

    def total_pnl(self, current_prices: dict[str, float]) -> float:
        return self.portfolio_value(current_prices) - self.initial_balance

    def buy(
        self,
        symbol: str,
        current_price: float,
        amount_to_invest: float,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
    ) -> Optional[Position]:
        if symbol in self.positions:
            logger.warning(f"[PORTFOLIO] Position déjà ouverte sur {symbol}")
            return None

        total_cost = amount_to_invest + BROKER_FEE

        if total_cost > self.cash_balance:
            logger.warning(
                f"[PORTFOLIO] Fonds insuffisants pour {symbol}. "
                f"Besoin: ${amount_to_invest:.2f} | Disponible: ${self.cash_balance:.2f}"
            )
            return None

        if current_price <= 0:
            logger.error(f"[PORTFOLIO] Prix invalide pour {symbol}: {current_price}")
            return None

        quantity = amount_to_invest / current_price

        position = Position(
            symbol=symbol,
            quantity=quantity,
            buy_price=current_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
        )

        self.cash_balance -= total_cost
        self.positions[symbol] = position

        self._record_trade("BUY", symbol, quantity, current_price, amount_to_invest)

        logger.info(
            f"[BUY] {symbol} | "
            f"Qté: {quantity:.4f} | "
            f"Prix: ${current_price:.2f} | "
            f"Investi: ${amount_to_invest:.2f} | "
            f"Cash restant: ${self.cash_balance:.2f}"
        )

        return position

    def sell(
        self,
        symbol: str,
        current_price: float,
        reason: str = "MANUAL"
    ) -> Optional[dict]:
        if symbol not in self.positions:
            logger.warning(f"[PORTFOLIO] Aucune position ouverte sur {symbol}")
            return None

        position = self.positions[symbol]
        sell_amount = position.quantity * current_price
        pnl = position.current_pnl(current_price) - BROKER_FEE
        pnl_percent = position.current_pnl_percent(current_price)

        self.cash_balance += sell_amount
        del self.positions[symbol]

        trade_result = {
            "symbol": symbol,
            "quantity": position.quantity,
            "buy_price": position.buy_price,
            "sell_price": current_price,
            "pnl": pnl,
            "pnl_percent": pnl_percent,
            "reason": reason,
            "duration": datetime.now() - position.buy_time,
            "fees": BROKER_FEE,
        }

        self._record_trade("SELL", symbol, position.quantity, current_price, sell_amount, pnl)

        logger.info(
            f"[SELL] {symbol} | "
            f"Raison: {reason} | "
            f"Prix: ${current_price:.2f} | "
            f"PnL: ${pnl:+.2f} ({pnl_percent:+.2f}%) | "
            f"Frais inclus: ${BROKER_FEE:.2f} | "
            f"Cash: ${self.cash_balance:.2f}"
        )

        return trade_result

    def _record_trade(
        self,
        trade_type: str,
        symbol: str,
        quantity: float,
        price: float,
        total: float,
        pnl: float = 0.0
    ):
        self.trade_history.append({
            "timestamp": datetime.now(),
            "type": trade_type,
            "symbol": symbol,
            "quantity": quantity,
            "price": price,
            "total": total,
            "pnl": pnl,
        })

    def get_summary(self, current_prices: dict[str, float]) -> dict:
        return {
            "cash_balance": self.cash_balance,
            "total_invested": self.total_invested,
            "portfolio_value": self.portfolio_value(current_prices),
            "total_pnl": self.total_pnl(current_prices),
            "total_pnl_percent": (self.total_pnl(current_prices) / self.initial_balance) * 100,
            "open_positions": len(self.positions),
            "total_trades": len(self.trade_history),
        }

    def display_positions(self, current_prices: dict[str, float]):
        if not self.positions:
            logger.info("[PORTFOLIO] Aucune position ouverte")
            return

        logger.info("─" * 60)
        logger.info("📊 POSITIONS OUVERTES")
        logger.info("─" * 60)
        
        for symbol, pos in self.positions.items():
            price = current_prices.get(symbol, pos.buy_price)
            pnl = pos.current_pnl(price)
            pnl_pct = pos.current_pnl_percent(price)
            emoji = "🟢" if pnl >= 0 else "🔴"
            
            logger.info(
                f"{emoji} {symbol} | "
                f"Qté: {pos.quantity:.4f} | "
                f"Achat: ${pos.buy_price:.2f} | "
                f"Actuel: ${price:.2f} | "
                f"PnL: ${pnl:+.2f} ({pnl_pct:+.2f}%)"
            )
        logger.info("─" * 60)

