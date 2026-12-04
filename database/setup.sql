-- EventEase Database Setup
-- Secure Application Programming CA3

-- Create the application database.
CREATE DATABASE IF NOT EXISTS EventEase
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE EventEase;


-- 1. Users Table

CREATE TABLE IF NOT EXISTS users (
    user_id INT NOT NULL AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('student', 'admin') DEFAULT 'student',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (user_id),
    UNIQUE KEY email (email)
);


-- 2. Categories Table

CREATE TABLE IF NOT EXISTS categories (
    category_id INT NOT NULL AUTO_INCREMENT,
    category_name VARCHAR(100) NOT NULL,

    PRIMARY KEY (category_id),
    UNIQUE KEY category_name (category_name)
);


-- 3. Events Table

CREATE TABLE IF NOT EXISTS events (
    event_id INT NOT NULL AUTO_INCREMENT,
    category_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    venue VARCHAR(200) NOT NULL,
    event_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    capacity INT NOT NULL,
    created_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (event_id),

    CONSTRAINT fk_event_category
        FOREIGN KEY (category_id)
        REFERENCES categories(category_id),

    CONSTRAINT fk_event_creator
        FOREIGN KEY (created_by)
        REFERENCES users(user_id),

    CONSTRAINT chk_event_capacity
        CHECK (capacity > 0)
);


-- 4. Bookings Table

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    event_id INT NOT NULL,
    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('confirmed', 'cancelled')
        DEFAULT 'confirmed',

    PRIMARY KEY (booking_id),

    UNIQUE KEY uq_user_event (user_id, event_id),

    CONSTRAINT fk_booking_event
        FOREIGN KEY (event_id)
        REFERENCES events(event_id),

    CONSTRAINT fk_booking_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
);


-- 5. Stored XSS Demonstration Table

CREATE TABLE IF NOT EXISTS xss_comments (
    comment_id INT AUTO_INCREMENT PRIMARY KEY,
    comment_text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


--6  Insecure educational demonstration table.
-- Contains fictional test information only.

CREATE TABLE IF NOT EXISTS exposure_demo_users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_value VARCHAR(255) NOT NULL
);


-- 7. Default Event Categories

-- INSERT IGNORE prevents duplicate categories
-- when the setup script is executed again.

INSERT IGNORE INTO categories (category_name)
VALUES
    ('Careers'),
    ('Conference'),
    ('Networking'),
    ('Seminar'),
    ('Technology '),
    ('Workshops');


-- End of Database Setup
