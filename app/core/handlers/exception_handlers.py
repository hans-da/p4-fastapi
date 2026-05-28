from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from app.core.exceptions.base import AppException
from app.schemas.response import ApiError

async def app_exception_handler(
    request: Request,
    exc: AppException
):
    """
    Captura las excepciones personalizadas de la aplicación (AppException)
    y retorna una respuesta JSON estructurada con el esquema ApiError.
    """
    return JSONResponse(
        status_code=exc.code,
        content=jsonable_encoder(
            ApiError(
                codigo=exc.code,
                mensaje=exc.message,
                resultado=exc.result,
            )
        )
    )

async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    """
    Captura los errores de validación de FastAPI (Pydantic) y los
    formatea bajo el esquema estándar de la aplicación.
    """
    errors = []
    for err in exc.errors():
        errors.append({
            "loc": err.get("loc"),
            "msg": err.get("msg"),
            "type": err.get("type")
        })

    return JSONResponse(
        status_code=400,
        content=jsonable_encoder(
            ApiError(
                codigo=400,
                mensaje="Datos inválidos",
                resultado=errors
            )
        )
    )

