import os
import uuid
from flask import current_app
from werkzeug.datastructures import FileStorage

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg"}
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm", "ogg", "mov"}


def get_media_type(extension: str) -> str | None:
    ext = extension.lower().lstrip(".")
    if ext in ALLOWED_IMAGE_EXTENSIONS:
        return "image"
    if ext in ALLOWED_VIDEO_EXTENSIONS:
        return "video"
    return None


def save_file(file: FileStorage) -> dict:
    filename = file.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    media_type = get_media_type(ext)

    if not media_type:
        raise ValueError(f"Unsupported file type: .{ext}")

    unique_name = f"{uuid.uuid4()}.{ext}"
    upload_dir = current_app.config["UPLOAD_DIR"]
    os.makedirs(upload_dir, exist_ok=True)

    file_path = os.path.join(upload_dir, unique_name)
    file.save(file_path)

    return {
        "filename": unique_name,
        "url": f"/api/media/{unique_name}",
        "media_type": media_type,
    }


def delete_file(filename: str):
    upload_dir = current_app.config["UPLOAD_DIR"]
    file_path = os.path.join(upload_dir, filename)
    if os.path.exists(file_path):
        os.remove(file_path)
