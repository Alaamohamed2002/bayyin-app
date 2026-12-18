from rest_framework.test import APIClient, APITestCase


class GovernorateEndpointTests(APITestCase):
    def test_lists_every_governorate(self):
        response = APIClient().get("/api/geo/governorates/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 27)
        self.assertIn({"value": "asyut", "label": "أسيوط"}, data)

    def test_needs_no_login(self):
        self.assertEqual(APIClient().get("/api/geo/governorates/").status_code, 200)


class CorsPreflightTests(APITestCase):
    """الفرونت بيبعت Idempotency-Key، فالسيرفر لازم يسمح بيه في الـ preflight."""

    def test_preflight_allows_idempotency_key(self):
        response = APIClient().options(
            "/api/orders/place/",
            HTTP_ORIGIN="http://127.0.0.1:5173",
            HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type,authorization,idempotency-key",
        )
        allowed = response.headers.get("access-control-allow-headers", "").lower()
        self.assertIn("idempotency-key", allowed)
