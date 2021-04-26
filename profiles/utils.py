import uuid


def profile_photo_path(instance, filename):
    file_id = uuid.uuid4()
    extension = filename.split(".")[-1]
    return f"profile/person_{instance.person.id}/{file_id}.{extension}"
