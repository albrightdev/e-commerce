import os
from flask import Flask
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    CORS(app)  
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-25flow')
    
    # 1. Register Auth Routes
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    
    # 2. Register Product Routes
    from app.routes.products import products_bp
    app.register_blueprint(products_bp, url_prefix='/api/products')
    
    # 3. Register M-Pesa Routes
    from app.routes.mpesa import mpesa_bp
    app.register_blueprint(mpesa_bp, url_prefix='/api/mpesa')
    
    return app