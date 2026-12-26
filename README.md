<<<<<<< HEAD
# Scan2Order
Flask + React (no build step) + SQLite. Students use `/`, the owner uses `/owner`.

## Settings (environment variables)
| Name | Purpose |
|---|---|
| OWNER_PASSWORD | Required, 8+ characters |
| SECRET_KEY | Required in production: a long random string |
| PUBLIC_URL | Your deployed address, used in the QR code |
| COOKIE_SECURE | `1` on HTTPS hosting |
| SHOP_NAME | Name shown to students |
| DB_PATH | SQLite file location |
| DEMO_PAYMENT | `0` hides Demo Payment (use this for real sales) |

## Run on your computer
    pip install -r requirements.txt
    OWNER_PASSWORD=choose-a-password python app.py
Open http://localhost:5000 and http://localhost:5000/owner
(Windows PowerShell: `$env:OWNER_PASSWORD="choose-a-password"; python app.py`)

## Deploy on PythonAnywhere (free, keeps the SQLite file)
1. Create a free account, open Files, upload the zip, then in a Bash console:
       unzip scan2order.zip && cd scan2order
       mkvirtualenv s2o --python=python3.10 && pip install -r requirements.txt
2. Web tab > Add a new web app > Manual configuration > Python 3.10.
3. Set Virtualenv to `s2o`, and replace the WSGI file with (change USER and values):
       import os, sys
       sys.path.insert(0, "/home/USER/scan2order")
       os.environ.update(OWNER_PASSWORD="...", SECRET_KEY="...", COOKIE_SECURE="1",
                         PUBLIC_URL="https://USER.pythonanywhere.com")
       from app import app as application
4. Turn on Force HTTPS, press Reload, open `/owner`, log in and download the QR code.

Free web apps expire after a month unless you renew them on the Web tab, and have a small daily CPU allowance. Check current limits before relying on it in rush hour.

## Deploy on Render or similar
Build: `pip install -r requirements.txt`. Start: `gunicorn app:app`. Set the variables above.
Attach a persistent disk and point DB_PATH to it, otherwise orders are lost on redeploy or restart.

## Before real use
Demo Payment moves no money and anyone can press it. Set DEMO_PAYMENT=0 and collect cash or your own UPI at the counter.
Real online payment needs a payment gateway with server-side verification.
Back up the database file regularly.
=======
# Scan2Order
>>>>>>> ae0c541877053c998841f05608d1582ec17195a6
