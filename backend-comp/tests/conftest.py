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
