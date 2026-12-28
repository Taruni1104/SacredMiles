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
