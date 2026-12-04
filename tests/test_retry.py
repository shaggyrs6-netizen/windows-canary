import unittest
from unittest.mock import patch

import feeds
from indicator import indicator


class RetryTests(unittest.TestCase):
    def test_complete_failure_recovers_on_normal_poll(self):
        for keys, probe in [(["github", "claude"], False), (["github"], True)]:
            with self.subTest(keys=keys), patch.object(feeds, "probe", return_value=False), \
                    patch.object(feeds, "read_source", return_value=None) as read:
                state = {"favourites": keys, "probe": probe}
                for now in (1000, 1295, 1595):
                    with patch.object(feeds.time, "time", return_value=now):
                        feeds.refresh(state, False, selected_only=True, polling=True)
                    self.assertEqual(state["failedBatchSize"], len(keys))
                    for entry in state["sources"].values():
                        self.assertEqual(entry["retry"], now + 300)
                        self.assertEqual(entry["backoffFailures"], 0)
                read.return_value = []
                with patch.object(feeds.time, "time", return_value=1895):
                    feeds.refresh(state, False, selected_only=True, polling=True)
                self.assertEqual(state["lastFeedBatch"]["successful"], len(keys))
                self.assertTrue(state["lastFeedBatch"]["automatic"])
                self.assertEqual(state["failedBatchSize"], 0)

    def test_isolated_failure_exact_slack_and_backoff(self):
        state = {"favourites": ["github", "claude"]}
        with patch.object(feeds, "read_source", side_effect=lambda key: None if key == "github" else []):
            for now, poll, failures in [(1000, True, 1), (1294, True, 1), (1594, True, 2),
                                        (2193, False, 2)]:
                with patch.object(feeds.time, "time", return_value=now):
                    feeds.refresh(state, False, selected_only=True, polling=poll)
                self.assertEqual(state["sources"]["github"]["failures"], failures)
                self.assertEqual(state["failedBatchSize"], 0)
            self.assertEqual(state["sources"]["github"]["retry"], 2194)

    def test_cached_omission_and_unavailable(self):
        old = feeds.incident("id", "Sample", "active")
        cache, _ = feeds.merge({}, [old], 1000)
        cache, changes = feeds.merge(cache, [], 1300)
        self.assertEqual(changes, [])
        state = {"alerts": ["github"], "sources": {"github": cache}}
        def result(now):
            with patch.object(feeds.time, "time", return_value=now):
                return indicator(feeds.view(state)["rows"], now)
        level, dot, text = result(1300)
        self.assertEqual((level, dot), ("neutral", True))
        self.assertIn("Awaiting confirmation: GitHub", text)
        self.assertEqual(result(2201)[0], "unknown")
        state["sources"]["github"], _ = feeds.merge(cache, None, 1400)
        self.assertIn("Unavailable: GitHub", result(1400)[2])
        unlisted, changes = feeds.merge(cache, [], 1300 + 86400)
        self.assertEqual((unlisted["events"][0]["state"], changes), ("unlisted", []))
        _, changes = feeds.merge(cache, [dict(old, state="resolved")], 1400)
        self.assertEqual(changes[0][0], "resolved")

    def test_failed_batch_with_reachable_probe(self):
        state = {"probe": True, "favourites": ["github"]}
        with patch.object(feeds, "probe", return_value=True), patch.object(feeds, "read_source", return_value=None):
            feeds.refresh(state, True, selected_only=True)
        self.assertEqual(state["connection"], "reachable")
        self.assertEqual(state["sources"]["github"]["backoffFailures"], 1)
        self.assertEqual(feeds.view(state)["failedBatchSize"], 1)
