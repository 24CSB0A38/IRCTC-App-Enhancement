-- ============================================================
-- IRCTC App Enhancement — Database Schema
-- Run this once to set up the database:
--   mysql -u root -p < schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS irctc_db;
USE irctc_db;

-- ────────────────────────────────────────────
-- Table 1: Users
-- ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100),
    email       VARCHAR(150) UNIQUE NOT NULL,
    password    VARCHAR(255),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ────────────────────────────────────────────
-- Table 2: Trains
-- ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS trains (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    train_no     VARCHAR(10) NOT NULL,
    train_name   VARCHAR(100) NOT NULL,
    source       VARCHAR(100) DEFAULT 'Hyderabad',
    destination  VARCHAR(100) DEFAULT 'Visakhapatnam',
    start_time   VARCHAR(20),
    total_time   VARCHAR(50)
);

-- ────────────────────────────────────────────
-- Table 3: Coaches
-- coach_type: 'Sleeper' or 'AC'
-- coach_name: S1..S9 for Sleeper, A1..A5 for AC
-- ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS coaches (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    train_id    INT NOT NULL,
    coach_type  ENUM('Sleeper','AC') NOT NULL,
    coach_name  VARCHAR(10) NOT NULL,
    FOREIGN KEY (train_id) REFERENCES trains(id)
);

-- ────────────────────────────────────────────
-- Table 4: Seats
-- seat_type for Sleeper: LB, MB, UB, SLB, SUB
-- seat_type for AC:      LB, UB, SLB, SUB
-- Seat numbers per coach: 72 (Sleeper), 48 (AC)
-- Berth pattern (Sleeper, per compartment of 8 seats):
--   1=LB, 2=MB, 3=UB, 4=LB, 5=MB, 6=UB, 7=SLB, 8=SUB
-- Berth pattern (AC, per compartment of 6 seats):
--   1=LB, 2=UB, 3=LB, 4=UB, 5=SLB, 6=SUB
-- ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS seats (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    coach_id    INT NOT NULL,
    seat_number INT NOT NULL,
    seat_type   ENUM('LB','MB','UB','SLB','SUB') NOT NULL,
    is_booked   TINYINT(1) DEFAULT 0,
    FOREIGN KEY (coach_id) REFERENCES coaches(id)
);

-- ────────────────────────────────────────────
-- Table 5: Bookings
-- status: 'Booked', 'Upgraded', 'Cancelled'
-- ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS bookings (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    pnr         VARCHAR(10) UNIQUE NOT NULL,
    user_email  VARCHAR(150) NOT NULL,
    train_id    INT NOT NULL,
    coach_id    INT NOT NULL,
    seat_ids    TEXT NOT NULL,          -- comma-separated seat IDs
    seat_numbers TEXT NOT NULL,         -- comma-separated seat numbers (human readable)
    status      ENUM('Booked','Upgraded','Cancelled') DEFAULT 'Booked',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (train_id) REFERENCES trains(id),
    FOREIGN KEY (coach_id) REFERENCES coaches(id)
);

-- ============================================================
-- SEED DATA
-- ============================================================

-- Trains (matching IRCTC 3.html exactly)
INSERT INTO trains (train_no, train_name, start_time, total_time) VALUES
('12727', 'Godavari Express',    '09:00 AM', '13 hours'),
('12704', 'Falaknuma Express',   '10:30 AM', '12 hours 30 minutes'),
('12285', 'Duronto Express',     '08:00 AM', '9 hours'),
('12805', 'Janmabhoomi Express', '11:00 AM', '10 hours 15 minutes'),
('11019', 'Konark Express',      '12:00 PM', '9 hours 45 minutes'),
('17016', 'Visakha Express',     '02:00 PM', '8 hours 20 minutes'),
('12713', 'Satavahana Express',  '03:15 PM', '8 hours 50 minutes'),
('17240', 'Simhadri Express',    '01:30 PM', '11 hours 10 minutes');

-- ─── Procedure to seed coaches + seats for one train ───────
-- We call this inline for all 8 trains below.

-- For each train: 9 Sleeper coaches (S1–S9) × 72 seats each
--                 5 AC coaches      (A1–A5) × 48 seats each

-- Sleeper berth pattern (per compartment, seats repeat every 8):
--   pos 1→LB, 2→MB, 3→UB, 4→LB, 5→MB, 6→UB, 7→SLB, 8→SUB
-- AC berth pattern (per compartment, seats repeat every 6):
--   pos 1→LB, 2→UB, 3→LB, 4→UB, 5→SLB, 6→SUB

DROP PROCEDURE IF EXISTS seed_coaches_seats;
DELIMITER $$
CREATE PROCEDURE seed_coaches_seats(IN p_train_id INT)
BEGIN
    DECLARE ci INT DEFAULT 0;        -- coach loop index
    DECLARE si INT DEFAULT 1;        -- seat number
    DECLARE coach_id_var INT;
    DECLARE berth_pos INT;
    DECLARE seat_type_var ENUM('LB','MB','UB','SLB','SUB');

    -- Sleeper coaches S1..S9, 72 seats each
    SET ci = 1;
    WHILE ci <= 9 DO
        INSERT INTO coaches (train_id, coach_type, coach_name)
        VALUES (p_train_id, 'Sleeper', CONCAT('S', ci));
        SET coach_id_var = LAST_INSERT_ID();

        SET si = 1;
        WHILE si <= 72 DO
            SET berth_pos = ((si - 1) MOD 8) + 1;
            SET seat_type_var = CASE berth_pos
                WHEN 1 THEN 'LB'
                WHEN 2 THEN 'MB'
                WHEN 3 THEN 'UB'
                WHEN 4 THEN 'LB'
                WHEN 5 THEN 'MB'
                WHEN 6 THEN 'UB'
                WHEN 7 THEN 'SLB'
                WHEN 8 THEN 'SUB'
            END;
            INSERT INTO seats (coach_id, seat_number, seat_type, is_booked)
            VALUES (coach_id_var, si, seat_type_var, 0);
            SET si = si + 1;
        END WHILE;

        SET ci = ci + 1;
    END WHILE;

    -- AC coaches A1..A5, 48 seats each
    SET ci = 1;
    WHILE ci <= 5 DO
        INSERT INTO coaches (train_id, coach_type, coach_name)
        VALUES (p_train_id, 'AC', CONCAT('A', ci));
        SET coach_id_var = LAST_INSERT_ID();

        SET si = 1;
        WHILE si <= 48 DO
            SET berth_pos = ((si - 1) MOD 6) + 1;
            SET seat_type_var = CASE berth_pos
                WHEN 1 THEN 'LB'
                WHEN 2 THEN 'UB'
                WHEN 3 THEN 'LB'
                WHEN 4 THEN 'UB'
                WHEN 5 THEN 'SLB'
                WHEN 6 THEN 'SUB'
            END;
            INSERT INTO seats (coach_id, seat_number, seat_type, is_booked)
            VALUES (coach_id_var, si, seat_type_var, 0);
            SET si = si + 1;
        END WHILE;

        SET ci = ci + 1;
    END WHILE;
END$$
DELIMITER ;

-- Seed all 8 trains
CALL seed_coaches_seats(1);
CALL seed_coaches_seats(2);
CALL seed_coaches_seats(3);
CALL seed_coaches_seats(4);
CALL seed_coaches_seats(5);
CALL seed_coaches_seats(6);
CALL seed_coaches_seats(7);
CALL seed_coaches_seats(8);

-- Mark some seats as pre-booked so the UI shows realistic occupied seats
-- (matching roughly the distribution in the original hardcoded arrays)
-- Seats 1,2,3 in the first 3 compartments of S1 for each train
UPDATE seats SET is_booked = 1
WHERE coach_id IN (
    SELECT id FROM coaches WHERE coach_name = 'S1'
) AND seat_number IN (1, 2, 3, 9, 10, 17, 18, 25, 26, 33, 45, 67, 55, 14, 23, 30);

UPDATE seats SET is_booked = 1
WHERE coach_id IN (
    SELECT id FROM coaches WHERE coach_name = 'S2'
) AND seat_number IN (1, 2, 10, 12, 15, 14, 23, 45, 55, 67);

UPDATE seats SET is_booked = 1
WHERE coach_id IN (
    SELECT id FROM coaches WHERE coach_name = 'A1'
) AND seat_number IN (1, 2, 3, 7, 8, 13, 14, 19, 20, 25, 26, 31);

UPDATE seats SET is_booked = 1
WHERE coach_id IN (
    SELECT id FROM coaches WHERE coach_name = 'A2'
) AND seat_number IN (4, 5, 6, 10, 11, 12, 16, 17, 18, 22, 23, 24);

-- Seed a default booking with PNR 1234567890 for demo purposes (demo@irctc.com)
-- Train 1 (Godavari Express), Coach S1 (ID 1), Seats 1, 2 (Seat IDs 1, 2)
INSERT INTO bookings (pnr, user_email, train_id, coach_id, seat_ids, seat_numbers, status)
VALUES ('1234567890', 'demo@irctc.com', 1, 1, '1,2', '1,2', 'Booked');
