import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

db = SQLAlchemy()

def create_app():
    load_dotenv()
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "local-dev-only-change-me")
    try:
        rate = float(os.getenv("ELECTRICITY_RATE_PER_KWH", "8.0"))
        app.config["ELECTRICITY_RATE_PER_KWH"] = max(0.0, rate)
    except ValueError:
        app.config["ELECTRICITY_RATE_PER_KWH"] = 8.0
    database_url = os.getenv("DATABASE_URL", "").strip()
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url or "sqlite:///smart_electricity_saver.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    if database_url.startswith(("mysql://", "mysql+pymysql://")):
        # TIMESTAMP columns and query boundaries must use one consistent clock.
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
            "connect_args": {"init_command": "SET time_zone = '+00:00'"}
        }
    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)
    return app
