import json
import unittest
from unittest.mock import patch

from updates import latest_release, version_key


class Releases(unittest.TestCase):
    def test_semver_precedence(self):
        versions = ["v0.1.0-alpha", "v0.1.0-beta.1", "v0.1.0-beta.10", "v0.1.0-rc.1",
                    "v0.1.0", "v0.2.0", "v1.0.0"]
        self.assertEqual(sorted(versions[::-1], key=version_key), versions)
        self.assertEqual(version_key("1.0.0+test"), version_key("v1.0.0"))
        self.assertIsNone(version_key("latest"))
        self.assertIsNone(version_key("v1.0.0-beta.01"))

    def test_beta_and_pagination(self):
        first = [{"tag_name": "v1.0.0", "draft": True}] * 98 + [
            {"tag_name": "nightly", "draft": False}, {"tag_name": "v0.1.0-beta.2", "draft": False}]
        last = [{"tag_name": "v0.1.0-beta.10", "draft": False}]
        with patch("feeds.fetch", side_effect=[json.dumps(first), json.dumps(last)]) as fetch:
            self.assertEqual(latest_release()[1], "v0.1.0-beta.10")
            self.assertIn("page=2", fetch.call_args.args[0])

    def test_empty_and_invalid(self):
        with patch("feeds.fetch", return_value="[]"):
            self.assertIsNone(latest_release())
        with patch("feeds.fetch", return_value='{"message":"unavailable"}'):
            with self.assertRaises(ValueError):
                latest_release()
