import os
import sys
import unittest

try:
    from unittest.mock import Mock, patch
except ImportError:
    from mock import Mock, patch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from farazsms import FarazSMSError  # noqa: E402
from sms_gateway import (  # noqa: E402
    FarazSMSGateway,
    SMSGatewayError,
    get_gateway_name,
    get_sms_gateway,
)


class GatewaySelectionTests(unittest.TestCase):
    def test_default_gateway_is_kavenegar(self):
        self.assertEqual(get_gateway_name({}), "kavenegar")

    def test_farazsms_gateway_can_be_selected(self):
        self.assertEqual(get_gateway_name({"SMS_GATEWAY": "farazsms"}), "farazsms")

    def test_unknown_gateway_is_rejected(self):
        with self.assertRaises(SMSGatewayError):
            get_gateway_name({"SMS_GATEWAY": "unknown"})

    def test_farazsms_from_env_requires_credentials(self):
        with self.assertRaises(SMSGatewayError):
            get_sms_gateway({"SMS_GATEWAY": "farazsms"})


class FarazSMSGatewaySendTests(unittest.TestCase):
    def test_simple_send_when_pattern_code_is_not_configured(self):
        client = Mock()
        client.send_simple.return_value = {"status": "success"}
        gateway = FarazSMSGateway(client)

        gateway.send("Issue updated", ["09120000000", "09121111111"])

        client.send_simple.assert_called_once_with(
            "Issue updated",
            ["09120000000", "09121111111"],
        )
        client.send_pattern.assert_not_called()

    def test_pattern_send_when_pattern_code_is_configured(self):
        client = Mock()
        client.send_pattern.return_value = {"status": "success"}
        gateway = FarazSMSGateway(client, pattern_code="jira-pattern-1")

        gateway.send(
            "Issue updated",
            ["09120000000", "09121111111"],
            attributes={"issue_key": "OPS-9"},
        )

        self.assertEqual(client.send_pattern.call_count, 2)
        first_call = client.send_pattern.call_args_list[0]
        self.assertEqual(first_call[0][0], "jira-pattern-1")
        self.assertEqual(first_call[0][1]["issue_key"], "OPS-9")
        self.assertEqual(first_call[0][1]["message"], "Issue updated")
        self.assertEqual(first_call[0][2], "09120000000")
        client.send_simple.assert_not_called()

    def test_gateway_wraps_client_errors(self):
        client = Mock()
        client.send_simple.side_effect = FarazSMSError("send failed")
        gateway = FarazSMSGateway(client)

        with self.assertRaises(SMSGatewayError) as ctx:
            gateway.send("Issue updated", ["09120000000"])

        self.assertIn("send failed", str(ctx.exception))

    @patch("sms_gateway.FarazSMSClient")
    def test_from_env_uses_official_defaults(self, client_cls):
        client_cls.return_value = Mock()
        gateway = FarazSMSGateway.from_env(
            {
                "FARAZSMS_API_KEY": "abc",
                "FARAZSMS_LINE_NUMBER": "3000505",
            }
        )

        client_cls.assert_called_once_with(
            api_key="abc",
            line_number="3000505",
            base_url="https://api.farazsms.com",
            number_format="english",
        )
        self.assertIsNone(gateway.pattern_code)


if __name__ == "__main__":
    unittest.main()
