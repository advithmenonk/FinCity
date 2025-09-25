import csv
from flask import Flask, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, create_tables, insert_transactions, get_user_transactions
from datetime import datetime
import io


app = Flask(__name__)
app.secret_key = 'a_very_secret_and_long_random_key_here'

@app.route('/')
def home():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        if conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT password FROM users WHERE username = %s", (username,))
                user = cursor.fetchone()
                if user and check_password_hash(user[0], password):
                    session['username'] = username
                    return redirect(url_for('dashboard'))
        flash("Invalid username or password", 'error')
        return render_template('login.html')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        if conn:
            with conn.cursor() as cursor:
                try:
                    cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, hashed_password))
                    conn.commit()
                    session['username'] = username
                    flash("Account created successfully!", 'success')
                    return redirect(url_for('dashboard'))
                except Exception as e:
                    print(f"Error during signup: {e}")
                    flash("Username already exists", 'error')
                    return render_template('login.html')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash("You have been logged out.", 'info')
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('home'))

    username = session['username']
    
    # Get transactions from the database for the current user
    db_transactions = get_user_transactions(username)
    
    transactions = []
    # Convert tuples from database to a list of dictionaries
    for t in db_transactions:
        # The order is: transaction_date, description, amount, category
        transactions.append({
            'date': t[0].strftime('%d %b %Y'),
            'description': t[1],
            'amount': float(t[2]),
            'category': t[3]
        })

    # Initialize category totals
    category_totals = {
        'Savings': 0, 'Groceries': 0, 'Transport': 0,
        'Utilities': 0, 'Housing': 0, 'Debt': 0,
        'Uncategorized': 0
    }

    # Calculate totals for each category
    for t in transactions:
        category = t.get('category')
        amount = t.get('amount')
        if category and amount:
            if category in category_totals:
                category_totals[category] += amount
            else:
                category_totals['Uncategorized'] += amount

    # Determine the max value for scaling the buildings
    all_values = [abs(v) for v in category_totals.values()]
    max_value = max(all_values) if all_values else 1000

    return render_template(
        'dashboard.html',
        username=username,
        category_totals=category_totals,
        max_value=max_value,
        transactions=transactions
    )

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'username' not in session:
        flash('You must be logged in to upload files.', 'error')
        return redirect(url_for('login'))

    if 'csv_file' not in request.files:
        flash('No file part', 'error')
        return redirect(url_for('dashboard'))

    file = request.files['csv_file']
    
    if file.filename == '':
        flash('No selected file', 'error')
        return redirect(url_for('dashboard'))

    if file:
        try:
            stream = io.StringIO(file.stream.read().decode("utf-8-sig"), newline=None)
            
            transactions_to_insert = []
            
            header_row = []
            reader = csv.reader(stream)
            for row in reader:
                if 'Transaction Date' in row:
                    header_row = row
                    break
            
            if not header_row:
                flash('Could not find transaction header in CSV file.', 'error')
                return redirect(url_for('dashboard'))
                
            stream.seek(0)
            csv_reader = csv.DictReader(stream, fieldnames=header_row)

            for row in csv_reader:
                if row.get('Transaction Date') == 'Transaction Date':
                    break
            
            for row in csv_reader:
                if row.get('Description'):
                    transaction_date_str = row.get('Transaction Date')
                    description = row.get('Description')
                    amount_inr_str = row.get('Amount (INR)')
                    
                    try:
                        transaction_date = datetime.strptime(transaction_date_str, '%d %b %Y').date()
                        amount = float(amount_inr_str.replace(',', ''))
                        
                        # --- CORRECTED CATEGORIZATION LOGIC ---
                        category = 'Uncategorized'
                        description_lower = description.lower()

                        if 'salary' in description_lower:
                            category = 'Savings'
                        elif 'mortgage' in description_lower or 'rent' in description_lower:
                            category = 'Housing'
                        elif 'groceries' in description_lower or 'shopping' in description_lower:
                            category = 'Groceries'
                        elif 'uber' in description_lower or 'cab' in description_lower or 'taxi' in description_lower or 'ola' in description_lower:
                            category = 'Transport'
                        elif 'bill' in description_lower or 'electric' in description_lower:
                            category = 'Utilities'
                        elif 'loan' in description_lower or 'emi' in description_lower or 'card payment' in description_lower or 'credit card' in description_lower:
                            category = 'Debt'

                        transactions_to_insert.append((
                            session['username'],
                            transaction_date,
                            description,
                            amount,
                            category
                        ))
                    
                    except (ValueError, TypeError) as e:
                        print(f"Skipping row due to data conversion error: {e}. Row: {row}")
                        continue
            
            insert_transactions(transactions_to_insert)
            
            flash('CSV file uploaded and transactions saved successfully!', 'success')
            
        except Exception as e:
            flash(f"An unexpected error occurred: {e}", 'error')
            print(f"An unexpected error occurred: {e}")

    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
