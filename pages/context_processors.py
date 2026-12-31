"""Template context values shared across public pages."""

from django.conf import settings


def donation_settings(request):
    """Expose non-secret donation settings to templates."""
    return {
        "usd_to_ugx_rate": settings.USD_TO_UGX_RATE,
    }
