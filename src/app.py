from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
from config import Config
from models.sql_models import db
from models.mongo_models import mongo_logger
import time


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    CORS(app)

    db.init_app(app)
    mongo_logger.init_app(app)

    from routes.api import api_bp
    app.register_blueprint(api_bp)

    @app.errorhandler(Exception)
    def handle_exception(e):
        code = e.code if isinstance(e, HTTPException) else 500
        return jsonify({"error": str(e)}), code

    # Wait for MySQL to be ready, then create tables & seed MongoDB
    with app.app_context():
        for attempt in range(5):
            try:
                db.engine.connect()
                print("Connected to MySQL.")
                db.create_all()
                # Seed MongoDB with sample logs if empty
                if mongo_logger.db.logs.count_documents({}) == 0:
                    mongo_logger.log_activity(None, "SYSTEM_INIT",
                                              {"message": "System initialized."})
                    mongo_logger.log_activity(1, "USER_LOGIN",
                                              {"ip_address": "192.168.1.10"})
                    mongo_logger.log_activity(1, "PRODUCT_VIEW",
                                              {"product_id": 1})
                    mongo_logger.log_activity(2, "USER_LOGIN",
                                              {"ip_address": "192.168.1.11"})
                break
            except Exception as e:
                print(f"MySQL not ready ({e}), retrying in 5s...")
                time.sleep(5)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000)
