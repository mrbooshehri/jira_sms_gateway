import json
import os
import sys
import unittest

try:
    from unittest.mock import Mock
except ImportError:
    from mock import Mock

import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from farazsms import (  # noqa: E402
    DEFAULT_BASE_URL,
    PATTERN_SMS_PATH,
    SIMPLE_SMS_PATH,
    FarazSMSClient,
    FarazSMSError,
)


def _json_response(status_code, payload, reason="OK"):
    response = Mock()
    response.status_code = status_code
    response.reason = reason
    response.text = json.dumps(payload) if not isinstance(payload, str) else payload
    if isinstance(payload, str):
        response.json.side_effect = ValueError("No JSON")
    else:
        response.json.return_value = payload
    return response


class FarazSMSClientTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.client = FarazSMSClient(
            api_key="test-api-key",
            line_number="3000505",
            session=self.session,
        )

    def test_default_base_url_is_official_farazsms_api(self):
        self.assertEqual(DEFAULT_BASE_URL, "https://api.farazsms.com")
        self.assertEqual(self.client.base_url, "https://api.farazsms.com")

    def test_simple_sms_sends_official_headers_and_payload(self):
        self.session.post.return_value = _json_response(
            200,
            {
                "status": "success",
                "message": "",
                "data": {"id": 6976329, "type": "simple", "status": "in-queue"},
            },
        )

        result = self.client.send_simple(
            "Jira issue updated",
            ["09120000000", "09120000002"],
        )

        self.session.post.assert_called_once()
        args, kwargs = self.session.post.call_args
        self.assertEqual(args[0], "https://api.farazsms.com" + SIMPLE_SMS_PATH)
        self.assertEqual(
            kwargs["headers"],
            {
                "Api-Key": "test-api-key",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        self.assertEqual(
            kwargs["json"],
            {
                "text": "Jira issue updated",
                "recipients": ["09120000000", "09120000002"],
                "line_number": "3000505",
                "number_format": "english",
            },
        )
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["data"]["id"], 6976329)

    def test_pattern_sms_sends_official_headers_and_payload(self):
        self.session.post.return_value = _json_response(
            200,
            {
                "status": "success",
                "message": "",
                "data": {"id": 42, "type": "pattern", "status": "in-queue"},
            },
        )

        result = self.client.send_pattern(
            "jira-pattern-1",
            {"issue_key": "OPS-12", "status": "Done"},
            "09121234567",
        )

        args, kwargs = self.session.post.call_args
        self.assertEqual(args[0], "https://api.farazsms.com" + PATTERN_SMS_PATH)
        self.assertEqual(kwargs["headers"]["Api-Key"], "test-api-key")
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")
        self.assertEqual(kwargs["headers"]["Accept"], "application/json")
        self.assertEqual(
            kwargs["json"],
            {
                "code": "jira-pattern-1",
                "attributes": {"issue_key": "OPS-12", "status": "Done"},
                "recipient": "09121234567",
                "line_number": "3000505",
                "number_format": "english",
            },
        )
        self.assertEqual(result["data"]["type"], "pattern")

    def test_http_error_raises_farazsms_error(self):
        self.session.post.return_value = _json_response(
            401,
            {"status": "error", "message": "Invalid API key"},
            reason="Unauthorized",
        )

        with self.assertRaises(FarazSMSError) as ctx:
            self.client.send_simple("hello", ["09120000000"])

        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn("401", str(ctx.exception))
        self.assertIn("Invalid API key", str(ctx.exception))

    def test_api_error_status_raises_farazsms_error(self):
        self.session.post.return_value = _json_response(
            200,
            {"status": "error", "message": "Insufficient balance", "data": {}},
        )

        with self.assertRaises(FarazSMSError) as ctx:
            self.client.send_pattern("code-1", {"code": "1234"}, "09120000000")

        self.assertIn("Insufficient balance", str(ctx.exception))
        self.assertEqual(ctx.exception.response_body["status"], "error")

    def test_network_error_raises_farazsms_error(self):
        self.session.post.side_effect = requests.ConnectionError("connection refused")

        with self.assertRaises(FarazSMSError) as ctx:
            self.client.send_simple("hello", ["09120000000"])

        self.assertIn("connection refused", str(ctx.exception))

    def test_non_json_success_body_raises_farazsms_error(self):
        self.session.post.return_value = _json_response(200, "not-json")

        with self.assertRaises(FarazSMSError) as ctx:
            self.client.send_simple("hello", ["09120000000"])

        self.assertIn("non-JSON", str(ctx.exception))

    def test_missing_api_key_is_rejected(self):
        with self.assertRaises(FarazSMSError):
            FarazSMSClient(api_key="", line_number="3000505")

    def test_empty_recipients_are_rejected(self):
        with self.assertRaises(FarazSMSError):
            self.client.send_simple("hello", [])


if __name__ == "__main__":
    unittest.main()
