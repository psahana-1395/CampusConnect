import logging
import os
from datetime import date
from flask import Flask, redirect, render_template, session, url_for, flash
from werkzeug.security import generate_password_hash
from .config import Config
from .extensions import db, csrf
from .models import User, Event, Registration, ApplicationLog
from .routes import bp


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "static", "uploads"), exist_ok=True)
    db.init_app(app)
    csrf.init_app(app)
    app.register_blueprint(bp)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    @app.context_processor
    def global_context():
        user = db.session.get(User, session.get("user_id")) if session.get("user_id") else None
        return {"current_user": user, "college_name": app.config["COLLEGE_NAME"], "today": date.today()}

    @app.get("/")
    def home():
        events = Event.query.filter_by(publication_status="Published").order_by(Event.event_date).limit(6).all()
        return render_template("home.html", events=events)

    @app.get("/health")
    def health():
        db.session.execute(db.text("SELECT 1"))
        return {"status": "ok"}

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        print("Database tables created.")

    @app.cli.command("seed-admin")
    def seed_admin():
        college_id = os.environ.get("ADMIN_ID")
        email = os.environ.get("ADMIN_EMAIL")
        password = os.environ.get("ADMIN_PASSWORD")
        if not all((college_id, email, password)) or len(password) < 10:
            raise SystemExit("Set ADMIN_ID, ADMIN_EMAIL and an ADMIN_PASSWORD of at least 10 characters.")
        db.create_all()
        if User.query.filter((User.college_id == college_id) | (User.email == email)).first():
            raise SystemExit("An account with that admin ID or email already exists.")
        db.session.add(User(name=os.environ.get("ADMIN_NAME", "Campus Administrator"), college_id=college_id,
                            email=email, password_hash=generate_password_hash(password), role="Admin",
                            department="Administration", contact_number=os.environ.get("ADMIN_PHONE", "0000000000")))
        db.session.commit()
        app.logger.info("Admin account created for %s", college_id)
        print("Administrator account created.")

    @app.errorhandler(413)
    def too_large(_error):
        flash("Poster upload is too large. Maximum size is 3 MB.", "error")
        return redirect(url_for("home"))

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="That page could not be found."), 404

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        app.logger.exception("Unhandled application error")
        return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500

    return app
