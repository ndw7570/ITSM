import base64
import hashlib
import hmac
import os
import re

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.core.exceptions import ImproperlyConfigured
from django.db import models

from basis.conf import setting

_NONCE_BYTES = 12


def _decode_key(raw: str, name: str) -> bytes:
    key = base64.b64decode(raw)
    if len(key) != 32:
        raise ImproperlyConfigured(f"{name} 는 32바이트(AES-256) 여야 합니다.")
    return key


def _keys() -> dict[str, bytes]:
    return {version: _decode_key(raw, f"ENCRYPTION_KEYS[{version}]") for version, raw in setting("ENCRYPTION_KEYS").items()}


def encrypt(plain: str) -> str:
    version = str(setting("ENCRYPTION_KEY_VERSION"))
    keys = _keys()
    if version not in keys:
        raise ImproperlyConfigured(f"ENCRYPTION_KEY_VERSION {version} 의 키가 없습니다.")
    nonce = os.urandom(_NONCE_BYTES)
    sealed = AESGCM(keys[version]).encrypt(nonce, plain.encode(), version.encode())
    return f"v{version}:" + base64.b64encode(nonce + sealed).decode()


def decrypt(stored: str) -> str:
    prefix, _, body = stored.partition(":")
    if not prefix.startswith("v") or not body:
        raise ValueError("암호화 칸 형식이 아닙니다.")
    version = prefix[1:]
    keys = _keys()
    if version not in keys:
        raise ImproperlyConfigured(f"키 버전 {version} 이 설정에 없습니다.")
    blob = base64.b64decode(body)
    return AESGCM(keys[version]).decrypt(blob[:_NONCE_BYTES], blob[_NONCE_BYTES:], version.encode()).decode()


def index_of(plain: str, normalize: str | None = None) -> str:
    if normalize is not None:
        plain = NORMALIZERS[normalize](plain)
    key = _decode_key(setting("INDEX_KEY"), "INDEX_KEY")
    return hmac.new(key, plain.encode(), hashlib.sha256).hexdigest()


class EncryptedField(models.TextField):
    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        return decrypt(value)

    def get_prep_value(self, value):
        if value is None or value == "":
            return None
        return encrypt(str(value))


NORMALIZERS = {"digits": lambda value: re.sub(r"\D", "", value)}


class BlindIndexField(models.CharField):
    def __init__(self, *args, source: str, normalize: str | None = None, **kwargs):
        if normalize is not None and normalize not in NORMALIZERS:
            raise ImproperlyConfigured(f"모르는 정규화: {normalize}")
        self.source = source
        self.normalize = normalize
        kwargs.setdefault("max_length", 64)
        kwargs.setdefault("null", True)
        kwargs.setdefault("blank", True)
        kwargs.setdefault("editable", False)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs["source"] = self.source
        if self.normalize is not None:
            kwargs["normalize"] = self.normalize
        return name, path, args, kwargs

    def pre_save(self, model_instance, add):
        plain = getattr(model_instance, self.source)
        value = index_of(str(plain), self.normalize) if plain not in (None, "") else None
        setattr(model_instance, self.attname, value)
        return value


def _mask_registration(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) != 13:
        return "*" * len(value)
    return f"{digits[:6]}-{digits[6]}" + "*" * 6


def _mask_passport(value: str) -> str:
    return value[:1] + "*" * (len(value) - 1)


def _mask_account(value: str) -> str:
    return "*" * max(len(value) - 4, 0) + value[-4:]


_MASKERS = {
    "rrn": _mask_registration,
    "foreigner": _mask_registration,
    "passport": _mask_passport,
    "account": _mask_account,
}


def mask(kind: str, value: str | None) -> str | None:
    if not value:
        return value
    if kind not in _MASKERS:
        raise ValueError(f"모르는 마스킹 종류: {kind}")
    return _MASKERS[kind](value)
