import pytest
from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APIClient

from basis.audit.models import AuditEntry
from basis.audit.service import record
from basis.errors import Denied
from notes.models import Note

pytestmark = pytest.mark.django_db
RRN = "9001011234567"


def authed(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_create_response_never_contains_plain_rrn(make_user):
    client = authed(make_user("w", roles=["writer"]))
    body = client.post("/api/notes/create/", {"title": "a", "rrn": RRN}, format="json").json()
    assert RRN not in str(body)
    assert "900101-1" not in str(body).replace("900101-1******", "")


def test_auto_crud_output_omits_encrypted_fields():
    from basis.commands import CrudCommands

    crud = CrudCommands(Note, ["title", "rrn"], "t")
    assert "rrn" not in crud["create"].output().fields


def test_no_role_gets_403_before_existence_is_revealed(make_user):
    client = authed(make_user("nobody"))
    existing = Note.objects.create(title="a")
    assert client.post(f"/api/notes/{existing.pk}/delete/", {"version": 1}, format="json").status_code == 403
    assert client.post("/api/notes/999999/delete/", {"version": 1}, format="json").status_code == 403


def test_command_target_outside_read_scope_is_404(make_user):
    other = make_user("o", roles=["writer"])
    note = Note.objects.create(title="theirs", created_by=other)
    client = authed(make_user("w", roles=["writer"]))
    assert client.post(f"/api/notes/{note.pk}/update/", {"version": 1, "title": "x"}, format="json").status_code == 404


def test_user_target_requires_can_manage_even_without_object_check(make_user, isolated_policies):
    from basis.accounts.models import User
    from basis.commands import Command, execute

    isolated_policies.register("account.poke", tiers=("admin",), business=False)

    class Poke(Command):
        action = "account.poke"
        model = User

        def run(self, actor, target, data):
            return target

    admin = make_user("a", tier="admin")
    peer = make_user("a2", tier="admin")
    with pytest.raises(Denied):
        execute(Poke, admin, target_id=peer.pk)


def test_duplicate_is_409_not_500(make_user):
    client = authed(make_user("w", roles=["writer"]))
    client.post("/api/notes/create/", {"title": "same"}, format="json")
    response = client.post("/api/notes/create/", {"title": "same"}, format="json")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "duplicate"


def test_rrn_index_ignores_hyphen(make_user):
    client = authed(make_user("w", roles=["writer"]))
    assert client.post("/api/notes/create/", {"title": "a", "rrn": "900101-1234567"}, format="json").status_code == 201
    assert client.post("/api/notes/create/", {"title": "b", "rrn": RRN}, format="json").status_code == 409


def test_temp_password_does_not_take_a_history_slot(make_user, jwt_login):
    admin = make_user("a", tier="admin")
    member = make_user("m")
    client, _ = jwt_login("m")
    current = "Very-long-pass-123"
    for new in ("First-long-pass-1", "Second-long-pass-2", "Third-long-pass-3"):
        assert client.post("/api/auth/password/", {"current": current, "new": new}, format="json").status_code == 200
        client, _ = jwt_login("m", password=new)
        current = new
    temp = authed(admin).post(f"/api/accounts/{member.pk}/reset-password/", {}, format="json").json()["data"]["temp_password"]
    client, _ = jwt_login("m", password=temp)
    response = client.post("/api/auth/password/", {"current": temp, "new": "First-long-pass-1"}, format="json")
    assert response.status_code == 400


def test_login_limited_per_username_even_with_spoofed_xff(make_user, jwt_login):
    make_user("w")
    statuses = [jwt_login("w", password="wrong", HTTP_X_FORWARDED_FOR=f"198.51.100.{n}")[1].status_code for n in range(6)]
    assert statuses[-1] == 429


def test_num_proxies_must_be_declared(settings):
    from basis.apps import check_required_settings

    settings.REST_FRAMEWORK = {k: v for k, v in settings.REST_FRAMEWORK.items() if k != "NUM_PROXIES"}
    with pytest.raises(ImproperlyConfigured):
        check_required_settings()


def test_audit_base_manager_cannot_update(make_user):
    record(make_user("a"), "x.y")
    with pytest.raises(Denied):
        AuditEntry._base_manager.all().update(action="forged")
    assert AuditEntry.objects.get().action == "x.y"
