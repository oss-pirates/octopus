import re

from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse


@staff_member_required
def protected_media_view(request):
    response = HttpResponse(status=200)
    response["Content-Type"] = ""
    response["X-Accel-Redirect"] = re.sub(
        "/protected-media/", "/media-protected/", request.path
    )
    return response
