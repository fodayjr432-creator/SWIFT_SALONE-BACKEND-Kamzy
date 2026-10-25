from django.test import SimpleTestCase
from django.urls import reverse


class ApiRouteSmokeTests(SimpleTestCase):
    def test_health_endpoint_exposes_service_status(self):
        response = self.client.get(reverse("healthcheck"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_auth_status_endpoint_exposes_expected_message(self):
        response = self.client.get(reverse("auth-status"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("Supabase JWT", response.json()["authentication"])
