from flask import Blueprint, request, jsonify, render_template
from models.sql_models import db, User, Product, Order, OrderItem, Inventory
from models.mongo_models import mongo_logger
from datetime import datetime
from sqlalchemy import text

api_bp = Blueprint('api', __name__)

# Views
@api_bp.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@api_bp.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy"}), 200

# User CRUD
@api_bp.route('/api/login', methods=['POST'])
def login():
    data = request.json
    if not data or not data.get('username'):
        return jsonify({"error": "Missing username"}), 400
        
    username = data.get('username')
    user = User.query.filter_by(username=username).first()
    if user:
        mongo_logger.log_activity(user.id, "USER_LOGIN", {"ip_address": request.remote_addr})
        return jsonify({"message": "Logged in successfully", "user": user.to_dict()})
    return jsonify({"error": "User not found"}), 404

@api_bp.route('/api/users', methods=['POST'])
def create_user():
    data = request.json
    if not data or not data.get('username') or not data.get('email'):
        return jsonify({"error": "Missing required fields"}), 400
    
    user = User(username=data['username'], email=data['email'])
    db.session.add(user)
    db.session.commit()
    
    mongo_logger.log_activity(user.id, "USER_CREATED", {"username": user.username})
    return jsonify(user.to_dict()), 201

@api_bp.route('/api/users/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def user_operations(id):
    user = User.query.get_or_404(id)
    if request.method == 'GET':
        mongo_logger.log_activity(id, "USER_READ", {})
        return jsonify(user.to_dict())
    
    elif request.method == 'PUT':
        data = request.json
        if data.get('username'): user.username = data['username']
        if data.get('email'): user.email = data['email']
        db.session.commit()
        mongo_logger.log_activity(id, "USER_UPDATED", {"new_data": data})
        return jsonify(user.to_dict())
    
    elif request.method == 'DELETE':
        db.session.delete(user)
        db.session.commit()
        mongo_logger.log_activity(id, "USER_DELETED", {})
        return jsonify({"message": "User deleted"}), 204

# Product CRUD
@api_bp.route('/api/products', methods=['GET', 'POST'])
def manage_products():
    if request.method == 'POST':
        data = request.json
        if not data or not data.get('name') or not data.get('price'):
            return jsonify({"error": "Missing required fields"}), 400
        
        product = Product(name=data['name'], price=data['price'])
        db.session.add(product)
        db.session.commit()
        
        inventory = Inventory(product_id=product.id, stock_level=data.get('stock', 100))
        db.session.add(inventory)
        db.session.commit()

        mongo_logger.log_activity(None, "PRODUCT_CREATED", {"product_id": product.id, "name": product.name})
        return jsonify(product.to_dict()), 201
    
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 10, type=int)
    # Implement pagination using ORM
    pagination = Product.query.paginate(page=page, per_page=limit, error_out=False)
    products = pagination.items
    return jsonify([p.to_dict() for p in products])

@api_bp.route('/api/products/<int:id>', methods=['PUT', 'DELETE'])
def update_product(id):
    product = Product.query.get_or_404(id)
    if request.method == 'PUT':
        data = request.json
        if 'price' in data:
            product.price = data['price']
        db.session.commit()
        mongo_logger.log_activity(None, "PRODUCT_PRICE_UPDATED", {"product_id": product.id, "new_price": data.get('price')})
        return jsonify(product.to_dict())
    
    elif request.method == 'DELETE':
        db.session.delete(product)
        db.session.commit()
        mongo_logger.log_activity(None, "PRODUCT_DELETED", {"product_id": id})
        return jsonify({"message": "Product deleted"}), 204

# Orders CRUD
@api_bp.route('/api/orders', methods=['GET', 'POST'])
def manage_orders():
    if request.method == 'POST':
        data = request.json
        if not data or not data.get('user_id') or not data.get('items'):
            return jsonify({"error": "Missing user_id or items"}), 400
        
        user_id = data['user_id']
        items = data['items'] # List of {product_id, quantity}
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404

        order = Order(user_id=user_id, status='Pending')
        db.session.add(order)
        db.session.flush() # Get order.id

        for item in items:
            product_id = item['product_id']
            qty = item['quantity']
            # Check inventory
            inv = Inventory.query.filter_by(product_id=product_id).first()
            if not inv or inv.stock_level < qty:
                db.session.rollback()
                return jsonify({"error": f"Insufficient stock for product {product_id}"}), 400
            
            # Reduce inventory
            inv.stock_level -= qty
            
            order_item = OrderItem(order_id=order.id, product_id=product_id, quantity=qty)
            db.session.add(order_item)
            
        db.session.commit()
        
        mongo_logger.log_activity(user_id, "ORDER_CREATED", {"order_id": order.id, "items": items})
        return jsonify(order.to_dict()), 201

    orders = Order.query.all()
    return jsonify([o.to_dict() for o in orders])

@api_bp.route('/api/orders/<int:id>', methods=['GET'])
def get_order(id):
    # READ ORDER DETAILS WITH JOIN handled by ORM relationships
    order = Order.query.get_or_404(id)
    return jsonify(order.to_dict())

# Compare raw SQL vs ORM
@api_bp.route('/api/compare', methods=['GET'])
def compare_queries():
    import time
    
    # ORM Query
    start_orm = time.time()
    orm_users = User.query.all()
    orm_time = time.time() - start_orm
    
    # Raw SQL Query
    start_sql = time.time()
    raw_users = db.session.execute(text("SELECT id, username, email FROM users")).fetchall()
    sql_time = time.time() - start_sql
    
    return jsonify({
        "orm_time_seconds": round(orm_time, 6),
        "sql_time_seconds": round(sql_time, 6),
        "orm_count": len(orm_users),
        "raw_sql_count": len(raw_users),
        "insight": "Raw SQL is typically faster for reads, while ORM provides safety and developer productivity."
    })

# Activity Logs
@api_bp.route('/api/logs', methods=['GET'])
def get_logs():
    user_id = request.args.get('user_id', type=int)
    action = request.args.get('action')
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    start_date = None
    end_date = None
    if start_date_str:
        try:
            start_date = datetime.fromisoformat(start_date_str)
        except ValueError:
            pass
    if end_date_str:
        try:
            end_date = datetime.fromisoformat(end_date_str)
        except ValueError:
            pass
            
    try:
        logs = mongo_logger.get_logs(user_id=user_id, action=action, start_date=start_date, end_date=end_date)
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
