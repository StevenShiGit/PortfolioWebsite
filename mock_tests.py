from datetime import datetime
import bcrypt
import json
from datetime import date, timedelta
import logs
import mysql.connector

from dotenv import load_dotenv
from os import getenv
load_dotenv()


db = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"),  # actual password
    database='sampledb'  # actual database name
)

mycursor = db.cursor(dictionary=True)

# Patients for testing
patient_1 = {
    "first_name": "John",
    "last_name": "Doe",
    "birth_date": "1990-01-01",
    "gender": "Male",
    "healthcard_number": "1234567890",
    "phone_number": "123-456-7890",
    "email_address": "john.doe@example.com",
    "password": "password123",
    "address": "123 Main St",
    "postal_code": "A1B 2C3"
}

log_data = {
    "logs_STATUS": "Active",
    "logs_NAME": "Test Log",
    "logs_startdate": date.today().isoformat(),
    "logs_enddate": date.today() + timedelta(days=30),
    "daysperweek": 5,
    "target_HR": "120-160",
    "prescription": "30 mins of moderate exercise",
    "other_comments": "Ensure proper hydration",
}

log_data_to_update = {
    "logs_NAME": "Updated Log",
    "logs_startdate": (date.today() + timedelta(days=1)).isoformat(),
    "daysperweek": 3,
    "target_HR": "100-140",
    "prescription": "20 mins of light exercise",
    "other_comments": "Take breaks as needed",
}
exc_log_data = {
    "day_number_entry": 1,
    "exc_date": date.today().isoformat(),
    "exc_weight": 150,
    "exc_type": "Running",
    "exc_distance": 5,
    "exc_duration": 30,
    "exc_resting_hr": 60,
    "exc_active_hr": 120,
    "exc_resting_bp": "120/80",
    "exc_active_bp": "140/90",
    "exc_RPE": 5,
    "exc_RTC": "Good",
    "exc_row_comments": "Good workout"
}

exc_log_data_to_update = {
    "exc_date": (date.today() + timedelta(days=1)).isoformat(),
    "exc_weight": 160,
    "exc_type": "Cycling",
    "exc_distance": 10,
    "exc_duration": 45,
    "exc_resting_hr": 65,
    "exc_active_hr": 130,
    "exc_resting_bp": "122/82",
    "exc_active_bp": "142/92",
    "exc_RPE": 6,
    "exc_RTC": "Excellent",
    "exc_row_comments": "Great workout"
}
# creates a patient and returns the id associated with the patient


def create_patient(patient_info):
    # Assuming mycursor and mydb are already defined and connected to the database
    email_address = patient_info['email_address']
    password = patient_info['password']
    first_name = patient_info['first_name']
    last_name = patient_info['last_name']
    healthcard_number = patient_info['healthcard_number']
    birth_date = datetime.strptime(
        patient_info['birth_date'], '%Y-%m-%d').date()
    gender = patient_info['gender']
    phone_number = patient_info['phone_number']
    address = patient_info['address']
    postal_code = patient_info['postal_code']
    # Assuming biography might not be provided
    biography = patient_info.get('biography', '')

    hashed_password = bcrypt.hashpw(password.encode(
        'utf-8'), bcrypt.gensalt()).decode('utf-8')

    mycursor.execute(
        "SELECT * FROM patients WHERE email_address = %s", (email_address,))
    existing_user = mycursor.fetchone()

    if existing_user:
        print("Email already exists!")
        return

    try:
        query = """ INSERT INTO patients 
                    (email_address, password, first_name, last_name, healthcard_number, birth_date, gender, phone_number, address, postal_code, biography) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """

        values = (email_address, hashed_password, first_name, last_name, healthcard_number,
                  birth_date, gender, phone_number, address, postal_code, biography)

        mycursor.execute(query, values)
        db.commit()
        print(f"Inserted {json.dumps(patient_info)} into patient database")
        query = """ SELECT id FROM patients WHERE email_address = %s """
        mycursor.execute(query, (email_address,))
        patient_id = mycursor.fetchone()['id']
        return patient_id
    except Exception as e:
        print(f"An error occurred: {str(e)}")


def database_testing():
    mycursor.execute(
        "DELETE FROM patients WHERE email_address = %s", (patient_1['email_address'],))
    mycursor.execute("SELECT * FROM patients")
    print(mycursor.fetchall())
    db.commit()
    print("### create_patient")
    patient_id = create_patient(patient_1)
    print("Patient ID: ", patient_id)
    print("-------------------------")
    print("### create_log")
    success, log_1_id = logs.create_log(db, patient_id, log_data)
    print("Prints true if log 1 was created successfully: ", success)
    success, log_2_id = logs.create_log(db, patient_id, log_data)
    print("Prints true if log 2 was created successfully: ", success)
    print("Log 1 ID: ", log_1_id)
    print("Log 2 ID: ", log_2_id)
    print("-------------------------")
    print("### get_logs_by_patient")
    success, log = logs.get_logs_by_patient(db, patient_id)
    print("Prints true if logs were retrieved successfully: ", success)
    print("Logs: ", log)
    print("-------------------------")
    print("### get_log_by_id")
    success, log = logs.get_log_by_id(db, patient_id, log_1_id)
    print("Prints true if log 1 was retrieved successfully: ", success)
    print("Log 1: ", log)
    print("-------------------------")
    print("### update_log")
    log_data_to_update['logs_ID'] = log_2_id
    success = logs.update_log_by_id(db, patient_id, log_data_to_update)
    print("Prints true if log 2 was updated successfully: ", success)
    success, log = logs.get_log_by_id(db, patient_id, log_2_id)
    print("Updated log 2: ", log)
    print("-------------------------")
    print("### delete_log")
    success = logs.delete_log_by_id(db, patient_id, log_2_id)
    print("Prints true if log 2 was deleted successfully: ", success)
    success, log = logs.get_logs_by_patient(db, patient_id)
    print("Logs after deletion: ", log)
    print("testing if get_log_by_id returns false after deletion: ")
    success, log = logs.get_log_by_id(db, patient_id, log_2_id)
    print("should be empty since log 2 was not retrieved successfully: ", log)
    print("-------------------------")
    print("Create excercise log")
    exc_log_data['log_id'] = log_1_id
    exc_log_id = logs.create_exc_log(db, patient_id, exc_log_data)
    print("Prints true if excercise log was created successfully: ", success)
    print("Excercise log ID: ", exc_log_id)
    print("-------------------------")
    print("### get_exc_logs_by_id")
    exc_logs = logs.get_exc_logs_by_id(db, patient_id, log_1_id)
    print("Excercise logs (error if False): ", exc_logs)
    print("-------------------------")
    print("### update_exc_log_by_id")
    exc_log_data_to_update['id'] = exc_log_id
    success = logs.update_exc_log_by_id(db, patient_id, exc_log_data_to_update)
    print("Prints true if exercise log was updated successfully: ", success)
    exc_logs = logs.get_exc_logs_by_id(db, patient_id, log_1_id)
    print("Updated exercise logs: ", exc_logs)
    print("****NOTE: WE SHOULD CHECK IF THE UPDATED EXERCISE LOG IS CORRECT****")
    print("-------------------------")
    print("-------------------------")
    print("-------------------------")
    print("Testing completed, reverting changes")
    print("-------------------------")
    print("-------------------------")
    print("-------------------------")
    mycursor.execute("DELETE FROM patients WHERE id = %s", (patient_id,))
    db.commit()
    print("Patient deleted, displaying patients table")
    mycursor.execute("SELECT * FROM patients")
    print(mycursor.fetchall())
    print("Reverting changes completed")
    db.close()


database_testing()
