from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import CategoryDB, UserDB
from app.schemi import CategoryOut

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(
    include_archived: bool = False,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = select(CategoryDB).where(CategoryDB.users_id == user.id)
    if not include_archived:
        query = query.where(CategoryDB.archived_at.is_(None))
    return db.scalars(query.order_by(func.lower(CategoryDB.name))).all()
