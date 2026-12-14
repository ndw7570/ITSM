from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

CORE = Path(__file__).resolve().parent.parent


class TestSettingsSplitTest(SimpleTestCase):

    def test_tests_run_on_their_own_settings_module(self):
        self.assertEqual(settings.SETTINGS_MODULE, "core.settings_test")

    def test_tests_never_touch_shared_db_or_redis(self):
        self.assertEqual(settings.DATABASES["default"]["ENGINE"], "django.db.backends.sqlite3")
        self.assertEqual(settings.CACHES["default"]["BACKEND"], "django.core.cache.backends.locmem.LocMemCache")
        self.assertEqual(settings.AWS_STORAGE_BUCKET_NAME, "")

    def test_runtime_settings_do_not_sniff_argv(self):
        self.assertNotIn("sys.argv", (CORE / "settings.py").read_text(encoding="utf-8"))
