from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class StrategyFamily(str, Enum):
    TIME_SERIES_MOMENTUM = "TIME_SERIES_MOMENTUM"
    CROSS_SECTIONAL_TREND = "CROSS_SECTIONAL_TREND"
    COINTEGRATION_PAIRS = "COINTEGRATION_PAIRS"
    FUTURES_BASIS_CARRY = "FUTURES_BASIS_CARRY"
    FUNDING_RATE_CARRY = "FUNDING_RATE_CARRY"
    SPATIAL_ARBITRAGE = "SPATIAL_ARBITRAGE"
    INVENTORY_AWARE_MARKET_MAKING = "INVENTORY_AWARE_MARKET_MAKING"


class SignalParams(BaseModel):
    lookback_bars: int = 20
    smoothing_window: int = 5
    entry_threshold: float = 0.0
    exit_threshold: float = 0.0


class UniverseFilter(BaseModel):
    symbols: list[str] = Field(default_factory=list)
    min_daily_volume_usd: float = 0.0
    exclude_symbols: list[str] = Field(default_factory=list)


class RiskParams(BaseModel):
    max_position_fraction: float = Field(default=0.1, ge=0.0, le=1.0)
    volatility_target: float = Field(default=0.15, ge=0.0)
    max_drawdown_limit: float = Field(default=0.2, ge=0.0, le=1.0)


class CostAssumptions(BaseModel):
    fee_rate_bps: float = Field(default=10.0, ge=0.0)
    slippage_bps: float = Field(default=5.0, ge=0.0)
    market_impact_model: str = "linear"


class DataRequirements(BaseModel):
    min_history_bars: int = Field(default=60, ge=1)
    requires_funding_rate: bool = False
    requires_order_book: bool = False
    ohlcv_columns: list[str] = Field(
        default_factory=lambda: ["open", "high", "low", "close", "volume"]
    )


class StrategyConfig(BaseModel):
    family: StrategyFamily
    execution_mode: Literal["backtest"] = "backtest"
    requires_infra_check: bool = False
    signal_params: SignalParams = Field(default_factory=SignalParams)
    universe_filter: UniverseFilter = Field(default_factory=UniverseFilter)
    risk_params: RiskParams = Field(default_factory=RiskParams)
    cost_assumptions: CostAssumptions = Field(default_factory=CostAssumptions)
    data_requirements: DataRequirements = Field(default_factory=DataRequirements)

    @model_validator(mode="after")
    def check_market_making_infra(self) -> StrategyConfig:
        if (
            self.family == StrategyFamily.INVENTORY_AWARE_MARKET_MAKING
            and not self.requires_infra_check
        ):
            raise ValueError(
                "INVENTORY_AWARE_MARKET_MAKING requires requires_infra_check=True"
            )
        return self
