# Flask 2FA + OAuth Auth Demo

A small **Flask** web application demonstrating a production-shaped authentication flow:

- 🔐 **Local accounts** with bcrypt-hashed passwords
- 📱 **Two-factor authentication** via TOTP (Google Authenticator / Authy) with QR-code enrollment
- 🐙 **GitHub OAuth 2.0** single sign-on via [Authlib](https://authlib.org/)
- 🚫 **Account lockout** after repeated failed login attempts (5-minute cooldown)
- 🗄️ **SQLite** persistence via `sqlite3`

Built as the final deliverable for *Assignment 3* in **IKT101 — Programming** at the University of Agder.

## Features in detail

### 1. Local registration with TOTP enrollment
On `POST /register`:

1. Password is hashed with `bcrypt`.
2. A random TOTP secret is generated with `pyotp.random_base32()`.
3. A `provisioning_uri` QR code is rendered to base64 PNG and returned to the client so the user can scan it with their authenticator app.
4. The user is stored in `users` with `provider='local'`.

### 2. Login with brute-force protection
- Passwords are verified against the bcrypt hash.
- On failure, `failed_attempts` and `last_failed_attempt` columns are updated.
- After several failures within `LOCKOUT_TIME = 300 s`, the account is locked.

### 3. GitHub OAuth single sign-on
`/login/github` → `authorize_redirect` → GitHub consent → `/auth/github/callback` → user is created on first login (`provider='github'`) and a session is established.

## Project structure

```
.
├── app.py             # Flask app, routes, OAuth registration
├── auth.py            # Local auth blueprint: register / login / TOTP verify
├── db.py              # SQLite connection helpers + schema init
├── templates/
│   ├── index.html     # Landing / login page
│   └── dashboard.html # Post-login dashboard
├── static/
│   └── styles.css
├── requirements.txt
├── .env.example
└── .gitignore
```

### Database schema
```sql
CREATE TABLE users (
    user_id              INTEGER PRIMARY KEY,
    username             TEXT UNIQUE,
    email                TEXT UNIQUE,
    provider             TEXT,           -- 'local' or 'github'
    password_hash        TEXT,
    totp_secret          TEXT,
    failed_attempts      INTEGER DEFAULT 0,
    last_failed_attempt  REAL
);
```

## Running locally

### 1. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create a GitHub OAuth app

Go to [github.com/settings/developers](https://github.com/settings/developers) → **OAuth Apps** → **New OAuth App**:

- Homepage URL: `http://localhost:5000`
- Authorization callback URL: `http://localhost:5000/auth/github/callback`

Copy the **Client ID** and **Client Secret**.

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your GitHub OAuth credentials.
```

For local development you can export them in your shell instead:

```bash
export GITHUB_CLIENT_ID=...
export GITHUB_CLIENT_SECRET=...
```

### 4. Run the app

```bash
python app.py
```

The app starts on [http://localhost:5000](http://localhost:5000). The SQLite database `users.db` is created automatically on first request.

## Security notes

- **Never commit `.env` or `users.db`** — both are excluded by `.gitignore`.
- `app.secret_key` is generated with `os.urandom(24)` at startup — sessions are invalidated on each restart. For production, set a stable `FLASK_SECRET_KEY` env var.
- The `LOCKOUT_TIME` lockout is per-account, in-process, and won't survive a DB reset — fine for a course demo, replace with a proper rate limiter for real use.
- HTTPS, CSRF tokens, and proper session storage are *not* configured here — this is a learning exercise, not a production-ready stack.

## Tech stack

- **Flask 3** — web framework
- **Authlib** — OAuth 2.0 client
- **bcrypt** — password hashing
- **pyotp** — TOTP (RFC 6238) implementation
- **qrcode** + **Pillow** — QR code generation for TOTP enrollment
- **SQLite** (stdlib `sqlite3`) — persistence
