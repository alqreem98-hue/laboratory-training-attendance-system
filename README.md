# Laboratory Training Attendance System

A web-based attendance and training-hours management system for University Central Laboratory trainees.

## Main Features

- Trainee login using Trainee ID
- Check-in and check-out
- Daily task summary
- Total training hours and attendance days
- Full attendance history for each trainee
- Admin login
- Admin dashboard
- Trainees management
- Attendance summary
- CSV export for Excel and Power BI
- Light, clean, university-style interface

## Correct GitHub Structure

The repository home page must show these directly:

```text
app.py
setup.py
requirements.txt
Procfile
runtime.txt
README.md
templates/
static/
```

Do not upload:

```text
venv/
instance/
__pycache__/
```

## Local Run

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install Flask Flask-SQLAlchemy SQLAlchemy gunicorn
.\venv\Scripts\python.exe setup.py
.\venv\Scripts\python.exe app.py
```

Open:

```text
http://127.0.0.1:5000
```

Admin:

```text
http://127.0.0.1:5000/admin
```

## Default Admin Login

```text
Username: admin
Password: labadmin2024
```

## Render Settings

Build Command:

```text
pip install -r requirements.txt
```

Start Command:

```text
python setup.py && gunicorn app:app
```

Environment Variables:

```text
PYTHON_VERSION = 3.11.7
SECRET_KEY = choose-a-long-secret-key
ADMIN_USERNAME = choose-admin-username
ADMIN_PASSWORD = choose-strong-password
```
