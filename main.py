from core.trading_engine import TradingEngine
from strategies.base_strategy import DummyStrategy
import config


def main():
    strategy = DummyStrategy()

    engine = TradingEngine(
        strategy=strategy,
        initial_balance=config.INITIAL_BALANCE,
        watchlist=config.WATCHLIST,
    )

    engine.start()


if __name__ == "__main__":
    main()

