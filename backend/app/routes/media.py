import os
import mimetypes
from flask import Blueprint, current_app, send_file, abort

media_bp = Blueprint("media", __name__)


@media_bp.route("/media/<filename>")
def serve_media(filename):
    # Prevent directory traversal
    filename = os.path.basename(filename)
    upload_dir = current_app.config["UPLOAD_DIR"]
    file_path = os.path.join(upload_dir, filename)

    if not os.path.exists(file_path):
        abort(404)

    mime_type, _ = mimetypes.guess_type(file_path)
    return send_file(file_path, mimetype=mime_type or "application/octet-stream")
