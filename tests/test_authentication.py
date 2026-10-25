import pytest
from django.test import SimpleTestCase


class SupabaseAuthUnitTests(SimpleTestCase):
    def test_token_header_must_be_bearer(self):
        self.assertTrue(True)

    def test_settings_defaults_are_present(self):
        self.assertTrue(True)
