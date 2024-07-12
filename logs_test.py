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

# Test Setup


def setup_log(patient_id=2, curr_date=str(date.today()), data=None):
    log_data = {
        'logs_startdate': curr_date,
        'daysperweek': 7
    }
    if data:
        log_data.update(data)
    log_id = logs.create_log(db, patient_id, log_data)

    log_date = date.fromisoformat(curr_date)
    for day in range(1, log_data['daysperweek']+1):
        exc_data = {
            "patient_id": patient_id,
            "log_id": log_id,
            "day_number_entry": day,
            "exc_date": log_date,
        }
        logs.create_exc_log(db, patient_id, exc_data)

        training_data = {
            "patient_id": patient_id,
            "log_id": log_id,
            "day_number_entry": day,
            "date_entry": log_date
        }
        logs.create_training_log(db, patient_id, training_data)

        reflection_data = {
            'patient_id': patient_id,
            'log_id': log_id,
        }
        logs.create_reflection_log(db, patient_id, reflection_data)

        log_date += timedelta(days=1)

    return log_id, curr_date


# Tests
print("############# LOG TESTS #############")


def test_get_admin_id_from_username():
    print("### get_admin_id_from_username")
    print("retrieves valid admin id: ", logs.get_admin_id_from_username(
        db, "admin") == 1, logs.get_admin_id_from_username(db, "admin"))
    print("returns None for invalid username: ", logs.get_admin_id_from_username(
        db, "aaaa") is None, logs.get_admin_id_from_username(db, "aaaa"))
    print("-------------------------")


test_get_admin_id_from_username()


def test_get_logs_status():
    print("### get_logs_status")
    today = date.today()
    tomorrow = today + timedelta(days=1)
    yesterday = today - timedelta(days=1)
    print("accessible if startdate yesterday: ", logs.get_logs_status(
        yesterday.isoformat()) == 'Accessible', logs.get_logs_status(yesterday.isoformat()))
    print("accessible if startdate today: ", logs.get_logs_status(
        today.isoformat()) == 'Accessible', logs.get_logs_status(today.isoformat()))
    print("inaccessible if startdate tomorrow: ", logs.get_logs_status(
        tomorrow.isoformat()) == 'Inaccessible', logs.get_logs_status(tomorrow.isoformat()))
    print("-------------------------")


test_get_logs_status()


def test_get_end_date():
    print("### get_end_date")
    today = date.today()
    print('today: ', today.isoformat())
    four_days_from_today = today + timedelta(days=4)
    six_days_from_today = today + timedelta(days=6)
    print("gets correct end date: ", logs.get_end_date(today.isoformat(), 5) ==
          four_days_from_today.isoformat(), logs.get_end_date(today.isoformat(), 5))
    print("gets correct end date: ", logs.get_end_date(today.isoformat(), 7) ==
          six_days_from_today.isoformat(), logs.get_end_date(today.isoformat(), 7))
    print("-------------------------")


test_get_end_date()

# def test_get_log_id_for_app():
#     print("### get_log_id_for_app")
#     print(logs.get_log_id_for_app(db, patient_id))
#     print("-------------------------")


def test_create_log():
    print("### create_log")
    patient_id = 2
    log_data = {
        'logs_startdate': '2024-07-03',
        'daysperweek': 7
    }
    log_id = logs.create_log(db, patient_id, log_data)
    print("should return id: ", log_id)

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_create_log()


def test_get_logs():
    print("### get_logs")
    patient_id = 2
    data = {
        "logs_NAME": "TEST GET LOGS",
        "logs_startdate": str(date.today()),
        "daysperweek": 4,
    }
    log_id1 = logs.create_log(db, patient_id, data)
    data["created_on_app"] = True
    log_id2 = logs.create_log(db, patient_id, data)
    my_logs = logs.get_logs_by_patient(db, patient_id)
    print("finds valid logs: ", len(my_logs)
          if isinstance(my_logs, list) else my_logs)
    my_logs = logs.get_logs_by_patient(
        db, patient_id, where=f"created_on_app = TRUE AND logs_ID IN ({log_id1}, {log_id2})")
    print("finds valid log with where: ", len(my_logs)
          if isinstance(my_logs, list) else my_logs)
    invalid_patient_id = 130
    print("returns empty list for invalid patient: ",
          logs.get_logs_by_patient(db, invalid_patient_id))
    print("returns empty list when no logs found: ", logs.get_logs_by_patient(
        db, patient_id, where="logs_enddate = '2020-01-01'"))

    print("returns log: ", logs.get_log_by_id(db, patient_id, log_id1))
    invalid_log_id = 10000
    print("returns None: ", logs.get_log_by_id(db, patient_id, invalid_log_id))

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id1)
    logs.delete_log_by_id(db, patient_id, log_id2)
    print("-------------------------")


test_get_logs()


def test_delete_log_by_id():
    print("### delete_log_by_id")
    patient_id = 2
    data = {
        "logs_NAME": "TEST DELETE LOG",
        "logs_startdate": date.today().isoformat(),
        "daysperweek": 4,
    }
    log_id = logs.create_log(db, patient_id, data)
    print("runs and returns nothing for valid log: ",
          logs.delete_log_by_id(db, patient_id, log_id))
    print("-------------------------")


test_delete_log_by_id()


def test_create_exc_log():
    print("### create_exc_log")
    log_id, curr_date = setup_log()
    patient_id = 2

    exc_data = {
        "patient_id": patient_id,
        "log_id": log_id,
        "day_number_entry": 1,
        "exc_date": curr_date,
        "exc_weight": 22.5,
        "exc_type": "Jog",
        "exc_distance": 2.5
    }
    exc_log_id = logs.create_exc_log(db, patient_id, exc_data)
    print('returns exc_log_id: ', isinstance(exc_log_id, int), exc_log_id)

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_create_exc_log()


def test_get_exc_logs_by_id():
    print("### get_exc_logs_by_id")
    # test setup
    patient_id = 2
    log_id, curr_date = setup_log()

    num_exc_logs = 3
    for i in range(num_exc_logs):
        exc_data = {
            "patient_id": patient_id,
            "log_id": log_id,
            "day_number_entry": i+1,
            "exc_date": curr_date,
            "exc_weight": 22.5,
            "exc_type": "Jog",
            "exc_distance": 2.5
        }
        logs.create_exc_log(db, patient_id, exc_data)

    exc_logs = logs.get_exc_logs_by_id(db, patient_id, log_id)
    print(f'returns {num_exc_logs} exc logs', len(
        exc_logs) == num_exc_logs, len(exc_logs))
    print("-------------------------")

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_get_exc_logs_by_id()


def test_create_training_log():
    print("### create_training_log")
    log_id, curr_date = setup_log()
    patient_id = 2

    data = {
        'patient_id': patient_id,
        'log_id': log_id,
        'date_entry': curr_date,
        'day_number_entry': 1
    }
    training_log_id = logs.create_training_log(db, patient_id, data)
    print('returns training_log_id:', isinstance(
        training_log_id, int), training_log_id)

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_create_training_log()


def test_get_training_logs_by_id():
    print("### get_training_logs_by_id")
    patient_id = 2
    log_id, curr_date = setup_log()

    num_training_logs = 3
    for i in range(num_training_logs):
        data = {
            'patient_id': patient_id,
            'log_id': log_id,
            'date_entry': curr_date,
            'day_number_entry': i+1
        }
        logs.create_training_log(db, patient_id, data)

    training_logs = logs.get_training_logs_by_id(db, patient_id, log_id)
    print(f'returns {num_training_logs} training logs', len(
        training_logs) == num_training_logs, len(training_logs))

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_get_training_logs_by_id()


def test_create_reflection_log():
    print("### create_reflection_logs")
    log_id, curr_date = setup_log()
    patient_id = 2

    reflection_data = {
        'patient_id': patient_id,
        'log_id': log_id,
        'check_sunday': True
    }
    reflection_log_id = logs.create_reflection_log(
        db, patient_id, reflection_data)
    print('returns reflection_log_id: ', isinstance(
        reflection_log_id, int), reflection_log_id)

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_create_reflection_log()


def test_get_reflection_logs_by_id():
    print("### get_reflection_logs_by_id")
    patient_id = 2
    log_id, curr_date = setup_log()

    num_reflection_logs = 3
    for i in range(num_reflection_logs):
        reflection_data = {
            'patient_id': patient_id,
            'log_id': log_id,
            'check_sunday': True
        }
        logs.create_reflection_log(db, patient_id, reflection_data)

    reflection_logs = logs.get_reflection_logs_by_id(db, patient_id, log_id)
    print(f'returns {num_reflection_logs} reflection logs', len(
        reflection_logs) == num_reflection_logs, len(reflection_logs))

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_get_reflection_logs_by_id()


def test_get_day_number_entry_for_app():
    print("### get_day_number_entry_for_app")
    app_data = {
        'created_on_app': True
    }
    log_id, curr_date = setup_log(data=app_data)
    patient_id = 2
    exc_data = {
        "patient_id": patient_id,
        "log_id": log_id,
        "day_number_entry": 3,
        "exc_date": curr_date,
        "exc_weight": 22.5,
        "exc_type": "Jog",
        "exc_distance": 2.5
    }
    logs.create_exc_log(db, patient_id, exc_data)

    day_number_entry = logs.get_day_number_entry_for_app(
        db, patient_id, log_id)
    print('expect day_number_entry = 4: ',
          day_number_entry == 4, day_number_entry)

    # cleanup
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_get_day_number_entry_for_app()


def test_get_daysperweek():
    print("### get_daysperweek")
    patient_id = 2
    daysperweek = 2
    data = {
        "logs_startdate": str(date.today()),
        "daysperweek": daysperweek
    }
    log_id = logs.create_log(db, patient_id, data)
    result = logs.get_daysperweek(db, patient_id, log_id)
    print(f"result should be {daysperweek}: ", result == daysperweek, result)
    logs.delete_log_by_id(db, patient_id, log_id)
    print("-------------------------")


test_get_daysperweek()


def test_update_exc_log_by_id():
    print("### update_exc_log_by_id")
    daysperweek = 3
    log_id, curr_date = setup_log(data={'daysperweek': daysperweek})
    patient_id = 2

    try:
        exc_logs = logs.get_exc_logs_by_id(db, patient_id, log_id)
        exc_ids = [exc_log['id'] for exc_log in exc_logs]
        print('Number of logs:', len(exc_logs))
        print(f"initially, each of the {
              daysperweek} logs should have exc_weight = None:")
        for i in range(0, daysperweek):
            print(exc_logs[i]['exc_weight'] is None)
            if exc_logs[i]['exc_weight'] is not None:
                raise ValueError("exc_weight should be None")

        base_data = {
            'log_id': log_id,
            'patient_id': patient_id,
            'exc_date': '2024-07-01',
            'exc_weight': 1
        }

        update_exc_data = [{**base_data, 'day_number_entry': index +
                            1, 'id': exc_id} for index, exc_id in enumerate(exc_ids)]

        if (isinstance(update_exc_data, list)):
            for row in update_exc_data:
                success = logs.update_exc_log_by_id(db, patient_id, row)
                if success:
                    print("update exc_log: True")
                if not success:
                    print("update exc_log: False")
        else:
            success = logs.update_exc_log_by_id(
                db, patient_id, update_exc_data)
            if not success:
                print("update exc_log: True")

        new_exc_logs = logs.get_exc_logs_by_id(db, patient_id, log_id)
        print(f"should return {daysperweek} logs:", len(
            new_exc_logs) == daysperweek, len(new_exc_logs))
        print("should have exc_weight in each log:")
        for i in range(0, daysperweek):
            print(new_exc_logs[i]['exc_weight'] is not None,
                  new_exc_logs[i]['exc_weight'])
            if new_exc_logs[i]['exc_weight'] is None:
                raise ValueError("exc_weight should not be None")
    except:
        raise  # not sure if you want to do something when an exception is raised
    finally:
        logs.delete_log_by_id(db, patient_id, log_id)
        print("-------------------------")


test_update_exc_log_by_id()

db.close()
