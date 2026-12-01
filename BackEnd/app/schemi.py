from datetime import date, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

from app.costanti import MIN_AGE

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
