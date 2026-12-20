import secrets
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from PIL import Image
from werkzeug.exceptions import abort

from flask_blog import db
from flask_blog.db_old import get_db
from flask_blog.forms import UpdateAccountForm

bp = Blueprint("blog", __name__)


@bp.route("/")
def index():
    db = get_db()
    posts = db.execute(
        "SELECT p.id, title, body, created, author_id, username"
        " FROM post p JOIN user u ON p.author_id = u.id"
        " ORDER BY created DESC"
    ).fetchall()
    return render_template("blog/index.html", title="Posts", posts=posts)


def save_picture(form_picture):
    random_hex = secrets.token_hex(8)
    file_extension = Path(form_picture.filename).suffix
    name = random_hex + file_extension
    if current_app.static_folder is None:
        raise RuntimeError("Static folder does not exist")
    path = Path(current_app.static_folder) / "profile_pictures" / name
    with Image.open(form_picture) as i:
        i.thumbnail((125, 125))
        i.save(path)
    return name


@bp.route("/account", methods=("GET", "POST"))
@login_required
def account():
    form = UpdateAccountForm()
    if form.validate_on_submit():
        if form.picture.data:
            # Save the new picture and remove the old one
            new_picture = save_picture(form.picture.data)
            if current_user.image_file != "default.svg":
                if current_app.static_folder is None:
                    raise RuntimeError("Static folder does not exist")

                old_picture = (
                    Path(current_app.static_folder)
                    / "profile_pictures"
                    / current_user.image_file
                )

                if old_picture.exists():
                    old_picture.unlink()

                current_user.image_file = new_picture

        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash("Your account has been updated!", "success")
        return redirect(url_for("blog.account"))
    elif request.method == "GET":
        form.username.data = current_user.username
        form.email.data = current_user.email

    image_file = url_for(
        "static", filename=f"profile_pictures/{current_user.image_file}"
    )
    return render_template(
        "blog/account.html", title="Account", form=form, image_file=image_file
    )


@bp.route("/about")
def about():
    return render_template("blog/about.html", title="About")


@bp.route("/create", methods=("GET", "POST"))
@login_required
def create():
    if request.method == "POST":
        title = request.form["title"]
        body = request.form["body"]
        error = None

        if not title:
            error = "Title is required."

        if error is not None:
            flash(error)
        else:
            db = get_db()
            db.execute(
                "INSERT INTO post (title, body, author_id) VALUES (?, ?, ?)",
                (title, body, current_user.id),
            )
            db.commit()
            return redirect(url_for("blog.index"))

    return render_template("blog/create.html")


def get_post(id, check_author=True):
    post = (
        get_db()
        .execute(
            "SELECT p.id, title, body, created, author_id, username"
            " FROM post p JOIN user u ON p.author_id = u.id"
            " WHERE p.id = ?",
            (id,),
        )
        .fetchone()
    )

    if post is None:
        abort(404, f"Post id {id} doesn't exist.")

    if check_author and post["author_id"] != g.user["id"]:
        abort(403)

    return post


@bp.route("/<int:id>/update", methods=("GET", "POST"))
@login_required
def update(id):
    post = get_post(id)

    if request.method == "POST":
        title = request.form["title"]
        body = request.form["body"]
        error = None

        if not title:
            error = "Title is required."

        if error is not None:
            flash(error)
        else:
            db = get_db()
            db.execute(
                "UPDATE post SET title = ?, body = ? WHERE id = ?", (title, body, id)
            )
            db.commit()
            return redirect(url_for("blog.index"))

    return render_template("blog/update.html", post=post)


@bp.route("/<int:id>/delete", methods=("POST",))
@login_required
def delete(id):
    get_post(id)  # check author
    db = get_db()
    db.execute("DELETE FROM post WHERE id = ?", (id,))
    db.commit()
    return redirect(url_for("blog.index"))
