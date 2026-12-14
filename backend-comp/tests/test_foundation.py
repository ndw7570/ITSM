from datetime import date

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from rest_framework.exceptions import ValidationError

from basis import clock
from basis.conf import setting
from basis.errors import Conflict, exception_handler
from basis.settings.base import require_local_database


def test_freeze_fixes_today():
    with clock.freeze(date(2030, 1, 2)):
        assert clock.today() == date(2030, 1, 2)
    assert clock.today() != date(2030, 1, 2)


def test_error_envelope():
    response = exception_handler(Conflict("stale", "바뀜"), {})
    assert response.status_code == 409
    assert response.data == {
        "ok": False,
        "data": None,
        "error": {"code": "stale", "message": "바뀜", "fields": None},
    }


def test_drf_validation_maps_to_envelope():
    response = exception_handler(ValidationError({"a": ["x"]}), {})
    assert response.status_code == 400
    assert response.data["error"]["code"] == "invalid"
    assert response.data["error"]["fields"] == {"a": ["x"]}


def test_test_settings_refuse_remote_db():
    with pytest.raises(ImproperlyConfigured):
        require_local_database({"default": {"ENGINE": "django.db.backends.postgresql", "HOST": "10.0.0.5"}})


def test_test_settings_accept_sqlite_and_localhost():
    require_local_database({"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}})
    require_local_database({"default": {"ENGINE": "django.db.backends.postgresql", "HOST": "localhost"}})


def test_missing_setting_raises():
    with override_settings(BASIS={}):
        with pytest.raises(ImproperlyConfigured):
            setting("ROLES")
