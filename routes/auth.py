from flask import Blueprint
from flask import render_template
from flask import request
from flask import redirect
from flask import flash

from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash

from flask_login import login_user
from flask_login import logout_user

from models.user import User
from models.user import db

from services.email_service import send_login_email

auth = Blueprint("auth", __name__)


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
# LOGIN
# =====================================

@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()

        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user)

            # ===========================
            # Kirim Email Login
            # ===========================
            email_sent = send_login_email(user)
            if email_sent:
                flash("Login berhasil. Email notifikasi telah dikirim.", "success")
            else:
                flash("Login berhasil. (Gagal mengirim email notifikasi, silakan cek koneksi/konfigurasi SMTP)", "warning")

            return redirect("/dashboard")

        flash("Email atau Password salah.", "danger")

    return render_template("auth/login.html")


# =====================================
# LOGOUT
# =====================================

@auth.route("/logout")
def logout():

    logout_user()

    flash("Berhasil logout.", "info")

    return redirect("/login")