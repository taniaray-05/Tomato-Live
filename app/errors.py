from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def body(code, message, details=None):
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details
        }
    }


def register_error_handlers(app: FastAPI):

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError):
        return JSONResponse(
            content=body(exc.code, exc.message, exc.details),
            status_code=exc.status
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(
            content=body(
                "VALIDATION_ERROR",
                "Invalid request",
                jsonable_encoder(exc.errors())
            ),
            status_code=422
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            content=body("HTTP_ERROR", str(exc.detail)),
            status_code=exc.status_code
        )

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        return JSONResponse(
            content=body("INTERNAL_ERROR", "Something went wrong"),
            status_code=500
        )
