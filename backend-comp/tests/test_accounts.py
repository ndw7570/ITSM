from datetime import timedelta

import pytest

from basis import clock
from basis.accounts.models import User

pytestmark = pytest.mark.django_db
PW = "Very-long-pass-123"


def test_login_returns_tokens(make_user, jwt_login):
    make_user("w", roles=["writer"])
    client, response = jwt_login("w")
    assert response.status_code == 200
    assert client.get("/api/notes/").status_code == 200


def test_reset_password_on_higher_tier_denied(make_user, jwt_login):
    make_user("owner", tier="owner")
    system = make_user("sys", tier="system")
    client, _ = jwt_login("owner")
    response = client.post(f"/api/accounts/{system.pk}/reset-password/", {}, format="json")
    assert response.status_code == 403
    system.refresh_from_db()
    assert system.check_password(PW)


def test_reset_password_on_same_tier_denied(make_user, jwt_login):
    make_user("a1", tier="admin")
    other = make_user("a2", tier="admin")
    client, _ = jwt_login("a1")
    assert client.post(f"/api/accounts/{other.pk}/reset-password/", {}, format="json").status_code == 403


def test_reset_password_on_lower_tier_returns_temp_once(make_user, jwt_login):
    make_user("a", tier="admin")
    member = make_user("m")
    client, _ = jwt_login("a")
    response = client.post(f"/api/accounts/{member.pk}/reset-password/", {}, format="json")
    assert response.status_code == 200
    temp = response.json()["data"]["temp_password"]
    member.refresh_from_db()
    assert member.check_password(temp)
    assert member.temp_password_until is not None


def test_lock_higher_tier_denied(make_user, jwt_login):
    make_user("a", tier="admin")
    owner = make_user("o", tier="owner")
    client, _ = jwt_login("a")
    assert client.post(f"/api/accounts/{owner.pk}/lock/", {"reason": "x"}, format="json").status_code == 403


def test_password_change_revokes_old_tokens(make_user, jwt_login):
    make_user("w", roles=["writer"])
    client, _ = jwt_login("w")
    old = client._credentials["HTTP_AUTHORIZATION"]
    response = client.post("/api/auth/password/", {"current": PW, "new": "Another-long-pass-456"}, format="json")
    assert response.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=old)
    assert client.get("/api/notes/").status_code == 401


def test_refresh_token_revoked_by_generation(make_user, jwt_login):
    user = make_user("w", roles=["writer"])
    client, response = jwt_login("w")
    refresh = response.json()["data"]["refresh"]
    user.bump_generation()
    assert client.post("/api/auth/refresh/", {"refresh": refresh}, format="json").status_code == 401


def test_logout_all_revokes(make_user, jwt_login):
    make_user("w", roles=["writer"])
    client, _ = jwt_login("w")
    assert client.post("/api/auth/logout-all/", {}, format="json").status_code == 200
    assert client.get("/api/notes/").status_code == 401


def test_logout_blacklists_refresh(make_user, jwt_login):
    make_user("w", roles=["writer"])
    client, response = jwt_login("w")
    refresh = response.json()["data"]["refresh"]
    assert client.post("/api/auth/logout/", {"refresh": refresh}, format="json").status_code == 200
    assert client.post("/api/auth/refresh/", {"refresh": refresh}, format="json").status_code == 401


def test_locked_user_token_rejected_next_request(make_user, jwt_login):
    make_user("a", tier="admin")
    member = make_user("m", roles=["writer"])
    admin_client, _ = jwt_login("a")
    member_client, _ = jwt_login("m")
    assert admin_client.post(f"/api/accounts/{member.pk}/lock/", {"reason": "퇴사"}, format="json").status_code == 200
    assert member_client.get("/api/notes/").status_code == 401


def test_lock_requires_reason(make_user, jwt_login):
    make_user("a", tier="admin")
    member = make_user("m")
    client, _ = jwt_login("a")
    assert client.post(f"/api/accounts/{member.pk}/lock/", {}, format="json").status_code == 400


def test_temp_password_forces_change(make_user, jwt_login):
    make_user("w", roles=["writer"], temp_password_until=clock.now() + timedelta(days=7))
    client, _ = jwt_login("w")
    response = client.post("/api/notes/create/", {"title": "x"}, format="json")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "password_change_required"
    assert client.post("/api/auth/password/", {"current": PW, "new": "Another-long-pass-456"}, format="json").status_code == 200


def test_expired_temp_password_cannot_login(make_user, jwt_login):
    make_user("w", temp_password_until=clock.now() - timedelta(minutes=1))
    _, response = jwt_login("w")
    assert response.status_code == 401


def test_stale_password_blocks_business(make_user, jwt_login):
    make_user("w", roles=["writer"], password_changed_at=clock.now() - timedelta(days=91))
    client, _ = jwt_login("w")
    response = client.post("/api/notes/create/", {"title": "x"}, format="json")
    assert response.json()["error"]["code"] == "password_expired"


def test_password_min_12(make_user, jwt_login):
    make_user("w")
    client, _ = jwt_login("w")
    response = client.post("/api/auth/password/", {"current": PW, "new": "Short-1a"}, format="json")
    assert response.status_code == 400


def test_no_reuse_of_last_3(make_user, jwt_login):
    make_user("w")
    client, _ = jwt_login("w")
    current = PW
    for new in ("First-long-pass-1", "Second-long-pass-2", "Third-long-pass-3"):
        response = client.post("/api/auth/password/", {"current": current, "new": new}, format="json")
        assert response.status_code == 200, response.json()
        client, _ = jwt_login("w", password=new)
        current = new
    reused = client.post("/api/auth/password/", {"current": current, "new": "First-long-pass-1"}, format="json")
    assert reused.status_code == 400
    oldest = client.post("/api/auth/password/", {"current": current, "new": PW}, format="json")
    assert oldest.status_code == 200


def test_login_throttle_ignores_spoofed_xff(make_user, jwt_login):
    make_user("w")
    codes = []
    for n in range(6):
        _, response = jwt_login("w", password="wrong", HTTP_X_FORWARDED_FOR=f"10.9.9.{n}, 203.0.113.9")
        codes.append(response.status_code)
    assert codes[-1] == 429


def test_create_account_cannot_grant_equal_tier(make_user, jwt_login):
    make_user("a", tier="admin")
    client, _ = jwt_login("a")
    response = client.post("/api/accounts/create/", {"username": "n", "tier": "admin"}, format="json")
    assert response.status_code == 403
    assert not User.objects.filter(username="n").exists()


def test_create_account_returns_temp_password(make_user, jwt_login):
    make_user("a", tier="admin")
    client, _ = jwt_login("a")
    response = client.post("/api/accounts/create/", {"username": "n", "tier": "member", "roles": ["writer"]}, format="json")
    assert response.status_code == 201
    created = User.objects.get(username="n")
    assert created.check_password(response.json()["data"]["temp_password"])
    assert created.roles == ["writer"]


def test_set_roles_rejects_unknown_role(make_user, jwt_login):
    make_user("a", tier="admin")
    member = make_user("m")
    client, _ = jwt_login("a")
    assert client.post(f"/api/accounts/{member.pk}/roles/", {"roles": ["ghost"]}, format="json").status_code == 400


def test_audit_never_stores_password_hash(make_user, jwt_login):
    from basis.audit.models import AuditEntry

    make_user("a", tier="admin")
    member = make_user("m")
    client, _ = jwt_login("a")
    client.post(f"/api/accounts/{member.pk}/reset-password/", {}, format="json")
    entry = AuditEntry.objects.get(action="account.reset_password")
    assert "password" not in (entry.before or {}) and "password" not in (entry.after or {})
