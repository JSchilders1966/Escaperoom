from flask import Blueprint

# Play flow is handled entirely by the pages blueprint (server-side HTML).
# This blueprint is kept as a stub so __init__.py can still import it.
play_bp = Blueprint("play", __name__)
