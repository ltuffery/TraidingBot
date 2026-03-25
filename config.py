import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")
INITIAL_BALANCE = 1_000.00          # Capital de départ en $
MAX_POSITION_SIZE = 0.10             # Max 10% du capital par position
STOP_LOSS_PERCENT = 0.05             # Stop loss à -5%
TAKE_PROFIT_PERCENT = 0.10           # Take profit à +10%

WATCHLIST = [
    "AAPL",
    "TSLA",
    "NVDA",
    "MSFT",
    "GOOGL",
]

CHECK_INTERVAL = 60 # 60s

SIMULATION_MODE = True

