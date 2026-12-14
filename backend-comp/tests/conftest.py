import pytest

from basis import policy


@pytest.fixture
def isolated_policies():
    saved = dict(policy.registry)
    yield policy
    policy.registry.clear()
    policy.registry.update(saved)


@pytest.fixture
def make_user(db):
    from basis.accounts.models import User

    def build(username="u", tier="member", roles=(), **extra):
        user = User.objects.create_user(username=username, password="Very-long-pass-123", tier=tier, roles=list(roles), **extra)
        return user

    return build


@pytest.fixture(autouse=True)
def clear_local_cache():
    from django.core.cache import cache

    cache.clear()


@pytest.fixture
def jwt_login():
    from rest_framework.test import APIClient

    def login(username, password="Very-long-pass-123", **extra):
        client = APIClient()
        response = client.post("/api/auth/login/", {"username": username, "password": password}, format="json", **extra)
        if response.status_code == 200:
            access = response.json()["data"]["access"]
            client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        return client, response

    return login
