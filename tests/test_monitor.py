import unittest

from monitor.checker import TargetConfig, TargetStatus, check_target
from monitor.metrics import render_prometheus_metrics


class TestMetricsAndChecker(unittest.TestCase):
    def test_prometheus_metrics_format(self) -> None:
        statuses = [
            TargetStatus(
                name='Site "Main"',
                url="https://example.com",
                up=True,
                status_code=200,
                latency_ms=42.5,
                ssl_days_remaining=75,
            ),
            TargetStatus(
                name="Down Service",
                url="http://localhost:9999",
                up=False,
                status_code=0,
                latency_ms=10.0,
                ssl_days_remaining=None,
            ),
        ]
        output = render_prometheus_metrics(statuses)
        self.assertIn("# TYPE infra_target_up gauge", output)
        self.assertIn('infra_target_up{name="Site \\"Main\\"",url="https://example.com"} 1', output)
        self.assertIn('infra_target_up{name="Down Service",url="http://localhost:9999"} 0', output)
        self.assertIn('infra_target_ssl_days_remaining{name="Down Service",url="http://localhost:9999"} -1', output)

    def test_unreachable_target_returns_down_status_safely(self) -> None:
        status = check_target(TargetConfig(name="Closed Port", url="http://127.0.0.1:59999"), timeout=0.5)
        self.assertFalse(status.up)
        self.assertEqual(status.status_code, 0)
        self.assertNotEqual(status.error, "")


if __name__ == "__main__":
    unittest.main()
