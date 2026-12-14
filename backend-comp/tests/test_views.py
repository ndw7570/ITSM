import pytest
from django.core.exceptions import ImproperlyConfigured
from rest_framework.test import APIClient

from basis.views import ReadViewSet
from notes.models import Note

pytestmark = pytest.mark.django_db


@pytest.fixture
def as_user(make_user):
    def login(username, roles):
        client = APIClient()
        user = make_user(username, roles=roles)
        client.force_authenticate(user)
        return client, user

    return login


def test_patch_is_method_not_allowed(as_user):
    client, user = as_user("w", ["writer"])
    note = Note.objects.create(title="a", created_by=user)
    for method in (client.patch, client.put, client.delete):
        response = method(f"/api/notes/{note.pk}/", {"title": "b"}, format="json")
        assert response.status_code == 405
    note.refresh_from_db()
    assert note.title == "a"


def test_unknown_query_param_400(as_user):
    client, _ = as_user("w", ["writer"])
    response = client.get("/api/notes/?soft_delete_mode=all")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unknown_query_param"


def test_declared_filter_works(as_user):
    client, _ = as_user("r", ["reviewer"])
    Note.objects.create(title="alpha")
    Note.objects.create(title="beta")
    response = client.get("/api/notes/?title=alp")
    assert [row["title"] for row in response.json()["data"]["results"]] == ["alpha"]


def test_list_respects_scope(as_user):
    client, user = as_user("w", ["writer"])
    Note.objects.create(title="mine", created_by=user)
    Note.objects.create(title="theirs")
    body = client.get("/api/notes/").json()
    assert body["ok"] is True
    assert [row["title"] for row in body["data"]["results"]] == ["mine"]


def test_retrieve_outside_scope_is_404(as_user):
    client, _ = as_user("w", ["writer"])
    other = Note.objects.create(title="theirs")
    assert client.get(f"/api/notes/{other.pk}/").status_code == 404


def test_rrn_is_masked_in_read(as_user):
    client, _ = as_user("r", ["reviewer"])
    note = Note.objects.create(title="a", rrn="9001011234567")
    assert client.get(f"/api/notes/{note.pk}/").json()["data"]["rrn"] == "900101-1******"


def test_read_viewset_without_action_fails_at_definition():
    with pytest.raises(ImproperlyConfigured):
        type("Bad", (ReadViewSet,), {"model": Note})


def test_command_endpoint_envelope(as_user):
    client, _ = as_user("w", ["writer"])
    response = client.post("/api/notes/create/", {"title": "a"}, format="json")
    assert response.status_code == 201
    body = response.json()
    assert body["ok"] is True and body["data"]["title"] == "a"


def test_command_endpoint_denied_envelope(as_user):
    client, _ = as_user("r", ["reviewer"])
    response = client.post("/api/notes/create/", {"title": "a"}, format="json")
    assert response.status_code == 403
    assert response.json()["ok"] is False


def test_anonymous_gets_401():
    assert APIClient().get("/api/notes/").status_code == 401


def test_submit_then_approve_flow(as_user):
    writer, user = as_user("w", ["writer"])
    reviewer, _ = as_user("r", ["reviewer"])
    note = Note.objects.create(title="a", created_by=user)
    assert writer.post(f"/api/notes/{note.pk}/submit/", {"version": 1}, format="json").status_code == 200
    assert writer.post(f"/api/notes/{note.pk}/approve/", {"version": 2}, format="json").status_code == 403
    assert reviewer.post(f"/api/notes/{note.pk}/approve/", {"version": 2}, format="json").status_code == 200
    note.refresh_from_db()
    assert note.status == "approved"
