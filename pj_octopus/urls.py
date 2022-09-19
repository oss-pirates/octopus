from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from pirates.urls import urlpatterns as pirates_urlpatterns

from shared.views import protected_media_view
from sync.views import ImportPersonView

urlpatterns = [
    path("", admin.site.urls),
    path("markdownx/", include("markdownx.urls")),
    path("import-person/<str:keycloak_id>/", ImportPersonView.as_view()),
] + pirates_urlpatterns


if not settings.DEBUG:
    urlpatterns += [re_path("^protected-media/", protected_media_view)]
else:
    from django.conf.urls.static import static
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns

    # Serve static and media files from development server
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(
        settings.PROTECTED_MEDIA_URL, document_root=settings.PROTECTED_MEDIA_ROOT
    )

    if "debug_toolbar" in settings.INSTALLED_APPS:
        import debug_toolbar

        urlpatterns = [path("__debug__/", include(debug_toolbar.urls))] + urlpatterns
