LOGIN_PASSWORD = "una-password-lunga-abbastanza"


def register_payload(**changes):
    data = {
        "name": "Mario",
        "surname": "Rossi",
        "email": "Mario.Rossi@Example.it",
        "password": LOGIN_PASSWORD,
        "date_of_birth": "1990-05-20",
        "privacy_accepted": True,
    }
    data.update(changes)
    return data
