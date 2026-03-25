from abc import ABC, abstractmethod
import pandas as pd
from utils.logger import logger


class BaseStrategy(ABC):
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def should_buy(self, symbol: str, current_price: float, **kwargs) -> bool:
        pass

    @abstractmethod
    def should_sell(self, symbol: str, current_price: float, **kwargs) -> bool:
        pass

    def calculate_position_size(self, available_cash: float, max_percent: float = 0.10) -> float:
        return available_cash * max_percent

    def __str__(self):
        return f"Strategy({self.name})"


class DummyStrategy(BaseStrategy):
    def __init__(self):
        super().__init__("DummyStrategy")

    def should_buy(self, symbol: str, current_price: float, **kwargs) -> bool:
        # TODO: Implementer logique d'achat
        logger.debug(f"[{self.name}] should_buy({symbol}) : False (placeholder)")
        return False

    def should_sell(self, symbol: str, current_price: float, **kwargs) -> bool:
        # TODO: Implementer logique vente
        logger.debug(f"[{self.name}] should_sell({symbol}) : False (placeholder)")
        return False

