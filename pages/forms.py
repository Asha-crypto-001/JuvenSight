"""Forms for validating visitor input before it is saved or sent to an API."""

from decimal import Decimal

from django import forms

from .models import Donation


class DonationForm(forms.Form):
    """Validates donor input submitted from the donation modal to /donate/start/.

    Checks that the frequency and payment method match allowed choices,
    the USD gift amount is between $1.00 and $100,000.00, and the email is valid.
    """

    frequency = forms.ChoiceField(choices=Donation.FREQUENCY_CHOICES)
    amount_usd = forms.DecimalField(
        min_value=Decimal("1.00"),
        max_value=Decimal("100000.00"),
        max_digits=12,
        decimal_places=2,
    )
    donor_name = forms.CharField(max_length=120, strip=True)
    donor_email = forms.EmailField()
    payment_method = forms.ChoiceField(choices=Donation.METHOD_CHOICES)
