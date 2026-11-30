-- Run through init_db.py, which splits statements on semicolons.

CREATE TABLE IF NOT EXISTS users (
    user_id   INT AUTO_INCREMENT PRIMARY KEY,
    username  VARCHAR(50)  NOT NULL UNIQUE,
    password  VARCHAR(255) NOT NULL,
    role      ENUM('admin', 'doctor', 'receptionist') NOT NULL
);

-- name, contact and diagnosis are TEXT so that encrypted values fit
CREATE TABLE IF NOT EXISTS patients (
    patient_id          INT AUTO_INCREMENT PRIMARY KEY,
    name                TEXT NOT NULL,
    contact             TEXT NOT NULL,
    diagnosis           TEXT NOT NULL,
    anonymized_name     VARCHAR(50),
    anonymized_contact  VARCHAR(20),
    anonymized_diagnosis VARCHAR(50),
    date_added         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- user_id and role are NULL when there is no known user, e.g. a failed login
CREATE TABLE IF NOT EXISTS logs (
    log_id     INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT,
    role       VARCHAR(20),
    action     VARCHAR(50) NOT NULL,
    timestamp  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    details    TEXT,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

-- the audit log is append-only
CREATE TRIGGER IF NOT EXISTS logs_no_update BEFORE UPDATE ON logs
FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Audit log entries cannot be changed';

CREATE TRIGGER IF NOT EXISTS logs_no_delete BEFORE DELETE ON logs
FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Audit log entries cannot be deleted';
