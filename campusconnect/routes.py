import csv
import io
import logging
import re
from datetime import date, datetime, time
from functools import wraps
from flask import Blueprint, abort, current_app, flash, make_response, redirect, render_template, request, session, url_for
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from .extensions import db
from .models import ApplicationLog, Event, Registration, User

bp = Blueprint("main", __name__)
ALLOWED_CATEGORIES = {"Technical", "Cultural", "Sports", "Academic", "Other"}
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def log_action(action, description):
    db.session.add(ApplicationLog(user_id=session.get("user_id"), action=action, description=description))
    current_app.logger.info("%s: %s", action, description)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("main.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") != "Admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def parse_event_form(existing=None):
    form = request.form
    try:
        event_date = date.fromisoformat(form.get("event_date", ""))
        deadline = date.fromisoformat(form.get("registration_deadline", ""))
        start = time.fromisoformat(form.get("start_time", ""))
        end = time.fromisoformat(form.get("end_time", ""))
        capacity = int(form.get("capacity", ""))
    except (ValueError, TypeError):
        raise ValueError("Enter valid dates, times, and a whole-number capacity.")
    required = [form.get(k, "").strip() for k in ("title", "description", "venue", "organizer_name", "contact_information")]
    if not all(required) or form.get("category") not in ALLOWED_CATEGORIES:
        raise ValueError("Complete all required fields and choose a valid category.")
    if capacity < 1 or end <= start or deadline > event_date:
        raise ValueError("Capacity must be positive, end time must follow start time, and the deadline cannot follow the event date.")
    if existing and capacity < existing.active_count:
        raise ValueError("Capacity cannot be lower than the number of active registrations.")
    return event_date, deadline, start, end, capacity


@bp.route("/register", methods=["GET", "POST"])
def register():
    kind = request.args.get("role", request.form.get("role", "Student"))
    if kind not in {"Student", "Faculty"}:
        kind = "Student"
    if request.method == "POST":
        f = request.form
        name, college_id, email, password = (f.get(k, "").strip() for k in ("name", "college_id", "email", "password"))
        department, phone = f.get("department", "").strip(), f.get("contact_number", "").strip()
        branch, joining_year, semester = f.get("branch", "").strip().upper(), f.get("joining_year", "").strip(), f.get("semester", "").strip()
        if f.get("confirm_password") != password:
            flash("Passwords do not match.", "error")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        elif not all((name, college_id, email, department, phone)):
            flash("Please complete all required fields.", "error")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid email address.", "error")
        elif User.query.filter((User.college_id == college_id) | (func.lower(User.email) == email.lower())).first():
            flash("That college ID or email is already registered.", "error")
        elif kind == "Student" and not re.fullmatch(r"\d{2}SUUBE" + re.escape(branch) + r"\d{4}", college_id, re.I):
            flash("SRN must follow YY-SUU-BE-branch-4 digits, for example 24SUUBECS1395.", "error")
        elif kind == "Student" and branch not in current_app.config["BRANCH_CODES"]:
            flash("Choose a configured branch code.", "error")
        elif kind == "Student" and (not joining_year.isdigit() or int(joining_year) != 2000 + int(college_id[:2])):
            flash("Joining year must match the first two digits of your SRN.", "error")
        elif kind == "Faculty" and len(college_id) < 3:
            flash("Enter a valid employee ID.", "error")
        else:
            try:
                year = int(joining_year) if kind == "Student" else None
                user = User(name=name, college_id=college_id, email=email.lower(), password_hash=generate_password_hash(password),
                            role=kind, department=department, contact_number=phone, branch=branch if kind == "Student" else None,
                            joining_year=year, semester=semester if kind == "Student" else None)
                db.session.add(user)
                db.session.commit()
                flash("Your account is ready. Sign in to continue.", "success")
                return redirect(url_for("main.login"))
            except (ValueError, IntegrityError):
                db.session.rollback()
                flash("The account details could not be saved. Check the ID, year, and email.", "error")
    return render_template("register.html", role=kind, branches=current_app.config["BRANCH_CODES"])


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter(func.lower(User.college_id) == request.form.get("college_id", "").strip().lower()).first()
        if user and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["user_id"], session["role"] = user.id, user.role
            db.session.add(ApplicationLog(user_id=user.id, action="login", description="Successful login"))
            db.session.commit()
            current_app.logger.info("Successful login for %s", user.college_id)
            target = request.args.get("next")
            if target and not target.startswith("/"):
                target = None
            return redirect(target or (url_for("main.admin_dashboard") if user.role == "Admin" else url_for("main.dashboard")))
        current_app.logger.warning("Failed login attempt for supplied college ID")
        db.session.add(ApplicationLog(action="login_failed", description="Failed login attempt"))
        db.session.commit()
        flash("College ID or password is incorrect.", "error")
    return render_template("login.html")


@bp.post("/logout")
@login_required
def logout():
    log_action("logout", "User signed out")
    db.session.commit()
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.home"))


@bp.get("/events")
def events():
    query = Event.query.filter_by(publication_status="Published")
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    date_filter = request.args.get("date", "")
    available = request.args.get("available") == "1"
    if search:
        query = query.filter(Event.title.ilike(f"%{search}%"))
    if category in ALLOWED_CATEGORIES:
        query = query.filter_by(category=category)
    if date_filter:
        try:
            query = query.filter(Event.event_date == date.fromisoformat(date_filter))
        except ValueError:
            flash("Choose a valid date filter.", "error")
    result = query.order_by(Event.event_date, Event.start_time).all()
    if available:
        result = [event for event in result if event.registrations_open and event.spots_left > 0 and event.registration_deadline >= date.today()]
    return render_template("events.html", events=result, categories=sorted(ALLOWED_CATEGORIES))


@bp.get("/events/<int:event_id>")
def event_detail(event_id):
    event = db.get_or_404(Event, event_id)
    if event.publication_status != "Published" and session.get("role") != "Admin":
        abort(404)
    registration = Registration.query.filter_by(event_id=event_id, user_id=session.get("user_id"), status="Registered").first() if session.get("user_id") else None
    return render_template("event_detail.html", event=event, registration=registration)


@bp.route("/events/create", methods=["GET", "POST"])
@admin_required
def create_event():
    if request.method == "POST":
        try:
            event_date, deadline, start, end, capacity = parse_event_form()
            event = Event(title=request.form["title"].strip(), description=request.form["description"].strip(), category=request.form["category"],
                          event_date=event_date, registration_deadline=deadline, start_time=start, end_time=end, capacity=capacity,
                          venue=request.form["venue"].strip(), organizer_name=request.form["organizer_name"].strip(),
                          contact_information=request.form["contact_information"].strip(), eligibility=request.form.get("eligibility", "All students and faculty").strip(),
                          rules=request.form.get("rules", "").strip(), fee=request.form.get("fee", "Free").strip(),
                          publication_status="Published" if request.form.get("publish") == "1" else "Draft", created_by=session["user_id"])
            upload = request.files.get("poster")
            if upload and upload.filename:
                filename = secure_filename(upload.filename)
                extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
                if extension not in ALLOWED_IMAGE_EXTENSIONS:
                    raise ValueError("Poster must be a PNG, JPG, JPEG, or WEBP image.")
                event.poster_filename = f"{datetime.utcnow().timestamp():.0f}_{filename}"
                upload.save(current_app.root_path + "/static/uploads/" + event.poster_filename)
            db.session.add(event)
            log_action("event_created", f"Created event: {event.title}")
            db.session.commit()
            flash("Event created successfully.", "success")
            return redirect(url_for("main.admin_dashboard"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("event_form.html", event=None)


@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_event(event_id):
    event = db.get_or_404(Event, event_id)
    if request.method == "POST":
        try:
            event_date, deadline, start, end, capacity = parse_event_form(event)
            event.title, event.description = request.form["title"].strip(), request.form["description"].strip()
            event.category, event.event_date, event.registration_deadline = request.form["category"], event_date, deadline
            event.start_time, event.end_time, event.capacity = start, end, capacity
            event.venue, event.organizer_name = request.form["venue"].strip(), request.form["organizer_name"].strip()
            event.contact_information = request.form["contact_information"].strip()
            event.eligibility, event.rules, event.fee = request.form.get("eligibility", "").strip(), request.form.get("rules", "").strip(), request.form.get("fee", "Free").strip()
            event.publication_status = "Published" if request.form.get("publish") == "1" else "Draft"
            upload = request.files.get("poster")
            if upload and upload.filename:
                filename = secure_filename(upload.filename)
                extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
                if extension not in ALLOWED_IMAGE_EXTENSIONS:
                    raise ValueError("Poster must be a PNG, JPG, JPEG, or WEBP image.")
                event.poster_filename = f"{datetime.utcnow().timestamp():.0f}_{filename}"
                upload.save(current_app.root_path + "/static/uploads/" + event.poster_filename)
            db.session.commit()
            log_action("event_modified", f"Updated event: {event.title}")
            db.session.commit()
            flash("Event updated.", "success")
            return redirect(url_for("main.admin_dashboard"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("event_form.html", event=event)


@bp.post("/events/<int:event_id>/delete")
@admin_required
def delete_event(event_id):
    event = db.get_or_404(Event, event_id)
    if event.active_count:
        flash("Cancel active registrations before deleting this event.", "error")
    else:
        name = event.title
        db.session.delete(event)
        log_action("event_deleted", f"Deleted event: {name}")
        db.session.commit()
        flash("Event deleted.", "success")
    return redirect(url_for("main.admin_dashboard"))


@bp.post("/events/<int:event_id>/register")
@login_required
def register_event(event_id):
    if db.engine.dialect.name == "mysql":
        db.session.execute(db.text("SELECT id FROM event WHERE id = :id FOR UPDATE"), {"id": event_id})
    event = db.get_or_404(Event, event_id)
    user_id = session["user_id"]
    existing = Registration.query.filter_by(user_id=user_id, event_id=event_id).first()
    if event.publication_status != "Published" or not event.registrations_open:
        flash("Registration is closed for this event.", "error")
    elif event.registration_deadline < date.today():
        flash("The registration deadline has passed.", "error")
    elif existing and existing.status == "Registered":
        flash("You are already registered for this event.", "info")
    else:
        try:
            db.session.refresh(event)
            if event.active_count >= event.capacity:
                flash("This event has reached capacity.", "error")
            else:
                if existing:
                    existing.status, existing.registration_date = "Registered", datetime.utcnow()
                else:
                    user = db.session.get(User, user_id)
                    db.session.add(Registration(user_id=user.id, event_id=event_id, contact_number=user.contact_number,
                                                department=user.department, semester=user.semester))
                log_action("registration_created", f"Registered for event {event_id}")
                db.session.commit()
                flash("Registration confirmed. See you there!", "success")
                return redirect(url_for("main.my_registrations"))
        except IntegrityError:
            db.session.rollback()
            flash("You are already registered for this event.", "error")
        except Exception:
            db.session.rollback()
            raise
    db.session.rollback()
    return redirect(url_for("main.event_detail", event_id=event_id))


@bp.post("/registrations/<int:registration_id>/cancel")
@login_required
def cancel_registration(registration_id):
    registration = db.get_or_404(Registration, registration_id)
    if registration.user_id != session["user_id"] and session.get("role") != "Admin":
        abort(403)
    if registration.status == "Registered":
        registration.status = "Cancelled"
        log_action("registration_cancelled", f"Cancelled registration {registration_id}")
        db.session.commit()
        flash("Registration cancelled; the place is available again.", "success")
    return redirect(url_for("main.my_registrations"))


@bp.get("/my-registrations")
@login_required
def my_registrations():
    registrations = Registration.query.filter_by(user_id=session["user_id"]).order_by(Registration.registration_date.desc()).all()
    return render_template("my_registrations.html", registrations=registrations)


@bp.get("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "Admin":
        return redirect(url_for("main.admin_dashboard"))
    user = db.session.get(User, session["user_id"])
    registrations = Registration.query.filter_by(user_id=user.id).order_by(Registration.registration_date.desc()).limit(5).all()
    upcoming = Event.query.filter_by(publication_status="Published").filter(Event.event_date >= date.today()).order_by(Event.event_date).limit(3).all()
    return render_template("dashboard.html", user=user, registrations=registrations, events=upcoming)


@bp.get("/admin/dashboard")
@admin_required
def admin_dashboard():
    all_events = Event.query.order_by(Event.event_date.desc()).all()
    active = Registration.query.filter_by(status="Registered").count()
    recent = Registration.query.order_by(Registration.registration_date.desc()).limit(8).all()
    return render_template("admin_dashboard.html", events=all_events, total_users=User.query.filter(User.role != "Admin").count(),
                           total_events=Event.query.count(), upcoming=Event.query.filter(Event.event_date >= date.today()).count(),
                           completed=Event.query.filter_by(event_status="Completed").count(), active=active, recent=recent)


@bp.post("/admin/events/<int:event_id>/toggle")
@admin_required
def toggle_event(event_id):
    event = db.get_or_404(Event, event_id)
    action = request.form.get("action")
    if action == "close":
        event.registrations_open = False
        log_action("event_closed", f"Closed registrations for event {event.id}")
    elif action == "open":
        event.registrations_open = True
    elif action == "complete":
        event.event_status = "Completed"
    elif action == "publish":
        event.publication_status = "Published"
        log_action("event_published", f"Published event {event.id}")
    elif action == "unpublish":
        event.publication_status = "Draft"
    db.session.commit()
    flash("Event status updated.", "success")
    return redirect(request.referrer or url_for("main.admin_dashboard"))


@bp.get("/admin/participants")
@admin_required
def participants():
    query = Registration.query.join(User).join(Event)
    search = request.args.get("q", "").strip()
    event_id = request.args.get("event", "")
    if search:
        query = query.filter((User.name.ilike(f"%{search}%")) | (User.college_id.ilike(f"%{search}%")) | (Event.title.ilike(f"%{search}%")))
    if event_id.isdigit():
        query = query.filter(Registration.event_id == int(event_id))
    rows = query.order_by(Registration.registration_date.desc()).all()
    return render_template("participants.html", registrations=rows, events=Event.query.order_by(Event.title).all())


@bp.get("/admin/reports/export")
@admin_required
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Event", "Name", "College ID", "Role", "Email", "Department", "Contact", "Status", "Registered at"])
    for row in Registration.query.join(User).join(Event).order_by(Event.title, User.name).all():
        writer.writerow([row.event.title, row.user.name, row.user.college_id, row.user.role, row.user.email,
                         row.department, row.contact_number, row.status, row.registration_date.isoformat()])
    response = make_response("\ufeff" + output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=campusconnect-participants.csv"
    return response


@bp.get("/admin/logs")
@admin_required
def application_logs():
    logs = ApplicationLog.query.order_by(ApplicationLog.timestamp.desc()).limit(200).all()
    return render_template("logs.html", logs=logs)


@bp.errorhandler(403)
def forbidden(_error):
    return render_template("error.html", code=403, message="You don’t have permission to access this page."), 403
