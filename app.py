from flask import Flask, redirect, url_for, render_template
from flask_login import current_user
from config import Config

from flask_login import LoginManager

from models.user import db
from models.user import User

from routes.auth import auth
from routes.dashboard import dashboard
from routes.video import video

from services.email_service import mail

app = Flask(__name__)

app.config.from_object(Config)

# ==========================
# Database
# ==========================
db.init_app(app)

# ==========================
# Flask Mail
# ==========================
mail.init_app(app)

# ==========================
# Login Manager
# ==========================
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ==========================
# Register Blueprint
# ==========================
app.register_blueprint(auth)
app.register_blueprint(dashboard)
app.register_blueprint(video)


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    return render_template("index.html")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )