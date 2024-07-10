import mysql.connector
from dotenv import load_dotenv
from os import getenv
load_dotenv()


# See "schema.dbml" for instructions on updating this SQL when updating database schema
dev_db_setup_queries = """
CREATE TABLE IF NOT EXISTS`patients` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `first_name` VARCHAR(50) NOT NULL,
  `last_name` VARCHAR(50) NOT NULL,
  `birth_date` DATE NOT NULL,
  `gender` ENUM('Male','Female','Other') NOT NULL,
  `healthcard_number` VARCHAR(20) NOT NULL,
  `phone_number` VARCHAR(15) NOT NULL,
  `email_address` VARCHAR(100) NOT NULL,
  `password` VARCHAR(255) NOT NULL,
  `address` VARCHAR(255) NOT NULL,
  `postal_code` VARCHAR(10) NOT NULL,
  `biography` TEXT
);

CREATE TABLE IF NOT EXISTS `admin` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `username` VARCHAR(100) NOT NULL,
  `password` VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS `logs` (
  `logs_ID` INT PRIMARY KEY AUTO_INCREMENT,
  `logs_STATUS` VARCHAR(255) NOT NULL,
  `logs_NAME` VARCHAR(255) NOT NULL,
  `admin_id` INT,
  `patient_id` INT NOT NULL,
  `logs_startdate` DATE NOT NULL DEFAULT (CURRENT_TIMESTAMP),
  `logs_enddate` DATE NOT NULL,
  `daysperweek` INT NOT NULL DEFAULT 7,
  `target_HR` VARCHAR(255),
  `prescription` VARCHAR(255),
  `other_comments` MEDIUMTEXT,
  `created_on_app` BOOLEAN NOT NULL DEFAULT FALSE,
  `hospital_visit_status` VARCHAR(5),
  `final_comments` MEDIUMTEXT
);

CREATE TABLE IF NOT EXISTS `exc_logs` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `log_id` INT NOT NULL,
  `admin_id` INT,
  `patient_id` INT NOT NULL,
  `day_number_entry` INT NOT NULL,
  `exc_date` DATE,
  `exc_weight` FLOAT,
  `exc_type` VARCHAR(255),
  `exc_distance` FLOAT,
  `exc_duration` FLOAT,
  `exc_resting_hr` FLOAT,
  `exc_active_hr` FLOAT,
  `exc_resting_bp` VARCHAR(255),
  `exc_active_bp` VARCHAR(255),
  `exc_RPE` INT,
  `exc_RTC` VARCHAR(255),
  `exc_row_comments` VARCHAR(255),
  `exc_pre_BS` INT,
  `exc_post_BS` INT
);

CREATE TABLE IF NOT EXISTS `training_logs` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `log_id` INT NOT NULL,
  `admin_id` INT,
  `patient_id` INT NOT NULL,
  `day_number_entry` INT NOT NULL,
  `date_entry` DATE,
  `sets_entry` INT,
  `upperthigh_weightcolor` VARCHAR(255),
  `chest_weightcolor` VARCHAR(255),
  `calf_weightcolor` VARCHAR(255),
  `triceps_weightcolor` VARCHAR(255),
  `back_weightcolor` VARCHAR(255),
  `biceps_weightcolor` VARCHAR(255),
  `shoulders_weightcolor` VARCHAR(255),
  `other_weightcolor` VARCHAR(255),
  `upperthigh_reps` INT,
  `chest_reps` INT,
  `calf_reps` INT,
  `back_reps` INT,
  `biceps_reps` INT,
  `shoulders_reps` INT,
  `other_reps` INT,
  `upperthigh_RPE` INT,
  `chest_RPE` INT,
  `triceps_RPE` INT,
  `back_RPE` INT,
  `biceps_RPE` INT,
  `shoulders_RPE` INT,
  `other_RPE` INT,
  `other_exercise_Name` VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS `exc_training_reflection_logs` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `log_id` INT NOT NULL,
  `admin_id` INT,
  `patient_id` INT NOT NULL,
  `check_sunday` BOOLEAN,
  `check_monday` BOOLEAN,
  `check_tuesday` BOOLEAN,
  `check_wednesday` BOOLEAN,
  `check_thursday` BOOLEAN,
  `check_friday` BOOLEAN,
  `check_saturday` BOOLEAN,
  `comments_sunday` VARCHAR(255),
  `comments_monday` VARCHAR(255),
  `comments_tuesday` VARCHAR(255),
  `comments_wednesday` VARCHAR(255),
  `comments_thursday` VARCHAR(255),
  `comments_friday` VARCHAR(255),
  `comments_saturday` VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS `nutrition_logs` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `patient_id` INT NOT NULL,
  `date` DATE NOT NULL, 
  `food` VARCHAR(256) NOT NULL,
  `calories` INT,
  `fat` FLOAT NOT NULL,
  `protein` FLOAT NOT NULL,
  `carbs` FLOAT NOT NULL,
  `total_sugar` FLOAT NOT NULL,
  `amount` FLOAT NOT NULL,
  `unit` VARCHAR(256) NOT NULL,
)

ALTER TABLE `nutrition_logs` ADD FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE;

ALTER TABLE `logs` ADD FOREIGN KEY (`admin_id`) REFERENCES `admin` (`id`) ON DELETE CASCADE;
ALTER TABLE `logs` ADD FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE;

ALTER TABLE `exc_logs` ADD FOREIGN KEY (`log_id`) REFERENCES `logs` (`logs_ID`) ON DELETE CASCADE;
ALTER TABLE `exc_logs` ADD FOREIGN KEY (`admin_id`) REFERENCES `admin` (`id`) ON DELETE CASCADE;
ALTER TABLE `exc_logs` ADD FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE;

ALTER TABLE `training_logs` ADD FOREIGN KEY (`log_id`) REFERENCES `logs` (`logs_ID`) ON DELETE CASCADE;
ALTER TABLE `training_logs` ADD FOREIGN KEY (`admin_id`) REFERENCES `admin` (`id`) ON DELETE CASCADE;
ALTER TABLE `training_logs` ADD FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE;

ALTER TABLE `exc_training_reflection_logs` ADD FOREIGN KEY (`log_id`) REFERENCES `logs` (`logs_ID`) ON DELETE CASCADE;
ALTER TABLE `exc_training_reflection_logs` ADD FOREIGN KEY (`admin_id`) REFERENCES `admin` (`id`) ON DELETE CASCADE;
ALTER TABLE `exc_training_reflection_logs` ADD FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE;
"""

connection = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"),  # or some other password
)

# first create the database
cursor = connection.cursor()
cursor.execute("CREATE DATABASE IF NOT EXISTS sampledb")

# then connect into the database
connection = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"),  # or some other password
    database='sampledb'
)

cursor = connection.cursor()

# then make the necessary tables (update as needed)
for result in cursor.execute(dev_db_setup_queries, multi=True):
    if result.with_rows:
        print(result.fetchall())

cursor.close()

cursor = connection.cursor()
cursor.execute(
    "INSERT INTO admin (username, password) VALUES ('admin', '$2b$12$QpVsROklMPOQ7YsnhQJ6h.Mqr89zA59Xag9DEQj4Ow9Wld7PKLLXG')")
connection.commit()
cursor.close()

connection.close()
