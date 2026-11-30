import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)

CONSTRAINT_ERRORS = {
    "users_email_key": {
        "status": 409,
        "code": "email_taken",
        "message": "Questa email è già registrata",
        "field": "email",
    },
    "uq_categories_users_id_name": {
        "status": 409,
        "code": "category_name_taken",
        "message": "Esiste già una categoria con questo nome",
        "field": "name",
    },
    "ck_categories_default_not_archived": {
        "status": 409,
        "code": "default_category_locked",
        "message": "La categoria predefinita non si può archiviare",
        "field": None,
    },
    "fk_categories_to_transactions": {
        "status": 422,
        "code": "category_invalid",
        "message": "La categoria scelta non esiste",
        "field": "category_id",
    },
    "ck_transactions_type_amount": {
        "status": 422,
        "code": "type_amount_mismatch",
        "message": "Le entrate devono avere un importo positivo, le uscite negativo, e l'importo non può essere zero",
        "field": "amount",
    },
    "ck_users_min_age": {
        "status": 422,
        "code": "too_young",
        "message": "Per registrarti devi avere almeno 14 anni",
        "field": "date_of_birth",
    },
}


def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
    constraint = exc.orig.diag.constraint_name
    error = CONSTRAINT_ERRORS.get(constraint)

    if error is None:
        logger.error("Vincolo del database non gestito: %s", constraint)
        return JSONResponse(
            status_code=500,
            content={
                "detail": {
                    "code": "internal_error",
                    "message": "Si è verificato un errore, riprova più tardi",
                    "field": None,
                }
            },
        )

    return JSONResponse(
        status_code=error["status"],
        content={
            "detail": {
                "code": error["code"],
                "message": error["message"],
                "field": error["field"],
            }
        },
    )
