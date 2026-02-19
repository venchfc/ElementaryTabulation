import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect


db = SQLAlchemy()
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///tabulation.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")

    db.init_app(app)
    csrf.init_app(app)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    from . import routes
    app.register_blueprint(routes.bp)

    with app.app_context():
        from .models import User
        db.create_all()
        if not User.query.filter_by(is_main_admin=True).first():
            admin = User(username="admin", role="admin", is_main_admin=True)
            admin.set_password("admin123")
            db.session.add(admin)
            db.session.commit()

    return app
