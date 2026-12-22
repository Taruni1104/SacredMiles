-- Apply once to an existing database before deploying OTP throttling.
-- Bucket keys are HMACs; email addresses and IP addresses are not stored here.
-- Any OTP issued before this migration must be requested again after rollout.

ALTER TABLE otp_verifications
    ADD COLUMN challenge_hash CHAR(64) NULL AFTER code_hash,
    ADD INDEX idx_otp_challenge (challenge_hash, purpose);

CREATE TABLE otp_rate_limits (
    bucket_key CHAR(64) PRIMARY KEY,
    window_started_at DATETIME NOT NULL,
    request_count SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    last_requested_at DATETIME,
    INDEX idx_otp_rate_limits_last_requested (last_requested_at)
);
