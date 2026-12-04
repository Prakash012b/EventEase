 **EventEase – Online Event Booking and Management System**

**Project Overview**

EventEase is a web-based event booking and management application developed as part of the SAP(Secure Application Programming) project.

The application is designed for college and university students who want to discover and book places at educational and campus events.

## Application Features

### Visitors
- Browse university events.
- View event details.
- Register and log in.

### Students
- Book university events.
- View existing bookings.
- Cancel confirmed bookings.

### Administrators
- Access the administrator dashboard.
- Create university events.
- View and delete eligible events.
- Review security demonstration functionality.
- Review saved ZAP security reports when available.

## Technologies Used

- Python
- Flask
- MySQL
- PyMySQL
- HTML, CSS and JavaScript
- Jinja
- Flask-WTF
- Werkzeug
- Selenium
- ZAP
- GitHub

## Repository Branches

| Branch | Description |

| main | Project overview and documentation |
| insecure | Intentionally vulnerable implementations |
| secure | Security mitigations and additional controls |

## Security Vulnerabilities

The project demonstrates:

1. SQL Injection.
2. Reflected XSS.
3. DOM-Based XSS.
4. Stored XSS.
5. Sensitive Data Exposure.

## Security Mitigations

- Parameterised SQL queries.
- Automatic HTML escaping.
- Safe DOM manipulation.
- Salted password hashing.
- Role-based access control.
- CSRF protection.
- Session management.
- HTTP security headers.
- Application logging and monitoring.



## Installation Guide

### 1. Prerequisites

Install the following software:

- Python
- MySQL Server
- MySQL Workbench
- Visual Studio Code
- GitHub Desktop
- Microsoft Bing/ Google Crome

### 2. Clone the Repository

Clone EventEase using GitHub Desktop.

Select either the secure or insecure branch.

Open the repository in Visual Studio Code.

### 3. Create a Virtual Environment

```powershell
python -m venv venv
```

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Database Setup

Open MySQL Workbench using a database administrator
connection.

Open and execute:

database/setup.sql

This creates the EventEase database and required tables.

Create a dedicated local database application account:

```sql
CREATE USER IF NOT EXISTS
'eventease_app'@'localhost'
IDENTIFIED BY 'REPLACE_WITH_LOCAL_PASSWORD';

GRANT SELECT, INSERT, UPDATE, DELETE
ON EventEase.*
TO 'eventease_app'@'localhost';
```

Replace the placeholder with a chosen local password.

### 6. Environment Configuration

Copy .env.example to a new file named .env.

Configure the following variables:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_USER=eventease_app
DB_PASSWORD=your_local_password
DB_NAME=EventEase
SECRET_KEY=your_generated_secret_key
```

Generate a local Flask secret key using:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

The .env file must not be published to GitHub.

### 7. Start the Application

```powershell
python app.py
```

Open the application:

http://127.0.0.1:5000/

### 8. Administrator Account Setup

Register a fictional account through the application.

Using an authorised MySQL administrator connection,
update the role of that account:

```sql
UPDATE EventEase.users
SET role = 'admin'
WHERE email = 'admin@example.com';
```

Replace the example email with the registered email.

Log out and log in again to access administrator
functionality.

Create sample events through the administrator
dashboard before testing event booking functionality.

## Automated Testing

Selenium and Python unittest are used for automated
functional testing.

Start the application and open a separate terminal.

Run:

```powershell
python -m unittest discover -s tests -v
```

The automated test script is available on the
secure branch.

## Security Testing

Dynamic Application Security Testing was conducted
using ZAP on the insecure and secure implementations.

Manual vulnerability demonstrations were also used
to compare application behaviour.

Saved ZAP reports must be placed in the local reports
directory if the optional administrator report viewer
is used.

## Logging and Monitoring

The secure implementation records security-related
application events in:

logs/application.log

Application logs are excluded from GitHub.

## Security Notice

The insecure branch contains intentionally vulnerable
code for educational purposes only.

The application is intended for controlled local
testing using fictional demonstration information.

The insecure implementation must not be deployed
publicly or used to process real confidential data.

## Academic Purpose

This application was developed as part of the
Secure Application Programming CA3 assignment
at the National College of Ireland.