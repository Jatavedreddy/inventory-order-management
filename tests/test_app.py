import pytest
from src.app import create_app
from src.models.sql_models import db, User, Product, Inventory, Order, OrderItem
from src.models.mongo_models import mongo_logger
from src.config import Config
import os

class TestConfig(Config):
    TESTING = True
    # MySQL
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'root')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DB = os.environ.get('MYSQL_DATABASE', 'test_db')
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
    
    # MongoDB
    MONGO_HOST = os.environ.get('MONGO_HOST', 'localhost')
    MONGO_PORT = int(os.environ.get('MONGO_PORT', 27017))
    MONGO_DB = os.environ.get('MONGO_DB', 'test_logs')
    MONGO_URI = f"mongodb://{MONGO_HOST}:{MONGO_PORT}/{MONGO_DB}"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    
    app.config.update({
        "TESTING": True,
    })

    with app.app_context():
        # Clean Mongo logs
        mongo_logger.db.logs.delete_many({})
        # Drop and create SQL
        db.drop_all()
        db.create_all()

    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def test_sql_crud_and_mongo_logging(client, app):
    # 1. Create User
    response = client.post('/api/users', json={
        "username": "test_user",
        "email": "test@example.com"
    })
    assert response.status_code == 201
    user_data = response.get_json()
    user_id = user_data['id']

    # Check MongoDB for User Creation Log
    with app.app_context():
        logs = mongo_logger.get_logs(action="USER_CREATED")
        assert len(logs) == 1
        assert logs[0]['details']['username'] == "test_user"
    
    # 2. Create Product
    response = client.post('/api/products', json={
        "name": "Test Laptop",
        "price": 999.99,
        "stock": 10
    })
    assert response.status_code == 201
    product_data = response.get_json()
    product_id = product_data['id']

    # 3. Create Order
    response = client.post('/api/orders', json={
        "user_id": user_id,
        "items": [
            {"product_id": product_id, "quantity": 2}
        ]
    })
    assert response.status_code == 201
    order_data = response.get_json()
    assert order_data['status'] == 'Pending'
    
    # Check MongoDB for Order Creation Log
    with app.app_context():
        logs = mongo_logger.get_logs(action="ORDER_CREATED")
        assert len(logs) == 1
        assert logs[0]['user_id'] == user_id


def test_health(client):
    response = client.get('/health')
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}
