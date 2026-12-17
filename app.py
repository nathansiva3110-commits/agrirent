import os
from flask import Flask, session
from config import Config
from db import close_db, init_db, query_all
from routes import current_user, dashboard_url_for_role
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.farmer import farmer_bp
from routes.main import main_bp
from routes.operator import operator_bp
from routes.owner import owner_bp
from seed import seed_database
from translations import get_translator


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.teardown_appcontext(close_db)

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(farmer_bp)
    app.register_blueprint(owner_bp)
    app.register_blueprint(operator_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        lang = session.get("lang", app.config.get("DEFAULT_LANG", "en"))
        user = current_user()
        notifications = []
        unread_count = 0
        dash_url = "/"
        if user:
            notifications = query_all(
                "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 8",
                (user["id"],),
            )
            unread_count = sum(1 for n in notifications if not n["is_read"])
            dash_url = dashboard_url_for_role(user["role"])
        return {
            "t": get_translator(lang),
            "lang": lang,
            "current_user": user,
            "notifications": notifications,
            "unread_count": unread_count,
            "dashboard_url": dash_url,
        }

    with app.app_context():
        init_db()
        seed_database(app.config["UPLOAD_FOLDER"])

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
