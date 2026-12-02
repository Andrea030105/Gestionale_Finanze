from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

from app.costanti import MIN_AGE, MIN_DATE, PALETTE

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def clean_email(value):
    if isinstance(value, str):
        return value.strip().lower()
    return value


ROME = ZoneInfo("Europe/Rome")


def today_rome() -> date:
    return datetime.now(ROME).date()


def age_on(date_of_birth: date, today: date) -> int:
    age = today.year - date_of_birth.year
    birthday_not_yet = (today.month, today.day) < (
        date_of_birth.month,
        date_of_birth.day,
    )
    if birthday_not_yet:
        return age - 1
    return age


class UserRegister(BaseModel):
    name: NonEmptyStr
    surname: NonEmptyStr
    email: EmailStr
    password: str = Field(min_length=15, max_length=128)
    date_of_birth: date
    privacy_accepted: Literal[True]

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return clean_email(value)

    @field_validator("date_of_birth", mode="after")
    @classmethod
    def check_min_age(cls, value):
        if age_on(value, today_rome()) < MIN_AGE:
            raise ValueError(f"Devi avere almeno {MIN_AGE} anni")
        return value


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    surname: str
    email: str


class UserLogin(BaseModel):
    email: str
    password: str = Field(max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return clean_email(value)


def reject_null(value):
    if value is None:
        raise ValueError("Questo campo non può essere vuoto")
    return value


AccountType = Literal["checking", "card", "cash", "savings"]
Money = Annotated[Decimal, Field(max_digits=12, decimal_places=2)]


class AccountOut(BaseModel):
    id: int
    name: str
    account_type: str
    opening_balance: Decimal
    opening_date: date
    iban: str | None
    bic: str | None
    balance: Decimal


class AccountUpdate(BaseModel):
    name: NonEmptyStr | None = None
    account_type: AccountType | None = None
    opening_balance: Money | None = None
    opening_date: date | None = None

    @field_validator(
        "name", "account_type", "opening_balance", "opening_date", mode="before"
    )
    @classmethod
    def check_not_null(cls, value):
        return reject_null(value)

    @field_validator("opening_date", mode="after")
    @classmethod
    def check_opening_date(cls, value):
        if value < MIN_DATE:
            raise ValueError("La data del saldo iniziale non può essere prima del 1900")
        if value > today_rome():
            raise ValueError("La data del saldo iniziale non può essere nel futuro")
        return value


def check_badge_color(value):
    if value not in PALETTE:
        raise ValueError("Scegli un colore della palette")
    return value


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    badge_color: str
    is_default: bool
    archived_at: datetime | None


class CategoryCreate(BaseModel):
    name: NonEmptyStr
    badge_color: str = "blue"

    @field_validator("badge_color", mode="after")
    @classmethod
    def check_color(cls, value):
        return check_badge_color(value)


class CategoryUpdate(BaseModel):
    name: NonEmptyStr | None = None
    badge_color: str | None = None

    @field_validator("name", "badge_color", mode="before")
    @classmethod
    def check_not_null(cls, value):
        return reject_null(value)

    @field_validator("badge_color", mode="after")
    @classmethod
    def check_color(cls, value):
        return check_badge_color(value)


TransactionType = Literal["inflows", "outflows"]


def check_transaction_date(value):
    if value < MIN_DATE:
        raise ValueError("La data non può essere prima del 1900")
    if value > today_rome():
        raise ValueError("La data non può essere nel futuro")
    return value


class TransactionIn(BaseModel):
    category_id: int
    type: TransactionType
    name: NonEmptyStr
    description: str | None = None
    amount: Money
    date: date

    @field_validator("amount", mode="after")
    @classmethod
    def check_amount_sign(cls, value, info: ValidationInfo):
        if value == 0:
            raise ValueError("L'importo non può essere zero")
        transaction_type = info.data.get("type")
        if transaction_type == "inflows" and value < 0:
            raise ValueError("Le entrate devono avere un importo positivo")
        if transaction_type == "outflows" and value > 0:
            raise ValueError("Le uscite devono avere un importo negativo")
        return value

    @field_validator("date", mode="after")
    @classmethod
    def check_date(cls, value):
        return check_transaction_date(value)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int = Field(validation_alias="categories_id")
    type: str
    name: str
    description: str | None
    amount: Decimal
    date: date


class TotalsOut(BaseModel):
    inflows: Decimal
    outflows: Decimal
    net: Decimal


class TransactionListOut(BaseModel):
    items: list[TransactionOut]
    count: int
    totals: TotalsOut


class MonthlyOut(BaseModel):
    month: str
    inflows: Decimal
    outflows: Decimal


class DashboardOut(BaseModel):
    has_data: bool
    balance_now: Decimal
    monthly: list[MonthlyOut]


DeletionReason = Literal[
    "too_complicated",
    "missing_features",
    "other_app",
    "privacy",
    "not_needed",
    "other",
]


class AccountDeletionIn(BaseModel):
    password: str = Field(max_length=128)
    reason: DeletionReason | None = None
