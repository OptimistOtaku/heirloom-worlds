"""Exercise the cloud boundary using only fake settings and a mock HTTPS client."""

import json
import unittest
from unittest.mock import patch

from heirloom import observe


class ObserveTests(unittest.TestCase):
    def setUp(self):
        config = patch.object(observe, "_local_config", return_value={})
        config.start()
        self.addCleanup(config.stop)
        self.settings = {
            "HEIRLOOM_FUTURE_AGI": "1",
            "FI_API_KEY": "fake-api",
            "FI_SECRET_KEY": "fake-secret",
            "FI_PROJECT_NAME": "test-project",
            "FI_BASE_URL": "https://example.invalid",
        }
        self.trace = {
            "sequence_id": "private-sequence",
            "branch": "inherited",
            "events": [
                {"kind": "route", "decisions": 3, "matches": 2,
                 "route_id": "private-route", "source": "private-text"},
            ],
            "metrics": {"decisions": 3, "matches": 2, "zone_penalty_seconds": 90,
                        "extra": "private-extra"},
        }
        client = patch.object(observe, "HTTPSConnection")
        self.client = client.start()
        self.addCleanup(client.stop)
        self.response = self.client.return_value.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b"{}"

    def test_search_export_uses_only_verified_counts(self):
        from tools.share_search import trace
        item = trace()
        resource = json.loads(observe._payload(item,"unit"))["resourceSpans"][0]
        span = resource["scopeSpans"][0]["spans"][0]
        self.assertFalse(span["events"])
        for field in span["attributes"]:
            if field["key"] not in ("fi.span.kind","heirloom.branch"):
                self.assertIsInstance(field["value"]["intValue"],str)
                self.assertTrue(field["value"]["intValue"].isdecimal())
        self.assertEqual(item["metrics"]["matches"],345080)
        with self.assertRaises(ValueError):
            observe._payload(dict(item,events=self.trace["events"]),"unit")
        self.client.assert_not_called()

    def test_requires_opt_in_and_each_setting(self):
        for key in self.settings:
            if key == "FI_BASE_URL":
                continue
            with self.subTest(key=key), patch.object(observe, "os") as env:
                env.getenv.side_effect = {**self.settings, key: ""}.get
                self.assertFalse(observe.status()["configured"])
                self.assertFalse(observe.publish(self.trace)["sent"])
        self.client.assert_not_called()

    def test_one_redacted_trace(self):
        with patch.object(observe, "os") as env:
            env.getenv.side_effect = self.settings.get
            self.assertTrue(observe.status()["configured"])
            self.client.assert_not_called()
            self.assertTrue(observe.publish(self.trace)["sent"])
        self.client.assert_called_once_with("api.futureagi.com", timeout=5)
        request = self.client.return_value.request
        request.assert_called_once()
        method, path, body, headers = request.call_args.args
        self.assertEqual((method, path), ("POST", "/tracer/v1/traces"))
        self.assertEqual(headers, {"Content-Type": "application/json",
                                   "X-Api-Key": "fake-api", "X-Secret-Key": "fake-secret"})
        self.assertNotIn(b"private", body)
        self.assertNotIn(b"fake", body)
        resource = json.loads(body)["resourceSpans"][0]
        attrs = {a["key"]: a["value"]["stringValue"] for a in resource["resource"]["attributes"]}
        self.assertEqual(attrs["project_name"], "test-project")
        self.assertEqual(attrs["project_type"], "observe")
        span = resource["scopeSpans"][0]["spans"][0]
        self.assertRegex(span["traceId"], "^[0-9a-f]{32}$")
        self.assertRegex(span["spanId"], "^[0-9a-f]{16}$")
        self.assertEqual(span["events"][0]["name"], "evaluation.route")
        fields = {a["key"]: a["value"] for a in span["attributes"]}
        self.assertEqual(fields["heirloom.matches"], {"intValue": "2"})
        self.assertEqual(fields["heirloom.zone_penalty_seconds"], {"intValue": "90"})

    def test_rejects_text_in_structured_fields(self):
        with patch.object(observe, "os") as env:
            env.getenv.side_effect = self.settings.get
            self.trace["events"][0]["kind"] = "private-name"
            self.assertFalse(observe.publish(self.trace)["sent"])
            self.trace["events"][0]["kind"] = "route"
            for bad in ("private-text", -1, 4, True, 0.5, None):
                with self.subTest(bad=bad):
                    self.trace["metrics"]["matches"] = bad
                    self.assertFalse(observe.publish(self.trace)["sent"])
        self.client.assert_not_called()

    def test_failures_are_redacted_and_never_retried(self):
        with patch.object(observe, "os") as env:
            env.getenv.side_effect = self.settings.get
            self.response.status = 307
            self.assertFalse(observe.publish(self.trace)["sent"])
            self.response.status = 200
            self.response.read.return_value = b'{"partialSuccess":{"rejectedSpans":"1"}}'
            self.assertFalse(observe.publish(self.trace)["sent"])
            self.client.return_value.getresponse.side_effect = TimeoutError("fake-secret")
            result = observe.publish(self.trace)
            self.assertFalse(result["sent"])
            self.assertNotIn("fake-secret", result["message"])
        self.assertEqual(self.client.return_value.request.call_count, 3)
        self.assertEqual(self.client.return_value.close.call_count, 3)
