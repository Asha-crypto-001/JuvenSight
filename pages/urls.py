"""Maps browser addresses to the public page and donation functions."""

from django.urls import path

from . import views

# Placeholder pages keep their public addresses available until their full
# content is ready. Each entry provides the address, heading, URL name, and
# the original iteration number used to track the unfinished page.
PAGES_NOT_BUILT_YET = [
    ("our-work/", "Our work", "our_work", 6),
    ("privacy/", "Privacy", "privacy", 7),
]

urlpatterns = [
    # Public pages
    path("", views.home, name="home"),
    path("search/", views.search, name="search"),
    path("about/", views.about, name="about"),
    path("eye-health/", views.eye_health, name="eye_health"),
    path("eye-health/<slug:slug>/", views.eye_health_condition, name="eye_health_condition"),
    path("get-help/", views.get_help, name="get_help"),
    path("get-involved/", views.get_involved, name="get_involved"),
    path("news/", views.news, name="news"),
    path("contact/", views.contact, name="contact"),
    path("newsletters/", views.newsletters, name="newsletters"),

    # Donation endpoints
    path("donate/start/", views.donate_start, name="donate_start"),
    path("donate/webhook/", views.donate_webhook, name="donate_webhook"),
    path("donate/thanks/", views.donate_thanks, name="donate_thanks"),
]

# The placeholder loop adds each unfinished page to urlpatterns without
# repeating the same route and view setup for every page.
for address, page_title, url_name, iteration in PAGES_NOT_BUILT_YET:
    urlpatterns.append(
        path(
            address,
            views.page_not_built_yet,
            name=url_name,
            kwargs={"page_title": page_title, "built_in_iteration": iteration},
        )
    )
