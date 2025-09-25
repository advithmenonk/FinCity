import mysql.connector

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            database="fincity_db",
            user="root",
            password="advith@123",
            host="localhost"
        )
        return conn
    except mysql.connector.Error as e:
        print(f"Error connecting to the database: {e}")
        return None

def create_tables():
    conn = get_db_connection()
    if conn:
        with conn.cursor() as cursor:
            # Table for users
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    username VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL
                );
            """)

            # Table for transactions, including the 'category' column
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    username VARCHAR(255) NOT NULL,
                    transaction_date DATE NOT NULL,
                    description TEXT NOT NULL,
                    amount DECIMAL(15, 2) NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    FOREIGN KEY (username) REFERENCES users(username)
                );
            """)
        conn.commit()
        conn.close()

def insert_transactions(transactions_data):
    conn = get_db_connection()
    if conn:
        with conn.cursor() as cursor:
            try:
                sql = "INSERT INTO transactions (username, transaction_date, description, amount, category) VALUES (%s, %s, %s, %s, %s)"
                cursor.executemany(sql, transactions_data)
                conn.commit()
            except mysql.connector.Error as e:
                print(f"Error inserting transactions: {e}")
                conn.rollback()
        conn.close()

def get_user_transactions(username):
    conn = get_db_connection()
    if conn:
        with conn.cursor() as cursor:
            try:
                # Correctly selects transaction_date, description, amount, and category
                cursor.execute(
                    "SELECT transaction_date, description, amount, category FROM transactions WHERE username = %s ORDER BY transaction_date DESC",
                    (username,)
                )
                return cursor.fetchall()
            except mysql.connector.Error as e:
                print(f"Error fetching transactions: {e}")
    return []