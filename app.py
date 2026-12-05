# TypeTrack - CS-27
# Main Flask application
# ELEC4 Python Case Study Project

import os

from flask import Flask, jsonify
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config import Config
from extensions import db, migrate, login_manager, csrf
from routes.auth import register_auth
from routes.classroom import classroom_api
from routes.practice_text import practice_text_api
from routes.attempt import attempt_api
from routes.dictionary import dictionary_api

# Register database models for SQLAlchemy and migrations
import models  # noqa: F401


def create_app(test_config=None):
    """Create and configure the Flask application."""

    load_dotenv()

    app = Flask(__name__)

    # Load application configuration
    app.config.from_object(Config)
    app.config.update(Config.load_settings())

    # Allow isolated configuration during automated tests
    if test_config is not None:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be configured.")

    # Create local instance directory
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize Flask extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Register authentication routes and error handlers
    register_auth(app)

    # Register classroom API routes
    app.register_blueprint(classroom_api)
    app.register_blueprint(practice_text_api)
    app.register_blueprint(attempt_api)
    app.register_blueprint(dictionary_api)

    # Basic application route
    @app.get("/")
    def home():
        return jsonify({
            "system": "TypeTrack",
            "case_study": "CS-27",
            "description": "Typing Speed and Accuracy Trainer",
            "status": "running"
        })

    # Application and database health check
    @app.get("/api/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))

            return jsonify({
                "status": "ok",
                "database": "connected"
            }), 200

        except SQLAlchemyError:
            app.logger.exception("Database connection failed.")

            return jsonify({
                "error": "Database unavailable"
            }), 503

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=8000)
