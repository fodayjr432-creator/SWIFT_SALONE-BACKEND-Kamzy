from unittest.mock import patch

from django.test import SimpleTestCase
from django.urls import reverse


class ReadinessTests(SimpleTestCase):
    def test_ready_when_database_is_available(self):
        with patch("apps.common.views.connection"):
            response = self.client.get(reverse("ready"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ready", "checks": {"database": "ok"}},
        )

    def test_ready_does_not_expose_database_errors(self):
        with patch(
            "apps.common.views.connection",
        ) as connection:
            connection.cursor.side_effect = RuntimeError("internal database detail")
            response = self.client.get(reverse("ready"))

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "unavailable", "checks": {"database": "unavailable"}},
        )
        self.assertNotIn("internal database detail", response.content.decode())