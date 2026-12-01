import pytest
from app.schemi import UserRegister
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
