# CafeBot

A full-stack cafe/restaurant reservation and operations platform built with Python and Flask. CafeBot combines a WhatsApp booking bot with web dashboards for admins and staff, letting customers book, view, and cancel table reservations while staff manage live floor operations.

## Objective

To give small cafes and restaurants an affordable, low-friction booking system that works over WhatsApp (no app download needed for customers) while giving staff and admins a real-time operational dashboard.

## Key Features

- **WhatsApp booking bot** — customers book, view, and cancel reservations via a stateful WhatsApp conversation (Twilio)
- **Admin dashboard** — bookings, time-slot management, table CRUD, staff management, and reports
- **Staff live dashboard** — real-time table status, check-ins, walk-in seating, and checkout
- **Floor operations board** — quick seating, waitlist assignment, and table status management
- **Online payments** — Razorpay payment links integrated into the booking flow
- **Automated scheduling** — booking reminders, no-show auto-release, and rolling slot generation via APScheduler
- **Waitlist auto-allocation** — FIFO waitlist processing when tables free up

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | SQLite |
| Frontend | Jinja2 templates, Tailwind CSS, Alpine.js |
| Messaging | Twilio WhatsApp API |
| Payments | Razorpay |
| Scheduling | APScheduler |
| Deployment | Gunicorn, Procfile, nixpacks |

## Project Architecture
Admin / Staff Browser → Flask routes (admin.py / staff.py / ops.py / auth.py) → db.py → SQLite
WhatsApp Customer → Twilio webhook → bot.py state machine → db.py → payment.py (Razorpay)
Background Automation → app.py starts APScheduler → scheduler.py jobs → db.py

## Folder Structure

cafebot/
├── app.py # Flask entry point, blueprint registration, scheduler startup
├── admin.py, auth.py,
│ staff.py, ops.py, # Flask blueprints
│ bot.py, payment.py,
│ notifier.py, db.py,
│ utils.py, scheduler.py,
│ email_sender.py
├── templates/ # Jinja2 HTML templates
├── migrations/ # One-off database migration scripts
├── scripts/ # Dev utilities (init_db.py, seed_demo_data.py, diagnostic.py)
├── docs/ # Extended documentation and reports
├── data/ # Seed database for fresh deployments
├── requirements.txt
├── Procfile / nixpacks.toml # Deployment config
└── .env.example


## Installation

```bash
git clone https://github.com/Sanikarasal/cafebot.git
cd cafebot
pip install -r requirements.txt
```

## Environment Variables

Copy `.env.example` to `.env` and fill in your own values:

```bash
cp .env.example .env
```

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session signing key |
| `DB_DIR` | Directory for the SQLite database file |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` | Twilio credentials for WhatsApp |
| `TWILIO_WHATSAPP_NUMBER` | Twilio WhatsApp sender number |
| `CAFE_CONTACT_NUMBER` | Cafe's contact number shown to customers |
| `MAIL_USERNAME` / `MAIL_PASSWORD` / `MAIL_FROM_NAME` | Email used for password-reset OTPs |
| `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` | Razorpay payment credentials |
| `PAYMENT_AMOUNT_PAISE` | Booking payment amount, in paise |

## Running the Project

```bash
python scripts/init_db.py   # first-time setup only — creates a fresh database
python app.py
```

The app runs at `http://127.0.0.1:5000`. The WhatsApp webhook endpoint is `/webhook`; the login page is `/login`.

## Usage

- **Customers** book via WhatsApp by messaging the configured Twilio number.
- **Staff** log in at `/login` and are routed to `/staff/dashboard` for live table operations.
- **Admins** log in and are routed to `/admin/dashboard` for bookings, slots, tables, staff, and reports.

## Database

SQLite, initialized via `scripts/init_db.py`. Schema evolution is tracked through the scripts in `migrations/`. A seed database (`data/railway_seed.sqlite3`) is used to bootstrap fresh deployments where no database yet exists.

## Documentation

See [`docs/`](docs/) for a detailed system guide, architecture notes, and workflow breakdowns.

## Future Improvements

- Automated test suite (currently untested)
- API rate limiting for Twilio/Razorpay calls
- Multi-location support
- SMS fallback notifications

## Contributors

- Sanika Rasal ([@Sanikarasal](https://github.com/Sanikarasal))

## License

This project is licensed under the MIT License — see [`LICENSE`](LICENSE) for details.