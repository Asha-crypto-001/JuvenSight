from decimal import Decimal
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Donation, NewsItem, UpcomingEvent


class SiteSearchTests(TestCase):
    def test_search_finds_matching_page_content(self):
        response = self.client.get(reverse("search"), {"q": "glasses"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [result["title"] for result in response.context["results"]],
            [
                "About",
                "Eye health",
                "Needing glasses (refractive error)",
                "Squint (strabismus)",
                "Lazy eye (amblyopia)",
            ],
        )

    def test_search_finds_confirmed_contact_details(self):
        for query in ("0744024529", "iskilllink0@gmail.com", "Mbarara-Ruharo"):
            with self.subTest(query=query):
                response = self.client.get(reverse("search"), {"q": query})

                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [result["title"] for result in response.context["results"]],
                    ["Contact"],
                )

    def test_search_requires_every_word_in_the_page(self):
        response = self.client.get(
            reverse("search"),
            {"q": "glasses unrelatedword"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["results"], [])

    def test_search_reports_queries_over_the_limit(self):
        response = self.client.get(reverse("search"), {"q": "x" * 101})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["query_too_long"])

    def test_newsletters_page_explains_signup_is_not_available(self):
        response = self.client.get(reverse("newsletters"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "sign-up is not available yet")


class SiteNavigationTests(TestCase):
    def test_homepage_groups_navigation_by_topic(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        for label in ("About JuvenSight", "Eye health", "News and updates"):
            self.assertContains(response, label)
        for title in (
            "About",
            "Our work",
            "Contact",
            "Eye health guide",
            "Parts of the eye",
            "Protecting eyesight",
            "News",
            "Newsletters",
        ):
            self.assertContains(response, title)
        for removed_panel_class in (
            "site-navigation__mega-intro",
            "site-navigation__mega-eyebrow",
            "site-navigation__mega-heading",
        ):
            self.assertNotContains(response, removed_panel_class)
        for description in (
            "A child-centred charity dedicated to preventing avoidable visual impairment and blindness.",
            "Our name, mission, vision and organisation background.",
            "Plain-language guidance on parts of the eye, warning signs and common conditions.",
            "Updates and announcements from JuvenSight.",
        ):
            self.assertNotContains(response, description)
        self.assertContains(response, 'aria-controls="site-navigation-menu"')
        self.assertContains(response, 'id="site-navigation-about-panel"')
        self.assertContains(response, 'data-nav-toggle')
        self.assertContains(response, 'data-search-nav-open')
        self.assertContains(response, 'class="site-navigation__compact-logo"')
        self.assertNotContains(response, 'data-region-toggle')
        self.assertNotContains(response, "Regional information")
        self.assertNotContains(response, "Social links will be added")
        self.assertNotContains(response, "Photographs of children appear")
        for platform in ("Facebook", "Instagram", "X", "YouTube", "LinkedIn", "TikTok"):
            self.assertContains(response, f'aria-label="{platform}"')
        self.assertNotContains(response, "Language")
        self.assertContains(response, f'href="{reverse("newsletters")}"')


class DonationDialogTests(TestCase):
    def test_donate_dialog_uses_usd_presets_and_active_form(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f'href="{reverse("get_involved")}" aria-haspopup="dialog" aria-controls="site-donation-dialog" data-donation-open',
        )
        self.assertContains(response, 'id="site-donation-dialog"')
        self.assertContains(response, f'action="{reverse("donate_start")}" method="post"')
        self.assertContains(response, 'site-modal__close--icon')
        self.assertContains(response, 'class="button-ripple"')
        self.assertContains(response, 'class="button-icon"')
        self.assertContains(response, "One-time")
        self.assertContains(response, "Monthly")
        for amount in ("12", "25", "50", "115"):
            self.assertContains(response, f'data-donation-amount="{amount}"')
        self.assertContains(response, 'value="card"')
        self.assertContains(response, 'value="mobilemoneyuganda"')
        self.assertContains(response, 'value="googlepay"')
        self.assertContains(response, "data-donation-final-total")
        self.assertContains(response, "Total you will pay")
        self.assertContains(response, 'class="button-action site-donation-dialog__continue" type="submit">Donate now</button>')
        self.assertNotContains(response, "preview only")
        self.assertNotContains(response, "Preview only")
        self.assertContains(response, f'href="{reverse("contact")}"')


class DonationBackendTests(TestCase):
    def test_donate_start_rejects_invalid_form(self):
        response = self.client.post(
            reverse("donate_start"),
            {
                "frequency": "one-time",
                "amount_usd": "0.50",
                "donor_name": "",
                "donor_email": "not-an-email",
                "payment_method": "card",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Donation.objects.count(), 0)
        self.assertContains(response, "Please check your donation details", status_code=400)

    @override_settings(FLUTTERWAVE_SECRET_KEY="", USD_TO_UGX_RATE=4346)
    def test_donate_start_silently_ignores_without_key(self):
        card_response = self.client.post(
            reverse("donate_start"),
            {
                "frequency": "one-time",
                "amount_usd": "25.00",
                "donor_name": "Jane Donor",
                "donor_email": "jane@example.com",
                "payment_method": "card",
            },
        )
        self.assertEqual(card_response.status_code, 204)
        self.assertEqual(card_response.content, b"")
        self.assertEqual(Donation.objects.count(), 0)

    @override_settings(FLUTTERWAVE_SECRET_KEY="flw-test", USD_TO_UGX_RATE=4346)
    @patch("pages.views._flutterwave_request")
    def test_donate_start_creates_usd_and_ugx_donations_with_key(self, mock_flw):
        mock_flw.return_value = {
            "status": "success",
            "data": {"link": "https://checkout.flutterwave.com/v3/hosted/pay/test"},
        }
        card_response = self.client.post(
            reverse("donate_start"),
            {
                "frequency": "one-time",
                "amount_usd": "25.00",
                "donor_name": "Jane Donor",
                "donor_email": "jane@example.com",
                "payment_method": "card",
            },
        )
        self.assertEqual(card_response.status_code, 302)

        card_donation = Donation.objects.get(donor_email="jane@example.com")
        self.assertEqual(card_donation.currency, "USD")
        self.assertEqual(card_donation.amount, Decimal("25.00"))
        self.assertEqual(card_donation.status, Donation.STATUS_PENDING)

        momo_response = self.client.post(
            reverse("donate_start"),
            {
                "frequency": "monthly",
                "amount_usd": "12.00",
                "donor_name": "Sam Supporter",
                "donor_email": "sam@example.com",
                "payment_method": "mobilemoneyuganda",
            },
        )
        self.assertEqual(momo_response.status_code, 302)

        momo_donation = Donation.objects.get(donor_email="sam@example.com")
        self.assertEqual(momo_donation.currency, "UGX")
        self.assertEqual(momo_donation.amount, Decimal("52152"))
        self.assertEqual(momo_donation.frequency, Donation.FREQUENCY_MONTHLY)

    @override_settings(FLUTTERWAVE_WEBHOOK_SECRET="top-secret")
    def test_donate_webhook_rejects_missing_or_wrong_signature(self):
        response = self.client.post(
            reverse("donate_webhook"),
            data=json.dumps({"data": {"tx_ref": "abc", "id": 123}}),
            content_type="application/json",
            HTTP_VERIF_HASH="wrong-secret",
        )
        self.assertEqual(response.status_code, 401)

        missing_response = self.client.post(
            reverse("donate_webhook"),
            data=json.dumps({"data": {"tx_ref": "abc", "id": 123}}),
            content_type="application/json",
        )
        self.assertEqual(missing_response.status_code, 401)

    @override_settings(FLUTTERWAVE_SECRET_KEY="flw-test", FLUTTERWAVE_WEBHOOK_SECRET="top-secret")
    @patch("pages.views._flutterwave_request")
    def test_donate_webhook_verifies_and_marks_paid_idempotently(self, mock_flw):
        donation = Donation.objects.create(
            donor_name="Grace Donor",
            donor_email="grace@example.com",
            amount=Decimal("50.00"),
            currency="USD",
            frequency=Donation.FREQUENCY_ONE_TIME,
            payment_method=Donation.METHOD_GOOGLE_PAY,
        )
        mock_flw.return_value = {
            "status": "success",
            "data": {
                "status": "successful",
                "tx_ref": str(donation.reference),
                "currency": "USD",
                "amount": 50,
            },
        }

        payload = json.dumps({"data": {"tx_ref": str(donation.reference), "id": 987654}})
        first = self.client.post(
            reverse("donate_webhook"),
            data=payload,
            content_type="application/json",
            HTTP_VERIF_HASH="top-secret",
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), {"status": "ok"})

        donation.refresh_from_db()
        self.assertEqual(donation.status, Donation.STATUS_PAID)
        self.assertEqual(donation.provider_transaction_id, "987654")
        self.assertIsNotNone(donation.paid_at)

        second = self.client.post(
            reverse("donate_webhook"),
            data=payload,
            content_type="application/json",
            HTTP_VERIF_HASH="top-secret",
        )
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), {"status": "already_processed"})
        self.assertEqual(mock_flw.call_count, 1)

        thanks = self.client.get(reverse("donate_thanks"), {"tx_ref": str(donation.reference)})
        self.assertEqual(thanks.status_code, 200)
        self.assertContains(thanks, "Thank you for supporting JuvenSight")
        self.assertContains(thanks, "Paid")


class ContactDetailsTests(TestCase):
    def test_contact_details_and_whatsapp_link_are_available(self):
        for page_name in ("home", "contact"):
            response = self.client.get(reverse(page_name))

            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'href="tel:+256744024529"')
            self.assertContains(response, 'href="mailto:iskilllink0@gmail.com"')
            self.assertContains(response, "Mbarara-Ruharo")
            self.assertContains(response, 'href="https://wa.me/256744024529"')


class EyeHealthContentTests(TestCase):
    def test_home_removes_topics_shows_sample_news_and_full_mission_vision(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Children's eye health guide")
        self.assertNotContains(response, "topic-card")
        self.assertContains(response, "News &amp; events")
        self.assertContains(response, "No upcoming events or news updates have been published yet")
        self.assertNotContains(response, "Sample:")
        self.assertContains(
            response,
            "To promote pediatric eye health through community awareness, early identification of childhood eye conditions, accessible eye screening, timely referral, treatment support, advocacy and strategic partnerships aimed at preventing avoidable childhood blindness and visual impairment.",
        )
        self.assertContains(
            response,
            "A society where every child enjoys optimal eye health, has access to quality eye care services and is free from avoidable visual impairment and blindness.",
        )

    def test_eye_health_page_shows_clickable_condition_cards(self):
        response = self.client.get(reverse("eye_health"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Common parts of the eye")
        self.assertNotContains(response, "eye-explainer.js")
        self.assertNotContains(response, "Simplified side view of the human eye")
        self.assertNotContains(response, "data-eye-part")
        for part in ("Cornea", "Iris", "Pupil", "Lens", "Vitreous", "Retina", "Sclera", "Optic nerve"):
            self.assertContains(response, f">{part}</dt>")
        for slug in ("refractive-error", "squint", "lazy-eye", "cataract", "eye-infections", "protecting-eyes"):
            self.assertContains(response, reverse("eye_health_condition", args=[slug]))

    def test_eye_health_condition_detail_page_and_404(self):
        response = self.client.get(reverse("eye_health_condition", args=["squint"]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Squint (strabismus)")
        self.assertContains(response, "Images &amp; illustrations")
        self.assertContains(response, "Illustration 1: Eye alignment examples")
        self.assertContains(response, "Illustration 2: Early screening check")

        missing = self.client.get(reverse("eye_health_condition", args=["does-not-exist"]))
        self.assertEqual(missing.status_code, 404)


class NewsAndEventsSyncTests(TestCase):
    def test_empty_events_and_news_show_clean_messages_on_both_pages(self):
        home_response = self.client.get(reverse("home"))
        news_response = self.client.get(reverse("news"))

        self.assertEqual(home_response.status_code, 200)
        self.assertEqual(news_response.status_code, 200)
        self.assertEqual(home_response.context["featured_updates"], [])
        self.assertContains(home_response, "No upcoming events or news updates have been published yet")
        self.assertContains(news_response, "No upcoming events have been announced yet")
        self.assertContains(news_response, "No news updates have been published yet")

    def test_upcoming_events_take_priority_before_news(self):
        event = UpcomingEvent.objects.create(
            slug="mbarara-screening-day",
            title="Free eye screening in Mbarara",
            date="15 Feb 2027 · Mbarara",
            excerpt="Community screening for children under 18.",
            details="Open to parents and schools.",
            image_label="Add event photo",
        )
        news_items = [
            NewsItem.objects.create(
                slug=f"news-{i}",
                title=f"News update {i}",
                date="20 Feb 2027 · News",
                excerpt=f"Summary {i}.",
                details=f"Details {i}.",
                image_label="Add news photo",
            )
            for i in range(1, 4)
        ]
        home_response = self.client.get(reverse("home"))
        news_response = self.client.get(reverse("news"))

        featured = home_response.context["featured_updates"]
        self.assertEqual(len(featured), 3)
        self.assertEqual(featured[0], event)
        self.assertEqual(featured[0].item_type, "event")
        self.assertEqual(featured[1], news_items[2])
        self.assertEqual(featured[2], news_items[1])
        self.assertContains(home_response, "Upcoming events and updates")
        for item in featured:
            self.assertContains(home_response, f'{reverse("news")}#{item.slug}')
            self.assertContains(news_response, f'id="{item.slug}"')
            self.assertContains(news_response, item.title)

    def test_staff_can_open_news_and_event_admin_pages(self):
        user_model = get_user_model()
        staff_user = user_model.objects.create_superuser(
            username="content-editor",
            email="editor@example.com",
            password="test-password",
        )
        self.client.force_login(staff_user)

        for model_name in ("newsitem", "upcomingevent"):
            with self.subTest(model=model_name):
                response = self.client.get(f"/admin/pages/{model_name}/add/")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'name="image_file"')
                self.assertContains(response, 'type="file"')

    def test_uploaded_image_appears_on_home_and_news_pages(self):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color="green").save(image_buffer, format="PNG")
        image_content = image_buffer.getvalue()

        with TemporaryDirectory() as media_directory:
            with override_settings(MEDIA_ROOT=media_directory):
                item = NewsItem.objects.create(
                    slug="screening-sample",
                    title="Community screening update",
                    date="31 Dec 2026 · Mbarara",
                    excerpt="A sample story for checking uploaded images.",
                    image_file=SimpleUploadedFile(
                        "screening.png",
                        image_content,
                        content_type="image/png",
                    ),
                )

                home_response = self.client.get(reverse("home"))
                news_response = self.client.get(reverse("news"))

                self.assertContains(home_response, item.image_file.url)
                self.assertContains(news_response, item.image_file.url)
                self.assertTrue(Path(item.image_file.path).is_file())
                self.assertEqual(Path(item.image_file.path).read_bytes(), image_content)
