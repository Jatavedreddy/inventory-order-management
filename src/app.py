from flask import Flask
from config import Config
from models.sql_models import db
from models.mongo_models import mongo_logger
from routes.api import api_bp
from flask_cors import CORS
import time
from sqlalchemy import text

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app)

    db.init_app(app)
    mongo_logger.init_app(app)

    app.register_blueprint(api_bp)

    with app.app_context():
        retries = 5
        while retries > 0:
            try:
                # Try to connect to MySQL
                db.engine.connect()
                print("Connected to MySQL Database.")
                db.create_all()
                
                # Seed MongoDB if empty
                if mongo_logger.db.logs.count_documents({}) == 0:
                    print("Seeding MongoDB with initial activity logs...")
                    mongo_logger.log_activity(None, "SYSTEM_INIT", {"message": "Inventory management system initialized."})
                    mongo_logger.log_activity(1, "USER_LOGIN", {"ip_address": "192.168.1.10"})
                    mongo_logger.log_activity(1, "PRODUCT_VIEW", {"product_id": 1, "product_name": "Laptop"})
                    mongo_logger.log_activity(2, "USER_LOGIN", {"ip_address": "192.168.1.11"})
                    
                break
            except Exception as e:
                print(f"Error connecting to MySQL: {e}. Retrying in 5 seconds...")
                retries -= 1
                time.sleep(5)
                
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000)
