from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_mail import Mail
from .config import Config

db = SQLAlchemy()
migrate = Migrate()
mail = Mail()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)

    # Register blueprints
    from .auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.play import play_bp
    from .routes.media import media_bp
    from .routes.pages import pages_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(play_bp, url_prefix="/api/play")
    app.register_blueprint(media_bp, url_prefix="/api")
    app.register_blueprint(pages_bp)  # No prefix — serves HTML pages

    return app
