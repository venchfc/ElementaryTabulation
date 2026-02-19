from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from . import db


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_main_admin = db.Column(db.Boolean, default=False)

    scores = db.relationship("Score", backref="judge", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_closed = db.Column(db.Boolean, default=False)

    competitions = db.relationship("Competition", backref="event", lazy=True)


class Competition(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False)


class Contestant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    number = db.Column(db.String(20), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    photo_url = db.Column(db.String(255), nullable=True)

    scores = db.relationship("Score", backref="contestant", lazy=True)


class Criterion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    weight = db.Column(db.Float, default=0)
    is_active = db.Column(db.Boolean, default=False)
    is_locked = db.Column(db.Boolean, default=False)

    scores = db.relationship("Score", backref="criterion", lazy=True)


class Score(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    judge_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    contestant_id = db.Column(db.Integer, db.ForeignKey("contestant.id"), nullable=False)
    criterion_id = db.Column(db.Integer, db.ForeignKey("criterion.id"), nullable=False)
    value = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("judge_id", "contestant_id", "criterion_id", name="uq_score"),
    )


class AppSetting(db.Model):
    key = db.Column(db.String(120), primary_key=True)
    value = db.Column(db.String(120), nullable=False)
