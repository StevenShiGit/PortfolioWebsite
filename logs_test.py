import logs
import mysql.connector

from dotenv import load_dotenv
from os import getenv
load_dotenv()

from datetime import date, timedelta

db = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"), # actual password
    database='sampledb'  # actual database name
)

data = {
    "patient_id": 2,
    "logs_NAME": "DELETE TEST",
    "logs_startdate": "2024-06-21",
    "daysperweek": 4,
}

# Tests
print("############# LOG TESTS #############")

def test_get_admin_id_from_username():
    print("### get_admin_id_from_username")
    print("retrieves valid admin id: ", logs.get_admin_id_from_username(db, "admin") == 1, logs.get_admin_id_from_username(db, "admin"))
    print("returns None for invalid username: ", logs.get_admin_id_from_username(db, "aaaa") is None, logs.get_admin_id_from_username(db, "aaaa"))
    print("-------------------------")
test_get_admin_id_from_username()

def test_get_logs_status():
    print("### get_logs_status")
    today = date.today()
    tomorrow = today + timedelta(days=1)
    yesterday = today - timedelta(days=1)
    print("accessible if startdate yesterday: ", logs.get_logs_status(yesterday.isoformat()) == 'Accessible', logs.get_logs_status(yesterday.isoformat()))
    print("accessible if startdate today: ", logs.get_logs_status(today.isoformat()) == 'Accessible', logs.get_logs_status(today.isoformat()))
    print("inaccessible if startdate tomorrow: ", logs.get_logs_status(tomorrow.isoformat()) == 'Inaccessible', logs.get_logs_status(tomorrow.isoformat()))
    print("-------------------------")
test_get_logs_status()

def test_get_end_date():
    print("### get_end_date")
    today = date.today()
    print('today: ', today.isoformat())
    four_days_from_today = today + timedelta(days = 4)
    six_days_from_today = today + timedelta(days = 6)
    print("gets correct end date: ", logs.get_end_date(today.isoformat(), 5) == four_days_from_today.isoformat(), logs.get_end_date(today.isoformat(), 5))
    print("gets correct end date: ", logs.get_end_date(today.isoformat(), 7) == six_days_from_today.isoformat(), logs.get_end_date(today.isoformat(), 7))
    print("-------------------------")
test_get_end_date()

# def test_get_log_id_for_app():
#     print("### get_log_id_for_app")
#     print(logs.get_log_id_for_app(db, patient_id))
#     print("-------------------------")

# def test_create_log():
#     print("create_log")
#     logs.create_log(db, data)
#     print("-------------------------")

def test_get_logs():
    print("### get_logs")
    patient_id = 2
    data = {
        "patient_id": patient_id,
        "logs_NAME": "TEST GET LOGS",
        "logs_startdate": date.today().isoformat(),
        "daysperweek": 4,
    }
    success1, log_id_or_err1 = logs.create_log(db, data)
    data["created_on_app"] = True
    success2, log_id_or_err2 = logs.create_log(db, data)
    if not success1 or not success2:
        print("test setup failed, fix and try again")
        return
    success, logs_or_err = logs.get_logs_by_patient(db, patient_id)
    print("finds valid logs: ", success, len(logs_or_err) if isinstance(logs_or_err, list) else logs_or_err)
    success, logs_or_err = logs.get_logs_by_patient(db, patient_id, where="created_on_app = TRUE")
    print("finds valid log with where: ", success, len(logs_or_err) if isinstance(logs_or_err, list) else logs_or_err)
    invalid_patient_id = 130
    print("returns empty list for invalid patient: ", logs.get_logs_by_patient(db, invalid_patient_id))
    print("returns empty list when no logs found: ", logs.get_logs_by_patient(db, patient_id, where="logs_enddate = '2020-01-01'"))
    
    print("returns log: ", logs.get_log_by_id(db, patient_id, log_id_or_err1))
    invalid_log_id = 10000
    print("returns None: ", logs.get_log_by_id(db, patient_id, invalid_log_id))
    print("-------------------------")
test_get_logs()
    
def test_delete_log_by_id():
    print("### delete_log_by_id")
    patient_id = 2
    data = {
        "patient_id": patient_id,
        "logs_NAME": "TEST DELETE LOG",
        "logs_startdate": date.today().isoformat(),
        "daysperweek": 4,
    }
    success, log_id_or_err = logs.create_log(db, data)
    print("returns True for valid log: ", logs.delete_log_by_id(db, patient_id, log_id_or_err))
    print("-------------------------")
test_delete_log_by_id()
    
# def test_delete_exercise_log():
#     print("delete_exercise_log")
#     print("-------------------------")
# test_delete_exercise_log()

# logs.create_exercise_log(db, log_id):
# print("-------------------------")

# logs.create_training_log(db, log_id):
# print("-------------------------")

# logs.create_reflection_log(db, log_id):
# print("-------------------------")

db.close()