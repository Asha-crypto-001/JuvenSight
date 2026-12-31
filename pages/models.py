"""Database models for JuvenSight Initiative."""

import uuid

from django.db import models


class Donation(models.Model):
    """Records each donation initiated through the website."""

    # Allowed giving frequency values saved in the database.
    FREQUENCY_ONE_TIME = "one-time"
    FREQUENCY_MONTHLY = "monthly"
    FREQUENCY_CHOICES = [
        (FREQUENCY_ONE_TIME, "One-time"),
        (FREQUENCY_MONTHLY, "Monthly"),
    ]

    # Allowed payment method values sent to Flutterwave.
    METHOD_CARD = "card"
    METHOD_MOBILE_MONEY = "mobilemoneyuganda"
    METHOD_GOOGLE_PAY = "googlepay"
    METHOD_CHOICES = [
        (METHOD_CARD, "Card (Visa / Mastercard)"),
        (METHOD_MOBILE_MONEY, "Mobile Money (MTN / Airtel)"),
        (METHOD_GOOGLE_PAY, "Google Pay"),
    ]

    # Payment lifecycle states: starts as "pending" and updates via verified webhook.
    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_FAILED = "failed"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PAID, "Paid"),
        (STATUS_FAILED, "Failed"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    # Unique reference (tx_ref) shared with Flutterwave to match each payment callback.
    reference = models.CharField(max_length=64, unique=True, default=uuid.uuid4, editable=False)
    donor_name = models.CharField(max_length=120)
    donor_email = models.EmailField()
    # Actual amount and currency charged (USD for Card/Google Pay, UGX for Mobile Money).
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    frequency = models.CharField(max_length=16, choices=FREQUENCY_CHOICES, default=FREQUENCY_ONE_TIME)
    payment_method = models.CharField(max_length=32, choices=METHOD_CHOICES, default=METHOD_CARD)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    # Transaction ID returned by Flutterwave once the payment is verified.
    provider_transaction_id = models.CharField(max_length=128, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        # Show the newest donations first in queries and Django admin.
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.donor_name} — {self.currency} {self.amount} ({self.get_status_display()})"


class ContentUpdate(models.Model):
    """Shared information displayed for a news story or upcoming event."""

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=180, unique=True)
    date = models.CharField(
        max_length=100,
        help_text="Display text, such as '15 Feb 2027 · Mbarara'.",
    )
    excerpt = models.TextField()
    details = models.TextField(blank=True)
    image = models.CharField(
        max_length=255,
        blank=True,
        help_text="Optional path under static/, such as 'images/news/event.jpg'.",
    )
    image_file = models.ImageField(
        upload_to="news-events/",
        blank=True,
        help_text="Optional image selected from your device. Uploaded files are stored under media/news-events/.",
    )
    image_label = models.CharField(
        max_length=160,
        blank=True,
        help_text="Text shown when no image is provided.",
    )

    class Meta:
        abstract = True
        ordering = ["-id"]

    @property
    def item_type(self):
        """Return the type label used by the homepage update card."""
        return self.ITEM_TYPE

    def __str__(self):
        return self.title


class UpcomingEvent(ContentUpdate):
    """An event shown in the events section and featured ahead of news."""

    ITEM_TYPE = "event"


class NewsItem(ContentUpdate):
    """A news story shown in the latest updates section."""

    ITEM_TYPE = "news"
