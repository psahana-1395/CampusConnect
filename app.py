import csv
import io
import logging
import os
import re
import secrets
from datetime import date, datetime
from functools import wraps

import click
from flask import Flask, abort, flash, make_response, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect, FlaskForm
from sqlalchemy import UniqueConstraint, false, func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import BooleanField, DateField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField, TimeField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional


db = SQLAlchemy()
csrf = CSRFProtect()
BRANCH_CODES = tuple(x.strip().upper() for x in os.getenv('BRANCH_CODES', 'CS,EC,IS,AIML,ME,CV,EEE').split(',') if x.strip())
CATEGORIES = ['Technical', 'Cultural', 'Sports', 'Academic', 'Other']
ELIGIBILITY_OPTIONS = ('Student Only', 'Faculty Only', 'Everyone (Students + Faculty)')
ELIGIBILITY_ALIASES = {
    'student only': 'Student Only',
    'students only': 'Student Only',
    'faculty only': 'Faculty Only',
    'faculty': 'Faculty Only',
    'everyone (students + faculty)': 'Everyone (Students + Faculty)',
    'everyone': 'Everyone (Students + Faculty)',
    'open to all': 'Everyone (Students + Faculty)',
    'all': 'Everyone (Students + Faculty)',
    'students and faculty': 'Everyone (Students + Faculty)',
    'students + faculty': 'Everyone (Students + Faculty)',
}


def normalize_eligibility(value):
    return ELIGIBILITY_ALIASES.get((value or '').strip().casefold(), ELIGIBILITY_OPTIONS[2])

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    college_id = db.Column(db.String(32), unique=True, nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(16), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    branch = db.Column(db.String(12))
    joining_year = db.Column(db.Integer)
    semester = db.Column(db.String(40))
    contact_number = db.Column(db.String(24), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    registrations = db.relationship('Registration', backref='user', cascade='all, delete-orphan')

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    poster_filename = db.Column(db.String(255))
    category = db.Column(db.String(24), nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    venue = db.Column(db.String(160), nullable=False)
    organizer_name = db.Column(db.String(120), nullable=False)
    contact_information = db.Column(db.String(160), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    registration_deadline = db.Column(db.Date, nullable=False)
    eligibility = db.Column(db.String(255), default=ELIGIBILITY_OPTIONS[2])
    rules = db.Column(db.Text, default='')
    fee = db.Column(db.String(40), default='Free')
    publication_status = db.Column(db.String(16), default='Draft', nullable=False)
    registration_open = db.Column(db.Boolean, default=True, nullable=False)
    event_status = db.Column(db.String(16), default='Upcoming', nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    registrations = db.relationship('Registration', backref='event', cascade='all, delete-orphan')

class Registration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(16), default='Registered', nullable=False)
    contact_number = db.Column(db.String(24), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    semester = db.Column(db.String(40))
    __table_args__ = (UniqueConstraint('user_id', 'event_id', name='uq_registration_user_event'),)

class ApplicationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class BaseForm(FlaskForm):
    pass

class LoginForm(BaseForm):
    college_id = StringField('College ID', validators=[DataRequired(), Length(max=32)])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign in')

class RegisterForm(BaseForm):
    name = StringField('Full name', validators=[DataRequired(), Length(max=120)])
    college_id = StringField('SRN / Employee ID', validators=[DataRequired(), Length(min=5, max=32)])
    email = StringField('College email', validators=[DataRequired(), Email(), Length(max=160)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8), EqualTo('confirm_password', message='Passwords must match')])
    confirm_password = PasswordField('Confirm password', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired(), Length(max=100)])
    branch = SelectField('Branch', choices=[(x, x) for x in BRANCH_CODES], validators=[Optional()])
    joining_year = IntegerField('Joining year', validators=[Optional(), NumberRange(min=2000, max=2100)])
    semester = StringField('Semester / year', validators=[Optional(), Length(max=40)])
    contact_number = StringField('Contact number', validators=[DataRequired(), Length(min=7, max=24)])

class EventForm(BaseForm):
    title = StringField('Event title', validators=[DataRequired(), Length(max=160)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(max=10000)])
    category = SelectField('Category', choices=[(x, x) for x in CATEGORIES], validators=[DataRequired()])
    event_date = DateField('Event date', validators=[DataRequired()])
    start_time = TimeField('Start time', validators=[DataRequired()])
    end_time = TimeField('End time', validators=[DataRequired()])
    venue = StringField('Venue', validators=[DataRequired(), Length(max=160)])
    organizer_name = StringField('Organizer', validators=[DataRequired(), Length(max=120)])
    contact_information = StringField('Contact information', validators=[DataRequired(), Length(max=160)])
    capacity = IntegerField('Capacity', validators=[DataRequired(), NumberRange(min=1, max=100000)])
    registration_deadline = DateField('Registration deadline', validators=[DataRequired()])
    eligibility = SelectField('Eligibility', choices=[(value, value) for value in ELIGIBILITY_OPTIONS], default=ELIGIBILITY_OPTIONS[2], validators=[DataRequired()])
    rules = TextAreaField('Rules', validators=[Optional(), Length(max=5000)])
    fee = StringField('Fee (informational)', validators=[Optional(), Length(max=40)])
    published = BooleanField('Publish event')


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.getenv('SECRET_KEY') or secrets.token_hex(32), SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///campusconnect.db'), SQLALCHEMY_TRACK_MODIFICATIONS=False, MAX_CONTENT_LENGTH=4 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', COLLEGE_NAME=os.getenv('COLLEGE_NAME', 'CampusConnect'))
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    csrf.init_app(app)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')

    def log_action(action, description, user_id=None):
        db.session.add(ApplicationLog(action=action, description=description, user_id=user_id))
        app.logger.info('%s: %s', action, description)

    def current_user():
        user_id = session.get('user_id')
        return db.session.get(User, user_id) if user_id else None

    def event_count(event_id, lock=False):
        query = Registration.query.filter_by(event_id=event_id, status='Registered')
        return len(query.with_for_update().all()) if lock else query.count()

    def can_view_event(user, event):
        return not (user and user.role == 'Student' and normalize_eligibility(event.eligibility) == 'Faculty Only')

    def can_register(user, event):
        if not user or user.role not in ('Student', 'Faculty'):
            return False
        eligibility = normalize_eligibility(event.eligibility)
        return eligibility == ELIGIBILITY_OPTIONS[2] or eligibility == f'{user.role} Only'

    def eligibility_denial_message(user, event):
        if user.role == 'Faculty' and normalize_eligibility(event.eligibility) == 'Student Only':
            return 'This event is only available to students.'
        if user.role == 'Student' and normalize_eligibility(event.eligibility) == 'Faculty Only':
            return 'This event is only available to faculty.'
        return 'This event is only available to student and faculty accounts.'

    app.jinja_env.globals['current_user'] = current_user
    app.jinja_env.globals['event_count'] = lambda event: event_count(event.id)
    app.jinja_env.globals['today'] = date.today

    def login_required(role=None):
        def decorator(view):
            @wraps(view)
            def wrapped(*args, **kwargs):
                user = current_user()
                if not user:
                    flash('Please sign in to continue.', 'info')
                    return redirect(url_for('login', next=request.path))
                if role and user.role != role:
                    abort(403)
                return view(*args, **kwargs)
            return wrapped
        return decorator

    @app.errorhandler(403)
    def forbidden(_):
        return render_template('error.html', code=403, message='You do not have permission to view this page.'), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template('error.html', code=404, message='We could not find that page.'), 404

    @app.route('/')
    def home():
        events = Event.query.filter_by(publication_status='Published').filter(Event.event_date >= date.today()).order_by(Event.event_date).all()
        user = current_user()
        if user and user.role == 'Student':
            events = [event for event in events if can_view_event(user, event)]
        return render_template('home.html', events=events[:6])

    @app.route('/register/<role>', methods=['GET', 'POST'])
    def register(role):
        if role not in ('student', 'faculty'):
            abort(404)
        form = RegisterForm()
        if form.validate_on_submit():
            cid = form.college_id.data.strip().upper()
            if role == 'student':
                pattern = r'^\d{2}SUUBE' + r'(?:' + '|'.join(map(re.escape, BRANCH_CODES)) + r')' + r'\d{4}$'
                if not re.fullmatch(pattern, cid):
                    form.college_id.errors.append('Use the approved SRN format: YYSUUBE + configured branch code + 4 digits.')
                else:
                    form.branch.data = next((b for b in BRANCH_CODES if cid.endswith(b + cid[-4:])), form.branch.data)
                    if not form.joining_year.data:
                        form.joining_year.data = 2000 + int(cid[:2])
            elif not re.fullmatch(r'[A-Z0-9-]{4,32}', cid):
                form.college_id.errors.append('Enter a valid employee ID using letters, numbers, or hyphens.')
            if User.query.filter_by(college_id=cid).first():
                form.college_id.errors.append('That college ID is already registered.')
            if User.query.filter(func.lower(User.email) == form.email.data.strip().lower()).first():
                form.email.errors.append('That email is already registered.')
            if not form.errors:
                user = User(name=form.name.data.strip(), college_id=cid, email=form.email.data.strip().lower(), password_hash=generate_password_hash(form.password.data), role=role.title(), department=form.department.data.strip(), branch=form.branch.data if role == 'student' else None, joining_year=form.joining_year.data if role == 'student' else None, semester=form.semester.data.strip() if form.semester.data else None, contact_number=form.contact_number.data.strip())
                db.session.add(user)
                try:
                    db.session.commit()
                    log_action('user_registration', f'{role.title()} account created: {cid}', user.id)
                    db.session.commit()
                    flash('Account created. Sign in to discover campus events.', 'success')
                    return redirect(url_for('login'))
                except IntegrityError:
                    db.session.rollback()
                    flash('That college ID or email is already in use.', 'error')
        return render_template('register.html', form=form, role=role.title())

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(college_id=form.college_id.data.strip().upper()).first()
            if user and check_password_hash(user.password_hash, form.password.data):
                session.clear()
                session['user_id'] = user.id
                log_action('login_success', f'Successful login for {user.college_id}', user.id)
                db.session.commit()
                flash(f'Welcome back, {user.name.split()[0]}.', 'success')
                return redirect(url_for('admin_dashboard' if user.role == 'Admin' else 'dashboard'))
            log_action('login_failed', f'Failed login for {form.college_id.data[:32]}')
            db.session.commit()
            flash('The ID or password was not recognized.', 'error')
        return render_template('login.html', form=form)

    @app.post('/logout')
    @login_required()
    def logout():
        user = current_user()
        log_action('logout', f'User signed out: {user.college_id}', user.id)
        db.session.commit()
        session.clear()
        flash('You have been signed out.', 'info')
        return redirect(url_for('home'))

    @app.get('/events')
    def events():
        query = Event.query.filter_by(publication_status='Published')
        search = request.args.get('q', '').strip()[:120]
        category = request.args.get('category', '')
        availability = request.args.get('availability', '')
        if search:
            query = query.filter(Event.title.ilike(f'%{search}%'))
        if category in CATEGORIES:
            query = query.filter_by(category=category)
        items = query.order_by(Event.event_date, Event.start_time).all()
        user = current_user()
        if user and user.role == 'Student':
            items = [event for event in items if can_view_event(user, event)]
        if availability == 'open':
            items = [e for e in items if e.registration_open and e.registration_deadline >= date.today() and event_count(e.id) < e.capacity]
        elif availability == 'full':
            items = [e for e in items if event_count(e.id) >= e.capacity]
        return render_template('events.html', events=items, categories=CATEGORIES, search=search, category=category, availability=availability)

    @app.get('/events/<int:event_id>')
    def event_detail(event_id):
        event = db.get_or_404(Event, event_id)
        user = current_user()
        if event.publication_status != 'Published' and (not user or user.role != 'Admin'):
            abort(404)
        if not can_view_event(user, event):
            abort(404)
        registration = Registration.query.filter_by(event_id=event.id, user_id=session.get('user_id')).first() if session.get('user_id') else None
        return render_template('event_detail.html', event=event, registration=registration, eligibility_label=normalize_eligibility(event.eligibility), registration_allowed=can_register(user, event))

    @app.route('/events/create', methods=['GET', 'POST'])
    @login_required('Admin')
    def create_event():
        form = EventForm()
        if form.validate_on_submit():
            if form.end_time.data <= form.start_time.data or form.registration_deadline.data > form.event_date.data:
                flash('End time must follow start time and the deadline cannot be after the event.', 'error')
            else:
                event = Event(title=form.title.data.strip(), description=form.description.data.strip(), category=form.category.data, event_date=form.event_date.data, start_time=form.start_time.data, end_time=form.end_time.data, venue=form.venue.data.strip(), organizer_name=form.organizer_name.data.strip(), contact_information=form.contact_information.data.strip(), capacity=form.capacity.data, registration_deadline=form.registration_deadline.data, eligibility=form.eligibility.data, rules=form.rules.data or '', fee=form.fee.data or 'Free', publication_status='Published' if form.published.data else 'Draft', created_by=current_user().id)
                db.session.add(event)
                db.session.flush()
                log_action('event_created', f'Created event {event.title}', current_user().id)
                db.session.commit()
                flash('Event created successfully.', 'success')
                return redirect(url_for('admin_dashboard'))
        return render_template('event_form.html', form=form, heading='Create event')

    @app.route('/events/<int:event_id>/edit', methods=['GET', 'POST'])
    @login_required('Admin')
    def edit_event(event_id):
        if request.method == 'POST':
            event = db.session.execute(db.select(Event).where(Event.id == event_id).with_for_update()).scalar_one_or_none()
            if event is None:
                abort(404)
        else:
            event = db.get_or_404(Event, event_id)
        form = EventForm(obj=event)
        if request.method == 'GET':
            form.published.data = event.publication_status == 'Published'
            form.eligibility.data = normalize_eligibility(event.eligibility)
        if form.validate_on_submit():
            if form.end_time.data <= form.start_time.data or form.registration_deadline.data > form.event_date.data:
                flash('End time must follow start time and the deadline cannot be after the event.', 'error')
            else:
                active_registrations = event_count(event.id, lock=True)
                if form.capacity.data < active_registrations:
                    flash(f'Capacity cannot be lower than the {active_registrations} active registrations.', 'error')
                else:
                    for field in ('title','description','category','event_date','start_time','end_time','venue','organizer_name','contact_information','capacity','registration_deadline','eligibility','rules','fee'):
                        setattr(event, field, getattr(form, field).data)
                    event.publication_status = 'Published' if form.published.data else 'Draft'
                    log_action('event_modified', f'Updated event {event.title}', current_user().id)
                    db.session.commit()
                    flash('Event updated.', 'success')
                    return redirect(url_for('admin_dashboard'))
        if request.method == 'POST':
            db.session.rollback()
        return render_template('event_form.html', form=form, heading='Edit event')

    @app.post('/events/<int:event_id>/delete')
    @login_required('Admin')
    def delete_event(event_id):
        event = db.get_or_404(Event, event_id)
        if Registration.query.filter_by(event_id=event.id, status='Registered').count():
            flash('Events with active registrations cannot be deleted. Close registrations or retain the event record.', 'error')
        else:
            title = event.title
            db.session.delete(event)
            log_action('event_deleted', f'Deleted event {title}', current_user().id)
            db.session.commit()
            flash('Event deleted.', 'success')
        return redirect(url_for('admin_dashboard'))

    @app.post('/events/<int:event_id>/register')
    @login_required()
    def register_for_event(event_id):
        event = db.session.execute(db.select(Event).where(Event.id == event_id).with_for_update()).scalar_one_or_none()
        if event is None:
            abort(404)
        event_id = event.id
        user = current_user()
        existing = db.session.execute(db.select(Registration).where(Registration.user_id == user.id, Registration.event_id == event_id).with_for_update()).scalar_one_or_none()
        if event.publication_status != 'Published' or not event.registration_open:
            flash('Registration is closed for this event.', 'error')
            db.session.rollback()
        elif event.registration_deadline < date.today():
            flash('The registration deadline has passed.', 'error')
            db.session.rollback()
        elif not can_register(user, event):
            flash(eligibility_denial_message(user, event), 'error')
            db.session.rollback()
        elif existing and existing.status == 'Registered':
            flash('You are already registered for this event.', 'info')
            db.session.rollback()
        elif event_count(event.id, lock=True) >= event.capacity:
            flash('This event has reached capacity.', 'error')
            db.session.rollback()
        else:
            try:
                if existing:
                    existing.status = 'Registered'
                    existing.registration_date = datetime.utcnow()
                else:
                    db.session.add(Registration(user_id=user.id, event_id=event.id, contact_number=user.contact_number, department=user.department, semester=user.semester))
                db.session.flush()
                if event_count(event.id, lock=True) > event.capacity:
                    db.session.rollback()
                    flash('This event just filled up. Please try another event.', 'error')
                else:
                    log_action('registration_created', f'{user.college_id} registered for {event.title}', user.id)
                    db.session.commit()
                    flash('Registration confirmed. See you there!', 'success')
            except IntegrityError:
                db.session.rollback()
                flash('You already have a registration for this event.', 'info')
        return redirect(url_for('event_detail', event_id=event_id))

    @app.post('/registrations/<int:registration_id>/cancel')
    @login_required()
    def cancel_registration(registration_id):
        registration = db.get_or_404(Registration, registration_id)
        if registration.user_id != current_user().id and current_user().role != 'Admin':
            abort(403)
        if registration.status == 'Registered':
            registration.status = 'Cancelled'
            log_action('registration_cancelled', f'{registration.user.college_id} cancelled {registration.event.title}', current_user().id)
            db.session.commit()
            flash('Your registration has been cancelled.', 'success')
        return redirect(url_for('my_registrations'))

    @app.get('/my-registrations')
    @login_required()
    def my_registrations():
        user = current_user()
        registrations = Registration.query.filter_by(user_id=user.id).order_by(Registration.registration_date.desc()).all()
        if user.role == 'Student':
            registrations = [registration for registration in registrations if can_view_event(user, registration.event)]
        return render_template('my_registrations.html', registrations=registrations)

    @app.get('/dashboard')
    @login_required()
    def dashboard():
        user = current_user()
        if user.role == 'Admin':
            return redirect(url_for('admin_dashboard'))
        registrations = Registration.query.filter_by(user_id=user.id).order_by(Registration.registration_date.desc()).all()
        upcoming = Event.query.filter_by(publication_status='Published').filter(Event.event_date >= date.today()).order_by(Event.event_date).all()
        if user.role == 'Student':
            registrations = [registration for registration in registrations if can_view_event(user, registration.event)]
            upcoming = [event for event in upcoming if can_view_event(user, event)]
        return render_template('dashboard.html', registrations=registrations, upcoming=upcoming[:4])

    @app.get('/profile')
    @login_required()
    def profile():
        return render_template('profile.html', user=current_user())

    @app.get('/admin/dashboard')
    @login_required('Admin')
    def admin_dashboard():
        active = Registration.query.filter_by(status='Registered').count()
        popular = db.session.query(Event, func.count(Registration.id).label('n')).outerjoin(Registration, (Registration.event_id == Event.id) & (Registration.status == 'Registered')).group_by(Event.id).order_by(func.count(Registration.id).desc()).limit(5).all()
        recent = Registration.query.order_by(Registration.registration_date.desc()).limit(8).all()
        items = Event.query.order_by(Event.event_date.desc()).limit(12).all()
        return render_template('admin_dashboard.html', users=User.query.filter(User.role != 'Admin').count(), total_events=Event.query.count(), active=active, upcoming=Event.query.filter(Event.event_date >= date.today()).count(), completed=Event.query.filter_by(event_status='Completed').count(), popular=popular, recent=recent, events=items)

    @app.post('/admin/events/<int:event_id>/toggle-publish')
    @login_required('Admin')
    def toggle_publish(event_id):
        event = db.get_or_404(Event, event_id)
        event.publication_status = 'Draft' if event.publication_status == 'Published' else 'Published'
        log_action('event_published' if event.publication_status == 'Published' else 'event_unpublished', f'{event.title}: {event.publication_status}', current_user().id)
        db.session.commit()
        flash(f'Event is now {event.publication_status.lower()}.', 'success')
        return redirect(url_for('admin_dashboard'))

    @app.post('/admin/events/<int:event_id>/close')
    @login_required('Admin')
    def close_event(event_id):
        event = db.get_or_404(Event, event_id)
        event.registration_open = not event.registration_open
        log_action('event_closed' if not event.registration_open else 'event_reopened', f'Registration {"closed" if not event.registration_open else "reopened"}: {event.title}', current_user().id)
        db.session.commit()
        flash('Registration status updated.', 'success')
        return redirect(url_for('admin_dashboard'))

    @app.post('/admin/events/<int:event_id>/complete')
    @login_required('Admin')
    def complete_event(event_id):
        event = db.get_or_404(Event, event_id)
        event.event_status = 'Completed' if event.event_status != 'Completed' else 'Upcoming'
        db.session.commit()
        flash('Event status updated.', 'success')
        return redirect(url_for('admin_dashboard'))

    @app.get('/admin/participants')
    @login_required('Admin')
    def participants():
        query = Registration.query.join(Registration.user).join(Registration.event).distinct()
        search = request.args.get('q', '').strip()[:120]
        raw_event_id = request.args.get('event', '').strip()
        event_id = None
        invalid_event_id = False
        if raw_event_id:
            try:
                event_id = int(raw_event_id)
            except ValueError:
                invalid_event_id = True
        if search:
            pattern = f'%{search}%'
            query = query.filter((User.name.ilike(pattern)) | (User.college_id.ilike(pattern)) | (User.email.ilike(pattern)))
        if invalid_event_id:
            query = query.filter(false())
        elif event_id is not None:
            query = query.filter(Registration.event_id == event_id)
        return render_template('participants.html', registrations=query.order_by(Registration.registration_date.desc()).all(), events=Event.query.order_by(Event.title).all(), search=search, selected=event_id)

    @app.get('/admin/reports/export')
    @login_required('Admin')
    def export_csv():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Event','Name','College ID','Role','Department','Email','Contact','Semester/Year','Registration date','Status'])
        for r in Registration.query.join(Registration.user).join(Registration.event).order_by(Event.title, User.name):
            writer.writerow([r.event.title, r.user.name, r.user.college_id, r.user.role, r.department, r.user.email, r.contact_number, r.semester or '', r.registration_date.isoformat(), r.status])
        response = make_response('\ufeff' + output.getvalue())
        response.headers['Content-Type'] = 'text/csv; charset=utf-8'
        response.headers['Content-Disposition'] = 'attachment; filename=campusconnect-participants.csv'
        return response

    @app.get('/admin/logs')
    @login_required('Admin')
    def logs():
        return render_template('logs.html', logs=ApplicationLog.query.order_by(ApplicationLog.timestamp.desc()).limit(150).all())

    @app.cli.command('init-db')
    def init_db():
        db.create_all()
        click.echo('Database tables created.')

    @app.cli.command('create-admin')
    @click.option('--college-id', envvar='ADMIN_COLLEGE_ID', prompt=True)
    @click.option('--email', envvar='ADMIN_EMAIL', prompt=True)
    @click.option('--name', envvar='ADMIN_NAME', default='Campus Administrator', show_default=True)
    @click.option('--password', envvar='ADMIN_PASSWORD', prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(college_id, email, name, password):
        db.create_all()
        college_id = college_id.strip().upper()
        if len(password) < 12:
            raise click.ClickException('Admin password must contain at least 12 characters.')
        if User.query.filter((User.college_id == college_id) | (func.lower(User.email) == email.lower())).first():
            raise click.ClickException('An account with that ID or email already exists.')
        user = User(name=name.strip(), college_id=college_id, email=email.strip().lower(), password_hash=generate_password_hash(password), role='Admin', department='Administration', contact_number='Not provided')
        db.session.add(user)
        db.session.commit()
        click.echo('Administrator created.')

    return app

app = create_app()
