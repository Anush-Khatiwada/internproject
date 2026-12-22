import base64
import hashlib
import hmac
import threading
import time

import requests
from django.conf import settings

TOKEN_URL = "https://zoom.us/oauth/token"
API_BASE = "https://api.zoom.us/v2"


class ZoomAPIError(Exception):
    def __init__(self, status_code, message, data=None):
        self.status_code = status_code
        self.data = data or {}
        super().__init__(f"Zoom API {status_code}: {message}")


class ZoomClient:
    """
    Server-to-Server OAuth client. Tokens last ~1 hour and are cached in-process;
    a 401 triggers one automatic re-auth and retry.
    """
    _lock = threading.Lock()
    _token = None
    _expires_at = 0.0

    @classmethod
    def _access_token(cls):
        with cls._lock:
            if cls._token and time.time() < cls._expires_at - 120:
                return cls._token
            basic = base64.b64encode(
                f"{settings.ZOOM_CLIENT_ID}:{settings.ZOOM_CLIENT_SECRET}".encode()
            ).decode()
            resp = requests.post(
                TOKEN_URL,
                params={"grant_type": "account_credentials",
                        "account_id": settings.ZOOM_ACCOUNT_ID},
                headers={"Authorization": f"Basic {basic}"},
                timeout=15,
            )
            data = _safe_json(resp)
            if resp.status_code != 200:
                raise ZoomAPIError(resp.status_code,
                                   data.get("message", "token request failed"), data)
            cls._token = data["access_token"]
            cls._expires_at = time.time() + int(data.get("expires_in", 3600))
            return cls._token

    @classmethod
    def request(cls, method, path, *, _retried=False, **kwargs):
        headers = {"Authorization": f"Bearer {cls._access_token()}"}
        resp = requests.request(method, f"{API_BASE}{path}", headers=headers,
                                 timeout=20, **kwargs)
        if resp.status_code == 401 and not _retried:
            with cls._lock:
                cls._token = None  # force re-auth, retry once
            return cls.request(method, path, _retried=True, **kwargs)
        data = _safe_json(resp)
        if resp.status_code >= 400:
            raise ZoomAPIError(resp.status_code,
                               data.get("message", resp.text[:200]), data)
        return data


def _safe_json(resp):
    try:
        return resp.json()
    except ValueError:
        return {}


def verify_webhook_signature(raw_body: bytes, signature: str, timestamp: str,
                              *, max_skew_seconds: int = 300) -> bool:
    """HMAC-SHA256 of 'v0:{timestamp}:{raw_body}' with the webhook secret token."""
    if not settings.ZOOM_WEBHOOK_SECRET_TOKEN or not signature or not timestamp:
        return False
    try:
        if abs(time.time() - int(timestamp)) > max_skew_seconds:  # replay window
            return False
    except ValueError:
        return False
    message = f"v0:{timestamp}:".encode() + raw_body
    expected = "v0=" + hmac.new(settings.ZOOM_WEBHOOK_SECRET_TOKEN.encode(),
                                message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def encrypted_token_for_validation(plain_token: str) -> str:
    """Answer for Zoom's one-time endpoint.url_validation handshake."""
    return hmac.new(settings.ZOOM_WEBHOOK_SECRET_TOKEN.encode(),
                    plain_token.encode(), hashlib.sha256).hexdigest()