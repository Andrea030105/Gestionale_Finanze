from datetime import date as Date
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserDB(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    surname: Mapped[str] = mapped_column(Text)
    date_of_birth: Mapped[Date]
    email: Mapped[str] = mapped_column(Text, unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text, server_default="subscriber")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CurrentAccountDB(Base):
    __tablename__ = "current_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    users_id: Mapped[int]
    name: Mapped[str] = mapped_column(Text)
    account_type: Mapped[str] = mapped_column(Text, server_default="checking")
    opening_balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2, asdecimal=True), server_default="0"
    )
    opening_date: Mapped[Date] = mapped_column(server_default=func.current_date())
    iban: Mapped[str | None] = mapped_column(String(34))
    bic: Mapped[str | None] = mapped_column(String(11))


class CategoryDB(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    users_id: Mapped[int]
    name: Mapped[str] = mapped_column(Text)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    badge_color: Mapped[str] = mapped_column(Text, server_default="blue")
    is_default: Mapped[bool] = mapped_column(server_default="false")


class TransactionDB(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    users_id: Mapped[int]
    current_accounts_id: Mapped[int]
    categories_id: Mapped[int]
    recurring_transactions_id: Mapped[int | None]
    occurrence_date: Mapped[Date | None]
    type: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2, asdecimal=True))
    date: Mapped[Date]


class AccountDeletionDB(Base):
    __tablename__ = "account_deletions"

    id: Mapped[int] = mapped_column(primary_key=True)
    deleted_month: Mapped[Date]
    registered_month: Mapped[Date]
    months_active: Mapped[int]
    age_range: Mapped[str] = mapped_column(Text)
    transactions_count: Mapped[int]
    had_recurring: Mapped[bool]
    had_goals: Mapped[bool]
    reason: Mapped[str | None] = mapped_column(Text)
