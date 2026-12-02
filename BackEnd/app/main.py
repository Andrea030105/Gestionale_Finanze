from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.database import get_db
from app.errori import integrity_error_handler, validation_error_handler
from app.rotte import auth, categorie, conto, dashboard, movimenti, profilo

app = FastAPI(title="Gestione Finanze")

app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)

app.include_router(auth.router)
app.include_router(conto.router)
app.include_router(categorie.router)
app.include_router(movimenti.router)
app.include_router(dashboard.router)
app.include_router(profilo.router)


@app.get("/salute")
def salute(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except OperationalError:
        raise HTTPException(status_code=503, detail="DataBase non raggiungibile")
    return {"stato": "ok"}
