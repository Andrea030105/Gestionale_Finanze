from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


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
        if isinstance(value, str):
            return value.strip().lower()
        return value
