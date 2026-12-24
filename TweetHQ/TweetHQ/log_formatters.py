import json
import logging
from .request_context import get_request_id
from traceback import walk_tb
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):

    def format(self, record):
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.name == "django.request":
            log_data["message"] = "HTTP request failed"
            log_data["event"] = "request.failed"

        for field in (
            "event",
            "tweet_id",
            "method",
            "view",
            "status_code",
            "duration_ms",
            "slow_request",
        ):
            if hasattr(record, field):
                log_data[field] = getattr(record, field)

        request_id = (
            getattr(record, "request_id", None)
            or get_request_id()
        )

        if request_id:
            log_data["request_id"] = request_id

        if record.exc_info:
            exception_type, _, tb = record.exc_info

            if exception_type:
                log_data["exception_type"] = (
                    exception_type.__name__
                )

            if tb:
                log_data["stack_trace"] = [
                    {
                        "file": frame.f_code.co_filename,
                        "function": frame.f_code.co_name,
                        "line": line,
                    }
                    for frame, line in walk_tb(tb)
                ]

        return json.dumps(log_data, ensure_ascii=False)