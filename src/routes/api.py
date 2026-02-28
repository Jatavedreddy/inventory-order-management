from flask import Blueprint, request, jsonify, render_template
from models.sql_models import db, User, Product, Order, OrderItem, Inventory
from models.mongo_models import mongo_logger
from datetime import datetime
from sqlalchemy import text
import time

api_bp = Blueprint('api', __name__)


# --- Pages ---

@api_bp.route('/')
def index():
    return render_template('index.html')


@api_bp.route('/health')
def health_check():
    return jsonify({"status": "healthy"}), 200


# --- User CRUD ---

@api_bp.route('/api/login', methods=['POST'])
def login():
    data = request.json
    if not data or not data.get('username'):
        return jsonify({"error": "Missing username"}), 400
    user = User.query.filter_by(username=data['username']).first()
    if not user:
        return jsonify({"error": "User not found"}), 404
    mongo_logger.log_activity(user.id, "USER_LOGIN",
                              {"ip_address": request.remote_addr})
    return jsonify({"message": "Logged in successfully", "user": user.to_dict()})


@api_bp.route('/api/users', methods=['GET', 'POST'])
def manage_users():
    if request.method == 'POST':
        data = request.json
        if not data or not data.get('username') or not data.get('email'):
            return jsonify({"error": "Missing required fields"}), 400
        user = User(username=data['username'], email=data['email'])
        db.session.add(user)
        db.session.commit()
        mongo_logger.log_activity(user.id, "USER_CREATED",
                                  {"username": user.username})
        return jsonify(user.to_dict()), 201

    return jsonify([u.to_dict() for u in User.query.all()])


@api_bp.route('/api/users/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def user_operations(id):
    user = User.query.get_or_404(id)

    if request.method == 'GET':
        mongo_logger.log_activity(id, "USER_READ", {})
        return jsonify(user.to_dict())

    if request.method == 'PUT':
        data = request.json
        if data.get('username'):
            user.username = data['username']
        if data.get('email'):
            user.email = data['email']
        db.session.commit()
        mongo_logger.log_activity(id, "USER_UPDATED", {"new_data": data})
        return jsonify(user.to_dict())

    # DELETE
    db.session.delete(user)
    db.session.commit()
    mongo_logger.log_activity(id, "USER_DELETED", {})
    return jsonify({"message": "User deleted"}), 204


# --- Product CRUD ---

@api_bp.route('/api/products', methods=['GET', 'POST'])
def manage_products():
    if request.method == 'POST':
        data = request.json
        if not data or not data.get('name') or not data.get('price'):
            return jsonify({"error": "Missing required fields"}), 400
        product = Product(name=data['name'], price=data['price'])
        db.session.add(product)
        db.session.commit()
        inventory = Inventory(product_id=product.id,
                              stock_level=data.get('stock', 100))
        db.session.add(inventory)
        db.session.commit()
        mongo_logger.log_activity(None, "PRODUCT_CREATED",
                                  {"product_id": product.id, "name": product.name})
        return jsonify(product.to_dict()), 201

    # GET with pagination
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    products = Product.query.paginate(page=page, per_page=limit,
                                      error_out=False).items
    return jsonify([p.to_dict() for p in products])


@api_bp.route('/api/products/<int:id>', methods=['PUT', 'DELETE'])
def update_product(id):
    product = Product.query.get_or_404(id)

    if request.method == 'PUT':
        data = request.json
        if 'price' in data:
            product.price = data['price']
        db.session.commit()
        mongo_logger.log_activity(None, "PRODUCT_PRICE_UPDATED",
                                  {"product_id": product.id,
                                   "new_price": data.get('price')})
        return jsonify(product.to_dict())

    # DELETE
    db.session.delete(product)
    db.session.commit()
    mongo_logger.log_activity(None, "PRODUCT_DELETED", {"product_id": id})
    return jsonify({"message": "Product deleted"}), 204


# --- Order CRUD ---

@api_bp.route('/api/orders', methods=['GET', 'POST'])
def manage_orders():
    if request.method == 'POST':
        data = request.json
        if not data or not data.get('user_id') or not data.get('items'):
            return jsonify({"error": "Missing user_id or items"}), 400

        user = User.query.get(data['user_id'])
        if not user:
            return jsonify({"error": "User not found"}), 404

        order = Order(user_id=data['user_id'], status='Pending')
        db.session.add(order)
        db.session.flush()

        for item in data['items']:
            inv = Inventory.query.filter_by(product_id=item['product_id']).first()
            if not inv or inv.stock_level < item['quantity']:
                db.session.rollback()
                return jsonify({"error": f"Insufficient stock for product {item['product_id']}"}), 400
            inv.stock_level -= item['quantity']
            db.session.add(OrderItem(order_id=order.id,
                                     product_id=item['product_id'],
                                     quantity=item['quantity']))

        db.session.commit()
        mongo_logger.log_activity(data['user_id'], "ORDER_CREATED",
                                  {"order_id": order.id, "items": data['items']})
        return jsonify(order.to_dict()), 201

    return jsonify([o.to_dict() for o in Order.query.all()])


@api_bp.route('/api/orders/<int:id>')
def get_order(id):
    return jsonify(Order.query.get_or_404(id).to_dict())


# --- Raw SQL vs ORM comparison ---

@api_bp.route('/api/compare')
def compare_queries():
    start_orm = time.time()
    orm_users = User.query.all()
    orm_time = time.time() - start_orm

    start_sql = time.time()
    raw_users = db.session.execute(
        text("SELECT id, username, email FROM users")).fetchall()
    sql_time = time.time() - start_sql

    return jsonify({
        "orm_time_seconds": round(orm_time, 6),
        "sql_time_seconds": round(sql_time, 6),
        "orm_count": len(orm_users),
        "raw_sql_count": len(raw_users),
        "insight": "Raw SQL is typically faster for reads, "
                   "while ORM provides safety and developer productivity."
    })


# --- Activity Logs (MongoDB) ---

@api_bp.route('/api/logs')
def get_logs():
    user_id = request.args.get('user_id', type=int)
    action = request.args.get('action')

    # Parse optional date filters
    start_date = end_date = None
    try:
        if request.args.get('start_date'):
            start_date = datetime.fromisoformat(request.args['start_date'])
        if request.args.get('end_date'):
            end_date = datetime.fromisoformat(request.args['end_date'])
    except ValueError:
        pass

    try:
        logs = mongo_logger.get_logs(user_id=user_id, action=action,
                                     start_date=start_date, end_date=end_date)
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
