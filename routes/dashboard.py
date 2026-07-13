from flask import Blueprint
from flask import render_template
from flask import request
from flask import flash
from flask import redirect

from flask_login import login_required
from flask_login import current_user

from services.tcp_client import send_file

dashboard = Blueprint("dashboard", __name__)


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