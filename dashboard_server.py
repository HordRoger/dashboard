from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from bot.dashboard import DashboardService


class DashboardRequestHandler(BaseHTTPRequestHandler):
    service: DashboardService
    project_root: Path
    dashboard_file: Path

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send_html(self.dashboard_file.read_text(encoding="utf-8"))
            return
        if parsed.path == "/api/status":
            self._send_json(self.service.get_status())
            return
        if parsed.path == "/api/config":
            self._send_json(self.service.get_config())
            return
        if parsed.path == "/api/market-data":
            query = parse_qs(parsed.query)
            payload = self.service.get_market_data(
                symbol=_first(query.get("symbol")),
                timeframe=_first(query.get("timeframe")),
                limit=int(_first(query.get("limit")) or 100),
            )
            self._send_json(payload)
            return
        self._send_error_json(HTTPStatus.NOT_FOUND, "Risorsa non trovata")

    def do_POST(self) -> None:  # noqa: N802
        try:
            payload = self._read_json()
            parsed = urlparse(self.path)
            if parsed.path == "/api/config":
                self._send_json(self.service.save_config(payload))
                return
            if parsed.path == "/api/bot/start":
                self._send_json(
                    self.service.start_bot(confirm_live=bool(payload.get("confirm_live")))
                )
                return
            if parsed.path == "/api/bot/stop":
                self._send_json(self.service.stop_bot())
                return
            if parsed.path == "/api/bot/run-once":
                self._send_json(
                    self.service.run_once(confirm_live=bool(payload.get("confirm_live")))
                )
                return
            if parsed.path == "/api/backtest":
                self._send_json(self.service.run_backtest(payload))
                return
            if parsed.path == "/api/research-backtest":
                self._send_json(self.service.run_research_backtest(payload))
                return
            if parsed.path == "/api/grid-search":
                self._send_json(self.service.run_grid_search(payload))
                return
            self._send_error_json(HTTPStatus.NOT_FOUND, "Risorsa non trovata")
        except PermissionError as exc:
            self._send_error_json(HTTPStatus.CONFLICT, str(exc))
        except Exception as exc:  # noqa: BLE001
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _send_html(self, html: str) -> None:
        encoded = html.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, payload: dict | list) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_error_json(self, status: HTTPStatus, message: str) -> None:
        encoded = json.dumps({"error": message}).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def _first(values: list[str] | None) -> str | None:
    return values[0] if values else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the local trading bot dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent
    service = DashboardService(project_root, config_path=args.config)
    handler = DashboardRequestHandler
    handler.service = service
    handler.project_root = project_root
    handler.dashboard_file = project_root / "trading_bot_dashboard.html"

    server = ThreadingHTTPServer((args.host, args.port), handler)
    try:
        print(f"Dashboard disponibile su http://{args.host}:{args.port}")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        service.close()


if __name__ == "__main__":
    main()
