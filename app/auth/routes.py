import time
from collections import defaultdict, deque

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.forms import ChangePasswordForm, LoginForm, RegisterForm
from app.extensions import db
from app.models import User
from app.models.user import ROLE_STUDENT

auth_bp = Blueprint("auth", __name__)

# Pembatasan percobaan login sederhana (in-memory, cukup untuk MVP lokal).
_failed_logins: dict[str, deque] = defaultdict(deque)


def _login_blocked(key: str) -> bool:
    max_attempts = current_app.config["LOGIN_MAX_ATTEMPTS"]
    window = current_app.config["LOGIN_LOCKOUT_SECONDS"]
    attempts = _failed_logins[key]
    now = time.monotonic()
    while attempts and now - attempts[0] > window:
        attempts.popleft()
    return len(attempts) >= max_attempts


def _record_failed_login(key: str) -> None:
    _failed_logins[key].append(time.monotonic())


def _clear_failed_logins(key: str) -> None:
    _failed_logins.pop(key, None)


@auth_bp.route("/daftar", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(
            name=form.name.data.strip(),
            nim=form.nim.data.strip(),
            email=form.email.data.strip().lower(),
            role=ROLE_STUDENT,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Pendaftaran berhasil. Silakan login.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        key = f"{request.remote_addr}|{email}"
        if _login_blocked(key):
            flash(
                "Terlalu banyak percobaan login gagal. Coba lagi beberapa menit lagi.",
                "danger",
            )
            return render_template("auth/login.html", form=form)

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(form.password.data):
            _record_failed_login(key)
            flash("Email atau password salah.", "danger")
            return render_template("auth/login.html", form=form)
        if not user.is_active:
            flash("Akun Anda dinonaktifkan. Hubungi admin prodi.", "danger")
            return render_template("auth/login.html", form=form)

        _clear_failed_logins(key)
        login_user(user)
        flash(f"Selamat datang, {user.name}.", "success")
        next_page = request.args.get("next")
        # Hanya izinkan redirect relatif internal.
        if next_page and next_page.startswith("/") and not next_page.startswith("//"):
            return redirect(next_page)
        return redirect(url_for("index"))
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Anda telah logout.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profil")
@login_required
def profile():
    return render_template("auth/profile.html")


@auth_bp.route("/ubah-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Password saat ini salah.", "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Password berhasil diubah.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("auth/change_password.html", form=form)
