import secrets
import uuid


def generate_secret_key():
    secret_key = 0
    for n in range(4):
        secret_key += 10 ** n * (secrets.randbelow(8) + 1)
    return secret_key


def application_scan_path(instance, filename):
    file_id = uuid.uuid4()
    extension = filename.split(".")[-1]
    return f"application_scan/person_{instance.person.id}/{file_id}.{extension}"
