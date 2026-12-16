import logging
import os
import uuid
from urllib.parse import quote

from django.core.files.storage import default_storage
from django.db import transaction

from workbase import conf
from workbase.attachments.models import Attachment

logger = logging.getLogger(__name__)

MEGABYTE = 1024 * 1024


class UploadRejected(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def rules() -> dict[str, tuple[str, int]]:
    return conf.setting("UPLOAD_RULES")


def folder_of(kind: str) -> str:
    folders = conf.setting("UPLOAD_FOLDERS")
    if kind not in folders:
        raise UploadRejected(f"알 수 없는 업로드 종류입니다: {kind}")
    return folders[kind]


def upload_folder(kind: str, user) -> str:
    if user is None or not getattr(user, "is_authenticated", False):
        raise UploadRejected("로그인이 필요합니다.", status=401)
    return f"{folder_of(kind)}/account/{user.pk}"


def base_name(filename: str) -> str:
    return os.path.basename((filename or "").replace("\\", "/"))


def extension_of(filename: str) -> str:
    return os.path.splitext(base_name(filename))[1].lower()


def check(upload) -> tuple[str, str]:
    ext = extension_of(upload.name)
    allowed = rules()
    if ext not in allowed:
        names = " · ".join(sorted(e.lstrip(".").upper() for e in allowed))
        raise UploadRejected(f"{names} 만 올릴 수 있습니다.", status=415)
    content_type, limit = allowed[ext]
    if not upload.size:
        raise UploadRejected("빈 파일입니다.")
    if upload.size > limit:
        raise UploadRejected(f"{limit // MEGABYTE}MB 를 넘습니다.", status=413)
    return ext, content_type


def save(upload, *, folder: str, uploaded_by: int | None = None) -> Attachment:
    ext, content_type = check(upload)
    key = default_storage.save(f"{folder}/{uuid.uuid4().hex}{ext}", upload)
    return Attachment.objects.create(
        object_key=key,
        original_name=base_name(upload.name)[:255],
        content_type=content_type,
        byte_size=upload.size,
        uploaded_by=uploaded_by,
    )


def signed_url(attachment: Attachment, *, download: bool = False) -> str:
    if not download:
        return default_storage.url(attachment.object_key)
    name = quote(attachment.original_name)
    return default_storage.url(
        attachment.object_key,
        parameters={"ResponseContentDisposition": f"attachment; filename*=UTF-8''{name}"},
    )


def delete_object(key: str) -> None:
    try:
        default_storage.delete(key)
    except Exception:
        logger.exception("첨부 저장소 객체 삭제 실패: %s", key)


def discard(attachment: Attachment | None) -> None:
    if attachment is None:
        return
    if not attachment.is_deleted:
        attachment.is_deleted = True
        attachment.save(update_fields=["is_deleted"])
    key = attachment.object_key
    transaction.on_commit(lambda: delete_object(key))


def as_dict(attachment: Attachment | None) -> dict | None:
    if attachment is None:
        return None
    return {
        "id": attachment.attachment_id,
        "name": attachment.original_name,
        "size": attachment.byte_size,
        "uploadedAt": attachment.uploaded_at.isoformat(),
        "url": signed_url(attachment),
    }
