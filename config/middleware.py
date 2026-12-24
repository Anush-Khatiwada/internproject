import hmac
import ipaddress

from django.conf import settings


class TrustedProxyClientIPMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        client_ip = request.META.pop("HTTP_X_FORWARDED_FOR", "")
        forwarded_proto = request.META.pop("HTTP_X_FORWARDED_PROTO", "")
        proxy_secret = request.META.pop("HTTP_X_DJANGO_PROXY_SECRET", "")
        trusted_secret = settings.DJANGO_PROXY_SECRET

        trusted_proxy = trusted_secret and hmac.compare_digest(proxy_secret, trusted_secret)
        if trusted_proxy and client_ip:
            try:
                request.META["REMOTE_ADDR"] = str(ipaddress.ip_address(client_ip))
            except ValueError:
                pass
        if trusted_proxy and forwarded_proto in {"http", "https"}:
            request.META["HTTP_X_FORWARDED_PROTO"] = forwarded_proto

        return self.get_response(request)
