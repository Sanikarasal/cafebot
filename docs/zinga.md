# CafeBot System Guide and Key Code Map

This document is based on the current source code in this repository. It explains how the system actually works today and points to the main logic files and functions.

## 1. What This System Is

CafeBot is a Flask-based restaurant booking and operations system with:

- Admin and staff web dashboards
- WhatsApp booking flow through Twilio webhook
- SQLite database storage
- Razorpay payment-link confirmation
- APScheduler background jobs for reminders, no-shows, and slot generation

The customer-facing booking flow is primarily in WhatsApp. The browser UI is mainly for admin and staff operations.

## 2. Tech Stack

- Backend: Python + Flask
- Database: SQLite (`cafebot.db`)
- Templates: Jinja2
- Frontend helpers: Tailwind CSS, Alpine.js, fetch/AJAX
- Messaging: Twilio WhatsApp
- Payments: Razorpay payment links
- Background jobs: APScheduler
- Timezone handling: `pytz` with `Asia/Kolkata`

Main dependency list is in `requirements.txt`.

## 3. High-Level Architecture

```text
Admin / Staff Browser
  -> Flask routes
  -> admin.py / auth.py / staff.py / ops.py
  -> db.py
  -> SQLite

WhatsApp Customer
  -> Twilio webhook /webhook
  -> bot.py state machine
  -> db.py booking + conversation + waitlist logic
  -> payment.py Razorpay link
  -> db.py status update to Confirmed after payment

Background Automation
  -> app.py starts APScheduler
  -> scheduler.py jobs
  -> db.py slot generation and booking status updates
```

### 3.1 How The Files Are Connected

This is the real connection chain between modules:

```text
app.py
  -> registers blueprints from auth.py, admin.py, staff.py, ops.py, bot.py
  -> starts scheduler jobs from scheduler.py
  -> triggers slot generation in db.py

auth.py
  -> calls db.py for user lookup, OTP save/verify, password update
  -> calls email_sender.py for OTP email sending

admin.py
  -> calls db.py for dashboard metrics, bookings, slots, tables, reports
  -> sometimes calls notifier.py to send WhatsApp updates

staff.py
  -> calls db.py for live table state, walk-ins, booking status, release logic

ops.py
  -> calls db.py for floor board data, quick seating, waitlist assignment, booking edits

bot.py
  -> receives Twilio webhook
  -> loads/saves conversation state through db.py
  -> checks slots/tables through db.py
  -> creates payment links through payment.py
  -> confirms booking by updating db.py after payment success

scheduler.py
  -> reads bookings from SQLite
  -> sends reminders/no-show messages through notifier.py
  -> updates statuses and frees tables in DB

notifier.py
  -> uses Twilio REST API to send WhatsApp messages

payment.py
  -> uses Razorpay API to create and check payment links

utils.py
  -> shared by almost every major file for timezone, slot parsing, and status normalization
```

### 3.2 UI To Backend To Database Connection

There are two main frontend paths in this system:

#### Browser flow

```text
HTML template
  -> form submit or fetch/AJAX
  -> Flask route in admin.py / staff.py / ops.py / auth.py
  -> db.py business logic
  -> SQLite tables
  -> response back to template or JSON API
```

Examples:

- `templates/dashboard.html` -> `/admin/api/dashboard_data` -> `admin.py` -> `db.py`
- `templates/staff_dashboard.html` -> `/staff/api/live_tables` -> `staff.py` -> `db.py`
- `templates/floor.html` -> `/api/seat_guest` -> `ops.py` -> `db.atomic_quick_seat()`

#### WhatsApp flow

```text
Customer WhatsApp message
  -> Twilio webhook POST /webhook
  -> bot.py state handler
  -> db.py for conversation + booking logic
  -> payment.py if payment is needed
  -> Twilio reply back to customer
```

## 4. Main Runtime Flow

### 4.1 App startup

`app.py` is the entry point and does the following:

- Loads `.env`
- Creates the Flask app
- Registers blueprints:
  - `admin_bp`
  - `bot_bp`
  - `auth_bp`
  - `staff_bp`
  - `ops_bp`
- Seeds the database from `railway_seed.sqlite3` if needed
- Runs startup migrations:
  - `migrate_v11_user_phone_otp.py`
  - `migrate_v12_user_email.py`
- Auto-generates upcoming slots
- Starts APScheduler jobs

### 4.2 Background jobs started in `app.py`

- `scheduler.check_and_send_reminders()` every 60 seconds
- `scheduler.check_and_auto_noshow()` every 60 seconds
- `db.auto_generate_slots()` every 30 minutes

There is also a scheduler-start guard so multiple Gunicorn workers do not start duplicate schedulers.

### 4.3 End-to-End Workflow Map

This section shows how the connected files work together in real system workflows.

#### Workflow A: Login

```text
User opens /login
  -> auth.login()
  -> db.get_user_by_username()
  -> werkzeug password check
  -> Flask session set
  -> redirect to admin.dashboard() or staff.dashboard()
```

#### Workflow B: Admin dashboard refresh

```text
dashboard.html loads
  -> admin.dashboard() renders first page
  -> browser polls /admin/api/dashboard_data
  -> admin.api_dashboard_data()
  -> db.get_dashboard_metrics()
  -> db.get_recent_bookings()
  -> JSON returned to Alpine.js
  -> dashboard cards update
```

#### Workflow C: WhatsApp booking with payment

```text
Customer sends WhatsApp message
  -> Twilio calls /webhook
  -> bot.webhook()
  -> db.get_conversation() loads state
  -> bot state handlers collect name/date/slot/seats
  -> db.check_slot_capacity()
  -> db.get_available_tables() or db.get_combined_tables()
  -> db.create_booking() or db.create_combo_booking()
  -> payment.create_payment_link()
  -> db.set_booking_payment_link()
  -> customer pays
  -> customer replies "paid"
  -> payment.check_payment_link_status()
  -> db.update_booking_status(..., "Confirmed")
  -> bot replies with final booking confirmation
```

#### Workflow D: Waitlist upgrade

```text
No table available
  -> db.add_to_waitlist()
  -> waitlist row stored as pending

Later: booking cancelled or no-show happens
  -> db.admin_cancel_booking() or db.update_booking_status()
  -> db._auto_allocate_waitlist()
  -> recheck slot capacity + free tables in transaction
  -> create confirmed booking
  -> update waitlist row to allocated
  -> notifier.send_whatsapp_message()
```

#### Workflow E: Staff check-in / checkout

```text
Staff dashboard or floor board action
  -> staff.py or ops.py route
  -> db.update_booking_status()

If Arrived:
  -> booking status becomes Arrived
  -> table status becomes Occupied

If Completed:
  -> booking status becomes Completed
  -> table status becomes Needs Cleaning
  -> db schedules auto-release after 5 minutes
```

#### Workflow F: Walk-in seating

```text
Staff chooses table and guest count
  -> staff.action() or ops.api_seat_guest()
  -> db.atomic_quick_seat()
  -> transaction checks table conflict and slot capacity
  -> Arrived booking inserted
  -> table marked Occupied
  -> live dashboard sees update on next poll
```

#### Workflow G: Automation

```text
app.py starts APScheduler
  -> scheduler.check_and_send_reminders()
     -> reads active bookings
     -> notifier.send_whatsapp_message()

  -> scheduler.check_and_auto_noshow()
     -> finds late Pending/Confirmed bookings
     -> sends no-show message
     -> marks booking No-show
     -> frees table

  -> db.auto_generate_slots()
     -> reads slot_config.json
     -> inserts future slots if missing
```

## 5. Blueprints and Responsibilities

### 5.1 `auth.py`

Handles:

- Login
- Logout
- Forgot-password flow
- Role protection decorators

Important notes:

- Admin users go to `/admin/dashboard`
- Staff users go to `/staff/dashboard`
- Forgot-password uses **email OTP**, not WhatsApp OTP

### 5.2 `admin.py`

Handles admin-only pages:

- Dashboard
- All bookings
- Slot management
- Table CRUD
- Reports
- Staff management
- Admin settings

### 5.3 `staff.py`

Handles the staff dashboard and live table API:

- Walk-in seating
- Live table polling
- Check-in
- Checkout
- Force release

Important operational rules:

- Walk-ins are blocked if a reservation starts too soon
- Completed tables move to `Needs Cleaning`
- Cleaning auto-releases to `Vacant` after 5 minutes

### 5.4 `ops.py`

Handles the operational floor tools:

- Floor board
- Ops bookings page
- Waitlist page
- Customers page
- Table suggestion and quick seat APIs
- Manual waitlist assignment
- Inline booking edits

### 5.5 `bot.py`

Handles the WhatsApp chatbot:

- Twilio webhook
- Persistent conversation state
- Date/slot/seat/table selection
- Combo-table booking flow
- Waitlist join flow
- Payment confirmation flow
- Booking view and cancellation

### 5.6 `db.py`

This is the main business logic file. It contains:

- Connection helpers
- Runtime schema safety checks
- Conversation storage
- User lookup and OTP helpers
- Slot capacity logic
- Table availability logic
- Booking creation and combo booking logic
- Waitlist auto-allocation
- Dashboard/report queries
- Booking and table status updates
- Slot configuration and auto-generation

## 6. Core User Flows

### 6.1 Login flow

Flow:

1. User opens `/login`
2. `auth.login()` checks username/password
3. `db.get_user_by_username()` fetches the user
4. `check_password_hash()` verifies password
5. Flask session stores:
   - `logged_in`
   - `username`
   - `user_role`
6. Redirect:
   - admin -> `/admin/dashboard`
   - staff -> `/staff/dashboard`

### 6.2 Forgot-password flow

Flow:

1. User submits username
2. `auth.forgot_password()` checks recovery email
3. `db.set_reset_otp()` stores OTP and expiry
4. `email_sender.send_otp_email()` sends OTP
5. User submits OTP and new password
6. `db.verify_and_clear_otp()` validates OTP
7. `db.update_user_password()` updates password hash

### 6.3 WhatsApp booking flow

Main state machine constants in `bot.py`:

- `MAIN_MENU`
- `ASK_NAME`
- `ASK_DATE`
- `ASK_CUSTOM_DATE`
- `SELECT_SLOT`
- `ASK_SEATS`
- `SELECT_TABLE`
- `CONFIRM_BOOKING`
- `VIEW_BOOKINGS`
- `CANCEL_SELECT`
- `CANCEL_CONFIRM`
- `ASK_WAITLIST`
- `AWAITING_PAYMENT`

Flow:

1. Twilio sends POST to `/webhook`
2. `bot.webhook()` loads conversation state from DB
3. User chooses name, date, slot, guest count
4. Bot checks slot capacity with `db.check_slot_capacity()`
5. Bot picks:
   - single table via `db.get_available_tables()`
   - or combined tables via `db.get_combined_tables()`
   - or waitlist if no table is available
6. Bot creates booking:
   - single table -> `db.create_booking()`
   - combo table -> `db.create_combo_booking()`
7. Bot creates payment link through `payment.create_payment_link()`
8. User replies `paid`
9. Bot checks payment through `payment.check_payment_link_status()`
10. If paid, booking becomes `Confirmed` through `db.update_booking_status()`

### 6.4 Waitlist flow

Flow:

1. If no table is available, bot or staff can add a customer to waitlist
2. `db.add_to_waitlist()` stores the pending entry
3. If a booking is cancelled or becomes no-show:
   - `db.admin_cancel_booking()` or `db.update_booking_status()` calls `_auto_allocate_waitlist()`
4. `_auto_allocate_waitlist()`:
   - checks FIFO order by `created_at`
   - rechecks capacity inside `BEGIN IMMEDIATE`
   - finds the smallest fitting table
   - creates a `Confirmed` booking
   - marks waitlist row as `allocated`
   - sends WhatsApp notification after commit

### 6.5 Staff seating and checkout flow

There are two main staff flows:

#### Reserved guest check-in

1. Staff checks in the guest
2. `db.update_booking_status(booking_id, "Arrived")`
3. Table status becomes `Occupied`
4. `seated_at` is stored if missing

#### Walk-in seating

1. Staff chooses a table and guest count
2. `staff.action()` or `ops.api_seat_guest()` runs
3. `db.atomic_quick_seat()` creates an `Arrived` booking in a transaction
4. Table becomes `Occupied`

#### Checkout

1. Staff completes the booking
2. `db.update_booking_status(booking_id, "Completed")`
3. Table becomes `Needs Cleaning`
4. `_schedule_table_release()` auto-releases it to `Vacant` after 5 minutes

## 7. Core Data Model

Main tables used by the current system:

### `users`

- staff/admin login accounts
- password hash
- recovery email
- OTP fields added by migrations

### `bookings`

- customer reservation rows
- one row per table allocation
- combo bookings share `combo_group`
- stores status, reminder flag, payment link, timestamps

### `booking_groups`

- stores total guest count for combo bookings

### `tables`

- physical table inventory
- capacity
- location
- live table status

### `time_slots`

- per-date slot availability
- `max_guests` capacity per slot

### `waitlist`

- overflow booking requests
- pending/allocated/seated workflow

### `customers`

- used for messageability checks and session tracking

### `conversations`

- persisted WhatsApp state and conversation data

## 8. Booking Status Logic

Canonical booking statuses are normalized in `utils.py`.

Important statuses:

- `Pending`
- `Confirmed`
- `Arrived`
- `Completed`
- `No-show`
- `cancelled`

Operational meaning:

- `Pending`: created but not yet fully confirmed
- `Confirmed`: active reservation
- `Arrived`: guest has checked in / seated
- `Completed`: service finished; table enters cleaning flow
- `No-show`: reservation missed after grace period
- `cancelled`: cancelled by admin/user flow

`utils.get_active_booking_statuses()` treats these as active for most live logic:

- `Pending`
- `Confirmed`
- `Arrived`

## 9. Slot and Capacity Logic

Main slot logic is in `db.py`.

### 9.1 Slot generation

- Schedule comes from `slot_config.json`
- Loaded by `db.load_slot_config()`
- Saved by `db.save_slot_config()`
- Generated by `db.auto_generate_slots()`

Default behavior:

- generates slots for today + upcoming days
- avoids duplicates using normalized slot comparison

### 9.2 Capacity checks

`db.check_slot_capacity()` ensures the total guests in a slot do not exceed `max_guests`.

### 9.3 Table assignment

Single-table path:

- `db.get_available_tables(date, slot_time, guests)`

Combo-table path:

- `db.get_combined_tables(date, slot_time, guests)`

This means the system protects both:

- overall slot capacity
- individual table conflicts

## 10. Payment Logic

Main payment logic is in `payment.py` and `bot.py`.

Flow:

1. Booking is inserted first as `Pending`
2. Razorpay payment link is created
3. Link ID is saved to the booking with `db.set_booking_payment_link()`
4. User replies `paid`
5. Bot polls Razorpay using `payment.check_payment_link_status()`
6. If paid:
   - booking becomes `Confirmed`
7. If payment setup fails or expires:
   - `db.delete_pending_booking()` removes the pending booking

This is important because the system does not leave abandoned unpaid pending bookings forever.

## 11. Reminder and No-Show Automation

### 11.1 Reminder job

`scheduler.check_and_send_reminders()`:

- checks today’s active bookings
- sends a WhatsApp reminder if slot start is within 10 minutes
- only sends once using `reminder_sent`

### 11.2 No-show job

`scheduler.check_and_auto_noshow()`:

- checks today’s `Pending` and `Confirmed` bookings
- waits until 20 minutes after slot start
- sends no-show WhatsApp notification first
- then marks booking `No-show`
- frees the table

## 12. Reporting and Dashboards

### Admin dashboard

`admin.dashboard()` and `admin.api_dashboard_data()` use:

- `db.get_dashboard_metrics()`
- `db.get_recent_bookings()`
- `db.get_bookings_by_slot_today()`
- `db.get_weekly_booking_trend()`

Main metrics include:

- total tables
- today’s bookings
- today’s guests
- available tables
- waitlist count
- revenue today

### Reports page

`admin.reports()` uses `db.get_report_data()` to compute:

- total bookings
- total cancelled
- cancellation rate
- total guests
- most-used tables
- peak slots
- daily breakdown

## 13. Key Code Map

This is the fastest way to explain where the main logic lives in the repository.

| Area | File | Main functions / logic |
|---|---|---|
| App startup | `app.py` | app creation, blueprint registration, seed DB, start scheduler |
| Authentication | `auth.py` | `login()`, `logout()`, `forgot_password()`, decorators |
| Admin dashboard | `admin.py` | `dashboard()`, `api_dashboard_data()` |
| Admin bookings | `admin.py` | `all_bookings()`, `booking_action()` |
| Slot management | `admin.py` + `db.py` | `manage_slots()`, `update_slot_schedule()`, `auto_generate_slots()` |
| Table CRUD | `admin.py` | `manage_tables()` |
| Staff live operations | `staff.py` | `dashboard()`, `api_live_tables()`, `action()`, `checkin()`, `booking_action()` |
| Floor APIs | `ops.py` | `api_seat_guest()`, `api_checkout()`, `api_waitlist_assign()`, `api_booking_update()` |
| WhatsApp bot | `bot.py` | `webhook()`, state handlers, payment confirmation flow |
| Database logic | `db.py` | capacity, booking creation, combo booking, waitlist, metrics, slot config |
| Payment integration | `payment.py` | `create_payment_link()`, `check_payment_link_status()` |
| Notifications | `notifier.py` | `send_whatsapp_message()` |
| Background automation | `scheduler.py` | reminders and no-show processing |
| Shared helpers | `utils.py` | timezone, slot parsing, status normalization |

## 14. Main Logic Functions You Should Mention in a Viva or Demo

If someone asks “where is the main logic?”, these are the best answers:

### Booking creation

- `db.create_booking()`
- `db.create_combo_booking()`

Why important:

- prevents duplicate bookings
- prevents double-booking the same table
- checks slot capacity
- supports combined tables

### Waitlist reallocation

- `db._auto_allocate_waitlist()`

Why important:

- rechecks availability inside a transaction
- allocates fairly by FIFO
- converts waitlist entries into confirmed bookings

### Booking status and table-state sync

- `db.update_booking_status()`

Why important:

- booking status and table status stay consistent
- handles:
  - `Arrived` -> table `Occupied`
  - `Completed` -> table `Needs Cleaning`
  - `cancelled` / `No-show` -> table `Vacant`
- triggers waitlist reallocation when needed

### WhatsApp conversation engine

- `bot.webhook()`
- `bot.send_state_prompt()`
- `STATE_HANDLERS`

Why important:

- this is the conversational interface
- state is persisted in DB, not only in memory
- supports reset/back/payment/waitlist/cancel flows

### Live floor operations

- `staff.api_live_tables()`
- `ops.api_seat_guest()`
- `db.atomic_quick_seat()`

Why important:

- powers the real-time staff UI
- handles walk-ins safely
- keeps table usage operationally correct

### Slot generation and schedule control

- `db.load_slot_config()`
- `db.save_slot_config()`
- `db.auto_generate_slots()`

Why important:

- admin can change business schedule without code edits
- the system keeps future slots populated automatically

## 15. Suggested Demo Order

If you want to explain the system clearly, use this order:

1. Login and role-based redirect
2. Admin dashboard metrics
3. Admin bookings page
4. Slot configuration and regeneration
5. Table management
6. Staff dashboard and live table API
7. Floor board and quick seating
8. Waitlist handling
9. WhatsApp booking flow
10. Payment confirmation
11. Reminder/no-show automation

## 16. Short Summary

The best one-line explanation is:

**CafeBot is a Flask + SQLite restaurant operations system where the browser handles admin/staff work, WhatsApp handles customer booking, `db.py` contains the main business logic, and APScheduler keeps reminders, no-shows, and slot generation running automatically.**
