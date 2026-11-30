from app.sicurezza import hash_password, verify_password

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
