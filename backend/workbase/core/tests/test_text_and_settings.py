from django.conf import settings
from django.test import SimpleTestCase
from rest_framework.settings import api_settings

from workbase.core.text import josa


class JosaTests(SimpleTestCase):
    def test_picks_by_final_consonant(self):
        self.assertEqual(josa("직원", "이/가"), "이")
        self.assertEqual(josa("대상자", "이/가"), "가")
        self.assertEqual(josa("발령 11", "을/를"), "을")
        self.assertEqual(josa("2", "은/는"), "는")


class SettingsTests(SimpleTestCase):
    def test_num_proxies_is_read_by_drf(self):
        self.assertEqual(api_settings.NUM_PROXIES, 1)

    def test_api_schema_requires_login(self):
        self.assertIn(
            "rest_framework.permissions.IsAuthenticated",
            settings.SPECTACULAR_SETTINGS["SERVE_PERMISSIONS"],
        )
