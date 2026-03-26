import yfinance as yf
from typing import Optional
from utils.logger import logger


class MarketData:
    def get_current_price(self, symbol: str) -> Optional[float]:
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.fast_info
            price = data.last_price
            
            if price and price > 0:
                logger.info(f"[MARKET] {symbol} | Prix actuel: ${price:.2f}")
                return round(float(price), 4)
            
            logger.warning(f"[MARKET] Prix invalide pour {symbol}: {price}")
            return None

        except Exception as e:
            logger.error(f"[MARKET] Erreur lors de la recuperation de {symbol}: {e}")
            return None

    def get_prices_bulk(self, symbols: list[str]) -> dict[str, float]:
        prices = {}
        
        try:
            tickers = yf.Tickers(" ".join(symbols))
            
            for symbol in symbols:
                try:
                    price = tickers.tickers[symbol].fast_info.last_price
                    if price and price > 0:
                        prices[symbol] = round(float(price), 4)
                    else:
                        logger.warning(f"[MARKET] Prix invalide pour {symbol}")
                except Exception as e:
                    logger.error(f"[MARKET] Erreur pour {symbol}: {e}")

        except Exception as e:
            logger.error(f"[MARKET] Erreur bulk fetch: {e}")

            for symbol in symbols:
                price = self.get_current_price(symbol)
                if price:
                    prices[symbol] = price

        return prices

    def get_historical_data(self, symbol: str, period: str = "1mo", interval: str = "1d"):
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval)
            return df
        except Exception as e:
            logger.error(f"[MARKET] Erreur historique {symbol}: {e}")
            return None

