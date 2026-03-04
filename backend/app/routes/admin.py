from datetime import datetime
from flask import Blueprint, jsonify, request
from .. import db
from ..models import Room, Puzzle, PlaySession, PuzzleAttempt
from ..auth import login_required, get_current_user
from ..services.file_storage import save_file

admin_bp = Blueprint("admin", __name__)


# ─── Rooms ───────────────────────────────────────────────────────────────────

@admin_bp.route("/rooms", methods=["GET"])
@login_required
def list_rooms():
    user = get_current_user()
    rooms = Room.query.filter_by(owner_id=user.id).order_by(Room.created_at.desc()).all()
    return jsonify([r.to_dict() for r in rooms])


@admin_bp.route("/rooms", methods=["POST"])
@login_required
def create_room():
    user = get_current_user()
    data = request.get_json()

    if not data or not data.get("title"):
        return jsonify({"error": "Title is required"}), 400

    room = Room(
        owner_id=user.id,
        title=data["title"],
        description=data.get("description", ""),
        timer_enabled=data.get("timer_enabled", False),
        timer_minutes=data.get("timer_minutes"),
        is_published=data.get("is_published", False),
    )
    db.session.add(room)
    db.session.commit()
    return jsonify(room.to_dict()), 201


@admin_bp.route("/rooms/<room_id>", methods=["GET"])
@login_required
def get_room(room_id):
    user = get_current_user()
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    return jsonify(room.to_dict(include_puzzles=True))


@admin_bp.route("/rooms/<room_id>", methods=["PATCH"])
@login_required
def update_room(room_id):
    user = get_current_user()
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    data = request.get_json()

    if "title" in data:
        room.title = data["title"]
    if "description" in data:
        room.description = data["description"]
    if "timer_enabled" in data:
        room.timer_enabled = data["timer_enabled"]
    if "timer_minutes" in data:
        room.timer_minutes = data["timer_minutes"]
    if "is_published" in data:
        room.is_published = data["is_published"]
    room.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify(room.to_dict())


@admin_bp.route("/rooms/<room_id>", methods=["DELETE"])
@login_required
def delete_room(room_id):
    user = get_current_user()
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    db.session.delete(room)
    db.session.commit()
    return jsonify({"ok": True})


# ─── Puzzles ─────────────────────────────────────────────────────────────────

@admin_bp.route("/rooms/<room_id>/puzzles", methods=["GET"])
@login_required
def list_puzzles(room_id):
    user = get_current_user()
    Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzles = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    return jsonify([p.to_dict(include_answer=True) for p in puzzles])


@admin_bp.route("/rooms/<room_id>/puzzles", methods=["POST"])
@login_required
def create_puzzle(room_id):
    user = get_current_user()
    Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    data = request.get_json()

    if not data or not data.get("title") or not data.get("answer"):
        return jsonify({"error": "Title and answer are required"}), 400

    max_order = db.session.query(db.func.max(Puzzle.order_index)).filter_by(room_id=room_id).scalar()
    next_order = (max_order or -1) + 1

    puzzle = Puzzle(
        room_id=room_id,
        order_index=next_order,
        puzzle_type=data.get("puzzle_type", "text"),
        title=data["title"],
        instructions=data.get("instructions", ""),
        media_url=data.get("media_url"),
        media_type=data.get("media_type"),
        answer=data["answer"],
        answer_mode=data.get("answer_mode", "exact"),
        hint=data.get("hint"),
    )
    db.session.add(puzzle)
    db.session.commit()
    return jsonify(puzzle.to_dict(include_answer=True)), 201


@admin_bp.route("/rooms/<room_id>/puzzles/reorder", methods=["PATCH"])
@login_required
def reorder_puzzles(room_id):
    user = get_current_user()
    Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    data = request.get_json()
    ordered_ids = data.get("ordered_ids", [])

    for index, puzzle_id in enumerate(ordered_ids):
        Puzzle.query.filter_by(id=puzzle_id, room_id=room_id).update({"order_index": index})

    db.session.commit()
    return jsonify({"ok": True})


@admin_bp.route("/rooms/<room_id>/puzzles/<puzzle_id>", methods=["GET"])
@login_required
def get_puzzle(room_id, puzzle_id):
    user = get_current_user()
    Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzle = Puzzle.query.filter_by(id=puzzle_id, room_id=room_id).first_or_404()
    return jsonify(puzzle.to_dict(include_answer=True))


@admin_bp.route("/rooms/<room_id>/puzzles/<puzzle_id>", methods=["PATCH"])
@login_required
def update_puzzle(room_id, puzzle_id):
    user = get_current_user()
    Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzle = Puzzle.query.filter_by(id=puzzle_id, room_id=room_id).first_or_404()
    data = request.get_json()

    fields = ["puzzle_type", "title", "instructions", "media_url", "media_type", "answer", "answer_mode", "hint"]
    for field in fields:
        if field in data:
            setattr(puzzle, field, data[field])
    puzzle.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify(puzzle.to_dict(include_answer=True))


@admin_bp.route("/rooms/<room_id>/puzzles/<puzzle_id>", methods=["DELETE"])
@login_required
def delete_puzzle(room_id, puzzle_id):
    user = get_current_user()
    Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    puzzle = Puzzle.query.filter_by(id=puzzle_id, room_id=room_id).first_or_404()
    db.session.delete(puzzle)
    db.session.commit()

    # Re-index remaining puzzles
    remaining = Puzzle.query.filter_by(room_id=room_id).order_by(Puzzle.order_index).all()
    for i, p in enumerate(remaining):
        p.order_index = i
    db.session.commit()

    return jsonify({"ok": True})


# ─── Sessions (progress) ─────────────────────────────────────────────────────

@admin_bp.route("/rooms/<room_id>/sessions", methods=["GET"])
@login_required
def list_sessions(room_id):
    user = get_current_user()
    room = Room.query.filter_by(id=room_id, owner_id=user.id).first_or_404()
    sessions = PlaySession.query.filter_by(room_id=room_id).order_by(PlaySession.started_at.desc()).all()

    result = []
    for s in sessions:
        attempts = PuzzleAttempt.query.filter_by(session_id=s.id).all()
        puzzles_solved = len(set(a.puzzle_id for a in attempts if a.is_correct))
        attempt_count = len(attempts)

        # Per-puzzle breakdown
        puzzle_breakdown = {}
        for a in attempts:
            pid = a.puzzle_id
            if pid not in puzzle_breakdown:
                puzzle_breakdown[pid] = {"attempts": 0, "correct": False, "first_correct_at": None}
            puzzle_breakdown[pid]["attempts"] += 1
            if a.is_correct and not puzzle_breakdown[pid]["correct"]:
                puzzle_breakdown[pid]["correct"] = True
                puzzle_breakdown[pid]["first_correct_at"] = a.attempted_at.isoformat()

        result.append({
            **s.to_dict(),
            "puzzles_solved": puzzles_solved,
            "total_puzzles": len(room.puzzles),
            "total_attempts": attempt_count,
            "puzzle_breakdown": puzzle_breakdown,
        })

    return jsonify(result)


# ─── Upload ──────────────────────────────────────────────────────────────────

@admin_bp.route("/upload", methods=["POST"])
@login_required
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    try:
        result = save_file(file)
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
