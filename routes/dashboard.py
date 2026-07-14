from flask import Blueprint
from flask import render_template
from flask import request
from flask import flash
from flask import redirect

from flask_login import login_required
from flask_login import current_user

from services.tcp_client import send_file
from models.user import db, User
from werkzeug.security import generate_password_hash, check_password_hash

import os

dashboard = Blueprint("dashboard", __name__)

# Folder tujuan video streaming
UDP_VIDEO_FOLDER = os.path.join("udp", "videos")
UDP_VIDEO_FILENAME = "demo.mp4"

# Ekstensi video yang diperbolehkan
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


@dashboard.route("/dashboard")
@login_required
def home():

    return render_template(
        "dashboard/dashboard.html",
        user=current_user
    )


@dashboard.route("/upload", methods=["GET", "POST"])
@login_required
def upload():

    if request.method == "POST":

        if "file" not in request.files:

            flash("Tidak ada file.", "danger")

            return redirect("/upload")

        file = request.files["file"]

        if file.filename == "":

            flash("Pilih file terlebih dahulu.", "warning")

            return redirect("/upload")

        result = send_file(file)

        if "Gagal" in result:
            flash(result, "danger")
        else:
            flash(result, "success")

        return redirect("/upload")

    return render_template(
        "dashboard/upload.html"
    )


@dashboard.route("/upload-video", methods=["POST"])
@login_required
def upload_video():
    """
    Route khusus untuk mengganti video UDP Streaming.
    File yang diupload disimpan ke udp/videos/demo.mp4
    sehingga refresh browser pada halaman /video langsung
    memutar video baru.
    """
    if "video" not in request.files:
        flash("Tidak ada file video.", "danger")
        return redirect("/video")

    video_file = request.files["video"]

    if video_file.filename == "":
        flash("Pilih file video terlebih dahulu.", "warning")
        return redirect("/video")

    # Validasi ekstensi file
    ext = os.path.splitext(video_file.filename)[1].lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        flash(
            f"Format file tidak didukung ({ext}). "
            f"Gunakan: {', '.join(ALLOWED_VIDEO_EXTENSIONS)}",
            "danger"
        )
        return redirect("/video")

    # Simpan file menimpa demo.mp4 yang lama
    os.makedirs(UDP_VIDEO_FOLDER, exist_ok=True)
    save_path = os.path.join(UDP_VIDEO_FOLDER, UDP_VIDEO_FILENAME)

    try:
        video_file.save(save_path)
        flash(
            "✅ Video berhasil diupload! Klik 'Refresh Stream' untuk memuat video baru.",
            "success"
        )
    except Exception as e:
        flash(f"Gagal menyimpan video: {str(e)}", "danger")

    return redirect("/video")


@dashboard.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_profile":
            fullname = request.form.get("fullname", "").strip()
            if not fullname:
                flash("Nama lengkap tidak boleh kosong.", "warning")
                return redirect("/profile")

            current_user.fullname = fullname
            db.session.commit()
            flash("Profil berhasil diperbarui.", "success")
            return redirect("/profile")

        elif action == "change_password":
            old_password = request.form.get("old_password")
            new_password = request.form.get("new_password")
            confirm_password = request.form.get("confirm_password")

            if not old_password or not new_password or not confirm_password:
                flash("Semua bidang password harus diisi.", "warning")
                return redirect("/profile")

            if not check_password_hash(current_user.password, old_password):
                flash("Password lama Anda salah.", "danger")
                return redirect("/profile")

            if new_password != confirm_password:
                flash("Konfirmasi password baru tidak cocok.", "danger")
                return redirect("/profile")

            if len(new_password) < 6:
                flash("Password baru minimal harus 6 karakter.", "danger")
                return redirect("/profile")

            current_user.password = generate_password_hash(new_password)
            db.session.commit()
            flash("Password berhasil diubah. Silakan gunakan password baru pada login berikutnya.", "success")
            return redirect("/profile")

    return render_template("dashboard/profile.html", user=current_user)
