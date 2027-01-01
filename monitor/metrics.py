from .checker import TargetStatus


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def render_prometheus_metrics(statuses: list[TargetStatus]) -> str:
    """Formats target health checks in standard Prometheus text exposition format."""
    lines = [
        "# HELP infra_target_up Whether the monitored target is reachable (1 = UP, 0 = DOWN).",
        "# TYPE infra_target_up gauge",
    ]
    for s in statuses:
        labels = f'name="{_escape_label(s.name)}",url="{_escape_label(s.url)}"'
        lines.append(f"infra_target_up{{{labels}}} {1 if s.up else 0}")

    lines.extend(
        [
            "# HELP infra_target_http_status Last HTTP status code returned by target.",
            "# TYPE infra_target_http_status gauge",
        ]
    )
    for s in statuses:
        labels = f'name="{_escape_label(s.name)}",url="{_escape_label(s.url)}"'
        lines.append(f"infra_target_http_status{{{labels}}} {s.status_code}")

    lines.extend(
        [
            "# HELP infra_target_latency_ms Last measured HTTP response latency in milliseconds.",
            "# TYPE infra_target_latency_ms gauge",
        ]
    )
    for s in statuses:
        labels = f'name="{_escape_label(s.name)}",url="{_escape_label(s.url)}"'
        lines.append(f"infra_target_latency_ms{{{labels}}} {s.latency_ms:.1f}")

    lines.extend(
        [
            "# HELP infra_target_ssl_days_remaining Days until HTTPS SSL certificate expires (-1 if N/A).",
            "# TYPE infra_target_ssl_days_remaining gauge",
        ]
    )
    for s in statuses:
        labels = f'name="{_escape_label(s.name)}",url="{_escape_label(s.url)}"'
        days = s.ssl_days_remaining if s.ssl_days_remaining is not None else -1
        lines.append(f"infra_target_ssl_days_remaining{{{labels}}} {days}")

    return "\n".join(lines) + "\n"
