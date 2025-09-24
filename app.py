import os
from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, JWTManager, get_jwt_identity

# Initialize the Flask application
app = Flask(__name__)
CORS(app) # Enables CORS for all routes
app.config["JWT_SECRET_KEY"] = "your-super-secret-key-replace-me"  # Change this!
jwt = JWTManager(app)

# Database configuration
db_config = {
    'user': 'root',
    'password': 'advith@123',
    'host': 'localhost',
    'database': 'financity_db'
}

# Simple dictionary-based categorization engine
CATEGORIES = {
    'Housing': ['rent', 'mortgage'],
    'Groceries': ['supermarket', 'grocery', 'whole foods', 'trader joes'],
    'Entertainment': ['cinema', 'spotify', 'netflix', 'amazon prime', 'movie', 'ticketmaster'],
    'Transport': ['uber', 'lyft', 'gas station', 'petrol', 'train', 'bus'],
    'Utilities': ['utility', 'electricity', 'internet', 'water', 'gas'],
    'Food': ['restaurant', 'cafe', 'starbucks', 'mcdonalds', 'kfc']
}

def get_category_from_description(description):
    """Assigns a category based on keywords in the transaction description."""
    desc = description.lower()
    for category, keywords in CATEGORIES.items():
        if any(keyword in desc for keyword in keywords):
            return category
    return 'Other'

### API Endpoints ###

@app.route("/register", methods=["POST"])
def register():
    username = request.json.get("username", None)
    password = request.json.get("password", None)
    
    if not username or not password:
        return jsonify({"msg": "Username and password are required"}), 400
    
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor()
    
    hashed_password = generate_password_hash(password)
    
    try:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, hashed_password))
        conn.commit()
        return jsonify({"msg": "User created successfully"}), 201
    except mysql.connector.Error as err:
        return jsonify({"msg": f"Error: {err.msg}"}), 500
    finally:
        cursor.close()
        conn.close()

@app.route("/login", methods=["POST"])
def login():
    username = request.json.get("username", None)
    password = request.json.get("password", None)
    
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, password_hash FROM users WHERE username = %s", (username,))
    user = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        access_token = create_access_token(identity=user['id'])
        return jsonify(access_token=access_token)
    else:
        return jsonify({"msg": "Bad username or password"}), 401

@app.route("/upload", methods=["POST"])
@jwt_required()
def upload_file():
    current_user_id = get_jwt_identity()
    file = request.files.get('file')

    if not file:
        return jsonify({"msg": "No file part in the request"}), 400
    
    # Use pandas to read the CSV and process it
    try:
        df = pd.read_csv(file)
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        
        for index, row in df.iterrows():
            description = row['Description']
            amount = row['Amount']
            transaction_date = row['Date'] # Assuming a Date column
            category = get_category_from_description(description)
            
            sql = "INSERT INTO transactions (user_id, transaction_date, description, amount, category) VALUES (%s, %s, %s, %s, %s)"
            val = (current_user_id, transaction_date, description, amount, category)
            cursor.execute(sql, val)
        
        conn.commit()
        return jsonify({"msg": "Transactions processed successfully"}), 200
        
    except Exception as e:
        return jsonify({"msg": f"An error occurred: {e}"}), 500
    finally:
        cursor.close()
        conn.close()

@app.route("/data", methods=["GET"])
@jwt_required()
def get_user_data():
    current_user_id = get_jwt_identity()

    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    
    # Aggregate expenses by category
    cursor.execute("""
        SELECT category, SUM(amount) AS total_spent
        FROM transactions
        WHERE user_id = %s AND amount < 0
        GROUP BY category;
    """, (current_user_id,))
    spending_data = cursor.fetchall()
    
    # Calculate debt (sum of all negative transactions)
    cursor.execute("""
        SELECT SUM(amount) AS total_debt
        FROM transactions
        WHERE user_id = %s AND amount < 0;
    """, (current_user_id,))
    total_debt = cursor.fetchone()['total_debt']
    
    cursor.close()
    conn.close()
    
    return jsonify({
        "spending_by_category": spending_data,
        "total_debt": abs(total_debt) if total_debt else 0
    })

if __name__ == "__main__":
    app.run(debug=True)