"""Test suite for the dashboard HTTP endpoints."""

from __future__ import annotations

import io
import json
from http import HTTPStatus
from unittest.mock import MagicMock

import pytest


class TestableHandlerBase:
    """Base class to test DashboardRequestHandler methods without HTTP server."""

    def setup_handler_for_get(self, service: MagicMock, path: str):
        """Setup handler for a GET request."""
        from dashboard_server import DashboardRequestHandler

        class TestHandler(DashboardRequestHandler):
            """Test handler subclass that captures responses."""

            def __init__(self):
                pass  # Skip normal initialization

        handler = TestHandler()
        handler.service = service
        handler.path = path

        # Capture output
        response_buffer = io.BytesIO()
        headers_sent = {}
        response_status = []

        def capture_response(status: int) -> None:
            response_status.append(status)

        def capture_header(key: str, value: str) -> None:
            headers_sent[key] = value

        handler.send_response = capture_response
        handler.send_header = capture_header
        handler.end_headers = lambda: None
        handler.wfile = response_buffer

        return handler, response_buffer, headers_sent, response_status

    def setup_handler_for_post(self, service: MagicMock, path: str, payload: bytes):
        """Setup handler for a POST request."""
        from dashboard_server import DashboardRequestHandler

        class TestHandler(DashboardRequestHandler):
            """Test handler subclass that captures responses."""

            def __init__(self):
                pass  # Skip normal initialization

        handler = TestHandler()
        handler.service = service
        handler.path = path
        handler.rfile = io.BytesIO(payload)
        handler.headers = {"Content-Length": str(len(payload))}

        # Capture output
        response_buffer = io.BytesIO()
        headers_sent = {}
        response_status = []

        def capture_response(status: int) -> None:
            response_status.append(status)

        def capture_header(key: str, value: str) -> None:
            headers_sent[key] = value

        handler.send_response = capture_response
        handler.send_header = capture_header
        handler.end_headers = lambda: None
        handler.wfile = response_buffer

        return handler, response_buffer, headers_sent, response_status


class TestDashboardHandlerMethods(TestableHandlerBase):
    """Test suite for dashboard_server.py handler methods."""

    @pytest.fixture
    def mock_service(self) -> MagicMock:
        """Create a mock DashboardService with expected return values."""
        service = MagicMock()

        service.get_status.return_value = {
            "bot_running": False,
            "config": {
                "mode": "paper",
                "exchange": {"symbol": "BTC/USDT", "timeframe": "1h"},
            },
            "portfolio": {
                "balance_usdt": 10000.0,
                "positions": {"BTC": 0.5},
                "total_value": 25000.0,
                "pnl": 0.0,
            },
            "position": {"symbol": "BTC/USDT", "quantity": 0.5, "value": 25000.0},
            "risk": {
                "position_pct": 0.5,
                "daily_loss_pct": 0.0,
                "drawdown_pct": 0.0,
                "limits": {
                    "max_position_pct": 0.8,
                    "max_daily_loss_pct": 0.05,
                    "max_drawdown_pct": 0.1,
                },
            },
            "last_snapshot": {
                "timestamp": "2026-05-16T10:00:00",
                "symbol": "BTC/USDT",
                "price": 50000.0,
                "signal": {"action": "hold", "confidence": 0.7, "reason": "test"},
            },
            "recent_trades": [],
            "trade_summary": {"total_count": 0},
            "events": [],
        }

        service.get_config.return_value = {
            "mode": "paper",
            "exchange": {
                "symbol": "BTC/USDT",
                "timeframe": "1h",
                "api_key": "",
                "api_secret": "",
            },
            "strategy": {"name": "ma_crossover", "params": {}},
            "paper_trading": {"initial_balance_usdt": 10000.0},
            "order_fraction": 0.1,
        }

        service.get_market_data.return_value = {
            "symbol": "BTC/USDT",
            "timeframe": "1h",
            "candles": [
                {
                    "timestamp": 1715857200000,
                    "open": 49000.0,
                    "high": 51000.0,
                    "low": 48000.0,
                    "close": 50000.0,
                    "volume": 100.0,
                }
            ],
        }

        return service

    def test_get_root_endpoint_returns_html_200(self, mock_service: MagicMock) -> None:
        """Test GET / returns dashboard HTML with 200 status."""
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_get(
            mock_service, "/"
        )
        handler.dashboard_file = MagicMock()
        handler.dashboard_file.read_text.return_value = "<html><body>Dashboard</body></html>"

        handler.do_GET()

        assert response_status[0] == HTTPStatus.OK
        assert headers_sent.get("Content-Type") == "text/html; charset=utf-8"
        assert b"<html><body>Dashboard</body></html>" in response_buffer.getvalue()

    def test_get_api_status_returns_json_200(self, mock_service: MagicMock) -> None:
        """Test GET /api/status returns JSON with 200 status."""
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_get(
            mock_service, "/api/status"
        )

        handler.do_GET()

        assert response_status[0] == HTTPStatus.OK
        assert headers_sent.get("Content-Type") == "application/json; charset=utf-8"

        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert response_json["portfolio"]["balance_usdt"] == 10000.0
        assert response_json["config"]["mode"] == "paper"

    def test_get_api_config_returns_json_200(self, mock_service: MagicMock) -> None:
        """Test GET /api/config returns JSON with 200 status."""
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_get(
            mock_service, "/api/config"
        )

        handler.do_GET()

        assert response_status[0] == HTTPStatus.OK
        assert headers_sent.get("Content-Type") == "application/json; charset=utf-8"

        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert response_json["mode"] == "paper"
        assert response_json["exchange"]["symbol"] == "BTC/USDT"

    def test_get_api_market_data_returns_json_200(self, mock_service: MagicMock) -> None:
        """Test GET /api/market-data returns JSON with 200 status."""
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_get(
            mock_service, "/api/market-data?symbol=BTC/USDT&timeframe=1h&limit=100"
        )

        handler.do_GET()

        assert response_status[0] == HTTPStatus.OK
        assert headers_sent.get("Content-Type") == "application/json; charset=utf-8"

        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert response_json["symbol"] == "BTC/USDT"
        assert response_json["timeframe"] == "1h"
        assert len(response_json["candles"]) > 0

    def test_get_nonexistent_endpoint_returns_404(self, mock_service: MagicMock) -> None:
        """Test GET /api/nonexistent returns 404 error."""
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_get(
            mock_service, "/api/nonexistent"
        )

        handler.do_GET()

        assert response_status[0] == HTTPStatus.NOT_FOUND
        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert "error" in response_json

    def test_post_api_config_returns_200(self, mock_service: MagicMock) -> None:
        """Test POST /api/config returns updated config with 200 status."""
        updated_config = {"mode": "paper", "exchange": {"symbol": "ETH/USDT"}}
        mock_service.save_config.return_value = updated_config

        payload = json.dumps({"exchange": {"symbol": "ETH/USDT"}}).encode("utf-8")
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_post(
            mock_service, "/api/config", payload
        )

        handler.do_POST()

        assert response_status[0] == HTTPStatus.OK
        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert response_json["exchange"]["symbol"] == "ETH/USDT"

    def test_post_api_bot_start_returns_200(self, mock_service: MagicMock) -> None:
        """Test POST /api/bot/start returns result with 200 status."""
        mock_service.start_bot.return_value = {"started": True}

        payload = json.dumps({"confirm_live": False}).encode("utf-8")
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_post(
            mock_service, "/api/bot/start", payload
        )

        handler.do_POST()

        assert response_status[0] == HTTPStatus.OK
        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert response_json["started"] is True

    def test_post_api_bot_stop_returns_200(self, mock_service: MagicMock) -> None:
        """Test POST /api/bot/stop returns result with 200 status."""
        mock_service.stop_bot.return_value = {"stopped": True}

        payload = b""
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_post(
            mock_service, "/api/bot/stop", payload
        )

        handler.do_POST()

        assert response_status[0] == HTTPStatus.OK
        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert response_json["stopped"] is True

    def test_post_permission_error_returns_409(self, mock_service: MagicMock) -> None:
        """Test POST endpoint with PermissionError returns 409 status."""
        mock_service.start_bot.side_effect = PermissionError("Live mode requires confirmation")

        payload = json.dumps({"confirm_live": False}).encode("utf-8")
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_post(
            mock_service, "/api/bot/start", payload
        )

        handler.do_POST()

        assert response_status[0] == HTTPStatus.CONFLICT
        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert "error" in response_json

    def test_post_generic_error_returns_500(self, mock_service: MagicMock) -> None:
        """Test POST endpoint with generic error returns 500 status."""
        mock_service.run_backtest.side_effect = RuntimeError("Backtest failed")

        payload = json.dumps({"symbol": "BTC/USDT"}).encode("utf-8")
        handler, response_buffer, headers_sent, response_status = self.setup_handler_for_post(
            mock_service, "/api/backtest", payload
        )

        handler.do_POST()

        assert response_status[0] == HTTPStatus.INTERNAL_SERVER_ERROR
        response_body = response_buffer.getvalue().decode("utf-8")
        response_json = json.loads(response_body)
        assert "error" in response_json
