from datetime import datetime
from .extensions import db


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    college_id = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(120), nullable=False)
    branch = db.Column(db.String(20))
    joining_year = db.Column(db.Integer)
    semester = db.Column(db.String(30))
    contact_number = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    registrations = db.relationship("Registration", back_populates="user", cascade="all, delete-orphan")


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(30), nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    venue = db.Column(db.String(180), nullable=False)
    organizer_name = db.Column(db.String(120), nullable=False)
    contact_information = db.Column(db.String(180), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    registration_deadline = db.Column(db.Date, nullable=False)
    eligibility = db.Column(db.String(255), default="All students and faculty", nullable=False)
    rules = db.Column(db.Text, default="", nullable=False)
    fee = db.Column(db.String(50), default="Free", nullable=False)
    poster_filename = db.Column(db.String(255))
    publication_status = db.Column(db.String(20), default="Draft", nullable=False)
    event_status = db.Column(db.String(20), default="Upcoming", nullable=False)
    registrations_open = db.Column(db.Boolean, default=True, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    registrations = db.relationship("Registration", back_populates="event", cascade="all, delete-orphan")

    @property
    def active_count(self):
        return Registration.query.filter_by(event_id=self.id, status="Registered").count()

    @property
    def spots_left(self):
        return max(0, self.capacity - self.active_count)


class Registration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id", ondelete="CASCADE"), nullable=False)
    registration_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default="Registered")
    contact_number = db.Column(db.String(30), nullable=False)
    department = db.Column(db.String(120), nullable=False)
    semester = db.Column(db.String(30))
    user = db.relationship("User", back_populates="registrations")
    event = db.relationship("Event", back_populates="registrations")
    __table_args__ = (db.UniqueConstraint("user_id", "event_id", name="uq_user_event"),)


class ApplicationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="SET NULL"))
    action = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    user = db.relationship("User")
