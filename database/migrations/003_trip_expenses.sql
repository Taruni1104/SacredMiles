-- Apply after 002_saved_journeys.sql and before enabling trip expense APIs.

ALTER TABLE saved_trips
    ADD UNIQUE KEY uniq_saved_trips_id_owner (id, user_id);

CREATE TABLE trip_expenses (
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
