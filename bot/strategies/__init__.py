"""Trading strategies."""

from bot.strategies.ensemble import EnsembleStrategy
from bot.strategies.ma_crossover import MACrossoverStrategy
from bot.strategies.regime_router import RegimeRouterStrategy
from bot.strategies.trend_filter import TrendFilterStrategy

__all__ = [
    "EnsembleStrategy",
    "MACrossoverStrategy",
    "RegimeRouterStrategy",
    "TrendFilterStrategy",
]
