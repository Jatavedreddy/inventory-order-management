from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "username": self.username,
                "email": self.email, "created_at": self.created_at.isoformat()}


class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    inventory = db.relationship('Inventory', backref='product',
                                uselist=False, cascade='all, delete-orphan')

    def to_dict(self):
        return {"id": self.id, "name": self.name,
                "price": self.price, "created_at": self.created_at.isoformat()}


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(50), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref=db.backref('orders', lazy=True,
                           cascade='all, delete-orphan'))
    items = db.relationship('OrderItem', backref='order', lazy=True,
                            cascade='all, delete-orphan')

    def to_dict(self):
        return {"id": self.id, "user_id": self.user_id, "status": self.status,
                "created_at": self.created_at.isoformat(),
                "items": [i.to_dict() for i in self.items]}


class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    product = db.relationship('Product', backref=db.backref('order_items',
                              lazy=True, cascade='all, delete-orphan'))

    def to_dict(self):
        return {"id": self.id, "order_id": self.order_id,
                "product_id": self.product_id, "quantity": self.quantity,
                "product": self.product.name if self.product else None}


class Inventory(db.Model):
    __tablename__ = 'inventory'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'),
                           unique=True, nullable=False)
    stock_level = db.Column(db.Integer, default=0, nullable=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow,
                             onupdate=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "product_id": self.product_id,
                "stock_level": self.stock_level,
                "last_updated": self.last_updated.isoformat()}
