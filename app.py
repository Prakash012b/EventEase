# Import the required libraries
import os
import pymysql

from flask import Flask
from dotenv import load_dotenv

# Load private settings from the .env file
load_dotenv()

# Create the Flask application
app = Flask(__name__)

# Set the secret key for Flask sessions
app.secret_key = os.getenv("SECRET_KEY")


# Function to connect to the EventEase database
def get_db_connection():

    connection = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        cursorclass=pymysql.cursors.DictCursor
    )

    return connection


# Temporary homepage to test the database connection
@app.route("/")
def home():

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Check the database name
            cursor.execute("SELECT DATABASE() AS database_name")
            database = cursor.fetchone()

            # Count the available event categories
            cursor.execute("SELECT COUNT(*) AS total FROM categories")
            categories = cursor.fetchone()

        return (
            "EventEase is running successfully!<br>"
            f"Connected database: {database['database_name']}<br>"
            f"Available categories: {categories['total']}"
        )

    finally:
        connection.close()


# Run the application locally
if __name__ == "__main__":
    app.run(debug=True)