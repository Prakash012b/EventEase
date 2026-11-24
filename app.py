


#pip install Flask-WTF         Flask-WTF to protect the registration form 
#python -m pip install -r requirements.txt


# Import the required libraries
import os
import pymysql

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv

# Load private settings from the .env file
load_dotenv()

# Create the Flask application
app = Flask(__name__)

# Load the secret key from the private .env file
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

# Enable CSRF protection for submitted forms
csrf = CSRFProtect(app)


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


# Student registration
@app.route("/register", methods=["GET", "POST"])
def register():

    # Display the registration form when the page is first opened
    if request.method == "GET":
        return render_template("register.html")

    # Read the information submitted through the registration form
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    # Check that all required information has been provided
    if not full_name or not email or not password or not confirm_password:
        flash("Please complete all registration fields.")
        return redirect(url_for("register"))

    # Check the maximum lengths allowed by the database
    if len(full_name) > 100 or len(email) > 150:
        flash("Your name or email address is too long.")
        return redirect(url_for("register"))

    # Check that the password meets the minimum length
    if len(password) < 12 or len(password) > 128:
        flash("Your password must contain between 12 and 128 characters.")
        return redirect(url_for("register"))

    # Check that both password entries match
    if password != confirm_password:
        flash("The passwords do not match.")
        return redirect(url_for("register"))

    # Hash the password before saving it in MySQL
    password_hash = generate_password_hash(password)

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Insert a new student account using a parameterised query
            cursor.execute(
                """
                INSERT INTO users
                    (full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                """,
                (full_name, email, password_hash, "student")
            )

        # Save the new account in the database
        connection.commit()

        flash("Your account has been created successfully. You can now log in.")
        return redirect(url_for("register"))

    except pymysql.err.IntegrityError:
        # Handle duplicate email addresses without exposing database details
        connection.rollback()
        flash("An account with this email address already exists.")
        return redirect(url_for("register"))

    finally:
        # Close the database connection after the operation
        connection.close()



# Run the Flask development server
if __name__ == "__main__":
    app.run(debug=True)