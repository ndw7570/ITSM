from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions as drf
from rest_framework.response import Response


class BasisError(Exception):
    status = 400

    def __init__(self, code: str, message: str = "", fields=None, status: int | None = None):
        super().__init__(message or code)
        self.code = code
        self.message = message or code
        self.fields = fields
        if status is not None:
            self.status = status


class Invalid(BasisError):
    status = 400


class Denied(BasisError):
    status = 403

    def __init__(self, code: str = "denied", message: str = "이 동작을 할 권한이 없습니다.", fields=None, status=None):
        super().__init__(code, message, fields, status)


class NotFound(BasisError):
    status = 404

    def __init__(self, code: str = "not_found", message: str = "찾을 수 없습니다.", fields=None, status=None):
        super().__init__(code, message, fields, status)


class Conflict(BasisError):
    status = 409


def envelope(code: str, message: str, fields=None) -> dict:
    return {"ok": False, "data": None, "error": {"code": code, "message": message, "fields": fields}}


def ok(data, status: int = 200) -> Response:
    return Response({"ok": True, "data": data, "error": None}, status=status)


_DRF_CODES = {
    drf.NotAuthenticated: "unauthenticated",
    drf.AuthenticationFailed: "unauthenticated",
    drf.PermissionDenied: "denied",
    drf.NotFound: "not_found",
    drf.MethodNotAllowed: "method_not_allowed",
    drf.Throttled: "throttled",
    drf.UnsupportedMediaType: "unsupported_media_type",
    drf.ParseError: "parse_error",
}


def _drf_code(exc: drf.APIException) -> str:
    for cls, code in _DRF_CODES.items():
        if isinstance(exc, cls):
            return code
    return "error"


def exception_handler(exc, context):
    if isinstance(exc, BasisError):
        return Response(envelope(exc.code, exc.message, exc.fields), status=exc.status)
    if isinstance(exc, Http404):
        return Response(envelope("not_found", "찾을 수 없습니다."), status=404)
    if isinstance(exc, DjangoPermissionDenied):
        return Response(envelope("denied", "이 동작을 할 권한이 없습니다."), status=403)
    if isinstance(exc, drf.ValidationError):
        detail = exc.detail
        fields = detail if isinstance(detail, dict) else {"non_field_errors": detail}
        return Response(envelope("invalid", "입력값을 확인해 주세요.", fields), status=400)
    if isinstance(exc, drf.APIException):
        headers = {}
        if getattr(exc, "wait", None):
            headers["Retry-After"] = str(int(exc.wait))
        return Response(envelope(_drf_code(exc), str(exc.detail)), status=exc.status_code, headers=headers)
    return None
