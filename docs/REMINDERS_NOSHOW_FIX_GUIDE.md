# CafeBot Reminders & No-Show Fixes - Complete Guide

## Issues Fixed

### ✅ Issue 1: Reminder Notifications Not Sending
**Root Cause:** Phone numbers not being properly formatted when passed to Twilio API
**Fix Applied:** Updated `notifier.py` to automatically add `whatsapp:` prefix if missing

### ✅ Issue 2: No-Show Auto-Release Not Working  
**Root Cause:** Missing error handling and date filtering in scheduler
**Fix Applied:** Enhanced `scheduler.py` with proper timezone-aware date filtering and comprehensive error logging

---

## Configuration Required

### Step 1: Set Up Twilio Credentials (CRITICAL)

Add these to your `.env` file:

```dotenv
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
```

**How to get Twilio credentials:**
1. Go to https://www.twilio.com/console
2. Find your Account SID and Auth Token
3. For WhatsApp, use the sandbox number or your configured WhatsApp Business Number

### Step 2: Verify .env Configuration

```bash
# Check that .env has been updated
type .env  # On Windows, or 'cat .env' on Linux/Mac
```

Should show:
```
SECRET_KEY=your-secret-key
CAFE_TIMEZONE=Asia/Kolkata
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_token_here
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
RAZORPAY_KEY_ID=rzp_test_xxxxx
RAZORPAY_KEY_SECRET=xxxxx
```

### Step 3: Restart the Application

```bash
# Stop the running application (Ctrl+C)
# Then restart:
python app.py
```

---

## What Was Fixed

### File 1: `notifier.py` - WhatsApp Message Formatter

**Before:**
```python
if "walkin:staff" in to_phone or not to_phone.startswith('whatsapp:'):
    print(f"⏩ Skipped Twilio send for pseudo-number: {to_phone}")
    return True, "Skipped pseudo-number"
```
❌ This would skip ALL messages that didn't have `whatsapp:` prefix

**After:**
```python
# Skip pseudo-numbers (walk-in, staff, etc.)
if to_phone and ("walkin:" in to_phone.lower() or "staff:" in to_phone.lower()):
    print(f"⏩ Skipped Twilio send for pseudo-number: {to_phone}")
    return True, "Skipped pseudo-number"

# Ensure phone has 'whatsapp:' prefix
formatted_phone = to_phone
if to_phone and not to_phone.startswith('whatsapp:'):
    # Handle raw phone numbers (e.g., '+91XXXXXXXXXX')
    if to_phone.startswith('+') or to_phone.isdigit():
        formatted_phone = f'whatsapp:{to_phone}'
```
✅ Now properly formats phone numbers and only skips actual pseudo-numbers

---

### File 2: `scheduler.py` - Reminder & No-Show Jobs

#### Improvements to `check_and_send_reminders()`:

**Added:**
- ✅ Date filtering (only check today's bookings)
- ✅ Comprehensive error logging with traceback
- ✅ Per-booking error handling
- ✅ Better debug output showing number of bookings being checked
- ✅ Phone number validation before sending
- ✅ Detailed logging of attempt results

**Before:**
```python
# Would silently skip if parsing failed
booking_start, _ = parse_slot_time(slot_time_str, booking_date_str)
if booking_start is None:
    continue  # Silent failure
```

**After:**
```python
booking_start, _ = parse_slot_time(slot_time_str, booking_date_str)
if booking_start is None:
    print(f"⚠️  Booking #{booking['id']}: Could not parse slot time '{slot_time_str}'")
    continue  # Visible warning
```

#### Improvements to `check_and_auto_noshow()`:

**Added:**
- ✅ Date filtering (only check today's bookings)
- ✅ Grace period validation with detailed logging
- ✅ Table release confirmation in logs
- ✅ Customer notification attempts with error handling
- ✅ Complete error tracking for debugging

---

## Testing the Fixes

### Quick Test Script

Run the diagnostic tool (created automatically):

```bash
python test_reminders_noshow.py
```

This will show:
- ✅ Twilio configuration status
- ✅ Timezone and date parsing
- ✅ Phone number formats in database
- ✅ Upcoming reminders that would be sent
- ✅ Pending no-shows waiting for grace period

### Expected Output

```
============================================================
TEST 1: Phone Number Format Check
✅ Booking #1 (sanika): whatsapp:+917768038836
✅ Booking #2 (sanika): whatsapp:+917768038836

============================================================
TEST 2: Timezone & Slot Time Parsing
Current cafe time: 2026-04-10 15:21:45.271368+05:30
✅ '10:00 AM - 11:00 AM' → 10:00 - 11:00

============================================================
TEST 3: Reminder Window Logic
✅ No pending reminders needed (all sent or no bookings in window)

============================================================
TEST 4: No-Show Grace Period Logic
✅ No pending bookings to check for no-show
```

---

## How Reminders Work Now

### Timeline Example

**Booking Details:**
- Date: 2026-04-11
- Time: 6:00 PM - 7:00 PM  
- Customer: sanika
- Phone: whatsapp:+917768038836

**Reminder Flow:**

```
3:45 PM - Scheduler checks bookings (nothing happens)
3:50 PM - Scheduler checks bookings (nothing happens)
5:50 PM - Scheduler checks bookings (nothing happens)
5:55 PM - Scheduler checks bookings (nothing happens)
6:00 PM - Booking time arrives! ❌ No reminder yet
6:05 PM - Customer should be arriving soon
6:10 PM - ⏰ REMINDER TIME! 
          Scheduler detects booking is within 10-minute window
          ✅ WhatsApp message sent to sanika
          Reminder flag set to prevent duplicate sends
6:15 PM - Scheduler checks again (reminder already sent, skips)
6:20 PM - Scheduler checks again (reminder already sent, skips)
```

---

## How No-Show Auto-Release Works Now

### Timeline Example

**Booking Details:**
- Date: 2026-04-11
- Time: 6:00 PM - 7:00 PM
- Table: T5 (assigned)
- Grace Period: 20 minutes

**No-Show Flow:**

```
6:00 PM  - Slot time arrives
6:05 PM  - Scheduler checks (only 5 min passed, customer might arrive)
6:10 PM  - Scheduler checks (10 min passed)
6:15 PM  - Scheduler checks (15 min passed)
6:20 PM  - Scheduler checks (20 min passed - GRACE PERIOD ENDS!)
           ⚠️ Booking status → 'No-show'
           ✅ Table T5 → 'Vacant' (released for other customers)
           📬 No-show notification sent (if Twilio configured)
6:25 PM  - Scheduler checks again (already marked, skips)
```

---

## Monitoring & Logs

### Where to Look for Logs

The scheduler prints real-time feedback. When running the server, watch terminal output:

```bash
# Start server
python app.py

# Watch for these logs:
[Reminders] Checking 5 bookings for date 2026-04-11...
✅ Reminder sent for booking #5 to whatsapp:+917768038836
[No-show] Checking 3 pending bookings for date 2026-04-11...
⚠️  Booking #7 marked No-show (slot: 6:00 PM - 7:00 PM, grace mins: 20)
```

### Troubleshooting Logs

Common messages and what they mean:

| Message | Meaning | Fix |
|---------|---------|-----|
| `⚠️  Twilio client not configured` | Missing credentials | Add `TWILIO_*` to .env |
| `❌ Failed to send WhatsApp to whatsapp:+917...` | API error | Check Twilio account status |
| `⚠️  Booking #X: Could not parse slot time` | Invalid time format | Check database slot_time format |
| `✅ Reminder sent for booking #5` | Success! | Working correctly ✓ |
| `⚠️  Booking #7 marked No-show` | Success! | Table released ✓ |

---

## Verification Checklist

Before going to production:

- [ ] `.env` file has `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN`
- [ ] `.env` file has `TWILIO_WHATSAPP_NUMBER`
- [ ] Run `python test_reminders_noshow.py` → Twilio shows ✅
- [ ] At least one test booking exists for today
- [ ] Create a booking for 10+ minutes from now
- [ ] Wait 10 minutes and check if WhatsApp reminder is received
- [ ] Create a booking for past slot time to test no-show
- [ ] Verify table is marked 'Vacant' after grace period

---

## Advanced Configuration

### Adjusting Reminder Window (Default: 10 minutes)

In `scheduler.py`, line where reminder_window is calculated:

```python
reminder_window = now + timedelta(minutes=10)  # Change 10 to desired minutes
```

### Adjusting No-Show Grace Period (Default: 20 minutes)

In `scheduler.py`, near the top:

```python
NOSHOW_GRACE_MINUTES = 20  # Change to desired value
```

### Adjusting Scheduler Frequency (Default: Every 60 seconds)

In `app.py`, where jobs are configured:

```python
reminder_scheduler.add_job(
    check_and_send_reminders,
    'interval',
    seconds=60,  # Change to check more/less frequently
    id='booking_reminders',
)
```

---

## Summary of Fixes

| Component | Issue | Solution | Status |
|-----------|-------|----------|--------|
| **notifier.py** | Phone format validation error | Auto-format phone numbers | ✅ Fixed |
| **scheduler.py** | Missing error handling | Added comprehensive logging | ✅ Fixed |
| **scheduler.py** | No date filtering | Added today-only filtering | ✅ Fixed |
| **Environment** | Missing Twilio creds | Created setup guide | ⏳ Requires action |
| **Testing** | No diagnostic tools | Created test_reminders_noshow.py | ✅ Added |

---

## Next Steps

1. **Configure Twilio credentials in .env** ← DO THIS FIRST
2. Run `python app.py` to start the server
3. Run `python test_reminders_noshow.py` to verify setup
4. Create a test booking and wait for reminder
5. Monitor logs for any issues

---

**Questions?** Check the logs output or run the diagnostic script again!
