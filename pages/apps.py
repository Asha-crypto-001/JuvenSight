"""Configuration for the pages app that serves all public website pages."""

from django.apps import AppConfig


class PagesConfig(AppConfig):
    # Use 64-bit auto-incrementing integer IDs for new database records.
    default_auto_field = "django.db.models.BigAutoField"
    name = "pages"
    verbose_name = "Public pages"
