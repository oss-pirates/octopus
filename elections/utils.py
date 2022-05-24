import uuid


def declaration_file_path(instance, filename):
    file_id = uuid.uuid4()
    extension = filename.split(".")[-1]
    return f"elections/declaration/candidate_{instance.id}/{file_id}.{extension}"


def extra_file_path(instance, filename):
    file_id = uuid.uuid4()
    extension = filename.split(".")[-1]
    return f"elections/extra/candidate_{instance.id}/{file_id}.{extension}"
