from pathlib import PurePath

from basis.errors import BasisError

SIGNATURES = {
    "pdf": (b"%PDF-",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpeg": (b"\xff\xd8\xff",),
    "zip": (b"PK\x03\x04",),
}

EXTENSIONS = {
    ".pdf": "pdf",
    ".png": "png",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".docx": "zip",
    ".xlsx": "zip",
    ".pptx": "zip",
    ".zip": "zip",
}


def sniff(head: bytes) -> str | None:
    for kind, prefixes in SIGNATURES.items():
        if any(head.startswith(prefix) for prefix in prefixes):
            return kind
    return None


def verified_kind(filename: str, head: bytes) -> str:
    expected = EXTENSIONS.get(PurePath(filename).suffix.lower())
    actual = sniff(head)
    if expected is None or actual != expected:
        raise BasisError("unsupported_type", "허용되지 않는 파일 형식입니다.", status=415)
    return actual
