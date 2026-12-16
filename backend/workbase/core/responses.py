from rest_framework.response import Response


def success_response(data, message: str = "", many: bool = False, status: int = 200) -> Response:
    count = len(data) if many else 1
    return Response(
        {"success": True, "message": message, "meta": {"count": count}, "results": data},
        status=status,
    )
