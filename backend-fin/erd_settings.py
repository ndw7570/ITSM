"""ERD 추출 전용 설정. graph_models 를 위해서만 django_extensions 를 얹는다.

운영 설정(core.settings)에 개발 도구를 넣지 않으려고 분리했다.
    python manage.py graph_models --settings=erd_settings ...
"""

from core.settings import *  # noqa: F401,F403

INSTALLED_APPS = INSTALLED_APPS + ["django_extensions"]  # noqa: F405
