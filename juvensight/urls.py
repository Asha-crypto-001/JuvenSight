"""Addresses (URLs) for the whole website."""

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

# The private staff area at /admin/. Only staff who sign in can change anything.
admin.site.site_header = "JuvenSight Initiative staff area"
admin.site.site_title = "JuvenSight staff area"
admin.site.index_title = "Staff area"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("pages.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
