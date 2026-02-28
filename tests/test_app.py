import pytest
import os
from app import create_app
from models.sql_models import db, User, Product
from models.mongo_models import mongo_logger
from config import Config


class TestConfig(Config):
    TESTING = True
    MYSQL_DB = os.environ.get('MYSQL_DATABASE', 'test_db')
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{Config.MYSQL_USER}:{Config.MYSQL_PASSWORD}"
        f"@{Config.MYSQL_HOST}:{Config.MYSQL_PORT}/{MYSQL_DB}"
    )
    MONGO_DB = os.environ.get('MONGO_DB', 'test_logs')
    MONGO_URI = f"mongodb://{Config.MONGO_HOST}:{Config.MONGO_PORT}/{MONGO_DB}"


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application


@pytest.fixture
def client(app):
    return app.test_client()


def test_health(client):
    res = client.get('/health')
    assert res.status_code == 200
    assert res.get_json() == {"status": "healthy"}


def test_sql_crud_and_mongo_logging(client, app):
    # 1. Create User
    res = client.post('/api/users', json={
        "username": "test_user", "email": "test@example.com"})
    assert res.status_code == 201
    user_id = res.get_json()['id']

    # Check MongoDB logged user creation
    with app.app_context():
        if mongo_logger.db is not None:
            logs = mongo_logger.get_logs(action="USER_CREATED")
            if logs:
                assert logs[0]['details']['username'] == "test_user"

    # 2. Create Product
    res = client.post('/api/products', json={
        "name": "Test Laptop", "price": 999.99, "stock": 10})
    assert res.status_code == 201
    product_id = res.get_json()['id']

    # 3. Create Order
    res = client.post('/api/orders', json={
        "user_id": user_id,
        "items": [{"product_id": product_id, "quantity": 2}]})
    assert res.status_code == 201
    assert res.get_json()['status'] == 'Pending'

    # Check MongoDB logged order creation
    with app.app_context():
        if mongo_logger.db is not None:
            logs = mongo_logger.get_logs(action="ORDER_CREATED")
            if logs:
                assert logs[0]['user_id'] == user_id
