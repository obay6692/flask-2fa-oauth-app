import sqlite3
import base64
import pyotp
import qrcode
import io
import time
from flask import Blueprint, request, jsonify, session
import bcrypt
from db import get_db_connection

auth_bp = Blueprint('auth', __name__)

# Låseperiode i sekunder (f.eks. 300 sekunder = 5 minutter)
LOCKOUT_TIME = 300

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.json
    username = data['username']
    password = data['password']
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

    # Generer TOTP-sekret for brukeren
    totp_secret = pyotp.random_base32()
    try:
        # Bruker "with"-blokken for å sikre at tilkoblingen lukkes automatisk
        with get_db_connection() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, totp_secret, provider) VALUES (?, ?, ?, ?)",
                (username, password_hash, totp_secret, 'local')
            )
            conn.commit()

        # Generer QR-kode som base64-data URL for å vise i pop-up
        totp_uri = pyotp.totp.TOTP(totp_secret).provisioning_uri(username, issuer_name="YourAppName")
        qr = qrcode.make(totp_uri)
        buf = io.BytesIO()
        qr.save(buf, format='PNG')
        qr_data = base64.b64encode(buf.getvalue()).decode("utf-8")
        qr_image = f"data:image/png;base64,{qr_data}"

        return jsonify({"message": "User registered successfully.", "qr_code": qr_image})

    except sqlite3.IntegrityError:
        return jsonify({"error": "Username already exists"}), 400


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data['username']
    password = data['password']
    totp_code = data.get('totp_code')

    conn = get_db_connection()
    cursor = conn.execute(
        "SELECT password_hash, totp_secret, failed_attempts, last_failed_attempt, provider FROM users WHERE username = ?",
        (username,)
    )
    user = cursor.fetchone()

    if user:
        password_hash, totp_secret, failed_attempts, last_failed_attempt, provider = user
        current_time = time.time()

        if provider != 'local':
            conn.close()
            return jsonify({"error": "Please log in with GitHub"}), 403

        if failed_attempts >= 3:
            time_since_last_attempt = current_time - last_failed_attempt
            if time_since_last_attempt < LOCKOUT_TIME:
                conn.close()
                return jsonify({"error": "Account locked. Try again later."}), 403
            else:
                failed_attempts = 0

        if not bcrypt.checkpw(password.encode('utf-8'), password_hash):
            failed_attempts += 1
            conn.execute("UPDATE users SET failed_attempts = ?, last_failed_attempt = ? WHERE username = ?",
                         (failed_attempts, current_time, username))
            conn.commit()
            conn.close()
            return jsonify({"error": "Invalid credentials"}), 401

        totp = pyotp.TOTP(totp_secret)
        if not totp.verify(totp_code):
            conn.close()
            return jsonify({"error": "Invalid TOTP code"}), 401

        conn.execute("UPDATE users SET failed_attempts = 0 WHERE username = ?", (username,))
        conn.commit()
        conn.close()

        # Start en sesjon for brukeren
        session['username'] = username  # Denne linjen setter brukernavnet i sesjonen
        return jsonify({"message": "Logged in successfully with 2FA!"})

    else:
        conn.close()
        return jsonify({"error": "User not found"}), 404
