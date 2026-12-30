
"""One error format for the whole application.

    {"error": {"code": "NOT_FOUND", "message": "...", "details": null}}
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

log = logging.getLogger("paypause")

_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_ERROR",
}


class AppError(Exception):
    def __init__(
        self,
        status: int,
        message: str,
        code: str | None = None,
        details=None,
        headers: dict | None = None,
    ):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code or _CODES.get(status, "ERROR")
        self.details = details
        self.headers = headers


def error_response(
    status: int,
    message: str,
    code: str | None = None,
    details=None,
    headers=None,
) -> JSONResponse:
    body = {
        "error": {
            "code": code or _CODES.get(status, "ERROR"),
            "message": message,
            "details": details,
        }
    }

    return JSONResponse(
        body,
        status_code=status,
        headers=headers,
    )


def install_error_handlers(app: FastAPI) -> None:

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return error_response(
            exc.status,
            exc.message,
            exc.code,
            exc.details,
            exc.headers,
        )

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException):
        return error_response(
            exc.status_code,
            str(exc.detail),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        # Field names and reasons only.
        # Submitted values are never echoed back.
        details = [
            {
                "field": ".".join(str(p) for p in e["loc"][1:]),
                "reason": e["msg"],
            }
            for e in exc.errors()
        ]

        return error_response(
            422,
            "Please check the highlighted fields",
            details=details,
        )

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception):
        # Record the traceback for internal debugging.
        # Do not include request bodies, passwords or authorization headers.
        log.exception(
            "Unhandled exception on %s",
            request.url.path,
        )

        return error_response(
            500,
            "Something went wrong",
        )
