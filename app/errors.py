from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

OAUTH_ROUTES = frozenset({"/register"})
CHARACTER_NOT_IN_REPERTOIRE = "22021"


def _classify(field_path: tuple[str | int, ...]) -> str:
    if "redirect_uris" in field_path:
        return "invalid_redirect_uri"
    if "software_statement" in field_path:
        return "invalid_software_statement"
    return "invalid_client_metadata"


def install_oauth_error_handler(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        if request.url.path in OAUTH_ROUTES:
            errors = exc.errors()
            first = errors[0] if errors else {}
            loc = tuple(p for p in first.get("loc", ()) if p != "body")
            error = _classify(loc)
            description = first.get("msg", "request did not validate")
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"error": error, "error_description": description},
            )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": exc.errors()},
        )

    @app.exception_handler(DBAPIError)
    async def handle_unstorable_text(request: Request, exc: DBAPIError) -> JSONResponse:
        if getattr(exc.orig, "sqlstate", None) != CHARACTER_NOT_IN_REPERTOIRE:
            raise exc
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "invalid_request",
                "error_description": "request contains a NUL character",
            },
        )
