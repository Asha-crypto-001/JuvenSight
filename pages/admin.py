"""Staff admin configuration for JuvenSight Initiative."""

from django.contrib import admin

from .models import Donation, NewsItem, UpcomingEvent


# Shows donation records inside /admin/ so staff can inspect gifts, filter them,
# and search by donor or reference. All fields are read-only so real payment
# history cannot be accidentally altered or forged by hand.
@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    # Columns shown in the admin table list.
    list_display = (
        "reference",
        "donor_name",
        "donor_email",
        "amount",
        "currency",
        "frequency",
        "payment_method",
        "status",
        "created_at",
        "paid_at",
    )
    # Right-hand sidebar filters for narrowing down donations.
    list_filter = ("status", "frequency", "payment_method", "currency", "created_at")
    # Fields searched when using the admin search box.
    search_fields = ("reference", "donor_name", "donor_email", "provider_transaction_id")
    # Prevent staff from editing payment details after they are recorded.
    readonly_fields = (
        "reference",
        "donor_name",
        "donor_email",
        "amount",
        "currency",
        "frequency",
        "payment_method",
        "status",
        "provider_transaction_id",
        "created_at",
        "paid_at",
    )

    # Disables the "Add Donation" button because gifts are created only through checkout.
    def has_add_permission(self, request):
        return False


class ContentUpdateAdmin(admin.ModelAdmin):
    """Shared editing options for news stories and upcoming events."""

    list_display = ("title", "date", "slug")
    search_fields = ("title", "date", "excerpt", "details")
    prepopulated_fields = {"slug": ("title",)}
    exclude = ("image",)


@admin.register(NewsItem)
class NewsItemAdmin(ContentUpdateAdmin):
    """Lets staff add, edit, and remove published news stories."""


@admin.register(UpcomingEvent)
class UpcomingEventAdmin(ContentUpdateAdmin):
    """Lets staff add, edit, and remove upcoming events."""
