from food_api.nutrition_logs import create_nutrition_log
from logs import create_log, create_exc_log, create_training_log, create_reflection_log
import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv
from os import getenv
from datetime import date, timedelta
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

connection = mysql.connector.connect(
    host='localhost',
    user=getenv("MYSQL_USER"),
    password=getenv("MYSQL_PWD")
)

# first create the database
cursor = connection.cursor()
cursor.execute("CREATE DATABASE IF NOT EXISTS sampledb")

# then connect into the database
connection = mysql.connector.connect(
    host='localhost',
    user=getenv("MYSQL_USER"),
    password=getenv("MYSQL_PWD"),
    database="sampledb"
)

dbconfig = {
    "host": 'localhost',
    "user": 'root',
    "password": getenv("MYSQL_PWD"),
    "database": 'sampledb'
}

pool = pooling.MySQLConnectionPool(
    pool_name="mypool",
    pool_size=5,
    **dbconfig
)

connection = pool.get_connection()

# then make the necessary tables


def setup_tables(connection):
    cursor = connection.cursor()
    try:
        for result in cursor.execute(table_setup_queries, multi=True):
            if result.with_rows:
                print(result.fetchall())
    except mysql.connector.Error as e:
        print(str(e))
    finally:
        cursor.close()


# uncomment the line below to run database setup!
# setup_tables(connection)


def setup_fk_constraints(connection):
    cursor = connection.cursor()
    try:
        for result in cursor.execute(foreign_key_setup_queries, multi=True):
            if result.with_rows:
                print(result.fetchall())
    except mysql.connector.Error as e:
        print(str(e))
    finally:
        cursor.close()


# uncomment the line below to run foreign key constraint setup!
# setup_fk_constraints(connection)


# then create test data to be able to use the application
def create_test_data(connection):
    setup_cursor = connection.cursor(dictionary=True)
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
        # create a valid sample log for this user
        # test_log_data = {
        #     'logs_STATUS': 'Accessible',
        #     'logs_NAME': 'Test Log',
        #     'admin_id': admin_id,
        #     'patient_id': test_patient_id,
        #     'logs_startdate': str(date.today()),
        #     'logs_enddate': str(date.today() + timedelta(days=7)),
        #     'daysperweek': 7,
        #     'target_HR': '80 to 100 bpm',
        #     'prescription': 'Jog 3 km in 50 min. for 7 days per week',
        #     'other_comments': 'Test log',
        #     'created_on_app': False,
        #     'final_comments': 'Final comments',
        #     'other_exercise_Name': 'Sit Up'
        # }
        # create_log(pool.get_connection(), test_patient_id, test_log_data)
        # setup_cursor.execute("SELECT logs_ID FROM logs;")
        # test_log_id = setup_cursor.fetchone()['logs_ID']
        # print('test log id: ', test_log_id)
        # for day in range(1, 8):
        #     test_exc_data = {
        #         'patient_id': test_patient_id,
        #         'log_id': test_log_id,
        #         'admin_id': admin_id,
        #         'day_number_entry': day,
        #         'exc_date': str(date.today() + timedelta(days=day-1)),
        #         'exc_weight': '70',
        #         'exc_type': 'Jog',
        #         'exc_distance': '20',
        #         'exc_duration': '60',
        #         'exc_resting_hr': '60',
        #         'exc_active_hr': '100',
        #         'exc_resting_bp': '120/80',
        #         'exc_active_bp': '140/90',
        #         'exc_RPE': '8',
        #         'exc_RTC': 'Yes',
        #         'exc_row_comments': 'It was fun',
        #         'exc_pre_BS': '6.9',
        #         'exc_post_BS': '5.5'
        #     }
        #     create_exc_log(pool.get_connection(), test_patient_id, test_exc_data)
        #     test_training_data = {
        #         'patient_id': test_patient_id,
        #         'log_id': test_log_id,
        #         'admin_id': admin_id,
        #         'day_number_entry': day,
        #         'date_entry': str(date.today() + timedelta(days=day-1)),
        #         'sets_entry': '2',
        #         'upperthigh_weightcolor': 'Green',
        #         'chest_weightcolor': 'Green',
        #         'calf_weightcolor': 'Green',
        #         'triceps_weightcolor': 'Green',
        #         'back_weightcolor': 'Green',
        #         'biceps_weightcolor': 'Green',
        #         'shoulders_weightcolor': 'Green',
        #         'other_weightcolor': 'Green',
        #         'upperthigh_reps': '12',
        #         'chest_reps': '12',
        #         'calf_reps': '12',
        #         'triceps_reps': '12',
        #         'back_reps': '12',
        #         'biceps_reps': '12',
        #         'shoulders_reps': '12',
        #         'other_reps': '12',
        #         'upperthigh_RPE': '8',
        #         'chest_RPE': '8',
        #         'calf_RPE': '8',
        #         'triceps_RPE': '8',
        #         'back_RPE': '8',
        #         'biceps_RPE': '8',
        #         'shoulders_RPE': '8',
        #         'other_RPE': '8'
        #     }
        #     create_training_log(
        #         pool.get_connection(), test_patient_id, test_training_data)
        # test_reflection_data = {
        #     'patient_id': test_patient_id,
        #     'log_id': test_log_id,
        #     'admin_id': admin_id,
        #     'check_sunday': True,
        #     'check_monday': True,
        #     'check_tuesday': True,
        #     'check_wednesday': True,
        #     'check_thursday': True,
        #     'check_friday': True,
        #     'check_saturday': True,
        #     'comments_sunday': 'Good',
        #     'comments_monday': 'Good',
        #     'comments_tuesday': 'Good',
        #     'comments_wednesday': 'Good',
        #     'comments_thursday': 'Good',
        #     'comments_friday': 'Good',
        #     'comments_saturday': 'Good'
        # }
        # create_reflection_log(
        #     pool.get_connection(), test_patient_id, test_reflection_data)
        # setup_cursor.execute('SELECT COUNT(*) FROM exc_logs;')
        # print('exc_logs rows:', setup_cursor.fetchone()['COUNT(*)'])
        # setup_cursor.execute('SELECT COUNT(*) FROM training_logs;')
        # print('training_logs rows:', setup_cursor.fetchone()['COUNT(*)'])
        # setup_cursor.execute(
        #     'SELECT COUNT(*) FROM exc_training_reflection_logs;')
        # print('reflection_logs rows:', setup_cursor.fetchone()['COUNT(*)'])
        # # create sample nutrition log
        # test_nutrition_data = {
        #     'food': 'Test',
        #     'calories': 200,
        #     'fat': 10,
        #     'protein': 20,
        #     'carbs': 100,
        #     'total_sugar': 50,
        #     'amount': 1
        # }
        # create_nutrition_log(pool.get_connection(), test_patient_id, test_nutrition_data)
        # setup_cursor.execute('SELECT * FROM nutrition_logs;')
        # print('nutrition_log: ', setup_cursor.fetchall())
        connection.commit()
    except mysql.connector.Error as e:
        print('Error:', str(e))
        connection.rollback()
    finally:
        setup_cursor.close()


# uncomment the line below to create test data!
create_test_data(connection)

connection.close()
