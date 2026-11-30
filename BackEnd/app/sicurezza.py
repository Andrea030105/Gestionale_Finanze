from pwdlib import PasswordHash

calculator = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return calculator.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return calculator.verify(password, password_hash)
