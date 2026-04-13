# This file defines the Flask application factory for the backend API.
# It sets up CORS, rate limiting, and registers the API routes.

from flask import Flask
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from backend.api.routes import api_bp

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def create_app():
    """
    Application factory. Creates and configures the Flask app.
    """
    app = Flask(__name__)

    # Maximum upload size — Flask will reject anything larger with a 413 error
    app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_BYTES

    # Rate limiter storage — memory is fine for development
    app.config["RATELIMIT_STORAGE_URI"] = "memory://"

    # Allow requests from any origin — fine for development
    # In production you would restrict this to your frontend's domain
    CORS(app)

    # Rate limiter — identifies clients by their IP address
    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=[]  # No global limit — we apply limits per route
    )

    # Apply a specific limit to the analyse endpoint
    limiter.limit("5 per minute")(api_bp)

    # Register the Blueprint — this connects all routes to the app
    app.register_blueprint(api_bp)

    return app