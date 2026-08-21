# CafeBot - Project Report
**Date:** April 10, 2026

---

## Executive Summary

**CafeBot** is a full-stack restaurant/cafe booking and operations management system built with Python and Flask. It provides a complete solution for managing customer reservations, table allocations, staff operations, and customer communications via WhatsApp. The system features automated scheduling, payment processing, and real-time operational dashboards.

---

## 1. Project Overview

### Purpose
CafeBot enables cafes and restaurants to:
- Accept and manage customer bookings via web interface and WhatsApp
- Manage table allocations and floor operations
- Send automated reminders and notifications
- Process payments online
- Track customer information and booking history
- Provide staff dashboards for real-time operations

### Key Use Cases
1. **Customers**: Browse available time slots, make reservations, receive reminders
2. **Staff**: Manage table assignments, handle check-ins, track no-shows
3. **Admins**: Configure slots, manage staff, view analytics and reports
4. **Automated Systems**: Send reminders, auto-release no-show tables, generate slots

---

## 2. Technology Stack

### Backend & Framework
- **Python 3.x** with **Flask** web framework
- **SQLite** database for data persistence
- **Gunicorn** for production deployment

### External Integrations
- **Twilio WhatsApp API** - Customer messaging and notifications
- **Razorpay** - Payment processing with payment links
- **APScheduler** - Background job scheduling

### Frontend
- **Jinja2** templates - Server-side rendering
- **Tailwind CSS** - Responsive styling
- **Alpine.js** - Lightweight interactivity
- **Fetch API** - AJAX-based dynamic updates

### DevOps & Utilities
- **pytz** - Timezone management
- **werkzeug** - Security utilities (password hashing)
- **python-dotenv** - Environment configuration
- **nixpacks** - Container packaging
- **Procfile** - Heroku deployment configuration

---

## 3. Core Features

### 3.1 Booking Management
- **Multi-channel booking**: Web interface + WhatsApp chatbot via Twilio
- **Time slot management**: Configurable slots with automated generation (7 days ahead)
- **Capacity tracking**: Per-slot maximum guest capacity
- **Booking statuses**: Pending, Confirmed, Arrived, No-Show, Cancelled, Soft-Cancelled
- **Waitlist support**: Handle overflow demand
- **Group bookings**: Support for multiple guests

### 3.2 Table Operations
- **Floor management**: Physical table tracking with status (Vacant, Occupied, Needs Cleaning)
- **Smart allocation**: Auto-allocation or manual assignment
- **Guest seating**: Timestamp tracking for seated customers
- **Table release**: Automatic cleanup scheduling with grace periods

### 3.3 Automation & Scheduling
- **Booking reminders**: WhatsApp notifications 10 minutes before slot time
- **No-show auto-release**: Automatic table reclamation after grace period
- **Slot auto-generation**: Continuous 7-day rolling schedule maintenance
- **All jobs run every 60 seconds** (reminders/no-show) or **every 30 minutes** (slot generation)

### 3.4 Communications
- **WhatsApp integration**: Customers interact via WhatsApp chatbot
- **Twilio webhooks**: Handle incoming WhatsApp messages
- **Customer notifications**: Reminders, confirmations, cancellations
- **State machine**: Multi-turn conversation flow for complex interactions

### 3.5 Payments
- **Online payments**: Razorpay integration for secure transactions
- **Payment tracking**: Link bookings to payment status
- **Payment links**: Generate shareable payment URLs for customers
- **Payment history**: Track transaction attempts and completions

### 3.6 User & Access Management
- **Role-based access**: Admin, Staff roles with different permissions
- **Authentication**: Secure login with password hashing (werkzeug)
- **Session management**: Flask sessions with appropriate cookie settings
- **Admin-only features**: Staff management, slot configuration, system settings
- **Staff-only features**: Table operations, check-ins, floor management

---

## 4. System Architecture

### 4.1 High-Level Architecture Flow
```
┌─────────────────────────────────────┐
│    External Interfaces              │
├──────────────┬──────────┬───────────┤
│ Admin Panel  │ WhatsApp │ Payment   │
│ (Browser)    │ Chatbot  │ Gateway   │
└──────────────┼──────────┼───────────┘
               │          │
        ┌──────┴──────────┴─────────┐
        │                           │
        ▼                           ▼
    ┌────────────────────────────────────────┐
    │     Flask Application (app.py)         │
    │  ├─ auth.py      (Authentication)      │
    │  ├─ admin.py     (Admin Panel)         │
    │  ├─ staff.py     (Staff Dashboard)     │
    │  ├─ ops.py       (Operations)          │
    │  ├─ bot.py       (WhatsApp Chatbot)    │
    │  └─ payment.py   (Payment Handling)    │
    └────────────────────────────────────────┘
               │
               ▼
    ┌────────────────────────────────────────┐
    │    Database Layer (db.py)              │
    │  • Query building & execution          │
    │  • Connection pooling                  │
    │  • Schema management                   │
    └────────────────────────────────────────┘
               │
               ▼
    ┌────────────────────────────────────────┐
    │     SQLite Database (cafebot.db)       │
    │  ├─ bookings       (Reservations)      │
    │  ├─ tables         (Floor Layout)      │
    │  ├─ users          (Staff/Admin)       │
    │  ├─ customers      (Guest Info)        │
    │  ├─ payments       (Transactions)      │
    │  └─ time_slots     (Availability)      │
    └────────────────────────────────────────┘
         │        │             │
         ▼        ▼             ▼
    scheduler   notifier      utils
    (APScheduler) (Twilio)   (Timezone,
                             Parsing)
```

### 4.2 Request Flow Examples

**Web Booking Request:**
1. Customer fills form on `/bookings` page
2. Flask route receives HTML form POST
3. Calls `db.create_booking()` 
4. Booking stored in SQLite
5. Page redirects to confirmation
6. Background scheduler sends WhatsApp reminder at slot time

**WhatsApp Booking Request:**
1. Customer sends message to Twilio WhatsApp number
2. Twilio sends webhook POST to `/webhook`
3. `bot.py` processes message through state machine
4. Queries available slots via `db.get_available_slots()`
5. Stores booking and updates session state
6. Sends WhatsApp reply to customer
7. Scheduler handles reminders and no-shows

---

## 5. Database Schema

### Key Tables (Inferred from Migrations)

| Table | Purpose | Key Fields |
|-------|---------|-----------|
| **bookings** | Customer reservations | id, customer_id, slot_id, table_number, status, reminder_sent, seated_at, created_at, updated_at |
| **customers** | Guest information | id, name, phone, email |
| **users** | Admin/Staff accounts | id, username, password_hash, role |
| **tables** | Physical seating | table_number, capacity, status (Vacant/Occupied/Cleaning) |
| **time_slots** | Available booking times | id, slot_label, start_time, end_time, capacity, available |
| **waitlist** | Overflow bookings | id, customer_id, slot_id, status, created_at |
| **payments** | Payment records | id, booking_id, amount, status, razorpay_id |
| **conversations** | WhatsApp chat history | id, customer_id, message, direction (in/out), created_at |

### Schema Evolution
The project has undergone **10 migration versions**, indicating significant feature expansion:
- v1: Initial schema
- v2: Core tables
- v3: Role-based access
- v4: Customer data model
- v5: Schema normalization
- v6: Conversation tracking
- v7: Booking groups
- v8: Auto-allocation flag
- v9: Payment processing
- v10: Seated timestamp tracking

---

## 6. Core Modules

### 6.1 `app.py` - Main Application
- **Purpose**: Flask app initialization and routing setup
- **Responsibilities**:
  - Loads environment variables
  - Registers blueprints (auth, admin, bot, staff, ops)
  - Configures session and security settings
  - Initializes background scheduler for:
    - Booking reminders (every 60 seconds)
    - No-show auto-release (every 60 seconds)
    - Slot auto-generation (every 30 minutes)

### 6.2 `auth.py` - Authentication & Authorization
- **Purpose**: User login, role-based access control
- **Features**:
  - Login/logout routes
  - Password hashing with werkzeug
  - Decorators: `@login_required`, `@admin_required`, `@staff_required`
  - Session management
  - Role enforcement

### 6.3 `admin.py` - Admin Dashboard
- **Purpose**: Admin control panel
- **Features**:
  - Staff management (create, edit, delete users)
  - Slot configuration (create, modify, delete time slots)
  - View booking analytics and reports
  - System settings and configuration
  - API endpoints for real-time dashboard data

### 6.4 `staff.py` - Staff Dashboard
- **Purpose**: Day-to-day operations interface
- **Features**:
  - Live table status tracking
  - Check-in management (mark guest as arrived)
  - Table assignments and transitions
  - View pending bookings
  - Handle walk-ins and table cleanup

### 6.5 `ops.py` - Operations Routes
- **Purpose**: Additional operational features
- **Features**:
  - Detailed booking management
  - Floor management operations
  - Waitlist handling
  - Booking status updates

### 6.6 `bot.py` - WhatsApp Chatbot
- **Purpose**: Handle Twilio WhatsApp webhook and customer interactions
- **Features**:
  - Parse incoming WhatsApp messages
  - State machine for multi-turn conversations
  - Show available slots
  - Create/confirm bookings
  - Handle cancellations
  - Send booking confirmations

### 6.7 `db.py` - Database Layer
- **Purpose**: All SQLite database operations
- **Responsibilities**:
  - Connection management with thread-safe pooling
  - PRAGMA table_info for dynamic schema inspection
  - CRUD operations for all entities
  - Complex queries (slot availability, active bookings, etc.)
  - Transaction management
  - Schema auto-migration at runtime
  - Table release scheduling with threading timers

**Key Functions**:
- `get_db_connection()` - Thread-safe connection with row factory
- `auto_generate_slots()` - Create slots for next 7 days
- `get_available_slots()` - Query available times
- `create_booking()` - Insert new reservation
- `get_active_bookings()` - Query pending/confirmed bookings
- `force_release_table()` - Manual table cleanup

### 6.8 `scheduler.py` - Background Jobs
- **Purpose**: Automated recurring tasks
- **Jobs**:
  - `check_and_send_reminders()` - WhatsApp reminders 10 min before slot
  - `check_and_auto_noshow()` - Auto-release tables after grace period
  - Integrated with APScheduler

### 6.9 `notifier.py` - Messaging
- **Purpose**: Twilio WhatsApp notifications
- **Features**:
  - Send WhatsApp messages to customers
  - Reminders, confirmations, cancellations
  - Error handling and retry logic

### 6.10 `payment.py` - Payment Processing
- **Purpose**: Razorpay integration
- **Features**:
  - Generate payment links
  - Track payment status
  - Webhook handling for payment updates
  - Secure token exchange

### 6.11 `utils.py` - Utilities
- **Purpose**: Shared helper functions
- **Features**:
  - Timezone handling with `CAFE_TIMEZONE` (configurable)
  - Time parsing and normalization
  - Booking status helpers
  - Slot label parsing and validation
  - Date/time arithmetic

### 6.12 `diagnostic.py` - Debugging
- **Purpose**: Development and troubleshooting
- **Features**:
  - Database inspection tools
  - Log analysis
  - State verification

---

## 7. Deployment & Configuration

### Environment Variables
```
SECRET_KEY         - Flask session signing key
CAFE_TIMEZONE      - Local timezone (e.g. Asia/Kolkata)
TWILIO_ACCOUNT_SID - Twilio authentication
TWILIO_AUTH_TOKEN  - Twilio authentication
TWILIO_WHATSAPP_NUMBER - WhatsApp Business Number
RAZORPAY_KEY_ID    - Razorpay public key
RAZORPAY_KEY_SECRET - Razorpay secret key
DATABASE_URL       - SQLite path (optional)
```

### Production Deployment
- **Server**: Gunicorn with 2 workers
- **Port**: 5000 (configurable to $PORT for Heroku)
- **Timeout**: 120 seconds
- **Container**: nixpacks for standardized builds
- **Format**: Procfile for Heroku deployments

### Local Development
```bash
python app.py
# Runs on http://127.0.0.1:5000
# Webhook endpoint: http://127.0.0.1:5000/webhook
# Login panel: http://127.0.0.1:5000/login
```

---

## 8. Advanced Features

### 8.1 Timezone Management
- **Implementation**: `pytz` library with configurable `CAFE_TIMEZONE`
- **Guarantee**: All timestamps, slot times, and scheduler jobs operate in local cafe time
- **Benefits**: Works correctly regardless of server hosting location
- **Details**: 
  - Absolute time truth: UTC first, then cast to local timezone
  - Format parsing handles varied inputs (WhatsApp, manual entry)
  - Time mapping for slot boundary matching

### 8.2 Live Updates
- **Polling endpoints**: 15-second refresh rates for dynamic pages
  - `/admin/api/dashboard_data` - Real-time booking stats
  - `/staff/api/live_tables` - Table status updates
  - `/admin/slots/api/stats` - Slot availability
- **Technology**: Fetch API + Alpine.js

### 8.3 Slot Auto-Generation Logic
- **Configuration**: `slot_config.json`
  - `schedule`: Array of time slots (e.g., "10:00 AM - 11:00 AM")
  - `capacity`: Max guests per slot (default: 30)
  - `days_ahead`: How many days to pre-generate (default: 7)
- **Process**:
  - Runs every 30 minutes via background scheduler
  - Queries existing slots to avoid duplicates
  - Uses datetime arithmetic to identify missing days
  - Injects slots only for cafe's opening times

### 8.4 No-Show Grace Period
- **Workflow**:
  1. Customer's booking slot start time arrives
  2. System adds fixed grace minutes (configurable)
  3. If current time exceeds grace boundary → transitions to "No-Show"
  4. Associated table returned to "Vacant" status
  5. Floor operations can now seat walk-in customers
- **Automation**: Runs every 60 seconds; fully automatic

### 8.5 Thread-Safe Operations
- **Table Release Scheduling**: Uses threading Timers with Lock protection
- **Concurrent Access**: Database connections timeout-protected (20s)
- **Global State**: `_PENDING_TABLE_RELEASES_LOCK` prevents race conditions

---

## 9. Frontend & User Interfaces

### 9.1 Admin Panel
- **Routes**: `/admin/*`
- **Features**:
  - Dashboard with real-time booking metrics
  - Staff management (add/edit/delete users)
  - Slot management (configure availability)
  - Booking management interface
  - System settings
  - Reports and analytics
  - Protected by `@admin_required`

### 9.2 Staff Dashboard
- **Routes**: `/staff/*`
- **Features**:
  - Live table status board
  - Pending bookings queue
  - Check-in management
  - Floor operations
  - Protected by `@staff_required`

### 9.3 Customer Web Interface
- **Routes**: `/bookings`, `/bookings/confirm`, etc.
- **Features**:
  - Browse available slots
  - Make reservations
  - View booking history
  - Manage cancellations

### 9.4 WhatsApp Interface
- **Endpoint**: `/webhook` (Twilio POST)
- **Features**:
  - Natural conversation flow
  - Inline slot selection
  - Booking confirmation
  - Payment link delivery

---

## 10. Development Artifacts

### Initialization & Seeding
- **`init_db.py`** - Create fresh database schema
- **`seed_demo_data.py`** - Populate test data

### Database Migrations
- Total of **10 migration files** showing evolution:
  - `migrate_v2.py` through `migrate_v10_seated_at.py`
  - Tracks schema changes as features were added
- **Runtime migrations**: `db.py` auto-applies schema changes on connection

### Utility Scripts
- **`update_db_script.py`** - Database maintenance
- **`update_admin_script.py`** - Admin configuration
- **`update_tables_route.py`** - Table management tools

### Documentation
- **`TIMING_LOGIC_README.md`** - Detailed scheduling/timing architecture
- **`zinga.md`** - Technical demo guide for instructors
- **`zinkaChika.md`** - Additional documentation
- **`TIMING_LOGIC_README.md`** - Automation workflow details

---

## 11. Session Management & Security

### Configuration
- **Secret Key**: Environment variable (must change in production)
- **Cookie Settings**:
  - `SESSION_COOKIE_SAMESITE = 'Lax'` - CSRF protection
  - Larger cookie limit for multi-step booking flow
  - Flask default secure handling

### Password Security
- **Algorithm**: werkzeug password hashing (PBKDF2)
- **Storage**: Hash-only (password never stored plaintext)
- **Verification**: `check_password_hash()` for login

---

## 12. Key Metrics & Capabilities

| Metric | Value |
|--------|-------|
| **Database** | SQLite (file-based, no server needed) |
| **Concurrency** | Gunicorn 2 workers |
| **Background jobs** | 3 jobs (reminders, no-show, slot-gen) |
| **Job frequency** | 60s (reminders/no-show), 30m (slots) |
| **Timezone support** | Full timezone-aware operations |
| **Slot lookahead** | 7 days auto-generated |
| **Slot capacity** | Configurable (default 30) |
| **Reminder window** | 10 minutes before slot start |
| **No-show grace** | Configurable (typically 15-30 min) |
| **Messaging provider** | Twilio WhatsApp |
| **Payment provider** | Razorpay |
| **Frontend rendering** | Server-side Jinja2 + interactive Alpine.js |
| **API polling** | 15-second refresh for live data |

---

## 13. Project Status & Maturity

### Indicators of Maturity
✅ Multiple revision cycles (10 migrations)  
✅ Comprehensive feature set  
✅ Production-ready deployment (Gunicorn, Procfile)  
✅ Multiple integrations (Twilio, Razorpay)  
✅ Role-based access control  
✅ Automated background systems  
✅ Documentation and demo guides  

### Areas for Potential Enhancement
- API rate limiting (WhatsApp, Razorpay)
- Enhanced error logging and monitoring
- Database backup automation
- Multi-location support
- Advanced analytics and reporting
- Mobile app companion
- Slot pricing/dynamic pricing
- Guest dietary preferences
- QR-based check-in
- SMS fallback notifications

---

## 14. Developer Quick Reference

### Running Application
```bash
# Install dependencies
pip install -r requirements.txt

# Create .env with required variables
# Configure CAFE_TIMEZONE, TWILIO_*, RAZORPAY_* keys

# Initialize database (first time only)
python init_db.py

# Start application
python app.py
```

### Key Endpoints
| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/login` | GET/POST | User authentication |
| `/admin/*` | GET/POST | Admin dashboard |
| `/staff/*` | GET/POST | Staff operations |
| `/webhook` | POST | Twilio WhatsApp |
| `/bookings` | GET/POST | Customer booking |
| `/api/*` | GET | Real-time data (JSON) |

### Adding New Features
1. Create route in appropriate blueprint (admin.py/staff.py/ops.py)
2. Add database functions in db.py
3. Create Jinja2 template in templates/
4. Use fetch() for AJAX, or HTML forms for traditional POST
5. Run migrations if schema changes needed

### Testing Checklist
- [ ] Local Flask server starts without errors
- [ ] Login with test admin credentials
- [ ] Create booking via web form
- [ ] Send WhatsApp message to +1 (Twilio sandbox)
- [ ] Verify reminder sent at correct time
- [ ] Test no-show auto-release
- [ ] Verify slot auto-generation runs
- [ ] Test payment flow with Razorpay sandbox

---

## 15. Conclusion

**CafeBot** is a mature, feature-rich restaurant management platform combining web and WhatsApp interfaces with sophisticated automation. The architecture successfully balances simplicity (SQLite, single-file database) with functionality (payments, messaging, real-time updates). The codebase shows evidence of iterative development with thoughtful design decisions around timezone handling, thread safety, and role-based access control.

The project is production-ready and actively maintained, with clear separation of concerns across modules and comprehensive background automation that requires minimal human intervention.

---

**Report Generated:** April 10, 2026  
**Project:** CafeBot - Restaurant Booking & Operations System  
**Repository:** Sanikarasal/cafebot
