from __future__ import annotations

import pytest
from pydantic import ValidationError

from bot.strategies.domain import (
    CostAssumptions,
    DataRequirements,
    RiskParams,
    StrategyConfig,
    StrategyFamily,
)


def test_strategy_family_has_all_seven_members() -> None:
    assert len(StrategyFamily) == 7
    expected = {
        "TIME_SERIES_MOMENTUM",
        "CROSS_SECTIONAL_TREND",
        "COINTEGRATION_PAIRS",
        "FUTURES_BASIS_CARRY",
        "FUNDING_RATE_CARRY",
        "SPATIAL_ARBITRAGE",
        "INVENTORY_AWARE_MARKET_MAKING",
    }
    assert {m.value for m in StrategyFamily} == expected


def test_strategy_family_is_str_enum() -> None:
    assert isinstance(StrategyFamily.TIME_SERIES_MOMENTUM, str)


def test_strategy_config_default_execution_mode_is_backtest() -> None:
    config = StrategyConfig(family=StrategyFamily.TIME_SERIES_MOMENTUM)
    assert config.execution_mode == "backtest"


def test_strategy_config_rejects_non_backtest_execution_mode() -> None:
    with pytest.raises(ValidationError):
        StrategyConfig(family=StrategyFamily.TIME_SERIES_MOMENTUM, execution_mode="live")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        StrategyConfig(family=StrategyFamily.TIME_SERIES_MOMENTUM, execution_mode="paper")  # type: ignore[arg-type]


def test_strategy_config_defaults_are_valid() -> None:
    config = StrategyConfig(family=StrategyFamily.CROSS_SECTIONAL_TREND)
    assert config.signal_params is not None
    assert config.universe_filter is not None
    assert config.risk_params is not None
    assert config.cost_assumptions is not None
    assert config.data_requirements is not None


def test_strategy_config_market_making_requires_infra_check() -> None:
    with pytest.raises((ValidationError, ValueError)):
        StrategyConfig(
            family=StrategyFamily.INVENTORY_AWARE_MARKET_MAKING,
            requires_infra_check=False,
        )
    # Must succeed when requires_infra_check=True
    config = StrategyConfig(
        family=StrategyFamily.INVENTORY_AWARE_MARKET_MAKING,
        requires_infra_check=True,
    )
    assert config.requires_infra_check is True


def test_strategy_config_non_market_making_does_not_require_infra_check() -> None:
    config = StrategyConfig(
        family=StrategyFamily.FUTURES_BASIS_CARRY,
        requires_infra_check=False,
    )
    assert config.requires_infra_check is False


def test_risk_params_position_fraction_bounded() -> None:
    with pytest.raises(ValidationError):
        RiskParams(max_position_fraction=1.5)
    with pytest.raises(ValidationError):
        RiskParams(max_position_fraction=-0.1)


def test_cost_assumptions_fee_rate_non_negative() -> None:
    with pytest.raises(ValidationError):
        CostAssumptions(fee_rate_bps=-1.0)


def test_data_requirements_min_history_positive() -> None:
    with pytest.raises(ValidationError):
        DataRequirements(min_history_bars=0)
