"""Views: the code that shows each public page."""

from decimal import Decimal, InvalidOperation
import hmac
from html.parser import HTMLParser
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import conditions
from .conditions import (
    CONDITIONS_BY_SLUG,
    EYE_HEALTH_CONDITIONS,
)
from .forms import DonationForm
from .models import Donation, NewsItem, UpcomingEvent


SEARCHABLE_PAGES = [
    ("Home", "home", "pages/home.html"),
    ("About", "about", "pages/about.html"),
    ("Eye health", "eye_health", "pages/eye_health.html"),
    ("Get help", "get_help", "pages/get_help.html"),
    ("Get involved", "get_involved", "pages/get_involved.html"),
    ("Contact", "contact", "pages/contact.html"),
    ("News", "news", "pages/news.html"),
    ("Newsletters", "newsletters", "pages/newsletters.html"),
]

# Tags whose inner text should never appear in search results.
IGNORED_SEARCH_TAGS = {"script", "style", "svg", "noscript"}


class MainContentText(HTMLParser):
    """Extracts plain readable text from inside a rendered page's <main> tag.

    Skips scripts, styles, inline SVG icons, and <noscript> blocks so search
    only matches words a visitor can actually read on the page.
    """

    def __init__(self):
        super().__init__()
        # Tracks nesting depth so we only collect text while inside <main>.
        self.main_depth = 0
        self.ignored_depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.main_depth += 1
        elif self.main_depth and tag in IGNORED_SEARCH_TAGS:
            self.ignored_depth += 1

    def handle_endtag(self, tag):
        if tag == "main" and self.main_depth:
            self.main_depth -= 1
        elif self.ignored_depth and tag in IGNORED_SEARCH_TAGS:
            self.ignored_depth -= 1
        # Add a space after block elements so adjacent words do not merge together.
        elif self.main_depth and not self.ignored_depth and tag in {
            "p", "li", "dt", "dd", "h1", "h2", "h3", "h4", "section", "article",
        }:
            self.parts.append(" ")

    def handle_data(self, data):
        if self.main_depth and not self.ignored_depth:
            self.parts.append(data)

    def get_clean_text(self):
        # Collapse repeated spaces and newlines into single spaces.
        return re.sub(r"\s+", " ", " ".join(self.parts)).strip()


def get_featured_updates(limit=3):
    """Return events before recent news for the homepage update cards."""
    events = list(UpcomingEvent.objects.all())
    news_items = list(NewsItem.objects.all())
    return (events + news_items)[:limit]


def home(request):
    """Home page: hero, pathways, event-first updates and full mission/vision."""
    featured_updates = get_featured_updates(limit=3)
    return render(
        request,
        "pages/home.html",
        {
            "featured_updates": featured_updates,
            "has_upcoming_events": any(item.item_type == "event" for item in featured_updates),
        },
    )


def news(request):
    """News and upcoming events page: single source of truth for homepage updates."""
    return render(
        request,
        "pages/news.html",
        {
            "upcoming_events": UpcomingEvent.objects.all(),
            "news_items": NewsItem.objects.all(),
        },
    )


def about(request):
    """About page: who JuvenSight is, using the organisation's own wording."""
    return render(request, "pages/about.html")


def eye_health(request):
    """Eye health page: signs, clickable condition cards and protection, in plain language."""
    return render(
        request,
        "pages/eye_health.html",
        {"conditions": EYE_HEALTH_CONDITIONS},
    )


def eye_health_condition(request, slug):
    """Detail page for a single children's eye health topic with illustration slots."""
    condition = CONDITIONS_BY_SLUG.get(slug)
    if condition is None:
        raise Http404("Eye health topic not found.")

    related_conditions = [item for item in EYE_HEALTH_CONDITIONS if item["slug"] != slug][:3]
    return render(
        request,
        "pages/eye_health_condition.html",
        {
            "condition": condition,
            "related_conditions": related_conditions,
        },
    )


def get_help(request):
    """Get help page: urgent signs apart from routine ones, and what to do."""
    return render(request, "pages/get_help.html")


def get_involved(request):
    """Get involved page: the ways to support the work, and how to offer."""
    return render(request, "pages/get_involved.html")


def contact(request):
    """Contact page: how to reach the organisation."""
    return render(request, "pages/contact.html")


def newsletters(request):
    """Newsletter information and sign-up status."""
    return render(request, "pages/newsletters.html")


def search(request):
    """Search the readable content of public pages and condition detail guides.

    Reads the visitor's search text from ?q=..., splits it into words, and
    returns every page that contains all of those words along with a short snippet.
    """
    query = request.GET.get("q", "").strip()
    search_terms = query.casefold().split()
    results = []

    # Ignore empty searches and very long queries (over 100 characters).
    if search_terms and len(query) <= 100:
        # Provide dynamic data for templates that expect context variables.
        featured_updates = get_featured_updates(limit=3)
        page_contexts = {
            "home": {
                "featured_updates": featured_updates,
                "has_upcoming_events": any(item.item_type == "event" for item in featured_updates),
            },
            "eye_health": {"conditions": EYE_HEALTH_CONDITIONS},
            "news": {
                "upcoming_events": UpcomingEvent.objects.all(),
                "news_items": NewsItem.objects.all(),
            },
        }

        # Render each public page in memory, strip tags/scripts, and check for matches.
        for title, url_name, template_name in SEARCHABLE_PAGES:
            page_html = render_to_string(
                template_name,
                context=page_contexts.get(url_name, {}),
                request=request,
            )
            page_text = MainContentText()
            page_text.feed(page_html)
            searchable_text = page_text.get_clean_text()
            searchable_text_lower = searchable_text.casefold()

            if all(term in searchable_text_lower for term in search_terms):
                match_positions = [
                    searchable_text_lower.find(term) for term in search_terms
                ]
                match_position = min(match_positions)
                snippet_start = max(0, match_position - 70)
                snippet_end = min(len(searchable_text), match_position + 150)
                snippet = searchable_text[snippet_start:snippet_end].strip()

                if snippet_start:
                    snippet = f"…{snippet}"
                if snippet_end < len(searchable_text):
                    snippet = f"{snippet}…"

                results.append(
                    {
                        "title": title,
                        "url": reverse(url_name),
                        "snippet": snippet,
                    }
                )

        # Also include individual eye health condition detail pages in search results.
        for condition in EYE_HEALTH_CONDITIONS:
            condition_text = " ".join(
                [
                    condition["title"],
                    condition["short_text"],
                    condition["summary"],
                    *condition["signs"],
                    condition["what_to_do"],
                ]
            )
            condition_lower = condition_text.casefold()
            if all(term in condition_lower for term in search_terms):
                match_position = min(condition_lower.find(term) for term in search_terms)
                snippet_start = max(0, match_position - 70)
                snippet_end = min(len(condition_text), match_position + 150)
                snippet = condition_text[snippet_start:snippet_end].strip()
                if snippet_start:
                    snippet = f"…{snippet}"
                if snippet_end < len(condition_text):
                    snippet = f"{snippet}…"
                results.append(
                    {
                        "title": condition["title"],
                        "url": reverse("eye_health_condition", args=[condition["slug"]]),
                        "snippet": snippet,
                    }
                )

    return render(
        request,
        "pages/search.html",
        {
            "query": query,
            "results": results,
            "query_too_long": len(query) > 100,
        },
    )


def page_not_built_yet(request, page_title, built_in_iteration):
    """Temporary page for a part of the site that a later iteration builds."""
    context = {
        "page_title": page_title,
        "built_in_iteration": built_in_iteration,
    }
    return render(request, "pages/page_not_built_yet.html", context)


def _flutterwave_request(method, endpoint, payload=None):
    """Send an authenticated JSON request to the Flutterwave v3 API.

    Args:
        method: HTTP verb such as "POST" or "GET".
        endpoint: Path after /v3/ (for example, "payments").
        payload: Optional dictionary sent as JSON in the request body.

    Returns:
        The decoded JSON dictionary returned by Flutterwave.
    """
    url = f"https://api.flutterwave.com/v3/{endpoint.lstrip('/')}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {settings.FLUTTERWAVE_SECRET_KEY}",
        "Content-Type": "application/json",
    }
    api_request = Request(url, data=data, headers=headers, method=method)
    with urlopen(api_request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


@require_POST
def donate_start(request):
    """Start a donation submitted from the modal form.

    1. Validates donor input using DonationForm.
    2. If Flutterwave keys are not configured yet, returns HTTP 204 silently.
    3. Converts USD to UGX for Mobile Money (Cards and Google Pay stay in USD).
    4. Saves a "pending" Donation record in the database.
    5. Asks Flutterwave for a hosted checkout link and redirects the donor there.
    """
    form = DonationForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "pages/donate_status.html",
            {
                "status_heading": "Please check your donation details",
                "status_message": "Enter a valid amount (minimum USD 1.00), your full name, email address and preferred payment method.",
                "status_tone": "warning",
                "form_errors": form.errors,
            },
            status=400,
        )

    data = form.cleaned_data
    payment_method = data["payment_method"]
    amount_usd = data["amount_usd"]

    # Until Flutterwave credentials are configured, silently ignore checkout requests.
    if not settings.FLUTTERWAVE_SECRET_KEY:
        return HttpResponse(status=204)

    # Mobile Money Uganda settles in UGX; Cards and Google Pay settle in USD.
    if payment_method == Donation.METHOD_MOBILE_MONEY:
        currency = "UGX"
        charge_amount = (amount_usd * Decimal(settings.USD_TO_UGX_RATE)).quantize(Decimal("1"))
        payment_options = "mobilemoneyuganda"
    elif payment_method == Donation.METHOD_GOOGLE_PAY:
        currency = "USD"
        charge_amount = amount_usd
        payment_options = "googlepay,card"
    else:
        currency = "USD"
        charge_amount = amount_usd
        payment_options = "card"

    donation = Donation.objects.create(
        donor_name=data["donor_name"],
        donor_email=data["donor_email"],
        amount=charge_amount,
        currency=currency,
        frequency=data["frequency"],
        payment_method=payment_method,
        status=Donation.STATUS_PENDING,
    )

    payload = {
        "tx_ref": str(donation.reference),
        "amount": str(donation.amount),
        "currency": donation.currency,
        "payment_options": payment_options,
        "redirect_url": f"{settings.SITE_BASE_URL}{reverse('donate_thanks')}",
        "customer": {
            "email": donation.donor_email,
            "name": donation.donor_name,
        },
        "customizations": {
            "title": "JuvenSight Initiative",
            "description": (
                "Monthly support for children's eye health"
                if donation.frequency == Donation.FREQUENCY_MONTHLY
                else "One-time gift for children's eye health"
            ),
        },
    }

    try:
        api_response = _flutterwave_request("POST", "payments", payload)
        checkout_link = api_response.get("data", {}).get("link")
        if api_response.get("status") == "success" and checkout_link:
            return redirect(checkout_link)
    except (HTTPError, URLError, ValueError, OSError):
        pass

    donation.status = Donation.STATUS_FAILED
    donation.save(update_fields=["status"])
    return render(
        request,
        "pages/donate_status.html",
        {
            "status_heading": "Could not start payment",
            "status_message": "We could not connect to Flutterwave right now. Please try again in a moment or contact the team.",
            "donation": donation,
            "status_tone": "warning",
        },
        status=502,
    )


@csrf_exempt
@require_POST
def donate_webhook(request):
    """Receive and verify server-to-server payment notifications from Flutterwave.

    CSRF protection is exempted because Flutterwave calls this URL directly from
    its own servers. Security is enforced by checking the shared verif-hash secret
    and then re-checking the transaction with Flutterwave's verify API before
    marking a Donation record as paid.
    """
    expected_secret = settings.FLUTTERWAVE_WEBHOOK_SECRET
    received_hash = request.headers.get("verif-hash", "")

    # Constant-time comparison prevents timing attacks against the webhook secret.
    if not expected_secret or not hmac.compare_digest(received_hash, expected_secret):
        return HttpResponse("Invalid signature", status=401)

    try:
        body = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponse("Invalid payload", status=400)

    event_data = body.get("data") or {}
    tx_ref = str(event_data.get("tx_ref", ""))
    tx_id = str(event_data.get("id", ""))
    if not tx_ref or not tx_id:
        return HttpResponse("Missing transaction details", status=400)

    try:
        donation = Donation.objects.get(reference=tx_ref)
    except Donation.DoesNotExist:
        return HttpResponse("Unknown reference", status=404)

    # Idempotency: ignore duplicate notifications for already-confirmed gifts.
    if donation.status == Donation.STATUS_PAID:
        return JsonResponse({"status": "already_processed"})

    if not settings.FLUTTERWAVE_SECRET_KEY:
        return HttpResponse("Gateway not configured", status=503)

    try:
        verified = _flutterwave_request("GET", f"transactions/{tx_id}/verify")
        verified_data = verified.get("data") or {}
    except (HTTPError, URLError, ValueError, OSError):
        return HttpResponse("Verification failed", status=502)

    try:
        verified_amount = Decimal(str(verified_data.get("amount", "0")))
    except (InvalidOperation, ValueError):
        return HttpResponse("Invalid verification amount", status=502)

    verified_currency = str(verified_data.get("currency", ""))
    verified_status = str(verified_data.get("status", ""))
    verified_ref = str(verified_data.get("tx_ref", ""))

    # Only mark the donation paid when status, reference, currency and amount all match.
    if (
        verified_status == "successful"
        and verified_ref == str(donation.reference)
        and verified_currency == donation.currency
        and verified_amount >= donation.amount
    ):
        donation.status = Donation.STATUS_PAID
        donation.provider_transaction_id = tx_id
        donation.paid_at = timezone.now()
        donation.save(update_fields=["status", "provider_transaction_id", "paid_at"])
    elif verified_status in {"failed", "cancelled"}:
        donation.status = (
            Donation.STATUS_CANCELLED
            if verified_status == "cancelled"
            else Donation.STATUS_FAILED
        )
        donation.provider_transaction_id = tx_id
        donation.save(update_fields=["status", "provider_transaction_id"])

    return JsonResponse({"status": "ok"})


def donate_thanks(request):
    """Display the verified status of a returning donor's gift.

    Never trusts status query parameters in the browser URL; always reads the
    confirmed status stored in the database (updated by donate_webhook).
    """
    tx_ref = request.GET.get("tx_ref", "").strip()
    donation = Donation.objects.filter(reference=tx_ref).first() if tx_ref else None

    if donation and donation.status == Donation.STATUS_PAID:
        heading = "Thank you for supporting JuvenSight"
        message = "Your donation has been confirmed. Thank you for helping protect children's sight."
        tone = "success"
    elif donation and donation.status in {Donation.STATUS_FAILED, Donation.STATUS_CANCELLED}:
        heading = "Payment was not completed"
        message = "No confirmed payment was received for this reference. You are welcome to try again or contact our team."
        tone = "warning"
    elif donation:
        heading = "Confirming your payment"
        message = "We received your return from checkout and are waiting for Flutterwave to confirm the payment."
        tone = "info"
    else:
        heading = "Donation status"
        message = "If you just completed a gift, keep your payment receipt and contact our team if you need confirmation."
        tone = "info"

    return render(
        request,
        "pages/donate_status.html",
        {
            "status_heading": heading,
            "status_message": message,
            "donation": donation,
            "status_tone": tone,
        },
    )
