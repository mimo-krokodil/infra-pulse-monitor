import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path

from .checker import MonitorEngine, TargetConfig
from .dashboard import DASHBOARD_HTML
from .metrics import render_prometheus_metrics

DEFAULT_TARGETS = [
    TargetConfig("MimoKrokodil Cyber", "https://mimo-krokodil.github.io/mimo-krokodil-cyber/"),
    TargetConfig("GitHub", "https://github.com"),
    TargetConfig("Example", "https://example.com"),
]


def load_targets(config_path: str | None) -> list[TargetConfig]:
    if config_path and Path(config_path).exists():
        raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
        return [TargetConfig(name=item["name"], url=item["url"]) for item in raw]
    return DEFAULT_TARGETS


def make_handler(engine: MonitorEngine) -> type[BaseHTTPRequestHandler]:
    class PulseHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/" or self.path.startswith("/?"):
                body = DASHBOARD_HTML.encode("utf-8")
                self._send(200, "text/html; charset=utf-8", body)
            elif self.path == "/api/status":
                payload = {"targets": [asdict(s) for s in engine.snapshot()]}
                self._send(200, "application/json; charset=utf-8", json.dumps(payload).encode("utf-8"))
            elif self.path == "/metrics":
                body = render_prometheus_metrics(engine.snapshot()).encode("utf-8")
                self._send(200, "text/plain; version=0.0.4; charset=utf-8", body)
            elif self.path == "/healthz":
                self._send(200, "application/json", b'{"status":"ok"}')
            else:
                self._send(404, "application/json", b'{"error":"not found"}')

        def log_message(self, format: str, *args: object) -> None:
            return

        def _send(self, code: int, content_type: str, body: bytes) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return PulseHandler


def main() -> None:
    parser = argparse.ArgumentParser(description="Infra Pulse Monitor server")
    parser.add_argument("--host", default=os.environ.get("PULSE_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PULSE_PORT", "8080")))
    parser.add_argument("--config", default=os.environ.get("PULSE_CONFIG", "targets.json"))
    parser.add_argument("--interval", type=int, default=int(os.environ.get("PULSE_INTERVAL", "30")))
    args = parser.parse_args()

    targets = load_targets(args.config)
    engine = MonitorEngine(targets, interval_sec=args.interval)
    engine.start()

    server = ThreadingHTTPServer((args.host, args.port), make_handler(engine))
    print(f"Infra Pulse Monitor listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop()
        server.server_close()


if __name__ == "__main__":
    main()
