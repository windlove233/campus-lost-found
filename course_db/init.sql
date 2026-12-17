CREATE DATABASE campus_course_demo CHARACTER SET utf8mb4;
USE campus_course_demo;
CREATE TABLE IF NOT EXISTS student_accounts (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    student_no VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nickname VARCHAR(40) NOT NULL,
    password_hash VARCHAR(255) CHARACTER SET ascii NOT NULL,
    UNIQUE KEY uq_student_no (student_no),
    CONSTRAINT ck_student_no_digits CHECK (student_no <> '' AND student_no NOT REGEXP '[^0-9]')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS found_items (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    photo_name VARCHAR(100) NOT NULL,
    description VARCHAR(500) NULL,
    found_on DATE NULL,
    found_area VARCHAR(100) NULL,
    pickup_area VARCHAR(100) NULL,
    contact_info VARCHAR(120) NULL,
    photo_clues JSON NOT NULL,
    image_embedding VARBINARY(2048) NOT NULL,
    author_id BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL DEFAULT NULL,
    UNIQUE KEY uq_found_photo (photo_name),
    CONSTRAINT fk_found_author FOREIGN KEY (author_id) REFERENCES student_accounts (id),
    CONSTRAINT ck_found_embedding CHECK (OCTET_LENGTH(image_embedding) = 2048)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS item_claims (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    found_item_id BIGINT UNSIGNED NOT NULL,
    claimant_id BIGINT UNSIGNED NOT NULL,
    proof VARCHAR(500) NOT NULL,
    handoff_note VARCHAR(300) NULL,
    status ENUM('pending', 'approved', 'rejected', 'completed') NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_item_claimant (found_item_id, claimant_id),
    KEY idx_claimant (claimant_id, id),
    CONSTRAINT fk_claim_item FOREIGN KEY (found_item_id) REFERENCES found_items (id),
    CONSTRAINT fk_claim_student FOREIGN KEY (claimant_id) REFERENCES student_accounts (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS lost_reports (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    author_id BIGINT UNSIGNED NULL,
    tracking_token_hash BINARY(32) NOT NULL,
    description VARCHAR(500) NOT NULL,
    lost_on DATE NULL,
    lost_area VARCHAR(100) NULL,
    text_embedding VARBINARY(2048) NOT NULL,
    best_found_item_id BIGINT UNSIGNED NULL,
    best_score DOUBLE NULL,
    ranker_version VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP NULL DEFAULT NULL,
    UNIQUE KEY uq_lost_tracking_token (tracking_token_hash),
    KEY idx_lost_active (closed_at, id),
    KEY idx_lost_author (author_id, id),
    CONSTRAINT fk_lost_author FOREIGN KEY (author_id) REFERENCES student_accounts (id),
    CONSTRAINT fk_lost_best_found FOREIGN KEY (best_found_item_id) REFERENCES found_items (id),
    CONSTRAINT ck_lost_description CHECK (CHAR_LENGTH(TRIM(description)) > 0),
    CONSTRAINT ck_lost_embedding CHECK (OCTET_LENGTH(text_embedding) = 2048),
    CONSTRAINT ck_lost_best CHECK ((best_found_item_id IS NULL) = (best_score IS NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS match_notifications (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    lost_report_id BIGINT UNSIGNED NOT NULL,
    found_item_id BIGINT UNSIGNED NOT NULL,
    score DOUBLE NOT NULL,
    ranker_version VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    read_at TIMESTAMP NULL DEFAULT NULL,
    UNIQUE KEY uq_notification_pair (lost_report_id, found_item_id),
    KEY idx_notification_inbox (lost_report_id, read_at, id),
    CONSTRAINT fk_notification_report FOREIGN KEY (lost_report_id) REFERENCES lost_reports (id),
    CONSTRAINT fk_notification_item FOREIGN KEY (found_item_id) REFERENCES found_items (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

INSERT INTO student_accounts(student_no,nickname,password_hash)
VALUES ('889999','示例发布人','disabled');
