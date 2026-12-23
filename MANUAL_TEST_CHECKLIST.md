# Manual test checklist

Run these checks by hand after setup, and again after any change to detection, signal control, challans or
email. Each item says what to do and what you should see. Tick the box when it passes.

Before you start:

- [ ] Requirements installed (`venv/bin/pip install -r requirements.txt`). Python 3.13.
- [ ] `.env` created from `.env.example`, with your own `SECRET_KEY`.
- [ ] `python manage.py migrate` runs without errors.
- [ ] `python manage.py check` reports no issues.
- [ ] `python manage.py test` runs. Only the tests that need `ultralytics` (or trained weights) may error.

## 1. Accounts

- [ ] **Sign up as a user.** Open `/accounts/signup/`, create a user with an email address. You are signed in
      (or sent to login). The header shows your username and a Log out button.
- [ ] **Log in and out.** Log out with the Log out button. Log in again at `/accounts/login/`. You return to the dashboard.
- [ ] **Add a vehicle.** Open `/accounts/vehicles/add/` and register a plate such as `MH31AB1234`. It saves
      without error. Registering the same plate again is refused.
- [ ] **Admin access.** Log in as an admin (created in the README setup). The header shows the **Admin** badge
      and the **Review queue** link. A normal user does not see them.
- [ ] **Non-admin is refused.** As a normal user, open `/detection/upload/`, `/anpr/review/` and
      `/signal/live-intersection/`. Each one must refuse access or redirect to login.

## 2. Dashboard

- [ ] **Counts are real.** On `/` (as admin), the cards show total, paid, pending, overdue and revenue. With no
      challans, all show 0. After creating a challan, total and pending go up by 1.
- [ ] **Revenue** only grows when a challan is marked paid.

## 3. Manual challan and PDF

- [ ] **Create a challan.** `/challan/report/`: choose a registered vehicle and a violation. A success message
      appears. The message says whether the email was sent.
- [ ] **PDF.** In `/challan/all/`, the challan's PDF link downloads a PDF that shows the plate, the fine and
      the pay-by date.
- [ ] **Mark as paid.** Mark the challan paid (manual, no payment gateway). It moves from pending to paid, and
      revenue increases by its fine.
- [ ] **Overdue filter.** Set a challan's due date to the past in the Django admin (`/admin/`). Open
      `/challan/all/`. It shows as overdue, and the overdue count increases.

## 4. Email

- [ ] **Console mode (default with DEBUG=True).** Create a challan. The terminal prints the email with the
      subject `E-Challan Issued - <plate>`, a "Pay by" date and the PDF attachment.
- [ ] **SMTP mode.** Set the `EMAIL_*` values in `.env` (Gmail app password). Create a challan. The owner receives
      the email with the PDF. Remember to restart the server after changing `.env`.
- [ ] **SMTP failure.** Set a wrong `EMAIL_HOST_PASSWORD`. Create a challan. The challan is still saved, the page
      shows a warning, and the server log records the failure. No error page appears.

## 5. Daily reminders

- [ ] **Dry run.** `python manage.py send_challan_reminders --dry-run`. It prints the owners and "would send"
      counts. No email is sent and no `ReminderLog` row is created.
- [ ] **Send once.** `python manage.py send_challan_reminders`. Each owner with an unpaid challan receives one email
      listing all of their unpaid challans. Paid challans are not listed.
- [ ] **Run twice the same day.** Run the command again. It reports "already reminded today" and sends nothing.
- [ ] **Next day.** Run it with tomorrow's date (see the tests for the `today` argument, or wait a day). Owners are
      emailed again.
- [ ] **Owner without an email** is skipped and counted as "no email address".

## 6. Models and detection

- [ ] **Model status.** `python manage.py check_models` lists each model with its path and whether it is found.
      Missing models show the "not installed" note and the path to put the file at.
- [ ] **Upload a photo with no violation.** `/detection/upload/` with a street photo shows no violation cards and
      no error.
- [ ] **Upload a photo with a helmet violation** (after `models/helmet.pt` is installed). A violation card appears.
      Without the helmet model, the page warns that helmet violations were NOT checked.
- [ ] **Triple riding.** A photo with three riders on one motorcycle gives a "3 riders detected" card. A photo
      with two riders gives no card. If `models/triple.pt` is installed, a triple also needs its confirmation.
- [ ] **Automatic challan.** With `models/plate.pt` installed and a clear plate that is registered, the page says the
      challan was issued automatically and the owner was emailed. The challan appears in `/challan/all/`.
- [ ] **Review queue.** A plate that reads only roughly (or with no plate detector) appears in `/anpr/review/`.
      Approve it with the correct plate. A challan is created and the email is sent. Reject another one: nothing
      is fined.
- [ ] **Duplicate.** Upload the same clip twice within 10 minutes. The second run reports a repeat skipped and
      creates no second challan.

## 7. Signal control

- [ ] **Live 4-lane page.** `/signal/live-intersection/`: the four lane tiles show, each with a traffic light.
- [ ] **Rotation order.** Start the controller. Green passes North, East, South, West, then North again, whatever the
      traffic. Amber lasts 3 seconds after each green.
- [ ] **Green times.** An empty lane gets 5 seconds, a normal lane 15 seconds, and the most crowded lane (5+
      vehicles) 30 seconds, on its own turn.
- [ ] **Emergency.** An ambulance or fire truck in a lane gives that lane 30 seconds. After two emergency turns in a
      row, the rotation resumes.
- [ ] **Boxes on all lanes.** Upload a clip to each lane. Every lane shows boxes and track IDs, not just one.
      Boxes stay on screen until the next sample arrives.
- [ ] **Live-count demo.** `/signal/live-count-demo/` with one clip: an annotated video plays, and the vehicle counts
      and recent detections are shown.

## 8. Security and deployment

- [ ] **Secrets.** `.env` is not inside any zip or repository you share. `.env.example` contains placeholders only.
- [ ] **Rotated.** Any key or password that was ever in a shared `.env` has been changed.
- [ ] **Admin signup.** `/accounts/signup/admin/` has been restricted (invite code or removed) before real use.
- [ ] **Production.** With `DEBUG=False`, `ALLOWED_HOSTS` is set, `collectstatic` has run, and the pages still load with
      CSS and JavaScript.

## 9. Optional: PostgreSQL

- [ ] Set `DB_ENGINE=postgres` and the `DB_*` values in `.env`. Run `python manage.py migrate`. The pages work as above.
