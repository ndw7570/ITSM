import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from basis.attachments.models import Attachment
from notes.models import Note

pytestmark = pytest.mark.django_db

PDF = b"%PDF-1.7\n" + b"0" * 100
EXE = b"MZ\x90\x00" + b"0" * 100


@pytest.fixture(autouse=True)
def media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def writer(make_user):
    user = make_user("w", roles=["writer"])
    client = APIClient()
    client.force_authenticate(user)
    return client, user


def upload(client, note, name="a.pdf", content=PDF):
    return client.post(
        f"/api/attachments/notes.note/{note.pk}/",
        {"file": SimpleUploadedFile(name, content)},
        format="multipart",
    )


def test_upload_and_download(writer):
    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    response = upload(client, note)
    assert response.status_code == 201
    attachment_id = response.json()["data"]["id"]
    download = client.get(f"/api/attachments/notes.note/{note.pk}/{attachment_id}/download/")
    assert download.status_code == 200
    assert b"".join(download.streaming_content) == PDF


def test_pdf_extension_with_exe_content_415(writer):
    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    response = upload(client, note, "a.pdf", EXE)
    assert response.status_code == 415
    assert Attachment.all_objects.count() == 0


def test_unknown_extension_415(writer):
    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    assert upload(client, note, "a.exe", EXE).status_code == 415


def test_oversize_413(writer, settings):
    settings.BASIS = {**settings.BASIS, "ATTACHMENT_MAX_BYTES": 50}
    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    assert upload(client, note).status_code == 413


def test_detach_other_targets_attachment_404(writer):
    client, user = writer
    mine = Note.objects.create(title="mine", created_by=user)
    other = Note.objects.create(title="other", created_by=user)
    attachment_id = upload(client, other).json()["data"]["id"]
    response = client.post(f"/api/attachments/notes.note/{mine.pk}/{attachment_id}/detach/")
    assert response.status_code == 404
    assert Attachment.objects.filter(pk=attachment_id).exists()


def test_download_requires_target_read(writer, make_user):
    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    attachment_id = upload(client, note).json()["data"]["id"]
    stranger = APIClient()
    stranger.force_authenticate(make_user("s", roles=["writer"]))
    assert stranger.get(f"/api/attachments/notes.note/{note.pk}/{attachment_id}/download/").status_code == 404


def test_attach_to_others_note_denied(writer, make_user):
    client, _ = writer
    reviewer = make_user("r", roles=["reviewer"])
    note = Note.objects.create(title="a", created_by=reviewer)
    reviewer_client = APIClient()
    reviewer_client.force_authenticate(reviewer)
    assert upload(reviewer_client, note).status_code == 403


def test_unregistered_target_type_404(writer):
    client, _ = writer
    response = client.post("/api/attachments/basis_accounts.user/1/", {"file": SimpleUploadedFile("a.pdf", PDF)}, format="multipart")
    assert response.status_code == 404


def test_attachment_marked_with_owner_delete(writer):
    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    attachment_id = upload(client, note).json()["data"]["id"]
    note.soft_delete(by=user)
    assert not Attachment.objects.filter(pk=attachment_id).exists()
    assert Attachment.all_objects.get(pk=attachment_id).deleted_at is not None


def test_detach_writes_audit(writer):
    from basis.audit.models import AuditEntry

    client, user = writer
    note = Note.objects.create(title="a", created_by=user)
    attachment_id = upload(client, note).json()["data"]["id"]
    assert client.post(f"/api/attachments/notes.note/{note.pk}/{attachment_id}/detach/").status_code == 200
    assert AuditEntry.objects.filter(action="note.detach").count() == 1
