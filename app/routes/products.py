from flask import Blueprint, request, jsonify
from app.database import execute_query, fetch_all, fetch_one

# Create a Blueprint for product-related paths
products_bp = Blueprint('products', __name__)

@products_bp.route('/', methods=['GET'])
def get_all_products():
    """
    Fetches all clothing items from the database to display on the storefront grid.
    Supports optional filtering by category via query parameters (e.g., /api/products?category=Shoes).
    """
    category = request.args.get('category')
    
    try:
        if category:
            # Fetch products filtered by a specific category
            query = "SELECT * FROM Products WHERE Category = %s ORDER BY CreatedAt DESC"
            products = fetch_all(query, (category,))
        else:
            # Fetch absolutely everything on the shelves
            query = "SELECT * FROM Products ORDER BY CreatedAt DESC"
            products = fetch_all(query)
            
        return jsonify(products), 200
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve catalog: {str(e)}"}), 500


@products_bp.route('/<int:product_id>', methods=['GET'])
def get_single_product(product_id):
    """
    Fetches detail specifications for a single item when a user clicks on it.
    """
    try:
        query = "SELECT * FROM Products WHERE ProductID = %s"
        product = fetch_one(query, (product_id,))
        
        if not product:
            return jsonify({"error": "Product not found"}), 404
            
        return jsonify(product), 200
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve product details: {str(e)}"}), 500


@products_bp.route('/add', methods=['POST'])
def add_product():
    """
    Admin utility endpoint to quickly seed or upload new outfits into the inventory.
    """
    data = request.get_json()
    
    name = data.get('name')
    description = data.get('description')
    price = data.get('price')
    stock_quantity = data.get('stockQuantity', 0)
    category = data.get('category')
    image_url = data.get('imageUrl')
    
    if not name or not price:
        return jsonify({"error": "Product name and price are strictly required"}), 400
        
    try:
        query = """
            INSERT INTO Products (Name, Description, Price, StockQuantity, Category, ImageURL)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        params = (name, description, price, stock_quantity, category, image_url)
        new_product_id = execute_query(query, params)
        
        return jsonify({
            "message": "Product added to catalog successfully!",
            "productId": new_product_id
        }), 201
    except Exception as e:
        return jsonify({"error": f"Failed to add product to database: {str(e)}"}), 500