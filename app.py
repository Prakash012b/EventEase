






# Import the required libraries
import os
import pymysql

from flask import Flask, render_template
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

                        # Retrieve all available event categories
            cursor.execute("""
                SELECT category_id, category_name
                FROM categories
                ORDER BY category_name
            """)

            # Store the returned category records
            categories = cursor.fetchall()

        # Display the homepage and provide its category data
        return render_template(
            "index.html",
            categories=categories
        )

    finally:

        # Always close the database connection
        connection.close()


# Run the Flask development server
if __name__ == "__main__":
    app.run(debug=True)