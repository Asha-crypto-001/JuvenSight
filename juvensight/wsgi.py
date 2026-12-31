"""Exposes the website to a web server when the site is live."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "juvensight.settings")

application = get_wsgi_application()
