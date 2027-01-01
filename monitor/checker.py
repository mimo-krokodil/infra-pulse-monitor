from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
import socket
import ssl
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

USER_AGENT = "infra-pulse-monitor/1.0 (+https://github.com/mimo-krokodil/infra-pulse-monitor)"


@dataclass
class TargetConfig:
    name: str
    url: str


@dataclass
class TargetStatus:
    name: str
    url: str
    up: bool = False
    status_code: int = 0
    latency_ms: float = 0.0
    ssl_days_remaining: int | None = None
    last_checked: str = ""
    error: str = ""
    history_ms: list[float] = field(default_factory=list)


def get_ssl_days_remaining(hostname: str, port: int = 443, timeout: float = 4.0) -> int | None:
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
        not_after = cert.get("notAfter") if cert else None
        if not not_after:
            return None
        expiry = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        return (expiry - datetime.now(timezone.utc)).days
    except Exception:
        return None


def check_target(target: TargetConfig, timeout: float = 6.0) -> TargetStatus:
    req = Request(target.url, headers={"User-Agent": USER_AGENT}, method="GET")
    start = time.perf_counter()
    status_code = 0
    up = False
    error = ""

    try:
        with urlopen(req, timeout=timeout) as resp:
            status_code = resp.status
            up = 200 <= status_code < 400
    except HTTPError as err:
        status_code = err.code
        up = False
        error = f"HTTP {err.code}"
    except URLError as err:
        error = str(err.reason)
    except Exception as err:
        error = str(err)

    latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
    parsed = urlparse(target.url)
    ssl_days = (
        get_ssl_days_remaining(parsed.hostname or "", parsed.port or 443)
        if parsed.scheme == "https" and up
        else None
    )

    return TargetStatus(
        name=target.name,
        url=target.url,
        up=up,
        status_code=status_code,
        latency_ms=latency_ms,
        ssl_days_remaining=ssl_days,
        last_checked=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        error=error,
    )


def send_webhook_alert(webhook_url: str, status: TargetStatus) -> None:
    if not webhook_url:
        return
    state = "RECOVERED (UP)" if status.up else "DOWN"
    payload = json.dumps(
        {
            "text": f"[infra-pulse-monitor] {status.name} ({status.url}) is {state} | HTTP {status.status_code} | {status.error or 'OK'}"
        }
    ).encode("utf-8")
    req = Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        method="POST",
    )
    try:
        with urlopen(req, timeout=4.0):
            pass
    except Exception:
        pass


class MonitorEngine:
    def __init__(self, targets: list[TargetConfig], interval_sec: int = 30) -> None:
        self.targets = targets
        self.interval_sec = max(5, interval_sec)
        self.webhook_url = os.environ.get("ALERT_WEBHOOK_URL", "").strip()
        self._lock = threading.Lock()
        self._statuses: dict[str, TargetStatus] = {
            t.url: TargetStatus(name=t.name, url=t.url) for t in targets
        }
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def run_once(self) -> None:
        for target in self.targets:
            fresh = check_target(target)
            with self._lock:
                prev = self._statuses.get(target.url)
                history = list(prev.history_ms) if prev else []
                history.append(fresh.latency_ms)
                fresh.history_ms = history[-20:]
                state_changed = prev is not None and prev.last_checked != "" and prev.up != fresh.up
                self._statuses[target.url] = fresh

            if state_changed and self.webhook_url:
                send_webhook_alert(self.webhook_url, fresh)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            self.run_once()
            self._stop_event.wait(self.interval_sec)

    def snapshot(self) -> list[TargetStatus]:
        with self._lock:
            return list(self._statuses.values())
