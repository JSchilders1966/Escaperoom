from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from .. import db
from ..models import User, Room, Puzzle, PlaySession, PuzzleAttempt
from ..auth import get_current_user
from ..services.answer_checker import check_answer
from datetime import datetime

pages_bp = Blueprint("pages", __name__)


def admin_required():
    """Return current user or redirect to login."""
    user = get_current_user()
    if not user:
        return None, redirect(url_for("pages.login"))
    return user, None


# ─── Root ────────────────────────────────────────────────────────────────────

@pages_bp.route("/")
def index():
    user = get_current_user()
    if user:
        return redirect(url_for("pages.dashboard"))
    return redirect(url_for("pages.login"))


# ─── Auth ────────────────────────────────────────────────────────────────────

@pages_bp.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("pages.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            session.permanent = True
            return redirect(url_for("pages.dashboard"))
        flash("Ongeldige gebruikersnaam of wachtwoord.", "error")

    return render_template("auth/login.html")


# ─── Admin Dashboard ─────────────────────────────────────────────────────────

@pages_bp.route("/admin/")
def dashboard():
    user, redir = admin_required()
    if redir:
        return redir
    rooms = Room.query.filter_by(owner_id=user.id).order_by(Room.created_at.desc()).all()
    return render_template("admin/dashboard.html", user=user, rooms=rooms)


# ─── Rooms ───────────────────────────────────────────────────────────────────

@pages_bp.route("/admin/rooms/new", methods=["GET", "POST"])
def room_new():
    user, redir = admin_required()
    if redir:
        return redir

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Titel is verplicht.", "error")
            return render_template("admin/room_form.html", user=user, room=None)

        timer_enabled = request.form.get("timer_enabled") == "on"
        timer_minutes_raw = request.form.get("timer_minutes", "")
        timer_minutes = int(timer_minutes_raw) if timer_minutes_raw.isdigit() else None
        is_published = request.form.get("is_published") == "on"

        room = Room(
            owner_id=user.id,
            title=title,
            description=request.form.get("description", ""),
            timer_enabled=timer_enabled,
            timer_minutes=timer_minutes if timer_enabled else None,
            is_published=is_published,
        )
        db.session.add(room)
        db.session.commit()
        flash("Escape room aangemaakt!", "success")
        return redirect(url_for("pages.room_detail", room_id=room.id))

    return render_template("admin/room_form.html", user=user, room=None)


@pages_bp.route("/admin/rooms/<room_id>")
def room_detail(room_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    return render_template("admin/room_detail.html", user=user, room=room, puzzles=puzzles)


@pages_bp.route("/admin/rooms/<room_id>/edit", methods=["GET", "POST"])
def room_edit(room_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Titel is verplicht.", "error")
            return render_template("admin/room_form.html", user=user, room=room)

        timer_enabled = request.form.get("timer_enabled") == "on"
        timer_minutes_raw = request.form.get("timer_minutes", "")
        timer_minutes = int(timer_minutes_raw) if timer_minutes_raw.isdigit() else None

        room.title = title
        room.description = request.form.get("description", "")
        room.timer_enabled = timer_enabled
        room.timer_minutes = timer_minutes if timer_enabled else None
        room.is_published = request.form.get("is_published") == "on"
        room.updated_at = datetime.utcnow()
        db.session.commit()
        flash("Wijzigingen opgeslagen!", "success")
        return redirect(url_for("pages.room_detail", room_id=room.id))

    return render_template("admin/room_form.html", user=user, room=room)


@pages_bp.route("/admin/rooms/<room_id>/delete", methods=["POST"])
def room_delete(room_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    db.session.delete(room)
    db.session.commit()
    flash("Escape room verwijderd.", "info")
    return redirect(url_for("pages.dashboard"))


# ─── Puzzles ─────────────────────────────────────────────────────────────────

@pages_bp.route("/admin/rooms/<room_id>/puzzles/new", methods=["GET", "POST"])
def puzzle_new(room_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        answer = request.form.get("answer", "").strip()
        if not title or not answer:
            flash("Titel en antwoord zijn verplicht.", "error")
            return render_template("admin/puzzle_form.html", user=user, room=room, puzzle=None)

        max_order = db.session.query(db.func.max(Puzzle.order_index)).filter_by(room_id=room_id).scalar()
        next_order = (max_order or -1) + 1

        puzzle = Puzzle(
            room_id=room_id,
            order_index=next_order,
            puzzle_type=request.form.get("puzzle_type", "text"),
            title=title,
            instructions=request.form.get("instructions", ""),
            media_url=request.form.get("media_url") or None,
            media_type=request.form.get("media_type") or None,
            answer=answer,
            answer_mode=request.form.get("answer_mode", "exact"),
            hint=request.form.get("hint") or None,
        )
        db.session.add(puzzle)
        db.session.commit()
        flash("Puzzel toegevoegd!", "success")
        return redirect(url_for("pages.room_detail", room_id=room_id))

    return render_template("admin/puzzle_form.html", user=user, room=room, puzzle=None)


@pages_bp.route("/admin/rooms/<room_id>/puzzles/<puzzle_id>/edit", methods=["GET", "POST"])
def puzzle_edit(room_id, puzzle_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzle = Puzzle.query.filter_by(id=puzzle_id, room_id=room_id).first_or_404()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        answer = request.form.get("answer", "").strip()
        if not title or not answer:
            flash("Titel en antwoord zijn verplicht.", "error")
            return render_template("admin/puzzle_form.html", user=user, room=room, puzzle=puzzle)

        puzzle.puzzle_type = request.form.get("puzzle_type", "text")
        puzzle.title = title
        puzzle.instructions = request.form.get("instructions", "")
        puzzle.media_url = request.form.get("media_url") or None
        puzzle.media_type = request.form.get("media_type") or None
        puzzle.answer = answer
        puzzle.answer_mode = request.form.get("answer_mode", "exact")
        puzzle.hint = request.form.get("hint") or None
        puzzle.updated_at = datetime.utcnow()
        db.session.commit()
        flash("Puzzel bijgewerkt!", "success")
        return redirect(url_for("pages.room_detail", room_id=room_id))

    return render_template("admin/puzzle_form.html", user=user, room=room, puzzle=puzzle)


@pages_bp.route("/admin/rooms/<room_id>/puzzles/<puzzle_id>/delete", methods=["POST"])
def puzzle_delete(room_id, puzzle_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzle = Puzzle.query.filter_by(id=puzzle_id, room_id=room_id).first_or_404()
    db.session.delete(puzzle)
    db.session.commit()

    # Re-index remaining puzzles
    remaining = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    for i, p in enumerate(remaining):
        p.order_index = i
    db.session.commit()

    flash("Puzzel verwijderd.", "info")
    return redirect(url_for("pages.room_detail", room_id=room_id))


# ─── Sessions ────────────────────────────────────────────────────────────────

@pages_bp.route("/admin/rooms/<room_id>/sessions")
def sessions(room_id):
    user, redir = admin_required()
    if redir:
        return redir
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    play_sessions = PlaySession.query.filter_by(room_id=room_id).order_by(PlaySession.started_at.desc()).all()
    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()

    sessions_data = []
    for s in play_sessions:
        attempts = PuzzleAttempt.query.filter_by(session_id=s.id).all()
        puzzles_solved = len(set(a.puzzle_id for a in attempts if a.is_correct))
        sessions_data.append({
            "session": s,
            "puzzles_solved": puzzles_solved,
            "total_attempts": len(attempts),
        })

    return render_template("admin/sessions.html", user=user, room=room,
                           sessions_data=sessions_data, total_puzzles=len(puzzles))


# ─── Play Flow ───────────────────────────────────────────────────────────────
# Students access a room via /play/<room_id>
# Their session is tracked via a browser cookie: session['play_<room_id>'] = session_id

def _get_play_session(room_id: str) -> PlaySession | None:
    session_id = session.get(f"play_{room_id}")
    if not session_id:
        return None
    return db.session.get(PlaySession, session_id)


@pages_bp.route("/play/<room_id>")
def play_entry(room_id):
    room = Room.query.filter_by(id=room_id, is_published=True).first_or_404()
    s = _get_play_session(room_id)

    if s:
        if s.completed_at:
            return redirect(url_for("pages.play_complete", room_id=room_id))
        return redirect(url_for("pages.play_puzzle", room_id=room_id))

    return render_template("play/entry.html", room=room)


@pages_bp.route("/play/<room_id>/start", methods=["POST"])
def play_start(room_id):
    room = Room.query.filter_by(id=room_id, is_published=True).first_or_404()

    # Prevent creating a second session if one exists
    if _get_play_session(room_id):
        return redirect(url_for("pages.play_puzzle", room_id=room_id))

    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    if not puzzles:
        flash("Deze escape room heeft nog geen puzzels.", "error")
        return redirect(url_for("pages.play_entry", room_id=room_id))

    player_name = request.form.get("player_name", "").strip()
    if not player_name:
        flash("Vul je naam in.", "error")
        return redirect(url_for("pages.play_entry", room_id=room_id))

    ps = PlaySession(room_id=room_id, player_name=player_name)
    db.session.add(ps)
    db.session.commit()

    session[f"play_{room_id}"] = ps.id
    session.permanent = True
    return redirect(url_for("pages.play_puzzle", room_id=room_id))


@pages_bp.route("/play/<room_id>/puzzle")
def play_puzzle(room_id):
    room = Room.query.filter_by(id=room_id, is_published=True).first_or_404()
    s = _get_play_session(room_id)

    if not s:
        return redirect(url_for("pages.play_entry", room_id=room_id))
    if s.completed_at:
        return redirect(url_for("pages.play_complete", room_id=room_id))

    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()

    if s.current_puzzle_index >= len(puzzles):
        return redirect(url_for("pages.play_complete", room_id=room_id))

    puzzle = puzzles[s.current_puzzle_index]
    attempt_count = PuzzleAttempt.query.filter_by(session_id=s.id, puzzle_id=puzzle.id).count()
    feedback = session.pop("play_feedback", None)

    return render_template(
        "play/puzzle.html",
        room=room,
        puzzle=puzzle,
        play_session=s,
        current_index=s.current_puzzle_index,
        total=len(puzzles),
        attempt_count=attempt_count,
        feedback=feedback,
    )


@pages_bp.route("/play/<room_id>/answer", methods=["POST"])
def play_answer(room_id):
    room = Room.query.filter_by(id=room_id, is_published=True).first_or_404()
    s = _get_play_session(room_id)

    if not s:
        return redirect(url_for("pages.play_entry", room_id=room_id))

    # Check timer expiry
    if room.timer_enabled and room.timer_minutes:
        time_limit = room.timer_minutes * 60
        elapsed = s.elapsed_seconds + int((datetime.utcnow() - s.started_at).total_seconds())
        if elapsed >= time_limit:
            s.completed_at = datetime.utcnow()
            s.elapsed_seconds = time_limit
            db.session.commit()
            session["play_feedback"] = {"timed_out": True}
            return redirect(url_for("pages.play_complete", room_id=room_id))

    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    puzzle = puzzles[s.current_puzzle_index]
    submitted = request.form.get("answer", "").strip()

    is_correct = check_answer(submitted, puzzle.answer, puzzle.answer_mode)

    db.session.add(PuzzleAttempt(
        session_id=s.id,
        puzzle_id=puzzle.id,
        submitted_answer=submitted,
        is_correct=is_correct,
    ))

    if is_correct:
        s.elapsed_seconds += int((datetime.utcnow() - s.started_at).total_seconds())
        s.started_at = datetime.utcnow()
        next_index = s.current_puzzle_index + 1

        if next_index >= len(puzzles):
            s.completed_at = datetime.utcnow()
            s.current_puzzle_index = next_index
            db.session.commit()
            return redirect(url_for("pages.play_complete", room_id=room_id))
        else:
            s.current_puzzle_index = next_index
            db.session.commit()
            return redirect(url_for("pages.play_puzzle", room_id=room_id))
    else:
        db.session.commit()
        session["play_feedback"] = {"correct": False, "hint": puzzle.hint}
        return redirect(url_for("pages.play_puzzle", room_id=room_id))


@pages_bp.route("/play/<room_id>/complete")
def play_complete(room_id):
    room = Room.query.filter_by(id=room_id).first_or_404()
    s = _get_play_session(room_id)

    if not s:
        return redirect(url_for("pages.play_entry", room_id=room_id))

    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    attempts = PuzzleAttempt.query.filter_by(session_id=s.id).all()
    puzzles_solved = len(set(a.puzzle_id for a in attempts if a.is_correct))
    timed_out = session.pop("play_feedback", {}).get("timed_out", False)

    return render_template(
        "play/complete.html",
        room=room,
        play_session=s,
        total_puzzles=len(puzzles),
        puzzles_solved=puzzles_solved,
        total_attempts=len(attempts),
        timed_out=timed_out,
    )
