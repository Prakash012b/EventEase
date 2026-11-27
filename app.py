


#pip install Flask-WTF         Flask-WTF to protect the registration form 
#python -m pip install -r requirements.txt


# Import the required libraries
import os
import pymysql

from flask import Flask,render_template,request, redirect, url_for, flash, session
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Load private settings from the .env file
load_dotenv()

# Create the Flask application
app = Flask(__name__)

# Load the secret key from the private .env file
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

# Session cookie security settings
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False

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


@app.route("/login", methods=["GET", "POST"])
def login():

    # Display the login page
    if request.method == "GET":
        return render_template("login.html")

    # Get the submitted login details
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    # Check that both fields have been completed
    if not email or not password:
        return render_template(
            "login.html",
            error_message="Please enter your email and password."
        )

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Find the account using its email address
            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash, role
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

        # Check the submitted password against the stored hash
        if user and check_password_hash(
            user["password_hash"], password
        ):

            # Clear any previous session data
            session.clear()

            # Store the authenticated user's information
            session["user_id"] = user["user_id"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]

            flash("Login successful. Welcome to EventEase!")
            return redirect(url_for("home"))
        else:
        # Show an error when the email or password is incorrect
            return render_template(
                "login.html",
                error_message="Invalid email or password."
            )

    finally:
        connection.close()


@app.route("/events")
def browse_events():

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT e.event_id, e.title, e.venue,
                       e.event_date, c.category_name
                FROM events e
                JOIN categories c
                ON e.category_id = c.category_id
                WHERE e.event_date >= CURDATE()
                ORDER BY e.event_date
            """)

            events = cursor.fetchall()

        return render_template("events.html", events=events)

    finally:
        connection.close()

@app.route("/events/<int:event_id>")
def event_details(event_id):

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT e.*, c.category_name
                FROM events e
                JOIN categories c
                ON e.category_id = c.category_id
                WHERE e.event_id = %s
            """, (event_id,))

            event = cursor.fetchone()

        if event is None:
            return "Event not found", 404

        return render_template("event_details.html", event=event)

    finally:
        connection.close()


@app.route("/logout", methods=["POST"])
def logout():

    # Remove all information stored in the session
    session.clear()

    flash("You have been logged out successfully.")

    return redirect(url_for("home"))    


# Run the Flask development server
if __name__ == "__main__":
    app.run(debug=True)