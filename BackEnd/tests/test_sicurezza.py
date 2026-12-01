from datetime import datetime, timedelta, timezone

import jwt
from app.sicurezza import (
    ALGORITHM,
    JWT_SECRET,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

PASSWORD = "PasswordGestionaleFinanze"


def test_hash_starts_with_argon2():
    password_hash = hash_password(PASSWORD)
    assert password_hash.startswith("$argon2")


def test_verify_password():
    password_hash = hash_password(PASSWORD)

    wrong_password = "TestPasswordGestionaleFinanze"

    assert verify_password(PASSWORD, password_hash) is True
    assert verify_password(wrong_password, password_hash) is False


def test_same_password_gives_different_hashes():
    password_hash_1 = hash_password(PASSWORD)
    password_hash_2 = hash_password(PASSWORD)

    assert password_hash_1 != password_hash_2
    assert verify_password(PASSWORD, password_hash_1) is True
    assert verify_password(PASSWORD, password_hash_2) is True


def test_token_round_trip():
    token = create_access_token(42)
    user_id = decode_access_token(token)

    assert user_id == 42
    assert isinstance(user_id, int)


def test_expired_token_rejected():
    token = create_access_token(42, expire_minutes=-1)
    user_id = decode_access_token(token)

    assert user_id is None


def test_token_with_wrong_secret_rejected():
    wrong_secret = "not-the-real-secret-but-long-enough-for-hs256"

    expire_minutes = 90
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    payload = {"sub": "42", "exp": expires_at}
    token = jwt.encode(payload, wrong_secret, algorithm=ALGORITHM)
    user_id = decode_access_token(token)

    assert user_id is None


def test_token_without_exp_rejected():
    payload = {"sub": "42"}
    token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)
    user_id = decode_access_token(token)

    assert user_id is None
