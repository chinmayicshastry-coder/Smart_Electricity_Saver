import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

db = SQLAlchemy()

def create_app():
    load_dotenv()
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "local-dev-only-change-me")
    database_url = os.getenv("DATABASE_URL", "").strip()
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url or "sqlite:///smart_electricity_saver.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    from .routes import bp
    app.register_blueprint(bp)
    return app
