import uuid
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from . import db


def gen_id():
    return str(uuid.uuid4())


class User(db.Model):
    __tablename__ = "user"
    id = db.Column(db.String, primary_key=True, default=gen_id)
    username = db.Column(db.String(80), unique=True, nullable=False)
    name = db.Column(db.String(255))
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    rooms = db.relationship("Room", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "name": self.name,
        }


class Room(db.Model):
    __tablename__ = "room"
    id = db.Column(db.String, primary_key=True, default=gen_id)
    owner_id = db.Column(db.String, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    timer_enabled = db.Column(db.Boolean, default=False)
    timer_minutes = db.Column(db.Integer)
    is_published = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    puzzles = db.relationship(
        "Puzzle",
        backref="room",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="Puzzle.order_index",
    )
    play_sessions = db.relationship("PlaySession", backref="room", lazy=True)

    def to_dict(self, include_puzzles=False):
        d = {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "timer_enabled": self.timer_enabled,
            "timer_minutes": self.timer_minutes,
            "is_published": self.is_published,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "puzzle_count": len(self.puzzles),
            "session_count": len(self.play_sessions),
        }
        if include_puzzles:
            d["puzzles"] = [p.to_dict() for p in self.puzzles]
        return d


class Puzzle(db.Model):
    __tablename__ = "puzzle"
    id = db.Column(db.String, primary_key=True, default=gen_id)
    room_id = db.Column(db.String, db.ForeignKey("room.id"), nullable=False)
    order_index = db.Column(db.Integer, nullable=False, default=0)
    puzzle_type = db.Column(db.String(20), nullable=False, default="text")  # text | media
    title = db.Column(db.String(255), nullable=False)
    instructions = db.Column(db.Text)
    media_url = db.Column(db.String(512))
    media_type = db.Column(db.String(10))  # image | video
    answer = db.Column(db.String(1024), nullable=False)
    answer_mode = db.Column(db.String(20), default="exact")  # exact | contains | regex
    hint = db.Column(db.String(1024))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    attempts = db.relationship("PuzzleAttempt", backref="puzzle", lazy=True)

    def to_dict(self, include_answer=False):
        d = {
            "id": self.id,
            "room_id": self.room_id,
            "order_index": self.order_index,
            "puzzle_type": self.puzzle_type,
            "title": self.title,
            "instructions": self.instructions,
            "media_url": self.media_url,
            "media_type": self.media_type,
            "answer_mode": self.answer_mode,
            "hint": self.hint,
        }
        if include_answer:
            d["answer"] = self.answer
        return d


class PlaySession(db.Model):
    __tablename__ = "play_session"
    id = db.Column(db.String, primary_key=True, default=gen_id)
    room_id = db.Column(db.String, db.ForeignKey("room.id"), nullable=False)
    player_name = db.Column(db.String(255), nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    current_puzzle_index = db.Column(db.Integer, default=0)
    elapsed_seconds = db.Column(db.Integer, default=0)

    attempts = db.relationship("PuzzleAttempt", backref="session", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "player_name": self.player_name,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "current_puzzle_index": self.current_puzzle_index,
            "elapsed_seconds": self.elapsed_seconds,
        }


class PuzzleAttempt(db.Model):
    __tablename__ = "puzzle_attempt"
    id = db.Column(db.String, primary_key=True, default=gen_id)
    session_id = db.Column(db.String, db.ForeignKey("play_session.id"), nullable=False)
    puzzle_id = db.Column(db.String, db.ForeignKey("puzzle.id"), nullable=False)
    submitted_answer = db.Column(db.Text, nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False)
    attempted_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "puzzle_id": self.puzzle_id,
            "submitted_answer": self.submitted_answer,
            "is_correct": self.is_correct,
            "attempted_at": self.attempted_at.isoformat(),
        }
