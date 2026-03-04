from functools import wraps
from flask import Blueprint, session, redirect, url_for, jsonify
from . import db
from .models import User

auth_bp = Blueprint("auth", __name__)


def login_required(f):
    """Decorator for JSON API routes — returns 401 if not authenticated."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("pages.login"))


@auth_bp.route("/me")
def me():
    user = get_current_user()
    if not user:
        return jsonify({"user": None}), 200
    return jsonify({"user": user.to_dict()}), 200
