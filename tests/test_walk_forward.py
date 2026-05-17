from __future__ import annotations

import pytest

from bot.core.walk_forward import WalkForwardOptimizer, WalkForwardSplitter
from bot.strategies.domain import CostAssumptions, RiskParams, StrategyConfig, StrategyFamily


def make_synthetic_candles(
    num_candles: int, start_price: float = 100.0
) -> list[dict]:
    """Generate synthetic OHLCV candles with gradual price increase."""
    candles = []
    price = start_price
    for i in range(num_candles):
        price += 0.1
        candles.append(
            {
                "timestamp": i,
                "open": price,
                "high": price + 0.5,
                "low": price - 0.5,
                "close": price,
                "volume": 1000.0,
            }
        )
    return candles


def make_config(
    fee_rate_bps: float = 0.0,
    slippage_bps: float = 0.0,
    max_position_fraction: float = 1.0,
) -> StrategyConfig:
    return StrategyConfig(
        family=StrategyFamily.TIME_SERIES_MOMENTUM,
        cost_assumptions=CostAssumptions(
            fee_rate_bps=fee_rate_bps,
            slippage_bps=slippage_bps,
        ),
        risk_params=RiskParams(max_position_fraction=max_position_fraction),
    )


class TestWalkForwardSplitter:
    def test_basic_split(self):
        """Test basic window splitting with known parameters."""
        splitter = WalkForwardSplitter(
            in_sample_length=30,
            out_of_sample_length=10,
            step=5,
        )

        candles = make_synthetic_candles(100)
        windows = splitter.split(candles)

        assert len(windows) == 13

        assert len(windows[0][0]) == 30
        assert len(windows[0][1]) == 10

        assert len(windows[1][0]) == 30
        assert len(windows[1][1]) == 10

    def test_insufficient_candles(self):
        """Test error when not enough candles for split."""
        splitter = WalkForwardSplitter(
            in_sample_length=30,
            out_of_sample_length=10,
            step=5,
        )

        candles = make_synthetic_candles(20)
        with pytest.raises(ValueError, match="Not enough candles"):
            splitter.split(candles)

    def test_exact_boundary(self):
        """Test with exactly minimum required candles."""
        splitter = WalkForwardSplitter(
            in_sample_length=30,
            out_of_sample_length=10,
            step=10,
        )

        candles = make_synthetic_candles(40)
        windows = splitter.split(candles)

        assert len(windows) == 1
        assert len(windows[0][0]) == 30
        assert len(windows[0][1]) == 10

    def test_window_boundaries(self):
        """Test that windows are correctly bounded."""
        splitter = WalkForwardSplitter(
            in_sample_length=25,
            out_of_sample_length=15,
            step=20,
        )

        candles = make_synthetic_candles(100)
        windows = splitter.split(candles)

        in_sample, out_of_sample = windows[0]
        assert in_sample[0]["timestamp"] == 0
        assert in_sample[-1]["timestamp"] == 24
        assert out_of_sample[0]["timestamp"] == 25
        assert out_of_sample[-1]["timestamp"] == 39


class TestWalkForwardOptimizer:
    def test_walk_forward_end_to_end(self):
        """Test full walk-forward optimization with synthetic data."""
        candles = make_synthetic_candles(80)
        config = make_config(fee_rate_bps=0.0, slippage_bps=0.0)

        optimizer = WalkForwardOptimizer(
            in_sample_length=30,
            out_of_sample_length=10,
            step=15,
            timeframe="1h",
            initial_balance_usdt=10000.0,
            strategy_config=config,
        )

        fast_periods = [5, 7]
        slow_periods = [20, 25]

        result = optimizer.run(candles, fast_periods, slow_periods)

        assert result.num_windows == 3
        assert len(result.window_results) == 3

    def test_result_aggregation(self):
        """Test that aggregated metrics are computed correctly."""
        candles = make_synthetic_candles(100)
        config = make_config(fee_rate_bps=0.0, slippage_bps=0.0)

        optimizer = WalkForwardOptimizer(
            in_sample_length=30,
            out_of_sample_length=10,
            step=20,
            timeframe="1h",
            initial_balance_usdt=10000.0,
            strategy_config=config,
        )

        fast_periods = [5, 7]
        slow_periods = [20, 25]

        result = optimizer.run(candles, fast_periods, slow_periods)

        assert result.mean_out_of_sample_sharpe is not None
        assert result.median_out_of_sample_sharpe is not None
        assert result.mean_max_drawdown is not None
        assert result.max_drawdown_peak is not None
        assert result.positive_return_fraction is not None

        assert isinstance(result.mean_out_of_sample_sharpe, float)
        assert isinstance(result.positive_return_fraction, float)
        assert 0.0 <= result.positive_return_fraction <= 1.0

    def test_window_results_contain_parameters(self):
        """Test that each window result contains best parameters and metrics."""
        candles = make_synthetic_candles(80)
        config = make_config(fee_rate_bps=0.0, slippage_bps=0.0)

        optimizer = WalkForwardOptimizer(
            in_sample_length=30,
            out_of_sample_length=10,
            step=20,
            timeframe="1h",
            initial_balance_usdt=10000.0,
            strategy_config=config,
        )

        fast_periods = [5, 7, 9]
        slow_periods = [20, 25, 30]

        result = optimizer.run(candles, fast_periods, slow_periods)

        for wr in result.window_results:
            assert wr.best_fast in fast_periods
            assert wr.best_slow in slow_periods
            assert wr.best_fast < wr.best_slow

            assert isinstance(wr.in_sample_sharpe, float)
            assert isinstance(wr.out_of_sample_sharpe, float)
            assert isinstance(wr.out_of_sample_return, float)
            assert isinstance(wr.out_of_sample_drawdown, float)

            assert wr.window_index >= 0
            assert wr.in_sample_start < wr.in_sample_end
            assert wr.out_of_sample_start < wr.out_of_sample_end

    def test_costs_reduce_net_return(self):
        """Test that fees and slippage reduce out-of-sample returns."""
        candles = make_synthetic_candles(100)

        config_no_cost = make_config(fee_rate_bps=0.0, slippage_bps=0.0)
        config_with_cost = make_config(fee_rate_bps=10.0, slippage_bps=5.0)

        optimizer_no_cost = WalkForwardOptimizer(
            in_sample_length=30,
            out_of_sample_length=10,
            step=30,
            timeframe="1h",
            initial_balance_usdt=10000.0,
            strategy_config=config_no_cost,
        )

        optimizer_with_cost = WalkForwardOptimizer(
            in_sample_length=30,
            out_of_sample_length=10,
            step=30,
            timeframe="1h",
            initial_balance_usdt=10000.0,
            strategy_config=config_with_cost,
        )

        fast_periods = [5, 7]
        slow_periods = [20, 25]

        result_no_cost = optimizer_no_cost.run(candles, fast_periods, slow_periods)
        result_with_cost = optimizer_with_cost.run(candles, fast_periods, slow_periods)

        assert len(result_no_cost.window_results) > 0
        assert len(result_with_cost.window_results) > 0

        assert (
            result_with_cost.mean_out_of_sample_sharpe
            <= result_no_cost.mean_out_of_sample_sharpe
        )
