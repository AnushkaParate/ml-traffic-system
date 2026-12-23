# Machine-learning Traffic Management System

A Django web app for traffic enforcement and signal control. It uses YOLOv8 (vehicle, helmet, number-plate,
emergency-vehicle and three-wheeler models), OpenCV and EasyOCR to find violations in uploaded photos and
videos, and raises e-challans. Challan emails and a daily reminder go to vehicle owners.

## What it does

- **Violation detection.** No helmet, and triple riding (3+ people on one motorcycle), from photos and recorded clips.
- **Number-plate reading.** A plate detector crops each plate, EasyOCR reads it, and the text is fuzzy-matched to registered vehicles.
- **Automatic challans** when the plate match is confident (see "Automatic challans and the review queue").
- **Review queue** for low-confidence cases. An admin confirms or rejects them.
- **E-challans** with a PDF copy emailed to the owner, due dates, and an overdue status.
- **Daily reminders** that email each owner their unpaid challans (at most one email per owner per day).
- **Signal control.** A 4-lane fixed rotation (North, East, South, West). Green time depends on traffic density.
  An ambulance or fire truck gets priority.
- **Dashboard** with real counts: total, paid, pending, overdue, and revenue collected.

**Not included:**
- A payment gateway. "Mark as paid" is a manual admin action.
- A live camera feed (RTSP or webcam). Video is processed from recorded files.

## Requirements

- Python 3.13 (the pinned packages were tested on Python 3.13.16).
- Windows or Linux. macOS should work, but it was not tested.
- A GPU is optional and only speeds up training. Detection runs on a CPU, slowly.
- SQLite works out of the box. PostgreSQL is optional.

## Setup

Run these commands from the project folder (the one that contains `manage.py`).

1. Create a virtual environment and install the packages:

       python -m venv venv
       venv/bin/pip install -r requirements.txt          # Windows: venv\Scripts\pip install -r requirements.txt

   `ultralytics` installs PyTorch. On a GPU machine, install the matching PyTorch build first (see the
   comments in `requirements.txt`).

2. Create your settings file:

       cp .env.example .env                              # Windows: copy .env.example .env

   Open `.env` and set `SECRET_KEY` to a long random string. Never commit `.env`. It is in `.gitignore`.

3. Create the database tables:

       python manage.py migrate

4. Create an admin account. Either:
   - open `/accounts/signup/admin/` in the browser (see the security warning below), or
   - run `python manage.py createsuperuser`, then in `/admin/` open the Profile for that user and set
     **role** to *Traffic Admin*.

5. Start the server:

       python manage.py runserver

   Then open http://127.0.0.1:8000/.

## Environment variables

Every setting is read from `.env` through python-decouple. Values set only in the shell are not seen.
`.env.example` lists them all.

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | a development value | Django secret key. Set your own. |
| `DEBUG` | `True` | Set `False` for production. |
| `ALLOWED_HOSTS` | empty | Comma-separated host names, for example `127.0.0.1,localhost`. |
| `DB_ENGINE` | SQLite | Set `postgres` to use PostgreSQL. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | | PostgreSQL connection. |
| `DB_SSLMODE` | `require` | Used for PostgreSQL. Hosted providers usually need SSL. |
| `HELMET_MODEL_PATH` | `models/helmet.pt` | Helmet / no-helmet model. |
| `PLATE_MODEL_PATH` | `models/plate.pt` | Number-plate detector. Without it, no automatic challans are issued. |
| `EMERGENCY_MODEL_PATH` | `models/emergency.pt` | Ambulance / fire-truck model. Colour guess is the fallback. |
| `THREE_WHEELER_MODEL_PATH` | `models/three_wheeler.pt` | Auto / e-rickshaw model. |
| `TRIPLE_MODEL_PATH` | `models/triple.pt` | Optional. Confirms rule-based triple riding. |
| `EMAIL_BACKEND` | console when `DEBUG=True` | Set to `django.core.mail.backends.smtp.EmailBackend` for real email. |
| `EMAIL_HOST`, `EMAIL_PORT` | `smtp.gmail.com`, `587` | SMTP server. |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL` | `True`, `False` | Encryption. |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | | SMTP login. For Gmail, use an **app password**. |
| `EMAIL_TIMEOUT` | `20` | Seconds before an SMTP attempt gives up. |
| `DEFAULT_FROM_EMAIL` | a placeholder address | The "From" address on challan and reminder emails. |
| `CHALLAN_DUE_DAYS` | `15` | Days an unpaid challan waits before it becomes overdue. |
| `TIME_ZONE` | `UTC` | Time zone for "today" in reminders, for example `Asia/Kolkata`. |

## Running the pages

| Page | URL |
|---|---|
| Dashboard | `/` |
| Upload photo or video (violations) | `/detection/upload/` |
| Live-count demo (one clip, boxes and counts) | `/signal/live-count-demo/` |
| Live 4-lane signal page | `/signal/live-intersection/` |
| Signal simulator | `/signal/simulator/` |
| Manual challan report | `/challan/report/` |
| All challans (overdue filter) | `/challan/all/` |
| Review queue | `/anpr/review/` |
| Django admin | `/admin/` |

Upload, review, challan-list, reminder and signal pages are for traffic admins only.

### Management commands

    python manage.py check_models                      # which trained models are found
    python manage.py send_challan_reminders --dry-run  # show who would be emailed, send nothing
    python manage.py send_challan_reminders            # send today's reminders
    python manage.py test                              # run the test suite

Schedule `send_challan_reminders` once a day. See "Daily challan reminders" below.

## Automatic challans and the review queue

A detected violation is matched to a plate. The result is one of:

- **Automatic challan.** The plate detector found the plate, and the match is at least 90% similar to a
  registered number (`AUTO_MATCH_THRESHOLD` in `anpr/plate_reader.py`). The owner is emailed.
- **Review queue.** The match is between 75% and 90%, or the plate detector is not installed. An admin
  approves (entering the correct plate) or rejects the case at `/anpr/review/`.
- **Duplicate.** The same vehicle and violation within 10 minutes is not fined again (`DEDUP_WINDOW` in
  `challan/services.py`). Consecutive frames of one clip often show the same rider.

Without a trained plate detector, nothing is fined automatically. Every case goes to the review queue.

## Models and training

Trained weights go in `models/`. A feature whose model is missing is switched off, and the page says so.
Nothing else breaks. Run `python manage.py check_models` to see what the app finds.

| Model | File | Path setting | Status |
|---|---|---|---|
| Helmet / no-helmet | `models/helmet.pt` | `HELMET_MODEL_PATH` | Used when present. Train with `training/helmet_train.py` or the Colab notebook. |
| Number plate | `models/plate.pt` | `PLATE_MODEL_PATH` | Used when present. Needed for automatic challans. Colab notebook. |
| Ambulance / fire truck | `models/emergency.pt` | `EMERGENCY_MODEL_PATH` | Used when present (classes `ambulance`, `fire_truck`). Colour guess is the fallback. Colab notebook. |
| Three-wheeler (auto / e-rickshaw) | `models/three_wheeler.pt` | `THREE_WHEELER_MODEL_PATH` | Used when present. Train with `training/three_wheeler_train.py` or the Colab notebook. |
| Triple riding (optional) | `models/triple.pt` | `TRIPLE_MODEL_PATH` | Optional. When present, a rule-based triple must also be confirmed by a `triple_riding` box. Colab notebook. |

Leave a path setting blank to use `models/<name>.pt`. A relative path is taken from the project folder.
Values must go in `.env`, not in the shell.

### Training in Google Colab (recommended)

The notebooks in `training/colab/` train each model on a free Colab GPU:

| Notebook | Produces |
|---|---|
| `01_helmet_no_helmet.ipynb` | `helmet.pt` |
| `02_number_plate.ipynb` | `plate.pt` |
| `03_ambulance_fire_truck.ipynb` | `emergency.pt` |
| `04_three_wheeler.ipynb` | `three_wheeler.pt` |
| `05_triple_riding_optional.ipynb` | `triple.pt` (optional) |

For each notebook:

1. In Roboflow, create an API key. In Colab, open the key icon (Secrets) and add a secret named
   `ROBOFLOW_API_KEY`, with notebook access turned on. The key is never written into the notebook.
2. Upload this project as a ZIP and unzip it in Colab, or mount Google Drive. Set `PROJECT_DIR` to the
   folder that contains `manage.py`.
3. Choose a dataset on Roboflow Universe. Fill in `WORKSPACE`, `PROJECT` and `VERSION` from the dataset
   page address. The notebook lists the search words, size, class names and licence checks.
4. Run all cells in order. The validation cell prints the classes, image counts and class balance. Fix any
   "NOT FOUND" line before training.
5. Read the metrics cell: mAP50, mAP50-95, precision and recall, and AP50 for each class.
6. The last cell downloads the file. Put it in `models/` under the exact name, then run
   `python manage.py check_models`.

Each notebook also explains how to merge two datasets when one is too small.

### Training on your own machine

    python training/helmet_train.py check --data path/to/data.yaml
    python training/helmet_train.py train --data path/to/data.yaml
    python training/three_wheeler_train.py check --data path/to/data.yaml
    python training/three_wheeler_train.py train --data path/to/data.yaml

`train` copies the best weights into `models/`. Training on a CPU is very slow.

### `weights/best.pt` (vehicle model, not used for counting)

Its stored class names are `bus`, `car`, `motorbike` and `truck`. It has no bicycle, person or
three-wheeler class. The live counter still uses the standard `yolov8n.pt`, which covers more
classes. `best.pt` would only replace it after it has been measured on labelled clips from your own
cameras. No such test set exists in this project yet, so that comparison has not been made.

## Signal control

Rotation is fixed: North, East, South, West, then North again (`LANE_ORDER` in `signal_control/services.py`).
Traffic density changes only the green time, never the order.

- Normal traffic: 15 seconds green.
- Most crowded lane (at least 5 detected vehicles): 30 seconds green, on its own turn.
- Empty lane: 5 seconds green, on its own turn.
- Amber: 3 seconds after every green.
- An ambulance or fire truck in a lane: emergency priority, 30 seconds. It is capped at two turns in a row
  so a false alarm cannot block the junction.

The live page draws boxes and track IDs on all four lanes. Boxes stay on screen until the next sample arrives.

## Email, due dates and overdue challans

**Email.** Challan emails are sent over SMTP. Put these in `.env`:

    EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
    EMAIL_HOST=smtp.gmail.com
    EMAIL_PORT=587
    EMAIL_HOST_USER=your.address@gmail.com
    EMAIL_HOST_PASSWORD=<Gmail app password>

With `DEBUG=True` and no `EMAIL_BACKEND` set, mail goes to the console instead. If the SMTP server fails,
the challan is still saved. The page shows a warning and the challan's `email_sent` flag stays False.

**Due dates.** Each challan gets a due date `CHALLAN_DUE_DAYS` after it is issued (default 15). Unpaid
challans past that date are marked **overdue** when the challan list or the dashboard is opened. Paid
challans are never changed.

Migration `challan/migrations/0002_challan_due_date_and_overdue.py` also sets a due date on challans that
already exist.

## Daily challan reminders

The command `send_challan_reminders` emails each owner **one** message per day listing all of their
unpaid challans (pending and overdue). Paid challans are left out. Each owner gets at most one reminder per
calendar day, so running the command twice is safe. A row in `ReminderLog` records each send. If an email
fails, its row is deleted, so the next run retries that owner.

Set the time zone that defines "today":

    TIME_ZONE=Asia/Kolkata

Preview without sending or changing anything:

    python manage.py send_challan_reminders --dry-run

Schedule it once a day, at 09:00 for example.

**Linux / macOS (cron).** Run `crontab -e` and add the line below. Create the `logs` folder first.

    0 9 * * * cd /path/to/project && /path/to/venv/bin/python manage.py send_challan_reminders >> logs/reminders.log 2>&1

**Windows (Task Scheduler).** Run this in a command prompt, using your own paths:

    schtasks /Create /SC DAILY /TN "ChallanReminders" /ST 09:00 /TR "C:\path\to\venv\Scripts\python.exe C:\path\to\project\manage.py send_challan_reminders"

**Celery beat (optional).** If the project later uses Celery, a periodic task can call the same logic:

    from django.core.management import call_command
    call_command('send_challan_reminders')

Because each owner gets at most one email per day, a scheduler that runs more often than daily will not
spam anyone.

## Testing

    python manage.py test

Install the requirements first. Some detection tests import `ultralytics` and fail with
`ModuleNotFoundError` when it is missing. Those are the only expected failures. The rest of the suite
covers signal control, anpr, challan, reminders, rider logic and the model paths without needing trained
weights.

For the hands-on checks, follow `MANUAL_TEST_CHECKLIST.md`.

## Security

- **Rotate any real secret.** If your `.env` was ever shared, copied or committed, change the Django
  `SECRET_KEY`, the database password, the SMTP app password and the Roboflow API key.
- **Keep `.env` private.** Only `.env.example` (with placeholder values) belongs in version control.
- **Restrict admin signup before real use.** `/accounts/signup/admin/` is open to anyone at present, so
  anyone can create a traffic admin account. Put it behind an invite code or remove it before deployment.
- **Production settings.** Set `DEBUG=False`, set `ALLOWED_HOSTS`, run `python manage.py collectstatic`,
  and serve uploaded media through the web server. The app serves media only in DEBUG mode.
- **Resetting data.** `reset_db.py` permanently deletes every user, vehicle, violation and challan. It asks
  for confirmation, but use it only on a copy you do not need.

## Project layout

    accounts/      users, profiles (user / traffic admin), vehicles, signup and login
    anpr/          number-plate reading, automatic-challan decision, review queue
    challan/       violations, challans, PDFs, email, overdue, daily reminders
    dashboard/     home page with real counts
    detection/     YOLO models: helmet, triple riding, emergency, three-wheeler, plates; annotated video
    signal_control/ signal rotation, density timing, live intersection page
    training/      training scripts and Colab notebooks (training/colab/)
    templates/     HTML (cream and orange theme)
    models/        trained weights go here (not committed)
    traffic_system/ settings and URL configuration

## Known limitations

- The number-plate detector and the helmet model must be trained before those features work. Until then,
  they are reported as not installed.
- EasyOCR reads plates imperfectly. Low-confidence reads go to the review queue.
- Triple riding is decided from single sampled frames with no multi-frame confirmation. A stricter
  multi-frame rule is an open decision.
- `signal_control/views.py` defines `signal_video_upload`, but no URL points to it. The `/signal/video-upload/`
  address currently shows the live intersection page.
- `detection/helmet_detection.py` is an unused placeholder.

## Checking a downloaded model before use

`python tools/inspect_weights.py path/to/file.pt helmet` (or `three_wheeler`, `emergency`) prints the
model's class names and says whether this app will understand them. A `.pt` file is a pickle and can run
code when loaded, so only open files from sources you trust.
