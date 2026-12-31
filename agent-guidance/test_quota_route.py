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

    def test_direct_before_higher_scoring_third_party_opus(self):
        for role, authors, models, expected in [
            ("cross", ["openai"], ["sol"], "opus"),
            ("review", [], ["astra"], "sol"),
        ]:
            self.google["limits"]["windows"][2:] = [window("3p-5h", 99, 0.2), window("3p-weekly", 99, 1)]
            result = route(self.all, role, "normal", authors, NOW, author_models=models)
            self.assertGreater(result["scores"]["opus55"], result["scores"][expected])
            self.assertEqual(result["name"], expected)

    def test_neon_keeps_its_score_and_vendor_exclusions(self):
        self.google["limits"]["windows"][:2] = [window("gemini-5h", 70, 0.2), window("gemini-weekly", 70, 1)]
        self.google["limits"]["windows"][2:] = [window("3p-5h", 99, 0.2), window("3p-weekly", 99, 1)]
        r = route(self.all, "cross", "normal", ["openai"], NOW, author_models=["sol"])
        self.assertEqual(r["name"], "neon")
        r = route(self.all, "cross", "normal", ["openai", "anthropic"], NOW,
                  author_models=["sol", "sonnet"], exclude=["neon"])
        self.assertEqual(r["status"], "hold")
        self.assertNotIn("target", r)

    def test_split_pools_and_protected_review(self):
        self.claude["limits"]["windows"][1]["remainingPercent"] = 10
        r = route(self.all, "cross", "normal", ["openai"], NOW, author_models=["sol"])
        self.assertEqual(r["target"], {"providerInstanceId": "antigravity", "model": "claude-opus-5-5",
                                       "options": {"thought_level": "medium"}})
        self.assertIn("neon", r["skipped"])
        self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW, author_models=["sol"])["name"], "opus")
        self.assertEqual(route([self.google], "important", "normal", ["openai"], NOW, author_models=["sol"])["status"], "hold")

    def test_cross_vendor(self):
        for author in ("anthropic", "google"):
            self.assertEqual(route(self.all, "cross", "small", [author], NOW, author_models=["opus" if author == "anthropic" else "neon"])["name"], "astra")
        self.assertEqual(route(self.all, "cross", "normal", ["openai", "anthropic"], NOW, author_models=["sol", "opus"])["status"], "hold")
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
        self.assertEqual(route(self.all, "astra", "large", [], NOW)["target"]["options"]["reasoningEffort"], "medium")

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
        self.claude["limits"]["checkedAt"] = (NOW - timedelta(minutes=61)).isoformat()
        self.assertEqual(route(self.all, "cross", "normal", ["openai"], NOW, author_models=["sol"])["name"], "opus55")
        self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW, author_models=["sol"])["status"], "hold")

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
            self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW, author_models=["sol"])["status"], status)

    def test_integration_review_requires_third_vendor(self):
        authors = ["openai", "anthropic"]
        self.assertEqual(route(self.all, "important", "normal", authors, NOW, author_models=["sol", "opus"])["status"], "hold")
        self.google["limits"]["windows"][0]["remainingPercent"] = 90
        self.assertEqual(route(self.all, "important", "normal", authors, NOW, author_models=["sol", "opus"])["name"], "neon")
        self.assertEqual(route(self.all, "important", "normal", authors + ["google"], NOW, author_models=["sol", "opus", "neon"])["status"], "hold")

    def test_review_entry(self):
        def invoke(*args):
            with patch("sys.argv", ["quota_route.py", "review", *args]), patch(
                "subprocess.check_output", return_value=json.dumps({"accounts": self.all})
            ), patch("quota_route.datetime", wraps=datetime) as clock, patch("sys.stdout", new_callable=io.StringIO) as out:
                clock.now.return_value = NOW
                code = main()
                result = json.loads(out.getvalue())
                self.assertEqual(code, 0 if "target" in result else 2)
                return result

        for args in ([], ["--author", "openai"], ["--author-model", "unknown"]):
            self.assertEqual(invoke(*args)["status"], "hold")
        for flag, model in [([], "sonnet"), (["--complex"], "opus")]:
            result = invoke("--author-model", "gpt-6.2-sol", *flag)
            self.assertEqual(result["target"], {"providerInstanceId": "claudeAgent",
                             "model": "claude-" + model + "-5-6", "options": {"effort": "medium"}})
        self.assertNotEqual(invoke("--author-model", "sol", "--exclude", "sonnet")["name"], "sol")

    def test_no_self_review(self):
        for alias in ("sol", "gpt-6.2-sol", "gpt-6.2-sol-high", "SOL"):
            self.assertEqual(route([self.codex], "review", "normal", [], NOW,
                                   author_models=[alias])["status"], "hold")
        result = route(self.all, "review", "normal", [], NOW,
                       author_models=["sol", "claude-opus-5-5-medium", "sonnet", "opus"])
        self.assertEqual(result["status"], "hold")

    def test_medium_for_large_tasks_and_other_authors(self):
        for role in ("mechanical", "implement", "astra", "review"):
            authors = ["sonnet"] if role == "review" else []
            result = route([self.codex], role, "large", [], NOW, author_models=authors)
            self.assertEqual(result["target"]["options"], {"reasoningEffort": "medium"})
        result = route(self.all, "important", "large", ["openai"], NOW, author_models=["sol"])
        self.assertEqual(result["target"], {"providerInstanceId": "claudeAgent",
                         "model": "claude-opus-5-6", "options": {"effort": "medium"}})

    def test_review_quota_and_vendor(self):
        for age, left in [(3601, 100), (0, 1)]:
            self.claude["limits"]["checkedAt"] = (NOW - timedelta(seconds=age)).isoformat()
            self.claude["limits"]["windows"][0]["remainingPercent"] = left
            r = route(self.all, "review", "normal", [], NOW, author_models=["sol"])
            self.assertEqual(r["name"], "opus55")
            self.assertEqual(r["target"]["options"], {"thought_level": "medium"})
            self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW,
                                   author_models=["sol"])["status"], "hold")
        self.assertEqual(route(self.all, "important", "normal", ["anthropic"], NOW,
                               author_models=["sol"])["status"], "hold")

    def test_formal_and_decision(self):
        for role in ("important", "cross"):
            self.assertEqual(route(self.all, role, "small", ["openai"], NOW)["status"], "hold")
            self.assertEqual(route(self.all, role, "small", ["openai"], NOW, decision=True)["status"], "ready")
            self.assertEqual(route(self.all, role, "small", ["openai", "anthropic"], NOW,
                                   author_models=["sol"])["status"], "hold")

    def test_known_implementers(self):
        for name in ("claude-haiku-5-5", "sonnet[1m]", "claude-opus-5-6[1m]"):
            self.assertEqual(route(self.all, "important", "normal", ["anthropic"], NOW,
                                   author_models=[name])["name"], "astra")
        for name, key in (("sonnet[1m]", "sonnet"), ("claude-opus-5-6[1m]", "opus")):
            self.assertIn(key, route(self.all, "review", "small", [], NOW, author_models=[name])["skipped"])
        self.google["limits"]["windows"][0]["remainingPercent"] = 90
        self.assertEqual(route(self.all, "important", "normal", ["openai"], NOW,
                               author_models=["sol", "claude-haiku-5-5"])["name"], "neon")

    def test_grace_boundaries_and_busy(self):
        for age, minimum in [(600, 21), (601, 26), (1800, 26), (1801, 36), (3600, 36)]:
            self.codex["limits"]["windows"][0]["remainingPercent"] = minimum
            now = NOW + timedelta(seconds=age)
            result = route([self.codex], "implement", "normal", [], now)
            self.assertEqual(result["name"], "sol")
            self.assertEqual(result.get("staleSeconds"), {"codex": age} if age > 600 else None)
            busy = route([self.codex], "implement", "normal", [], now, busy=[("codex", "small")])
            self.assertEqual(busy["skipped"]["sol"], "预计消耗后低于预留")
        result = route([self.codex], "mechanical", "small", [], NOW + timedelta(seconds=3601))
        self.assertEqual(result["status"], "hold")
        self.assertIn("快照过期", result["skipped"]["luna"])

    def test_fresh_first_and_shared_review_grace(self):
        self.claude["limits"]["checkedAt"] = (NOW - timedelta(minutes=17)).isoformat()
        self.claude["limits"]["windows"][1]["remainingPercent"] = 80
        def review(accounts, complex_review=False):
            return route(accounts, "review", "normal", [], NOW, author_models=["sol"],
                         complex_review=complex_review)
        self.assertEqual(review(self.all)["name"], "opus55")
        self.assertEqual(review([self.claude])["name"], "sonnet")
        self.assertEqual(review([self.claude], True)["name"], "opus")
        for role in ("cross", "important"):
            self.assertEqual(route([self.claude], role, "normal", ["openai"], NOW,
                                   author_models=["sol"])["name"], "opus")
        self.claude["limits"]["windows"][0] = window("five_hour", 90, -0.1)
        self.assertEqual(review([self.claude])["status"], "hold")

    def test_review_waits_with_reserve_and_cutoff(self):
        for role, reserve in [("important", 5), ("cross", 15)]:
            for age, buffer in [(601, 10), (1761, 10), (2287, 20), (3000, 20), (3600, 20), (3601, 20)]:
                self.claude["limits"]["checkedAt"] = (NOW - timedelta(seconds=age)).isoformat()
                for margin in (0, -1):
                    self.claude["limits"]["windows"][1]["remainingPercent"] = reserve + 2 + buffer + margin
                    r = route([self.claude], role, "normal", ["openai"], NOW, author_models=["sol"])
                    if age <= 3600 and margin == 0:
                        self.assertEqual(r["name"], "opus")
                        self.assertEqual(r["target"]["options"], {"effort": "medium"})
                    else:
                        self.assertEqual(r["status"], "hold")
                        self.assertNotIn("target", r)

    def test_cli_cache_retry(self):
        fresh = json.dumps({"accounts": [self.codex]})
        self.codex["limits"]["checkedAt"] = (NOW - timedelta(minutes=17)).isoformat()
        old = json.dumps({"accounts": [self.codex]})
        self.codex["limits"]["windows"][0] = window("primary", 90, -0.1)
        reset = json.dumps({"accounts": [self.codex]})
        for reads, status, stale in [([fresh], 0, False), ([old, fresh], 0, False),
                                     ([reset, fresh], 0, False), ([reset, reset], 2, True),
                                     ([old, old], 0, True), ([old, b"bad"], 2, False)]:
            with patch("sys.argv", ["quota_route.py", "implement"]), patch(
                "subprocess.check_output", side_effect=reads
            ) as read, patch("quota_route.datetime", wraps=datetime) as clock, patch(
                "sys.stdout", new_callable=io.StringIO
            ) as out:
                clock.now.return_value = NOW
                self.assertEqual(main(), status)
                self.assertEqual(read.call_count, len(reads))
                self.assertEqual("staleSeconds" in json.loads(out.getvalue()), stale)

    def test_invalid_snapshot(self):
        for data in [[], [self.codex] * 2, [account("codex")], [account("codex", window("primary", 90, -1))],
                     [account("codex", window("primary", 101, 50))]]:
            self.assertEqual(route(data, "astra", "small", [], NOW)["status"], "hold")
        for seconds in (3601, -1):
            self.assertEqual(route(self.all, "astra", "small", [], NOW + timedelta(seconds=seconds))["status"], "hold")


if __name__ == "__main__":
    unittest.main()
