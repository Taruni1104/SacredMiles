-- Run once on an existing Yatra database.
ALTER TABLE users
    ADD COLUMN role ENUM('user', 'admin') NOT NULL DEFAULT 'user';

CREATE TABLE otp_verifications (
    email VARCHAR(254) NOT NULL,
    purpose ENUM('registration', 'login') NOT NULL,
    code_hash CHAR(64) NOT NULL,
    expires_at DATETIME NOT NULL,
    attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (email, purpose),
    INDEX idx_otp_expiry (expires_at)
);

CREATE TABLE service_offers (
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

CREATE TABLE curator_requests (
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
