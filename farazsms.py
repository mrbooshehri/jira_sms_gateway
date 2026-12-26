"""Official Faraz SMS REST client.

API base URL: https://api.farazsms.com
Website: https://farazsms.com
Docs: https://docs.farazsms.com
"""
from __future__ import print_function

import json

import requests

DEFAULT_BASE_URL = "https://api.farazsms.com"
SIMPLE_SMS_PATH = "/ws/v1/sms/simple"
PATTERN_SMS_PATH = "/ws/v1/sms/pattern"
DEFAULT_NUMBER_FORMAT = "english"
DEFAULT_TIMEOUT = 15


class FarazSMSError(Exception):
    """Raised when a Faraz SMS request fails."""

    def __init__(self, message, status_code=None, response_body=None):
        super(FarazSMSError, self).__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class FarazSMSClient(object):
    """HTTP client for the official Faraz SMS web service."""

    def __init__(
        self,
        api_key,
        line_number,
        base_url=None,
        number_format=None,
        timeout=None,
        session=None,
    ):
        if not api_key or not str(api_key).strip():
            raise FarazSMSError("Faraz SMS API key is required")
        if not line_number or not str(line_number).strip():
            raise FarazSMSError("Faraz SMS line number is required")

        self.api_key = str(api_key).strip()
        self.line_number = str(line_number).strip()
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        self.number_format = number_format or DEFAULT_NUMBER_FORMAT
        self.timeout = DEFAULT_TIMEOUT if timeout is None else timeout
        self.session = session or requests.Session()

    def _headers(self):
        return {
            "Api-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _url(self, path):
        return "{}{}".format(self.base_url, path)

    def _post(self, path, payload):
        url = self._url(path)
        try:
            response = self.session.post(
                url,
                headers=self._headers(),
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise FarazSMSError("Faraz SMS request failed: {}".format(exc))

        body_text = response.text
        parsed = None
        if body_text:
            try:
                parsed = response.json()
            except ValueError:
                parsed = None

        if response.status_code < 200 or response.status_code >= 300:
            detail = body_text or response.reason
            raise FarazSMSError(
                "Faraz SMS returned HTTP {}: {}".format(response.status_code, detail),
                status_code=response.status_code,
                response_body=parsed if parsed is not None else body_text,
            )

        if isinstance(parsed, dict) and parsed.get("status") == "error":
            message = parsed.get("message") or "Faraz SMS returned an error status"
            raise FarazSMSError(
                message,
                status_code=response.status_code,
                response_body=parsed,
            )

        if parsed is None:
            if body_text:
                raise FarazSMSError(
                    "Faraz SMS returned a non-JSON response",
                    status_code=response.status_code,
                    response_body=body_text,
                )
            return {}

        return parsed

    def send_simple(self, text, recipients):
        if not text:
            raise FarazSMSError("Faraz SMS text is required")
        recipient_list = [str(item).strip() for item in (recipients or []) if str(item).strip()]
        if not recipient_list:
            raise FarazSMSError("Faraz SMS recipients are required")

        payload = {
            "text": text,
            "recipients": recipient_list,
            "line_number": self.line_number,
            "number_format": self.number_format,
        }
        return self._post(SIMPLE_SMS_PATH, payload)

    def send_pattern(self, code, attributes, recipient):
        if not code or not str(code).strip():
            raise FarazSMSError("Faraz SMS pattern code is required")
        if not recipient or not str(recipient).strip():
            raise FarazSMSError("Faraz SMS pattern recipient is required")
        if attributes is None:
            attributes = {}
        if not isinstance(attributes, dict):
            raise FarazSMSError("Faraz SMS pattern attributes must be an object")

        payload = {
            "code": str(code).strip(),
            "attributes": attributes,
            "recipient": str(recipient).strip(),
            "line_number": self.line_number,
            "number_format": self.number_format,
        }
        return self._post(PATTERN_SMS_PATH, payload)


def dumps_payload(payload):
    """Serialize a payload the same way requests encodes JSON bodies."""
    return json.dumps(payload, separators=(",", ":"))
