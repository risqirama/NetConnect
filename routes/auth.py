from flask import Blueprint
from flask import render_template
from flask import request
from flask import redirect
from flask import flash
from flask import session
from flask import url_for

from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash

from flask_login import login_user
from flask_login import logout_user

from models.user import User
from models.user import db

from services.email_service import send_otp_email
from services.email_service import send_reset_password_email

from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from flask import current_app

import random
import time

auth = Blueprint("auth", __name__)

# Durasi OTP berlaku (detik)
OTP_EXPIRY_SECONDS = 300  # 5 menit


# =====================================
# REGISTER
# =====================================

@auth.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form["fullname"].strip()

        email = request.form["email"].strip().lower()

        password = request.form["password"]

        check_email = User.query.filter_by(email=email).first()

        if check_email:

            flash("Email sudah digunakan.", "danger")

            return redirect("/register")

        hashed = generate_password_hash(password)

        user = User(
            fullname=fullname,
            email=email,
            password=hashed
        )

        db.session.add(user)
        db.session.commit()

        flash("Register berhasil. Silakan login.", "success")

        return redirect("/login")

    return render_template("auth/register.html")


# =====================================
# LOGIN → Kirim OTP
# =====================================

@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()

        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            # Generate OTP 6 digit
            otp_code = str(random.randint(100000, 999999))

            # Simpan OTP + user_id + timestamp ke session
            session["otp_code"]      = otp_code
            session["otp_user_id"]   = user.id
            session["otp_timestamp"] = time.time()

            # Kirim OTP ke email user
            sent = send_otp_email(user, otp_code)

            if sent:
                flash(
                    f"Kode verifikasi telah dikirim ke {user.email}. "
                    "Periksa inbox / spam Anda.",
                    "info"
                )
            else:
                flash(
                    "Gagal mengirim kode OTP via email. "
                    "Periksa konfigurasi SMTP.",
                    "danger"
                )
                # Bersihkan session supaya tidak bisa bypass
                session.pop("otp_code", None)
                session.pop("otp_user_id", None)
                session.pop("otp_timestamp", None)
                return redirect("/login")

            return redirect(url_for("auth.verify"))

        flash("Email atau Password salah.", "danger")

    return render_template("auth/login.html")


# =====================================
# VERIFY → Input OTP
# =====================================

@auth.route("/verify", methods=["GET", "POST"])
def verify():

    # Cegah akses langsung tanpa melewati login
    if "otp_code" not in session or "otp_user_id" not in session:
        flash("Silakan login terlebih dahulu.", "warning")
        return redirect("/login")

    if request.method == "POST":

        input_otp = request.form.get("otp_code", "").strip()

        stored_otp       = session.get("otp_code")
        stored_user_id   = session.get("otp_user_id")
        stored_timestamp = session.get("otp_timestamp", 0)

        # Cek apakah OTP sudah kadaluarsa
        if time.time() - stored_timestamp > OTP_EXPIRY_SECONDS:
            session.pop("otp_code", None)
            session.pop("otp_user_id", None)
            session.pop("otp_timestamp", None)
            flash("Kode OTP sudah kadaluarsa. Silakan login ulang.", "danger")
            return redirect("/login")

        # Validasi OTP
        if input_otp == stored_otp:

            user = User.query.get(stored_user_id)

            if user:
                # Bersihkan session OTP setelah berhasil
                session.pop("otp_code", None)
                session.pop("otp_user_id", None)
                session.pop("otp_timestamp", None)

                login_user(user)

                flash("Verifikasi berhasil. Selamat datang!", "success")
                return redirect("/dashboard")

            else:
                flash("User tidak ditemukan.", "danger")
                return redirect("/login")

        else:
            flash("Kode OTP salah. Silakan coba lagi.", "danger")

    return render_template("auth/verify.html")


# =====================================
# FORGOT PASSWORD → Kirim link reset
# =====================================

@auth.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        user  = User.query.filter_by(email=email).first()

        # Selalu tampilkan pesan sukses (tidak bocorkan apakah email terdaftar)
        if user:
            s         = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
            token     = s.dumps(user.email, salt="reset-password-salt")
            reset_url = url_for("auth.reset_password", token=token, _external=True)
            send_reset_password_email(user, reset_url)

        flash(
            "Jika email Anda terdaftar, link reset password telah dikirim. "
            "Periksa inbox / spam Anda.",
            "info"
        )
        return redirect("/forgot-password")

    return render_template("auth/forgot_password.html")


# =====================================
# RESET PASSWORD → Set password baru
# =====================================

@auth.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    try:
        email = s.loads(token, salt="reset-password-salt", max_age=1800)  # 30 menit
    except SignatureExpired:
        flash("Link reset password sudah kadaluarsa. Silakan minta ulang.", "danger")
        return redirect("/forgot-password")
    except BadSignature:
        flash("Link reset password tidak valid.", "danger")
        return redirect("/forgot-password")

    user = User.query.filter_by(email=email).first()
    if not user:
        flash("Akun tidak ditemukan.", "danger")
        return redirect("/forgot-password")

    if request.method == "POST":
        new_password     = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            flash("Password tidak cocok. Coba lagi.", "danger")
            return render_template("auth/reset_password.html", token=token)

        if len(new_password) < 6:
            flash("Password minimal 6 karakter.", "danger")
            return render_template("auth/reset_password.html", token=token)

        user.password = generate_password_hash(new_password)
        db.session.commit()

        flash("Password berhasil direset. Silakan login dengan password baru Anda.", "success")
        return redirect("/login")

    return render_template("auth/reset_password.html", token=token)


# =====================================
# LOGOUT
# =====================================

@auth.route("/logout")
def logout():

    logout_user()

    # Bersihkan session OTP juga jika ada
    session.pop("otp_code", None)
    session.pop("otp_user_id", None)
    session.pop("otp_timestamp", None)

    flash("Berhasil logout.", "info")

    return redirect("/")