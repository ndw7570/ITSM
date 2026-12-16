from django.contrib.auth import get_user_model
from django.core.cache import cache

from workbase.accounts import tier as tier_svc
from workbase.accounts.models import UserProfile

User = get_user_model()

PASSWORD = "Strong-pass-2026!"


def make_user(username: str, *, role: str | None = None, tier: str = UserProfile.Tier.USER,
              display_name: str = "", password: str = PASSWORD):
    user = User.objects.create_user(username=username, password=password)
    UserProfile.objects.create(user=user, role=role, display_name=display_name)
    if tier != UserProfile.Tier.USER:
        tier_svc.set_tier(user, tier)
    user.refresh_from_db()
    return user


def login(client, username: str, password: str = PASSWORD) -> dict:
    cache.clear()
    response = client.post("/users/auth/login/", {"username": username, "password": password}, format="json")
    assert response.status_code == 200, response.content
    return response.json()


def bearer(client, access: str) -> None:
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
