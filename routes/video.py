from flask import Blueprint
from flask import render_template
from flask import Response
from flask_login import login_required

from services.video_stream import generate_frames

video = Blueprint(
    "video",
    __name__
)


@video.route("/video")
@login_required
def video_page():

    return render_template(
        "dashboard/video.html"
    )


@video.route("/video_feed")
@login_required
def video_feed():

    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )