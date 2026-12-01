from datetime import date, timedelta

import pytest
from app.modelli import UserDB
from app.schemi import (
    AccountUpdate,
    CategoryCreate,
    CategoryUpdate,
    UserOut,
    UserRegister,
    age_on,
    today_rome,
)
from pydantic import ValidationError


def valid_data():
    return {
        "name": "Mario",
        "surname": "Rossi",
        "email": "  Mario.Rossi@Example.IT ",
        "password": "GestioneFinanze",
        "date_of_birth": "1990-05-20",
        "privacy_accepted": True,
    }


def test_register_valid_data_normalizes_email():
    user = UserRegister(**valid_data())

    assert user.email == "mario.rossi@example.it"


def test_register_privacy_not_accepted_rejected():
    data = valid_data()
    data["privacy_accepted"] = False

    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_register_password_too_short_rejected():
    data = valid_data()
    data["password"] = "a" * 14

    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_register_password_too_long_rejected():
    data = valid_data()
    data["password"] = "a" * 129

    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_register_blank_name_rejected():
    data = valid_data()
    data["name"] = "    "

    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_register_invalid_email_rejected():
    data = valid_data()
    data["email"] = "mario@"

    with pytest.raises(ValidationError):
        UserRegister(**data)


def test_register_password_min_length_accepted():
    data = valid_data()
    data["password"] = "a" * 15

    user = UserRegister(**data)

    assert user.password == "a" * 15


def test_register_password_max_length_accepted():
    data = valid_data()
    data["password"] = "a" * 128

    user = UserRegister(**data)

    assert user.password == "a" * 128


def test_age_before_birthday():
    assert age_on(date(2012, 12, 20), date(2026, 12, 1)) == 13


def test_age_on_birthday():
    assert age_on(date(2012, 12, 20), date(2026, 12, 20)) == 14


def test_age_leap_day_before_birthday():
    assert age_on(date(2012, 2, 29), date(2026, 2, 28)) == 13


def test_age_leap_day_after_birthday():
    assert age_on(date(2012, 2, 29), date(2026, 3, 1)) == 14


def test_register_too_young_rejected():
    today = today_rome()
    data = valid_data()
    data["date_of_birth"] = date(today.year - 5, 1, 1)

    with pytest.raises(ValidationError) as error:
        UserRegister(**data)

    assert "14 anni" in str(error.value)


def test_register_adult_accepted():
    user = UserRegister(**valid_data())

    assert user.date_of_birth == date(1990, 5, 20)


def test_user_out_hides_password_hash():
    user_db = UserDB(
        id=1,
        name="Mario",
        surname="Rossi",
        email="mario.rossi@example.it",
        password_hash="$argon2id$fake",
        date_of_birth=date(1990, 5, 20),
    )

    data = UserOut.model_validate(user_db).model_dump()

    assert data["email"] == "mario.rossi@example.it"
    assert "password_hash" not in data


def test_account_update_keeps_only_sent_fields():
    data = AccountUpdate(name="  Conto casa ")

    assert data.model_dump(exclude_unset=True) == {"name": "Conto casa"}


def test_account_update_rejects_null_name():
    with pytest.raises(ValidationError) as error:
        AccountUpdate(name=None)

    assert "non può essere vuoto" in str(error.value)


def test_account_update_accepts_today_as_opening_date():
    assert AccountUpdate(opening_date=today_rome()).opening_date == today_rome()


def test_account_update_rejects_future_opening_date():
    with pytest.raises(ValidationError) as error:
        AccountUpdate(opening_date=today_rome() + timedelta(days=1))

    assert "nel futuro" in str(error.value)


def test_account_update_rejects_opening_date_before_1900():
    with pytest.raises(ValidationError) as error:
        AccountUpdate(opening_date=date(1899, 12, 31))

    assert "prima del 1900" in str(error.value)


def test_account_update_rejects_three_decimals():
    with pytest.raises(ValidationError):
        AccountUpdate(opening_balance="10.123")


def test_account_update_rejects_unknown_account_type():
    with pytest.raises(ValidationError):
        AccountUpdate(account_type="crypto")


def test_category_create_default_color_is_blue():
    assert CategoryCreate(name="Palestra").badge_color == "blue"


def test_category_create_unknown_color_rejected():
    with pytest.raises(ValidationError) as error:
        CategoryCreate(name="Palestra", badge_color="slate")

    assert "palette" in str(error.value)


def test_category_update_rejects_null_name():
    with pytest.raises(ValidationError):
        CategoryUpdate(name=None)
