"""Adaptadores exclusivos de homologação. Nunca registrar respostas ou headers."""

import hmac
import json
import os
import re
import time
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from twilio.http.http_client import TwilioHttpClient
from twilio.request_validator import RequestValidator
from twilio.rest import Client

env = os.environ


class Unavailable(Exception):
    pass


class Invalid(Exception):
    pass


def required(key):
    if not env.get(key):
        raise Unavailable()
    return env[key]


def phone(value):
    if not isinstance(value, str) or not re.fullmatch(r"[+0-9 ()-]{10,24}", value):
        raise Invalid()
    digits = re.sub("[ ()-]", "", value)
    digits = digits.removeprefix("+")
    if len(digits) == 11:
        digits = "55" + digits
    if not re.fullmatch("55[1-9]{2}9[0-9]{8}", digits):
        raise Invalid()
    return "+" + digits


def allowed(number):
    if number not in env.get("STAGING_PHONES", "").split(","):
        raise Invalid()


def send_json(method, url, headers, payload):
    try:
        r = httpx.request(
            method,
            url,
            headers=headers,
            json=payload,
            timeout=6,
            follow_redirects=False,
        )
        if r.status_code in (400, 401, 403, 422):
            raise Invalid()
        r.raise_for_status()
        data = r.json() if r.content else {}
        if not isinstance(data, dict):
            raise Unavailable()
        return data
    except (httpx.HTTPError, ValueError):
        raise Unavailable() from None


class Supabase:
    def call(self, method, path, token=None, data=None):
        base = required("SUPABASE_URL").rstrip("/")
        if not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", base):
            raise Unavailable()
        headers = {"apikey": required("SUPABASE_PUBLISHABLE_KEY")}
        if token:
            headers["Authorization"] = "Bearer " + token
        return send_json(method, base + "/auth/v1/" + path, headers, data)


STATES = {
    "Not Started": "SESSION_CREATED",
    "In Progress": "IN_PROGRESS",
    "Awaiting User": "IN_PROGRESS",
    "Resubmitted": "SUBMITTED",
    "In Review": "MANUAL_REVIEW",
    "Approved": "APPROVED",
    "Declined": "DECLINED",
    "Expired": "EXPIRED",
    "Kyc Expired": "EXPIRED",
    "Abandoned": "CANCELED",
}


def next_identity(old, new):
    if old == "APPROVED":
        return new == "EXPIRED"
    if old in ("EXPIRED", "CANCELED", "DECLINED", "ERROR"):
        return False
    if old == "MANUAL_REVIEW" and new == "SUBMITTED":
        return True
    order = [
        "SESSION_CREATED",
        "IN_PROGRESS",
        "SUBMITTED",
        "PROCESSING",
        "MANUAL_REVIEW",
    ]
    return old in order and (
        new in ("APPROVED", "DECLINED", "EXPIRED", "CANCELED")
        or new in order
        and order.index(new) > order.index(old)
    )


class Didit:
    def create(self, kind, ref, origin):
        workflow = required("DIDIT_" + kind.upper() + "_WORKFLOW_ID")
        required("DIDIT_WEBHOOK_SECRET")
        result = send_json(
            "POST",
            "https://verification.didit.me/v3/session/",
            {"x-api-key": required("DIDIT_API_KEY")},
            dict(
                workflow_id=workflow, vendor_data=ref, callback=origin + "/onboarding"
            ),
        )
        try:
            url = result["url"]
            parts = urlsplit(url)
            if parts.scheme != "https" or parts.netloc != required("DIDIT_HOST"):
                raise Unavailable()
            return str(UUID(result["session_id"])), url
        except (ValueError, KeyError, AttributeError, TypeError):
            raise Unavailable() from None

    def verify(self, raw, headers):
        secret = required("DIDIT_WEBHOOK_SECRET")
        mac = hmac.digest(secret.encode(), raw, "sha256").hex()
        if not hmac.compare_digest(
            mac.encode(), headers.get("X-Signature", "").encode()
        ):
            raise Invalid()
        try:
            p = json.loads(raw)
            stamp = p["timestamp"]
            if (
                type(stamp) != int
                or str(stamp) != headers.get("X-Timestamp")
                or abs(time.time() - stamp) > 300
                or p["webhook_type"] != "status.updated"
            ):
                raise Invalid()
            return str(UUID(p["session_id"])), STATES[p["status"]], stamp
        except (KeyError, ValueError, AttributeError, TypeError):
            raise Invalid() from None


DELIVERY = {
    "accepted": "QUEUED",
    "scheduled": "QUEUED",
    "queued": "QUEUED",
    "sending": "SENDING",
    "sent": "SENT",
    "delivered": "DELIVERED",
    "read": "DELIVERED",
    "undelivered": "UNDELIVERED",
    "failed": "FAILED",
    "canceled": "CANCELED",
}


def next_delivery(old, new):
    order = ["CREATED", "QUEUED", "SENDING", "SENT"]
    if old in ("DELIVERED", "FAILED", "CANCELED", "UNDELIVERED"):
        return False
    return new != old and (
        old == "UNKNOWN" or new not in order or order.index(new) > order.index(old)
    )


class Communications:
    def verify(self, origin, path, form, signature):
        if (
            not signature
            or not signature.isascii()
            or not RequestValidator(required("TWILIO_AUTH_TOKEN")).validate(
                origin + path, form, signature
            )
        ):
            raise Invalid()
        if form.get("AccountSid") != required("TWILIO_ACCOUNT_SID"):
            raise Invalid()
        sid = form.get("MessageSid", "")
        if not re.fullmatch(r"(SM|MM)[a-fA-F0-9]{32}", sid):
            raise Invalid()
        return sid

    def send(self, number, channel, template, origin):
        allowed(number)
        if required("MESSAGING_ENABLED") != "yes" or env.get("APP_ENV") != "staging":
            raise Unavailable()
        required("TWILIO_AUTH_TOKEN")
        client = Client(
            required("TWILIO_API_KEY_SID"),
            required("TWILIO_API_KEY_SECRET"),
            required("TWILIO_ACCOUNT_SID"),
            http_client=TwilioHttpClient(timeout=6, max_retries=0),
        )
        dest = ("whatsapp:" if channel == "whatsapp" else "") + number
        return client.messages.create(
            to=dest,
            messaging_service_sid=required("TWILIO_MESSAGING_SERVICE_SID"),
            content_sid=required(
                "TWILIO_" + channel.upper() + "_" + template.upper() + "_SID"
            ),
            status_callback=origin + "/api/webhooks/twilio/status",
        )
