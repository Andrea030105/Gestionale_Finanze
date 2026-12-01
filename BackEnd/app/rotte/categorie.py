from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import CategoryDB, UserDB
from app.schemi import CategoryOut, CategoryUpdate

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


def get_user_category(db: Session, user: UserDB, category_id: int) -> CategoryDB:
    category = db.scalars(
        select(CategoryDB).where(
            CategoryDB.users_id == user.id,
            CategoryDB.id == category_id,
        )
    ).one_or_none()
    if category is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "category_not_found",
                "message": "Categoria non trovata",
                "field": None,
            },
        )
    return category


@router.patch("/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int,
    data: CategoryUpdate,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    category = get_user_category(db, user, category_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    db.commit()
    return category


@router.post("/{category_id}/archive", response_model=CategoryOut)
def archive_category(
    category_id: int,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    category = get_user_category(db, user, category_id)
    if category.archived_at is None:
        category.archived_at = datetime.now(timezone.utc)
        db.commit()
    return category


@router.post("/{category_id}/restore", response_model=CategoryOut)
def restore_category(
    category_id: int,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    category = get_user_category(db, user, category_id)
    if category.archived_at is not None:
        category.archived_at = None
        db.commit()
    return category
