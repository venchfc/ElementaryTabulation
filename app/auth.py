from functools import wraps
from flask import session, redirect, url_for, flash, g
from .models import User


def load_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.get(user_id)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please login to continue.", "warning")
            return redirect(url_for("bp.login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = g.user
            if not user or user.role != role:
                flash("You are not allowed to access that page.", "danger")
                return redirect(url_for("bp.index"))
            return view(*args, **kwargs)

        return wrapped

    return decorator
