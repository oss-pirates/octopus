import secrets


def generate_secret_key():
    secret_key = 0
    for n in range(4):
        secret_key += 10 ** n * (secrets.randbelow(8) + 1)
    return secret_key
