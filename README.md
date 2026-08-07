# DanceFlow — Dance Group Management System

DanceFlow is a secure, role-based REST API built with Django REST Framework for managing dance group operations — including member registration, attendance, training, performances, and injury tracking.

---

## Features

- **JWT Authentication** with refresh token rotation and blacklisting on logout
- **Role-Based Access Control (RBAC)** — four roles: Admin, Director, Coach, Artist, each with scoped permissions
- **Two-step registration flow** with email verification before account activation
- **OTP email verification** via Gmail SMTP
- **Image-based CAPTCHA** to prevent bot registrations
- **Input sanitization** using `bleach` to prevent XSS on all user-submitted fields
- **Auto logout** on token expiry / inactivity
- **Audit logging** for tracking key user actions
- **Rate limiting** on sensitive endpoints (login, OTP requests) using Django's cache framework

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django, Django REST Framework |
| Auth | Simple JWT (access/refresh tokens, blacklist) |
| Database | SQLite (development) |
| Email | Gmail SMTP |
| Frontend | HTML, CSS, JavaScript (static pages) |
| Config | python-decouple (`.env` for secrets) |

---

## Project Structure

```
Dance_workflow_system/
├── config/            # Django project settings, URLs, WSGI/ASGI
├── users/             # Custom user model, auth, OTP, audit log
├── attendance/        # Attendance tracking
├── training/           # Training session management
├── performances/      # Performance scheduling
├── injuries/           # Injury reporting and tracking
├── Frontend/           # Static HTML pages (login, dashboard, admin, etc.)
├── requirements.txt
├── manage.py
└── .env                # Local secrets (not committed)
```

---

## Modules Overview

| App | Purpose |
|---|---|
| `users` | Custom user model, registration, login, JWT auth, OTP verification, RBAC, audit logging |
| `attendance` | Records and tracks member attendance for sessions |
| `training` | Manages training schedules and session details |
| `performances` | Tracks upcoming and past performances |
| `injuries` | Logs and monitors member injury reports |

---

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/vetrivel-max/danceflow-django-rest-api.git
cd danceflow-django-rest-api
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set up environment variables
Create a `.env` file in the project root with the following keys:
```
SECRET_KEY=
EMAIL_HOST_PASSWORD=
RECAPTCHA_SECRET_KEY=
EMAIL_HOST_USER=
DEFAULT_FROM_EMAIL=
```

> **Note:** `EMAIL_HOST_PASSWORD` should be a Gmail **App Password**, not your regular Gmail password.

### 5. Run migrations
```bash
python manage.py migrate
```

### 6. Start the development server
```bash
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000/`.

---

## Authentication Flow

1. User registers → receives OTP via email
2. User verifies OTP → account activated
3. User logs in → receives JWT access + refresh token
4. Refresh tokens rotate on use; old tokens are blacklisted
5. Role-based permissions restrict access to endpoints based on user role (Admin / Director / Coach / Artist)

---

## Security Practices Implemented

- Secrets managed via environment variables (`python-decouple`), never hardcoded
- Passwords never stored in plaintext (Django's built-in hashing)
- Input sanitized with `bleach` before storage
- CAPTCHA on registration to prevent automated abuse
- JWT blacklisting to properly invalidate sessions on logout
- Rate limiting on authentication-sensitive endpoints

---

## Author

**Vetrivel**
MSc Cybersecurity, PSB Academy / Coventry University

---

## License

This project was developed for academic coursework purposes.
