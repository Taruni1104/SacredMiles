-- Apply after the existing users table has been created.
-- These tables are account-owned; existing browser-local data is not changed.

CREATE TABLE IF NOT EXISTS saved_trips (
    id CHAR(36) PRIMARY KEY,
    user_id CHAR(36) NOT NULL,
    client_key CHAR(36) NOT NULL,
    name VARCHAR(180) NOT NULL,
    plan_data JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_saved_trips_user_client (user_id, client_key),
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
