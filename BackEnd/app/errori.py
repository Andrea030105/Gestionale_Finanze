import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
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


FIELD_MESSAGES = {
    "name": "Il nome è obbligatorio",
    "surname": "Il cognome è obbligatorio",
    "email": "Inserisci un'email valida",
    "password": "La password deve avere tra 15 e 128 caratteri",
    "date_of_birth": "Inserisci una data di nascita valida",
    "privacy_accepted": "Devi accettare l'informativa sulla privacy",
    "account_type": "Scegli un tipo di conto valido",
    "opening_balance": "Inserisci un importo valido, con al massimo 2 decimali",
    "opening_date": "Inserisci una data valida",
    "amount": "Inserisci un importo valido, con al massimo 2 decimali",
    "date": "Inserisci una data valida",
    "type": "Scegli se è un'entrata o un'uscita",
    "category_id": "Scegli una categoria",
    "date_from": "Inserisci una data valida",
    "date_to": "Inserisci una data valida",
    "reason": "Scegli un motivo dall'elenco",
}


def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    error = exc.errors()[0]

    location = error.get("loc", ())
    field = location[-1] if location and isinstance(location[-1], str) else None

    original = error.get("ctx", {}).get("error")
    if isinstance(original, ValueError):
        message = str(original)
    else:
        message = FIELD_MESSAGES.get(field, "Dati non validi")

    return JSONResponse(
        status_code=422,
        content={
            "detail": {"code": "validation_error", "message": message, "field": field}
        },
    )
