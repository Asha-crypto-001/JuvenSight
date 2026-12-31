# JuvenSight Initiative Website

Public website for **JuvenSight Initiative**, a non-governmental charity organisation focused on improving children's eye health and visual wellbeing through awareness, early detection, accessible screening, timely referral, treatment support, and rehabilitation.

Built with **Django 5.2**, plain HTML templates, vanilla CSS, and lightweight JavaScript.

## What's included

- **Home (`/`)** — Full-bleed hero banner, urgent eye-health guidance strip, pathways for families and supporters, event-first **News & events** section (up to 3 items, synced with `/news/`), and full Mission and Vision statements.
- **About (`/about/`)** — Organisation overview, meaning of the name *JuvenSight*, Mission and Vision, all 10 organisational objectives, and founder profile section.
- **Eye health (`/eye-health/`)** — Plain-language fact sheet covering common parts of the eye, warning signs, protective habits, and 6 clickable condition cards linking to dedicated detail pages (`/eye-health/<slug>/`) with image and illustration slots.
- **Get help (`/get-help/`)** — Clear separation between urgent warning signs requiring same-day care and routine concerns.
- **Get involved (`/get-involved/`)** — Ways for volunteers, schools, partners, and donors to connect with JuvenSight.
- **News & upcoming events (`/news/`)** — Staff can create and edit entries in Django admin. Uploaded images appear on the homepage and News page; upcoming events are shown first.
- **Contact (`/contact/`)** — Confirmed phone, email, address, and WhatsApp link.
- **Newsletters (`/newsletters/`)** — Current newsletter status page awaiting a mailing-list provider.
- **Site search (`/search/`)** — Full-text search across public pages and eye-health condition detail pages.
- **Donation dialog & backend** — 3-step modal (`Gift → Details → Payment`) supporting USD gift amounts (with live UGX reference conversion for Mobile Money) and wired to Flutterwave v3 endpoints (`/donate/start/`, `/donate/webhook/`, `/donate/thanks/`) with a `Donation` model and read-only Django admin view. When Flutterwave keys are not set in `.env`, checkout requests return HTTP `204` without recording a transaction.

## Project structure

| Path | Purpose |
| --- | --- |
| `manage.py` | Django management command entry point |
| `juvensight/settings.py` | Site settings, static files, uploaded media, database, and `.env`-driven Flutterwave configuration |
| `juvensight/urls.py` | Root URL configuration |
| `pages/conditions.py` | Structured data for eye-health topics |
| `pages/models.py` | Database models for donations, news items, and upcoming events |
| `pages/forms.py` | `DonationForm` validation |
| `pages/views.py` | Public page views, site search, and Flutterwave checkout/webhook/return handlers |
| `pages/templates/pages/` | Page templates |
| `pages/templates/layout/` | Shared header, navigation, donation modal, pre-footer, and footer |
| `static/css/main.css` | Complete stylesheet with `:root` design tokens and responsive breakpoints |
| `static/js/` | Header scroll behavior, navigation/mega-menus, search dialog, and donation modal logic |
| `static/images/` | Vector SVG logos and hero image |
| `media/news-events/` | Images uploaded through Django admin (created when the first image is uploaded) |
| `.env.example` | Template listing required and optional environment variables |

## Getting started locally

Requires **Python 3.10+**.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Then open `http://127.0.0.1:8000/`.

To create a staff account for `/admin/`:

```bash
python manage.py createsuperuser
```

To run the automated test suite:

```bash
python manage.py check
python manage.py test
```

## Configuration

Never commit `.env` or real API keys. Copy `.env.example` to `.env` and fill in:

| Variable | Description |
| --- | --- |
| `DJANGO_DEBUG` | `True` locally, `False` in production |
| `DJANGO_SECRET_KEY` | Random secret key (required when `DJANGO_DEBUG=False`) |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated production hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated HTTPS origins for form submissions |
| `FLUTTERWAVE_PUBLIC_KEY` | Flutterwave public API key (use sandbox keys while testing) |
| `FLUTTERWAVE_SECRET_KEY` | Flutterwave secret API key |
| `FLUTTERWAVE_WEBHOOK_SECRET` | Shared secret matching the `verif-hash` configured in Flutterwave |
| `SITE_BASE_URL` | Public HTTPS base URL for payment redirect callbacks (no trailing slash) |
| `USD_TO_UGX_RATE` | Reference USD-to-UGX rate used for Mobile Money calculations |

## Planned / remaining work

- Add approved, consented photographs and clinical illustrations for the hero banner, eye-health condition pages, news/events, and founder portrait (`Kambare Samuel`).
- Complete clinical review of all eye-health guidance text with a qualified eye-care professional.
- Build the remaining placeholder pages: **Our work (`/our-work/`)** and **Privacy (`/privacy/`)**.
- Publish confirmed news stories and upcoming events in `pages/conditions.py`.
- Connect a mailing-list provider for newsletter sign-ups and confirm official social media URLs.
- Move production storage from SQLite to **PostgreSQL** before accepting live donations.
- Complete Flutterwave business/NGO verification, configure the live webhook (`https://<domain>/donate/webhook/`), and optionally attach a Flutterwave `payment_plan` ID for automatic recurring monthly gifts.
- Optionally add a lightweight, accessible interactive 3D eye model on the Eye health page once an approved asset is ready.
