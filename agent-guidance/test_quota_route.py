import io
import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone

from quota_route import main, route

NOW = datetime(2026, 12, 27, tzinfo=timezone.utc)


def window(key, left, hours):
    return {"id": key, "kind": "weekly" if key in ("primary", "seven_day") or key.endswith("weekly") else "session",
            "remainingPercent": left, "resetsAt": (NOW + timedelta(hours=hours)).isoformat()}


def account(driver, *windows):
    return {"driver": driver, "limits": {"checkedAt": NOW.isoformat(), "windows": list(windows)}}


class Routing(unittest.TestCase):
    def setUp(self):
        self.codex = account("codex", window("primary", 69, 156))
        self.claude = account("claudeAgent", window("five_hour", 74, 0.2), window("seven_day", 23, 61))
        self.google = account("antigravity", window("gemini-5h", 8, 1.4), window("gemini-weekly", 77, 164),
                              window("3p-5h", 96, 2), window("3p-weekly", 98, 167))
        self.all = [self.codex, self.claude, self.google]

    def test_split_pools_and_protected_review(self):
        r = route(self.all, "cross", "normal", ["openai"], NOW)
        self.assertEqual(r["target"], {"providerInstanceId": "antigravity", "model": "claude-opus-5-5",
                                       "options": {"thought_level": "medium"}})
        self.assertIn("neon", r["skipped"])
        self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW)["name"], "opus")
        self.assertEqual(route([self.google], "important", "normal", ["openai"], NOW)["status"], "hold")

    def test_cross_vendor(self):
        for author in ("anthropic", "google"):
            self.assertEqual(route(self.all, "cross", "small", [author], NOW)["name"], "astra")
        self.assertEqual(route(self.all, "cross", "normal", ["openai", "anthropic"], NOW)["status"], "hold")
        with self.assertRaises(ValueError):
            route(self.all, "cross", "small", [], NOW)

    def test_prefer_expiring_surplus(self):
        self.assertEqual(route(self.all, "implement", "normal", [], NOW)["name"], "sol")
        self.google["limits"]["windows"][:2] = [window("gemini-5h", 60, 0.2), window("gemini-weekly", 60, 10)]
        self.assertEqual(route(self.all, "implement", "normal", [], NOW)["name"], "neon")
        self.assertEqual(route(self.all, "implement", "normal", [], NOW, exclude=["neon"])["name"], "sol")

    def test_size_and_inflight(self):
        self.codex["limits"]["windows"] = [window("primary", 16, 120)]
        self.assertEqual(route(self.all, "mechanical", "small", [], NOW)["name"], "luna")
        self.assertEqual(route(self.all, "mechanical", "large", [], NOW)["status"], "hold")
        self.assertEqual(route(self.all, "mechanical", "normal", [], NOW, [("codex", "small")])["status"], "hold")
        self.assertEqual(route(self.all, "astra", "large", [], NOW)["target"]["options"]["reasoningEffort"], "high")

    def test_cli_failure_never_returns_target_or_account(self):
        for raw in (b"bad json", b'{"accounts":[{"driver":"codex","email":"private"}]}'):
            with patch("sys.argv", ["quota_route.py", "implement"]), patch(
                "subprocess.check_output", return_value=raw
            ), patch("sys.stdout", new_callable=io.StringIO) as output:
                self.assertEqual(main(), 2)
                result = json.loads(output.getvalue())
                self.assertEqual(result["status"], "hold")
                self.assertNotIn("private", output.getvalue())
                self.assertNotIn("target", result)

    def test_stale_account_does_not_block_other_pools(self):
        self.claude["limits"]["checkedAt"] = (NOW - timedelta(minutes=11)).isoformat()
        self.assertEqual(route(self.all, "cross", "normal", ["openai"], NOW)["name"], "opus55")
        self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW)["status"], "hold")

    def test_refresh_gap_reserves_extra_five_points(self):
        self.assertEqual(route(self.all, "astra", "normal", [], NOW + timedelta(seconds=504))["name"], "astra")
        self.codex["limits"]["windows"][0]["remainingPercent"] = 10
        for age, status in [(300, "ready"), (301, "hold")]:
            self.assertEqual(route(self.all, "astra", "normal", [], NOW + timedelta(seconds=age))["status"], status)

    def test_idle_window_without_reset(self):
        short = self.claude["limits"]["windows"][0]
        del short["resetsAt"]
        for left, status in [(100, "ready"), (99, "hold")]:
            short["remainingPercent"] = left
            self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW)["status"], status)

    def test_integration_review_requires_third_vendor(self):
        authors = ["openai", "anthropic"]
        self.assertEqual(route(self.all, "important", "normal", authors, NOW)["status"], "hold")
        self.google["limits"]["windows"][0]["remainingPercent"] = 90
        self.assertEqual(route(self.all, "important", "normal", authors, NOW)["name"], "neon")
        self.assertEqual(route(self.all, "important", "normal", authors + ["google"], NOW)["status"], "hold")

    def test_invalid_snapshot(self):
        for data in [[], [self.codex] * 2, [account("codex")], [account("codex", window("primary", 90, -1))],
                     [account("codex", window("primary", 101, 50))]]:
            self.assertEqual(route(data, "astra", "small", [], NOW)["status"], "hold")
        for seconds in (601, -1):
            self.assertEqual(route(self.all, "astra", "small", [], NOW + timedelta(seconds=seconds))["status"], "hold")


if __name__ == "__main__":
    unittest.main()
