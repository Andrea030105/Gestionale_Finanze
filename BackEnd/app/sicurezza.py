import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

load_dotenv()

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_EXPIRE_MINUTES = int(os.environ["JWT_EXPIRE_MINUTES"])

ALGORITHM = "HS256"
calculator = PasswordHash.recommended()

COOKIE_NAME = "access_token"


def hash_password(password: str) -> str:
    return calculator.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return calculator.verify(password, password_hash)


def create_access_token(user_id: int, expire_minutes: int = JWT_EXPIRE_MINUTES) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=expire_minutes)
    payload = {"sub": str(user_id), "exp": expires_at}
    return jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    return int(payload["sub"])


DUMMY_PASSWORD_HASH = hash_password("dummy-password-used-to-equalize-login-timing")
