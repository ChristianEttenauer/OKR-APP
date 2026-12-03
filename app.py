import os

from flask import Flask

from extensions import db


def status_badge_class(status):
    return {
        "Completed": "bg-success",
        "On Track": "bg-primary",
        "At Risk": "bg-warning text-dark",
        "Behind": "bg-danger",
        "Not Started": "bg-secondary",
    }.get(status, "bg-secondary")


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-change-me"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", f"sqlite:///{os.path.join(app.instance_path, 'okr.db')}"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    from routes import bp as main_bp

    app.register_blueprint(main_bp)

    app.jinja_env.globals["status_badge_class"] = status_badge_class

    with app.app_context():
        db.create_all()

    return app


if __name__ == "__main__":
    create_app().run(debug=True, host="0.0.0.0", port=5000)
