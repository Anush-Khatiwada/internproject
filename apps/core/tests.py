from django.test import RequestFactory, TestCase, override_settings

from config.middleware import TrustedProxyClientIPMiddleware


class AdminTrailingSlashTests(TestCase):
    def test_admin_path_without_trailing_slash_redirects(self):
        response = self.client.get("/admin", follow=False)

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/admin/")


class TrustedProxyClientIPMiddlewareTests(TestCase):
    @override_settings(DJANGO_PROXY_SECRET="test-proxy-secret")
    def test_trusted_proxy_ip_replaces_proxy_address(self):
        request = RequestFactory().get(
            "/",
            HTTP_X_FORWARDED_FOR="203.0.113.10",
            HTTP_X_DJANGO_PROXY_SECRET="test-proxy-secret",
        )
        middleware = TrustedProxyClientIPMiddleware(lambda req: req)

        middleware(request)

        self.assertEqual(request.META["REMOTE_ADDR"], "203.0.113.10")
        self.assertNotIn("HTTP_X_FORWARDED_FOR", request.META)

    @override_settings(DJANGO_PROXY_SECRET="test-proxy-secret")
    def test_untrusted_forwarded_ip_is_ignored(self):
        request = RequestFactory().get(
            "/",
            HTTP_X_FORWARDED_FOR="203.0.113.10",
            HTTP_X_DJANGO_PROXY_SECRET="invalid",
        )
        original_ip = request.META["REMOTE_ADDR"]
        middleware = TrustedProxyClientIPMiddleware(lambda req: req)

        middleware(request)

        self.assertEqual(request.META["REMOTE_ADDR"], original_ip)
        self.assertNotIn("HTTP_X_FORWARDED_FOR", request.META)

    @override_settings(
        DJANGO_PROXY_SECRET="test-proxy-secret",
        SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
    )
    def test_trusted_proxy_https_scheme_is_used_for_secure_requests(self):
        request = RequestFactory().get(
            "/",
            HTTP_X_FORWARDED_PROTO="https",
            HTTP_X_DJANGO_PROXY_SECRET="test-proxy-secret",
        )
        middleware = TrustedProxyClientIPMiddleware(lambda req: req)

        middleware(request)

        self.assertTrue(request.is_secure())

    @override_settings(
        DJANGO_PROXY_SECRET="test-proxy-secret",
        SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
    )
    def test_untrusted_forwarded_https_scheme_is_ignored(self):
        request = RequestFactory().get(
            "/",
            HTTP_X_FORWARDED_PROTO="https",
            HTTP_X_DJANGO_PROXY_SECRET="invalid",
        )
        middleware = TrustedProxyClientIPMiddleware(lambda req: req)

        middleware(request)

        self.assertFalse(request.is_secure())
