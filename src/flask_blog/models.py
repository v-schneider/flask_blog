from datetime import UTC, datetime

from flask_login import UserMixin
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from flask_blog import db, login_manager


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class User(db.Model, UserMixin):
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(225), nullable=False)
    image_file: Mapped[str] = mapped_column(
        String(20), nullable=False, default="default.jpg"
    )
    posts: Mapped[list[Post]] = relationship(back_populates="author")

    def __init__(
        self,
        username: str,
        email: str,
        password: str,
        image_file: str | None = None,
    ) -> None:
        self.username = username
        self.email = email
        self.password = password

        if image_file is not None:
            self.image_file = image_file

    def __repr__(self):
        return f"User('{self.username}', '{self.email}')"


class Post(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    date_posted: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    author: Mapped[User] = relationship(back_populates="posts")

    def __init__(
        self,
        title: str,
        content: str,
        user_id: int,
        date_posted: datetime | None = None,
    ) -> None:
        self.title = title
        self.content = content
        self.user_id = user_id

        if date_posted is not None:
            self.date_posted = date_posted

    def __repr__(self):
        return f"Post('{self.title}', '{self.date_posted}')"
