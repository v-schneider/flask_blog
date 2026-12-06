from argon2 import PasswordHasher
from argon2.exceptions import (
    HashingError,
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import login_user, logout_user
from sqlalchemy.exc import IntegrityError

from flask_blog import db
from flask_blog.forms import LoginForm, RegistrationForm
from flask_blog.models import User

bp = Blueprint("auth", __name__, url_prefix="/auth")

ph = PasswordHasher()


@bp.route("/register", methods=("GET", "POST"))
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        error = None

        try:
            hashed_password = ph.hash(form.password.data)  # type: ignore
            user = User(
                username=form.username.data,  # type: ignore
                email=form.email.data,  # type: ignore
                password=hashed_password,
            )
            db.session.add(user)
            db.session.commit()
        except HashingError:
            error = "An unexpected error occurred. Please try again."
        except IntegrityError:
            error = "Unable to complete registration. Please try again."
        else:
            flash(
                "Your account has been created. You are now able to login.", "success"
            )
            return redirect(url_for("auth.login"))

        flash(error, "danger")

    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=("GET", "POST"))
def login():
    form = LoginForm()
    if form.validate_on_submit():
        error = None
        user = db.session.scalar(
            db.select(User).where(User.username == form.username.data)
        )

        try:
            if user and ph.verify(user.password, form.password.data):  # type: ignore
                login_user(user, remember=form.remember.data)
                next_page = request.args.get("next")
                return redirect(next_page) if next_page else redirect(url_for("index"))
            else:
                error = "Login Unsuccessful. Please check username and password."
        except VerifyMismatchError:
            error = "Login Unsuccessful. Please check username and password."
        except InvalidHashError, VerificationError:
            error = "An unexpected error occurred. Please try again."

        flash(error, "danger")

    return render_template("auth/login.html", form=form)


@bp.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("index"))
