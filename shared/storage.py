from django.conf import settings
from django.core.files.storage import FileSystemStorage

protected_media_storage = FileSystemStorage(
    location=settings.PROTECTED_MEDIA_ROOT, base_url=settings.PROTECTED_MEDIA_URL
)
