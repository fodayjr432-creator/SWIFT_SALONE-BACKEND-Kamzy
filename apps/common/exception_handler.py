import logging

from rest_framework.views import exception_handler
from rest_framework.response import Response

logger = logging.getLogger("apps.exceptions")


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        if isinstance(response.data, dict):
            response.data = {
                "error": {
                    "code": response.status_code,
                    "message": response.data.get("detail") or response.data,
                    "details": response.data if "detail" not in response.data else None,
                }
            }
        return response
    logger.error("Unhandled server error", exc_info=exc)
    return Response({"error": {"code": 500, "message": "Internal server error"}}, status=500)
