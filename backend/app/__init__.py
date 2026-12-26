from flask import Flask, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from app.config import Config

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]
)


def create_app():
    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.faces import faces_bp
    from app.routes.recognition import recognition_bp
    from app.routes.admin import admin_bp
    from app.routes.student import student_bp

    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})
    limiter.init_app(app)

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify({
            "error": "Rate limit exceeded",
            "message": str(e.description)
        }), 429

    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(faces_bp)
    app.register_blueprint(recognition_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(student_bp)

    return app
