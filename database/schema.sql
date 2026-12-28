-- Run against the database named by MYSQL_DATABASE in the application config.

CREATE TABLE IF NOT EXISTS destinations (
    id VARCHAR(80) PRIMARY KEY,
    name VARCHAR(180) NOT NULL,
    state VARCHAR(100) NOT NULL,
    type ENUM('temple', 'sightseeing') NOT NULL,
    time_needed DECIMAL(4, 1) NOT NULL DEFAULT 1,
    lat DECIMAL(9, 6) NOT NULL,
    lng DECIMAL(9, 6) NOT NULL,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS itineraries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(180) NOT NULL,
    days INT NOT NULL,
    trip_type VARCHAR(40) NOT NULL,
    start_location VARCHAR(180),
    end_location VARCHAR(180),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id CHAR(36) PRIMARY KEY,
    name VARCHAR(180) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    otp VARCHAR(6),
    otp_expiry DATETIME NULL,
    account_status ENUM('inactive', 'active') NOT NULL DEFAULT 'inactive',
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS saved_trips (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    client_key CHAR(36) NOT NULL,
    name VARCHAR(180) NOT NULL,
    plan_data JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_saved_trips_user_client (user_id, client_key),
    UNIQUE KEY uniq_saved_trips_id_owner (id, user_id),
    INDEX idx_saved_trips_user_updated (user_id, updated_at),
    CONSTRAINT fk_saved_trips_user
        FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS user_bucket_list (
    user_id CHAR(36) NOT NULL,
    destination_id VARCHAR(80) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, destination_id),
    INDEX idx_user_bucket_list_destination (destination_id),
    CONSTRAINT fk_user_bucket_list_user
        FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS trip_expenses (
    id CHAR(36) PRIMARY KEY,
    trip_id CHAR(36) NOT NULL,
    user_id CHAR(36) NOT NULL,
    category VARCHAR(32) NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'INR',
    spent_on DATE NOT NULL,
    note VARCHAR(500),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_trip_expenses_owner_trip_date (user_id, trip_id, spent_on),
    CONSTRAINT fk_trip_expenses_trip_owner
        FOREIGN KEY (trip_id, user_id) REFERENCES saved_trips(id, user_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS otp_verifications (
    email VARCHAR(254) NOT NULL,
    purpose ENUM('registration', 'login') NOT NULL,
    code_hash CHAR(64) NOT NULL,
    challenge_hash CHAR(64),
    expires_at DATETIME NOT NULL,
    attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (email, purpose),
    INDEX idx_otp_expiry (expires_at),
    INDEX idx_otp_challenge (challenge_hash, purpose)
);

CREATE TABLE IF NOT EXISTS otp_rate_limits (
    bucket_key CHAR(64) PRIMARY KEY,
    window_started_at DATETIME NOT NULL,
    request_count SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    last_requested_at DATETIME,
    INDEX idx_otp_rate_limits_last_requested (last_requested_at)
);

CREATE TABLE IF NOT EXISTS service_offers (
    id CHAR(36) PRIMARY KEY,
    service_type ENUM('train', 'bus', 'hotel') NOT NULL,
    title VARCHAR(180) NOT NULL,
    description TEXT,
    origin VARCHAR(180),
    destination VARCHAR(180),
    price DECIMAL(12, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'INR',
    source_url VARCHAR(1000) NOT NULL,
    booking_url VARCHAR(1000),
    valid_until DATETIME NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by CHAR(36) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_service_offers_public (active, service_type, valid_until),
    CONSTRAINT fk_service_offers_admin
        FOREIGN KEY (created_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS curator_requests (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    trip_name VARCHAR(180) NOT NULL,
    trip_data JSON NOT NULL,
    contact_phone VARCHAR(30),
    message TEXT,
    status ENUM('pending', 'contacted', 'closed') NOT NULL DEFAULT 'pending',
    admin_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_curator_requests_user (user_id, created_at),
    INDEX idx_curator_requests_status (status, created_at),
    CONSTRAINT fk_curator_requests_user
        FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS travel_costs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    destination_id VARCHAR(80) NOT NULL,
    mode VARCHAR(40) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'INR',
    source_url VARCHAR(500) NOT NULL,
    verified_at TIMESTAMP NOT NULL,
    INDEX idx_travel_costs_destination_verified (destination_id, verified_at)
);

CREATE TABLE IF NOT EXISTS transport_schedules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    destination_id VARCHAR(80) NOT NULL,
    mode VARCHAR(40) NOT NULL,
    operator_name VARCHAR(180) NOT NULL,
    departure_at DATETIME NOT NULL,
    arrival_at DATETIME NOT NULL,
    amount DECIMAL(10, 2),
    currency CHAR(3) DEFAULT 'INR',
    source_url VARCHAR(500) NOT NULL,
    verified_at TIMESTAMP NOT NULL,
    INDEX idx_transport_schedules_destination_departure (destination_id, departure_at)
);

-- Import the destination records from app.py during the first database
-- setup, or add INSERT statements for the destinations required by your pilot.
CREATE TABLE IF NOT EXISTS destination_price_reports (
 id CHAR(36) PRIMARY KEY,
 user_id CHAR(36) NOT NULL,
 destination_id VARCHAR(80) NOT NULL,
 category VARCHAR(60) NOT NULL,
 amount DECIMAL(12,2) NOT NULL,
 currency CHAR(3) NOT NULL DEFAULT 'INR',
 visit_date DATE NOT NULL,
 notes VARCHAR(500) NOT NULL DEFAULT '',
 status ENUM('pending','reviewed','rejected') NOT NULL DEFAULT 'pending',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 INDEX price_reports_user (user_id,destination_id),
 INDEX price_reports_status (status,created_at),
 CONSTRAINT price_reports_user_fk FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
