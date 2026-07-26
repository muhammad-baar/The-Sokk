"""
Optional: populate the database with a couple of demo sellers and products
so the home feed isn't empty on a fresh local setup.

Usage:
    python seed.py
"""
import eventlet
eventlet.monkey_patch()

from app import create_app
from app.extensions import db, bcrypt
from app.models import User, Shop, Product

app = create_app()

with app.app_context():
    if User.query.filter_by(email="amir@sokk.com").first():
        print("Demo data already exists — nothing to do.")
    else:
        amir = User(
            name="Amir Traders", email="amir@sokk.com", role="seller",
            password_hash=bcrypt.generate_password_hash("demo1234").decode("utf-8"),
        )
        layla = User(
            name="Layla Home Goods", email="layla@sokk.com", role="seller",
            password_hash=bcrypt.generate_password_hash("demo1234").decode("utf-8"),
        )
        db.session.add_all([amir, layla])
        db.session.flush()

        shop_a = Shop(owner_id=amir.id, name="Amir Electronics", categories=["Electronics", "Sports"])
        shop_b = Shop(owner_id=layla.id, name="Layla's Nest", categories=["Furniture", "Grocery"])
        db.session.add_all([shop_a, shop_b])
        db.session.flush()

        db.session.add_all([
            Product(shop_id=shop_a.id, name="Wireless Earbuds", price=45, weight="0.1kg", category="Electronics"),
            Product(shop_id=shop_a.id, name="Smart LED Bulb", price=12, weight="0.15kg", category="Electronics"),
            Product(shop_id=shop_a.id, name="Yoga Mat", price=20, weight="1kg", category="Sports"),
            Product(shop_id=shop_b.id, name="Oak Coffee Table", price=150, weight="18kg", category="Furniture"),
            Product(shop_id=shop_b.id, name="Basmati Rice 5kg", price=14, weight="5kg", category="Grocery"),
        ])
        db.session.commit()
        print("Seeded demo accounts: amir@sokk.com / layla@sokk.com — password: demo1234")
