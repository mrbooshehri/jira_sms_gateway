"""SMS gateway selection for the Jira webhook notifier."""
from __future__ import print_function

import os

from farazsms import DEFAULT_BASE_URL, DEFAULT_NUMBER_FORMAT, FarazSMSClient, FarazSMSError

SUPPORTED_GATEWAYS = ("kavenegar", "farazsms")
DEFAULT_GATEWAY = "kavenegar"


class SMSGatewayError(Exception):
    """Raised when gateway configuration or sending fails."""


def get_gateway_name(environ=None):
    env = os.environ if environ is None else environ
    name = (env.get("SMS_GATEWAY") or DEFAULT_GATEWAY).strip().lower()
    if name not in SUPPORTED_GATEWAYS:
        raise SMSGatewayError(
            "Unsupported SMS_GATEWAY '{}'. Use one of: {}".format(
                name, ", ".join(SUPPORTED_GATEWAYS)
            )
        )
    return name


class KavenegarGateway(object):
    name = "kavenegar"

    def __init__(self, api_key):
        if not api_key:
            raise SMSGatewayError("KAVENEGAR_API_KEY is required")
        from kavenegar import KavenegarAPI

        self.api = KavenegarAPI(api_key)

    def send(self, message, recipients, attributes=None):
        results = []
        for number in recipients:
            params = {
                "receptor": number,
                "message": message,
            }
            response = self.api.sms_send(params)
            print("SMS sent to {}: {}".format(number, response))
            results.append(response)
        return results


class FarazSMSGateway(object):
    name = "farazsms"

    def __init__(self, client, pattern_code=None):
        self.client = client
        self.pattern_code = (pattern_code or "").strip() or None

    @classmethod
    def from_env(cls, environ=None):
        env = os.environ if environ is None else environ
        api_key = env.get("FARAZSMS_API_KEY")
        line_number = env.get("FARAZSMS_LINE_NUMBER") or env.get("SENDER_NUMBER")
        base_url = env.get("FARAZSMS_BASE_URL") or DEFAULT_BASE_URL
        number_format = env.get("FARAZSMS_NUMBER_FORMAT") or DEFAULT_NUMBER_FORMAT
        pattern_code = env.get("FARAZSMS_PATTERN_CODE")
        try:
            client = FarazSMSClient(
                api_key=api_key,
                line_number=line_number,
                base_url=base_url,
                number_format=number_format,
            )
        except FarazSMSError as exc:
            raise SMSGatewayError(str(exc))
        return cls(client, pattern_code=pattern_code)

    def send(self, message, recipients, attributes=None):
        recipient_list = [str(item).strip() for item in (recipients or []) if str(item).strip()]
        if not recipient_list:
            raise SMSGatewayError("No SMS recipients provided")

        try:
            if self.pattern_code:
                pattern_attributes = dict(attributes or {})
                if "message" not in pattern_attributes:
                    pattern_attributes["message"] = message
                results = []
                for number in recipient_list:
                    response = self.client.send_pattern(
                        self.pattern_code,
                        pattern_attributes,
                        number,
                    )
                    print("Faraz SMS pattern sent to {}: {}".format(number, response))
                    results.append(response)
                return results

            response = self.client.send_simple(message, recipient_list)
            print("Faraz SMS simple sent to {}: {}".format(recipient_list, response))
            return [response]
        except FarazSMSError as exc:
            raise SMSGatewayError(str(exc))


def get_sms_gateway(environ=None):
    env = os.environ if environ is None else environ
    name = get_gateway_name(env)
    if name == "farazsms":
        return FarazSMSGateway.from_env(env)
    api_key = env.get("KAVENEGAR_API_KEY")
    return KavenegarGateway(api_key)
