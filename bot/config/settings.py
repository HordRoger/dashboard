from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict


class ExchangeSettings(BaseModel):
    name: str = "binance"
    symbol: str = "BTC/USDT"
    timeframe: str = "1h"
    api_key: str = ""
    api_secret: str = ""


class PaperTradingSettings(BaseModel):
    initial_balance_usdt: float = 10000.0

    @field_validator("initial_balance_usdt")
    @classmethod
    def validate_initial_balance(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("initial_balance_usdt must be greater than zero")
        return value


class LiveTradingSettings(BaseModel):
    testnet: bool = True
    max_position_pct: float = 0.02
    max_daily_loss_pct: float = 0.01
    max_drawdown_pct: float = 0.05
    live_readiness_strict: bool = False


class StrategySettings(BaseModel):
    name: str = "ma_crossover"
    params: dict[str, Any] = Field(default_factory=dict)


class TelegramSettings(BaseModel):
    enabled: bool = False
    token: str = ""
    chat_id: str = ""


class AppSettings(BaseSettings):
    mode: Literal["paper", "live"] = "paper"
    order_fraction: float = 0.10
    exchange: ExchangeSettings = Field(default_factory=ExchangeSettings)
    paper_trading: PaperTradingSettings = Field(default_factory=PaperTradingSettings)
    live_trading: LiveTradingSettings = Field(default_factory=LiveTradingSettings)
    strategy: StrategySettings = Field(default_factory=StrategySettings)
    telegram: TelegramSettings = Field(default_factory=TelegramSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return env_settings, dotenv_settings, init_settings, file_secret_settings

    @field_validator("order_fraction")
    @classmethod
    def validate_order_fraction(cls, value: float) -> float:
        if value <= 0 or value > 1:
            raise ValueError(
                "order_fraction must be greater than zero and less than or equal to one"
            )
        return value


def load_settings(config_path: str | Path = "config.yaml") -> AppSettings:
    path = Path(config_path)
    data: dict[str, Any] = {}

    if path.exists():
        try:
            import yaml
        except ModuleNotFoundError as exc:
            raise RuntimeError("PyYAML is required to load config.yaml") from exc

        with path.open("r", encoding="utf-8") as config_file:
            loaded = yaml.safe_load(config_file) or {}

        if not isinstance(loaded, dict):
            raise ValueError(f"Config file must contain a YAML mapping: {path}")

        data = loaded

    return AppSettings(**data)
