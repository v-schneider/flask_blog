import click

from flask_blog import db
from flask_blog.models import Post, User  # noqa: F401


@click.command("init-db")
def init_db_command():
    """Initialize the database."""
    db.create_all()
    click.echo("Database initialized.")
