from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from app.database import execute_query, fetch_one

# Create a Blueprint for authentication routes
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    # Extract form values from the incoming frontend JSON payload
    full_name = data.get('fullName')
    email = data.get('email')
    phone_number = data.get('phoneNumber')
    password = data.get('password')
    
    # 1. Simple validation check
    if not all([full_name, email, phone_number, password]):
        return jsonify({"error": "Missing required registration fields"}), 400
        
    try:
        # 2. Check if the email or phone number already exists in our MySQL Users table
        check_user_query = "SELECT UserID FROM Users WHERE Email = %s OR PhoneNumber = %s"
        existing_user = fetch_one(check_user_query, (email, phone_number))
        
        if existing_user:
            return jsonify({"error": "A user with this email or phone number already exists"}), 400
            
        # 3. Hash the raw password securely before writing to disk
        password_hash = generate_password_hash(password)
        
        # 4. Execute raw SQL statement to insert the new customer
        insert_query = """
            INSERT INTO Users (FullName, Email, PhoneNumber, PasswordHash)
            VALUES (%s, %s, %s, %s)
        """
        user_id = execute_query(insert_query, (full_name, email, phone_number, password_hash))
        
        return jsonify({
            "message": "User registered successfully!",
            "userId": user_id
        }), 201
        
    except Exception as e:
        return jsonify({"error": f"Database transaction failed: {str(e)}"}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
        
    try:
        # 1. Look up the profile using the unique email string
        login_query = "SELECT UserID, FullName, Email, PasswordHash FROM Users WHERE Email = %s"
        user = fetch_one(login_query, (email,))
        
        # 2. If user exists, compare the incoming password with the stored secure hash
        if user and check_password_hash(user['PasswordHash'], password):
            return jsonify({
                "message": "Login successful!",
                "user": {
                    "id": user['UserID'],
                    "fullName": user['FullName'],
                    "email": user['Email']
                }
            }), 200
            
        # Generic security response to prevent user enumeration
        return jsonify({"error": "Invalid email or password credentials"}), 401
        
    except Exception as e:
        return jsonify({"error": f"Authentication system error: {str(e)}"}), 500
