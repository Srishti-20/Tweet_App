import logging
from uuid import uuid4
from time import perf_counter
from django.conf import settings
from .request_context import request_id_context


logger = logging.getLogger("tweet.requests")


class RequestLoggingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = perf_counter()

        request_id = uuid4().hex

        token = request_id_context.set(request_id)
        request.request_id = request_id

        try:
            response = self.get_response(request)

            duration_ms = (
                perf_counter() - start_time
            ) * 1000

            slow_request = (
                duration_ms >= settings.SLOW_REQUEST_THRESHOLD_MS
            )

            response["X-Request-ID"] = request_id

            view_name = getattr(
                request.resolver_match,
                "view_name",
                None,
            )
            
            if response.status_code >= 500:
                log_level = logging.ERROR
            elif slow_request:
                log_level = logging.WARNING
            else:
                log_level = logging.INFO

            logger.log(
                log_level,
                "Request completed",
                extra={
                    "event": "request.completed",
                    "request_id": request_id,
                    "method": request.method,
                    "view": view_name or "unresolved",
                    "status_code": response.status_code,
                    "duration_ms": round(duration_ms, 2),
                    "slow_request": slow_request,
                },
            )

            return response

        finally:
            request_id_context.reset(token)