


#pip install Flask-WTF         Flask-WTF to protect the registration form 
#python -m pip install -r requirements.txt


# Import the required libraries
import os    # Import os to create the logs folder and build file paths.
import pymysql
import logging   # Import logging to record application and security events.
# Import RotatingFileHandler to prevent the log file growing indefinitely.
from logging.handlers import RotatingFileHandler

from flask import Flask,render_template,request, redirect, url_for, flash, session
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
# Allows us to preserve the original route information when creating our admin access-control.
from functools import wraps

# Import functions for displaying saved security reports.
from flask import send_from_directory, abort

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

# Set the minimum level of messages that the application will record.
app.logger.setLevel(logging.INFO)

# Build the path for the folder where log files will be stored.
log_folder = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "logs"
)

# Create the logs folder if it does not already exist.
os.makedirs(log_folder, exist_ok=True)

# Create a rotating log handler.
# The log file can grow to 1 MB before a backup file is created.
log_handler = RotatingFileHandler(
    os.path.join(log_folder, "application.log"),
    maxBytes=1024 * 1024,
    backupCount=3
)

# Define the format of each log entry.
log_format = logging.Formatter(
    "%(asctime)s - %(levelname)s - %(message)s"
)

# Apply the format to the log handler.
log_handler.setFormatter(log_format)

# Connect the handler to the Flask application logger.
app.logger.addHandler(log_handler)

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

            # Record the ID of the user who successfully logged in.
            app.logger.info(
                "User ID %s logged in successfully.",
                user["user_id"]
            )

            flash("Login successful. Welcome to EventEase!")
            return redirect(url_for("home"))
        else:
             # Record an unsuccessful login without storing the submitted password.
            app.logger.warning("Failed login attempt.")
        # Show an error when the email or password is incorrect
            return render_template(
                "login.html",
                error_message="Invalid email or password."
            )

           

    finally:
        connection.close()


# This decorator protects pages that only administrators can access.
def admin_required(route_function):

    # Preserve the original route's name and information.
    @wraps(route_function)
    def check_admin(*args, **kwargs):

        if "user_id" not in session:

            return redirect(url_for("login"))

        # Check whether the logged-in user is an administrator.
        if session.get("role") != "admin":

            # HTTP 403 means the user does not have permission.
            return "Access denied", 403

        # If the user is an admin, allow the requested page to open.
        return route_function(*args, **kwargs)

    # Return the protected version of the route.
    return check_admin

# This route displays the administrator dashboard.
@app.route("/admin")
@admin_required
def admin_dashboard():

    return render_template("admin_dashboard.html")


# Display saved ZAP security assessment reports.
@app.route("/admin/security-report/<report_type>")
def security_report(report_type):

    # Restrict security reports to administrators.
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    # Define the permitted security report files.
    reports = {
        "secure": "EventEase-Secure-ZAP-Report.html"
    }

    # Reject unknown report types.
    if report_type not in reports:
        abort(404)

    # Serve the selected report.
    response = send_from_directory(
        "reports",
        reports[report_type]
    )

    # Prevent scripts and forms inside exported reports
    # from interacting with the EventEase application.
    response.headers["Content-Security-Policy"] = (
        "sandbox; default-src 'none'; "
        "style-src 'unsafe-inline'; img-src data:"
    )

    # Prevent caching of security assessment reports.
    response.headers["Cache-Control"] = "no-store"

    return response



# Allow administrators to delete an event.
@app.route("/admin/events/delete/<int:event_id>", methods=["POST"])
@admin_required
def delete_event(event_id):

    # Connect to the database.
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Check whether the event has any bookings.
            cursor.execute("""
                SELECT COUNT(*) AS booking_count
                FROM bookings
                WHERE event_id = %s
            """, (event_id,))

            result = cursor.fetchone()

            # Do not delete an event that has booking records.
            if result["booking_count"] > 0:
                flash("This event has bookings and cannot be deleted.")
                return redirect(url_for("admin_dashboard"))

            # Delete the event if it has no bookings.
            cursor.execute("""
                DELETE FROM events
                WHERE event_id = %s
            """, (event_id,))

            # Save the deletion in MySQL.
            connection.commit()

           # Record the administrator action for security auditing.
            app.logger.warning(
                "Administrator user ID %s deleted event ID %s.",
                session["user_id"],
                event_id
            ) 

            # Check whether an event was actually deleted.
            if cursor.rowcount == 1:
                flash("Event deleted successfully.")
            else:
                flash("Event not found.")

        return redirect(url_for("admin_dashboard"))

    finally:
        # Always close the database connection.
        connection.close()


# This route allows administrators to create new events.
@app.route("/admin/events/add", methods=["GET", "POST"])
@admin_required
def add_event():

    # Connect to the EventEase database.
    connection = get_db_connection()

    try:

        # Create a database cursor to execute SQL queries.
        with connection.cursor() as cursor:

            # Check whether the form has been submitted.
            if request.method == "POST":

                # Get the submitted form values.
                # strip() removes unnecessary spaces.
                title = request.form.get("title", "").strip()
                description = request.form.get("description", "").strip()
                category_id = request.form.get("category_id", "")
                venue = request.form.get("venue", "").strip()
                event_date = request.form.get("event_date", "")
                start_time = request.form.get("start_time", "")
                end_time = request.form.get("end_time", "")
                capacity = request.form.get("capacity", "")

                # Make sure all required fields have been completed.
                if not all([
                    title, description, category_id, venue,
                    event_date, start_time, end_time, capacity
                ]):
                    flash("Please complete all event fields.")
                    return redirect(url_for("add_event"))

                # Check that the capacity is a valid whole number.
                try:
                    capacity = int(capacity)

                except (ValueError, TypeError):
                    flash("Please enter a valid capacity.")
                    return redirect(url_for("add_event"))

                # Capacity must be greater than zero.
                if capacity < 1:
                    flash("Capacity must be at least 1.")
                    return redirect(url_for("add_event"))

                # Check that the event title and venue fit the database.
                if len(title) > 150 or len(venue) > 200:
                    flash("The title or venue is too long.")
                    return redirect(url_for("add_event"))

                # Check that the selected category exists.
                cursor.execute("""
                    SELECT category_id
                    FROM categories
                    WHERE category_id = %s
                """, (category_id,))

                category = cursor.fetchone()

                if category is None:
                    flash("Please select a valid category.")
                    return redirect(url_for("add_event"))

                # Insert the new event into the database.
    
                cursor.execute("""
                    INSERT INTO events (
                        category_id,
                        title,
                        description,
                        venue,
                        event_date,
                        start_time,
                        end_time,
                        capacity,
                        created_by
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    category_id,
                    title,
                    description,
                    venue,
                    event_date,
                    start_time,
                    end_time,
                    capacity,
                    session["user_id"]
                ))

                # Saves new event permanently in MySQL.
                connection.commit()

                # Display a success message to the administrator.
                flash("Event added successfully.")

                # Return to the admin dashboard.
                return redirect(url_for("admin_dashboard"))

            # If the page is opened using GET, retrieve categories.
            cursor.execute("""
                SELECT category_id, category_name
                FROM categories
                ORDER BY category_name
            """)

            categories = cursor.fetchall()

        # Display the form and send the categories to its template.
        return render_template(
            "add_event.html",
            categories=categories
        )

    finally:

        # Always close the database connection.
        connection.close()

# Secure SQL injection demonstration.
@app.route("/sql-injection-demo", methods=["GET", "POST"])
@admin_required
def sql_injection_demo():

    # Store the results and submitted test input.
    results = []
    test_input = ""

    # Run the demonstration when the form is submitted.
    if request.method == "POST":

        # Get the input entered by the administrator.
        test_input = request.form.get("test_input", "").strip()

        # Connect to the EventEase database.
        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:

                # Secure query using a parameter placeholder.
                # User input is treated as data, not SQL instructions.
                cursor.execute(
                    """
                    SELECT event_id, title, venue
                    FROM events
                    WHERE title = %s
                    """,
                    (test_input,)
                )

                # Retrieve only records matching the submitted title.
                results = cursor.fetchall()

        finally:
            # Close the database connection.
            connection.close()

    # Display the results on the demonstration page.
    return render_template(
        "sql_injection_demo.html",
        results=results,
        test_input=test_input
    )




# Display upcoming events and allow users to search by title.
@app.route("/events")
def browse_events():

    # Get the search text submitted through the search form.
    search_term = request.args.get("search", "").strip()

    # Connect to the EventEase database.
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Use a parameterised query to safely search event titles.
            cursor.execute("""
                SELECT e.event_id, e.title, e.venue,
                       e.event_date, c.category_name
                FROM events e
                JOIN categories c
                ON e.category_id = c.category_id
                WHERE e.event_date >= CURDATE()
                AND e.title LIKE %s
                ORDER BY e.event_date
            """, (f"%{search_term}%",))

            # Retrieve the matching events.
            events = cursor.fetchall()

        # Send the events and search text to the HTML page.
        return render_template(
            "events.html",
            events=events,
            search_term=search_term
        )

    finally:
        # Close the database connection.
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


    # Allow a logged-in student to book an event.
@app.route("/events/<int:event_id>/book", methods=["POST"])
def book_event(event_id):

    # Check whether the user is logged in.
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Only students can make bookings.
    if session.get("role") != "student":
        return "Access denied", 403

    # Connect to the EventEase database.
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Find the selected event and its capacity.
            cursor.execute("""
                SELECT event_id, capacity
                FROM events
                WHERE event_id = %s
            """, (event_id,))

            event = cursor.fetchone()

            # Check whether the event exists.
            if event is None:
                return "Event not found", 404

            # Check whether this student already has a booking.
            cursor.execute("""
                SELECT booking_id, status
                FROM bookings
                WHERE user_id = %s AND event_id = %s
            """, (session["user_id"], event_id))

            existing_booking = cursor.fetchone()

            # Prevent a second active booking.
            if existing_booking and existing_booking["status"] == "confirmed":
                flash("You have already booked this event.")
                return redirect(url_for(
                    "event_details", event_id=event_id
                ))

            # Count the number of confirmed bookings.
            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM bookings
                WHERE event_id = %s AND status = 'confirmed'
            """, (event_id,))

            booking_count = cursor.fetchone()["total"]

            # Do not allow bookings when the event is full.
            if booking_count >= event["capacity"]:
                flash("Sorry, this event is fully booked.")
                return redirect(url_for(
                    "event_details", event_id=event_id
                ))

            # If the student previously cancelled, reactivate that booking.
            if existing_booking:

                cursor.execute("""
                    UPDATE bookings
                    SET status = 'confirmed',
                        booking_date = CURRENT_TIMESTAMP
                    WHERE booking_id = %s
                """, (existing_booking["booking_id"],))

            else:

                # Create a new booking for this student.
                cursor.execute("""
                    INSERT INTO bookings (user_id, event_id)
                    VALUES (%s, %s)
                """, (session["user_id"], event_id))

            # Save the booking in MySQL.
            connection.commit()

            flash("Your event booking was successful.")


            # Record the successful booking using the user and event IDs.
            app.logger.info(
                "User ID %s booked event ID %s.",
                session["user_id"],
                event_id
            )

        # Return the student to the event details page.
        return redirect(url_for(
            "event_details", event_id=event_id
        ))

    finally:
        # Close the database connection.
        connection.close()

# Display the bookings belonging to the currently logged-in student.
@app.route("/my-bookings")
def my_bookings():

    # Require the user to log in before viewing bookings.
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Only student accounts can access this page.
    if session.get("role") != "student":
        return "Access denied", 403

    # Open a connection to the EventEase database.
    connection = get_db_connection()

    try:

        # Create a database cursor for executing SQL.
        with connection.cursor() as cursor:

            # Retrieve only bookings belonging to this student.
            cursor.execute("""
                SELECT
                    b.booking_id,
                    b.booking_date,
                    b.status,
                    e.title,
                    e.venue,
                    e.event_date,
                    e.start_time,
                    e.end_time
                FROM bookings b
                JOIN events e ON b.event_id = e.event_id
                WHERE b.user_id = %s
                ORDER BY b.booking_date DESC
            """, (session["user_id"],))

            # Store the matching bookings.
            bookings = cursor.fetchall()

        # Display the student's bookings.
        return render_template(
            "my_bookings.html",
            bookings=bookings
        )

    finally:

        # Close the database connection after use.
        connection.close()

# Allow a student to cancel their own event booking.
@app.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):

    # Require the student to be logged in.
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Only student accounts can cancel bookings.
    if session.get("role") != "student":
        return "Access denied", 403

    # Open a connection to the database.
    connection = get_db_connection()

    try:

        # Create a cursor for database operations.
        with connection.cursor() as cursor:

            # Find the booking and confirm it belongs to this student.
            cursor.execute("""
                SELECT booking_id, status
                FROM bookings
                WHERE booking_id = %s
                  AND user_id = %s
            """, (
                booking_id,
                session["user_id"]
            ))

            # Retrieve the matching booking.
            booking = cursor.fetchone()

            # Reject the request if the booking does not belong to the student.
            if booking is None:
                return "Booking not found", 404

            # Prevent cancellation of a booking already cancelled.
            if booking["status"] == "cancelled":
                flash("This booking has already been cancelled.")
                return redirect(url_for("my_bookings"))

            # Update the booking status instead of deleting the record.
            cursor.execute("""
                UPDATE bookings
                SET status = 'cancelled'
                WHERE booking_id = %s
                  AND user_id = %s
            """, (
                booking_id,
                session["user_id"]
            ))

            # Save the cancellation in the database.
            connection.commit()

            # Inform the student that the cancellation succeeded.
            flash("Your booking has been cancelled.")

        # Record the successful cancellation without logging personal information.
        app.logger.info(
            "User ID %s cancelled booking ID %s.",
            session["user_id"],
            booking_id
        )

        # Return the student to their bookings page.
        return redirect(url_for("my_bookings"))

    finally:

        # Close the database connection.
        connection.close()

@app.route("/logout", methods=["POST"])
def logout():

    # Remove all information stored in the session
    session.clear()

    flash("You have been logged out successfully.")

    return redirect(url_for("home"))  


# Secure reflected XSS demonstration route.
@app.route("/xss/reflected", methods=["GET"])
def reflected_xss_demo():

    # Read the name submitted through the URL.
    name = request.args.get("name", "")

    # Pass the input to the template.
    # Jinja will automatically escape the value when displaying it.
    return render_template(
        "reflected_xss_demo.html",
        name=name
    )  


# Secure DOM-Based XSS demonstration page.
@app.route("/xss/dom", methods=["GET"])
def dom_xss_demo():

    # Display the DOM XSS demonstration template.
    return render_template("dom_xss_demo.html")


# Secure Stored XSS demonstration.
# Allows users to submit and view stored comments.
@app.route("/xss/stored", methods=["GET", "POST"])
def stored_xss_demo():

    # Connect to the EventEase database.
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Check whether a comment has been submitted.
            if request.method == "POST":

                # Retrieve the submitted comment.
                comment = request.form.get("comment", "").strip()

                # Only save comments that are not empty.
                if comment:

                    # Use parameterised SQL to prevent SQL injection.
                    cursor.execute(
                        "INSERT INTO xss_comments (comment_text) VALUES (%s)",
                        (comment,)
                    )

                    # Save the comment in the database.
                    connection.commit()

                # Prevent duplicate submissions when refreshing.
                return redirect(url_for("stored_xss_demo"))

            # Retrieve previously stored comments.
            cursor.execute("""
                SELECT comment_id, comment_text, created_at
                FROM xss_comments
                ORDER BY comment_id DESC
            """)

            comments = cursor.fetchall()

    finally:

        # Close the database connection.
        connection.close()

    # Pass the comments to the secure HTML template.
    return render_template(
        "stored_xss_demo.html",
        comments=comments
    )


# Create fictional accounts using secure password storage.
def create_secure_demo_users():

    # Connect to the EventEase database.
    connection = get_db_connection()

    # Fictional accounts used for educational testing only.
    demo_users = [
        ("demo_student", "SampleValue123"),
        ("demo_organiser", "SampleValue456")
    ]

    try:
        with connection.cursor() as cursor:

            # Process each demonstration account.
            for username, password in demo_users:

                # Check whether the account already exists.
                cursor.execute(
                    """
                    SELECT user_id
                    FROM exposure_demo_secure_users
                    WHERE username = %s
                    """,
                    (username,)
                )

                existing_user = cursor.fetchone()

                # Only insert accounts that do not exist.
                if not existing_user:

                    # Generate a salted password hash.
                    password_hash = generate_password_hash(
                        password,
                        method="scrypt:131072:8:1"
                    )

                    # Store the hash instead of the original password.
                    cursor.execute(
                        """
                        INSERT INTO exposure_demo_secure_users
                        (username, password_hash)
                        VALUES (%s, %s)
                        """,
                        (username, password_hash)
                    )

            # Save the database changes.
            connection.commit()

    finally:

        # Close the database connection.
        connection.close()

# Secure Sensitive Data Exposure demonstration.
@app.route("/sensitive-data-demo")
def sensitive_data_demo():

    # Only administrators can access the demonstration.
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    # Connect to the EventEase database.
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Retrieve only necessary account information.
            # Password hashes are not returned to the browser.
            cursor.execute("""
                SELECT user_id, username
                FROM exposure_demo_secure_users
            """)

            # Retrieve the account records.
            users = cursor.fetchall()

    finally:

        # Close the database connection.
        connection.close()

    # Display the secure demonstration page.
    return render_template(
        "sensitive_data_demo.html",
        users=users
    )



# Run the Flask development server
if __name__ == "__main__":

 # Create the secure fictional demonstration accounts.
    create_secure_demo_users()

    app.run(debug=True)