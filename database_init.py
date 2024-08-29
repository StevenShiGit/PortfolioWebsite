import mysql.connector
from dotenv import load_dotenv
from os import getenv
load_dotenv()

# See "schema.dbml" for instructions on updating this SQL when updating the database
table_setup_queries = """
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
  `biography` TEXT,
  `change_password_date` DATE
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
  `triceps_reps` INT,
  `back_reps` INT,
  `biceps_reps` INT,
  `shoulders_reps` INT,
  `other_reps` INT,
  `upperthigh_RPE` INT,
  `chest_RPE` INT,
  `calf_RPE` INT,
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
  `unit` VARCHAR(256) NOT NULL
);

CREATE TABLE IF NOT EXISTS `appointments` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `patient_id` INT NOT NULL,
  `status` VARCHAR(10) NOT NULL,
  `start_time` VARCHAR(10) NOT NULL,
  `reason` VARCHAR(255) NOT NULL,
  `date` DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS `expo_token` (
  `id` INT PRIMARY KEY AUTO_INCREMENT,
  `patient_id` INT NOT NULL,
  `token` VARCHAR(255) NOT NULL
);
"""

foreign_key_setup_queries = """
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

ALTER TABLE `nutrition_logs` ADD FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`) ON DELETE CASCADE;
"""


def setup_tables(connection):
    with connection.cursor() as cursor:
        try:
            for result in cursor.execute(table_setup_queries, multi=True):
                print(result.fetchall())
        except mysql.connector.Error as e:
            print(str(e))


def setup_fk_constraints(connection):
    with connection.cursor() as cursor:
        try:
            for result in cursor.execute(foreign_key_setup_queries, multi=True):
                if result.with_rows:
                    print(result.fetchall())
        except mysql.connector.Error as e:
            print(str(e))


def create_test_data(connection):
    with connection.cursor(dictionary=True) as setup_cursor:
        try:
            setup_cursor.execute("START TRANSACTION;")
            # create valid admin user with login details: username=admin, password=admin
            setup_cursor.execute(
                "INSERT INTO admin (username, password) VALUES ('admin', '$2b$12$QpVsROklMPOQ7YsnhQJ6h.Mqr89zA59Xag9DEQj4Ow9Wld7PKLLXG')")
            setup_cursor.execute('SELECT id FROM admin;')
            admin_id = setup_cursor.fetchone()['id']
            print('admin id: ', admin_id)
            # create test patient user with login details: email=test@test.com, password=test
            test_patient_data = {
                'first_name': 'John',
                'last_name': 'Doe',
                'birth_date': '1970-01-01',
                'gender': 'Male',
                'healthcard_number': '1234-567-890',
                'phone_number': '123-456-7890',
                'email_address': 'test@test.com',
                'password': '$2b$12$As8EjDCv96xBJJWiQAwSGewpBp1TJLFbj.2WgioCLMRujq4EbfvAW',
                'address': '1 John St',
                'postal_code': 'A1B 2C3'
            }
            patient_columns_string = ','.join(
                [column for column in test_patient_data.keys()])
            test_patient_params = tuple(test_patient_data.values())
            patient_values_string = ','.join(
                ["%s" for i in range(len(test_patient_params))])
            test_patient_query = f"INSERT INTO patients ({patient_columns_string}) VALUES ({patient_values_string});"
            setup_cursor.execute(test_patient_query, test_patient_params)
            setup_cursor.fetchall()
            setup_cursor.execute("SELECT id FROM patients;")
            test_patient_id = setup_cursor.fetchone()['id']
            print('test patient id: ', test_patient_id)
            connection.commit()
        except mysql.connector.Error as e:
            print('Error:', str(e))
            connection.rollback()


def main():
    with mysql.connector.connect(
        host='localhost',
        user=getenv("MYSQL_USER"),
        password=getenv("MYSQL_PWD")
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS sampledb")

    with mysql.connector.connect(
        host='localhost',
        user=getenv("MYSQL_USER"),
        password=getenv("MYSQL_PWD"),
        database="sampledb"
    ) as connection:
        # uncomment the line below to run database setup!
        # setup_tables(connection)
        # uncomment the line below to run foreign key constraint setup!
        # setup_fk_constraints(connection)
        # uncomment the line below to create test data!
        # create_test_data(connection)
        pass


if __name__ == "__main__":
    main()
