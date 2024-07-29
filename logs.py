from datetime import timedelta, date
from mysql.connector import Error
from database_error import DatabaseError
from logger_config import logger

def get_admin_id_from_username(db, username):
    admin_cursor = db.cursor(dictionary=True)
    row = ()
    try:
        admin_cursor.execute(
            "SELECT id FROM admin WHERE username = %s", (username,))
        row = admin_cursor.fetchone()
    except Error as e:
        logger.error("Something went wrong while getting admin username: %s", e)
        raise DatabaseError("Something went wrong while getting admin username") from e
    finally:
        admin_cursor.close()

    return row['id'] if row else None


def get_logs_status(logs_startdate):
    status = 'Inaccessible'
    curr_date = date.today()
    start_date = date.fromisoformat(logs_startdate)
    if curr_date >= start_date:
        status = 'Accessible'
    return status


def get_end_date(logs_startdate, daysperweek):
    daysperweek -= 1  # include current date
    end_date = date.fromisoformat(logs_startdate) + timedelta(days=daysperweek)
    return end_date.isoformat()


# internal logic, user's should not be able to directly call this
def get_daysperweek(db, patient_id, log_id):
    log = get_log_by_id(db, patient_id, log_id)
    return log['daysperweek'] if log else None


def get_log_id_for_app(db, patient_id):
    # check for existing valid log
    current_date = date.today().isoformat()
    logs = get_logs_by_patient(
        db, patient_id, f"created_on_app = TRUE AND logs_startdate <= '{current_date}' AND logs_enddate >= '{current_date}'")
    if len(logs) > 0:
        log_id = logs[-1]['logs_ID']  # get latest result
        return log_id

    # otherwise create new log
    log_id = create_log_for_app(db, patient_id)
    return log_id


def create_log_for_app(db, patient_id):
    current_date = date.today().isoformat()
    data = {
        "patient_id": patient_id,
        "logs_startdate": current_date,
        "daysperweek": 7,
        "other_comments": "Made on app",
        "created_on_app": True
    }

    log_id = create_log(db, patient_id, data)
    return log_id


def get_day_number_entry_for_app(db, patient_id, log_id):
    new_day_number = 0
    query = "SELECT day_number_entry FROM exc_logs WHERE patient_id = %s AND log_id = %s ORDER BY day_number_entry DESC LIMIT 1"
    params = (patient_id, log_id)
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, params)
        row = cursor.fetchone()
        new_day_number = row['day_number_entry'] + 1 if row else 1
    except Error as e:
        logger.error("Something went wrong while getting day number entry: %s", e)
        raise DatabaseError("Something went wrong while getting day number entry") from e
    finally:
        cursor.close()
        db.close()
    return new_day_number


def create_log(db, patient_id, data):
    logs_startdate = data['logs_startdate']
    # default to 'Log starting on [MM-DD-YYYY]'
    logs_NAME = data.get('logs_NAME', 'Log starting on ' + logs_startdate)
    daysperweek = data['daysperweek']
    target_HR = data.get('target_HR', None)  # default to None if not provided
    prescription = data.get('prescription', None)
    other_comments = data.get('other_comments', None)
    logs_STATUS = get_logs_status(logs_startdate)
    logs_enddate = get_end_date(logs_startdate, daysperweek)
    # default to False if not provided
    created_on_app = data.get('created_on_app', False)

    optional_params = [x for x in [target_HR,
                                   prescription, other_comments] if x != None]
    optional_params_count = len(optional_params)

    log_query = ("INSERT INTO logs (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, created_on_app" +
                 (target_HR and ", target_HR" or "") + (prescription and ", prescription" or "") + (other_comments and ", other_comments" or "") +
                 ") VALUES (%s, %s, %s, %s, %s, %s, %s" + ", %s"*optional_params_count + ");")
    log_params = tuple([logs_STATUS, logs_NAME, patient_id, logs_startdate,
                       logs_enddate, daysperweek, created_on_app] + optional_params)

    log_id = 0
    log_cursor = db.cursor()

    try:
        log_cursor.execute("START TRANSACTION")
        log_cursor.execute(log_query, log_params)
        db.commit()
        log_id = log_cursor.lastrowid
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while creating log: %s", e)
        raise DatabaseError("Something went wrong while creating log") from e
    finally:
        log_cursor.close()

    if 'admin_username' in data.keys() and len(data['admin_username']) > 0:
        admin_id = get_admin_id_from_username(db, data['admin_username'])
        if admin_id:
            admin_cursor = db.cursor()
            try:
                admin_cursor.execute("START TRANSACTION")
                admin_cursor.execute(
                    "UPDATE logs SET admin_id = %s WHERE logs_ID = %s;", (admin_id, log_id))
                db.commit()
            except Error as e:
                db.rollback()
                logger.error("Something went wrong while getting admin username: %s", e)
                raise DatabaseError("Something went wrong while getting admin username") from e
            finally:
                admin_cursor.close()
                db.close()
    else:
        db.close()

    return log_id


def get_logs_by_patient(db, patient_id, where="1=1"):
    data = []
    query = "SELECT * FROM logs WHERE patient_id = %s and " + where + ";"
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, (patient_id,))
        data = cursor.fetchall()

        for row in data:
            row['logs_startdate'] = row['logs_startdate'].isoformat()
            row['logs_enddate'] = row['logs_enddate'].isoformat()

        logger.info('get_logs_by_patient returns %s logs', len(data))
    except Error as e:
        logger.error("Something went wrong while getting logs: %s", e)
        raise DatabaseError("Something went wrong while getting logs") from e
    finally:
        cursor.close()
        db.close()
    return data


def get_log_by_id(db, patient_id, log_id):
    logs = get_logs_by_patient(db, patient_id, where=f"logs_id = {log_id}")
    return logs[0] if len(logs) > 0 else None


def update_log_by_id(db, patient_id, data):
    # Ensure 'log_id' is provided for the update
    logs_ID = data.pop('logs_ID', None)
    if logs_ID is None or patient_id is None:
        print('No log_id or patient_id provided for update')
        return False

    update_parts = []
    update_params = []

    # Optional fields that can be updated
    if 'logs_startdate' in data:
        update_parts.append("logs_startdate = %s")
        update_params.append(data['logs_startdate'])
        update_parts.append("logs_STATUS = %s")
        update_params.append(get_logs_status(data['logs_startdate']))
        if 'daysperweek' in data:
            update_parts.append("logs_enddate = %s")
            update_params.append(get_end_date(
                data['logs_startdate'], data['daysperweek']))

    if 'logs_NAME' in data:
        update_parts.append("logs_NAME = %s")
        update_params.append(data['logs_NAME'])

    if 'daysperweek' in data:
        update_parts.append("daysperweek = %s")
        update_params.append(data['daysperweek'])

    if 'target_HR' in data:
        update_parts.append("target_HR = %s")
        update_params.append(data['target_HR'])

    if 'prescription' in data:
        update_parts.append("prescription = %s")
        update_params.append(data['prescription'])

    if 'other_comments' in data:
        update_parts.append("other_comments = %s")
        update_params.append(data['other_comments'])

    if 'created_on_app' in data:
        update_parts.append("created_on_app = %s")
        update_params.append(data['created_on_app'])

    # If no fields to update, return
    if not update_parts:
        print("No data provided for update")
        return False

    update_query = "UPDATE logs SET " + \
        ", ".join(update_parts) + " WHERE logs_ID = %s AND patient_id = %s ;"
    update_params.extend([logs_ID, patient_id])

    update_cursor = db.cursor()

    try:
        update_cursor.execute("START TRANSACTION")
        update_cursor.execute(update_query, tuple(update_params))
        db.commit()
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while updating the log: %s", e)
        return False, e
    finally:
        update_cursor.close()
        db.close()
    return True


def delete_log_by_id(db, patient_id, log_id):
    log_cursor = db.cursor()
    try:
        log_cursor.execute("START TRANSACTION")
        log_cursor.execute(
            "DELETE FROM logs WHERE patient_id = %s AND logs_ID = %s;", (patient_id, log_id,))
        db.commit()
        return
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while deleting the log: %s", e)
        raise DatabaseError("Something went wrong while deleting the log") from e
    finally:
        log_cursor.close()
        db.close()
    return


def create_exc_log(db, patient_id, data):
    exc_log_id = 0

    data['patient_id'] = patient_id
    columns = data.keys()
    columns_string = ','.join([column for column in columns])

    params = tuple(data.values())
    values_string = ','.join(["%s" for i in range(len(params))])

    query = f"INSERT INTO exc_logs ({columns_string}) VALUES ({values_string});"
    print(query)
    print(params)
    exc_cursor = db.cursor()
    try:
        exc_cursor.execute("START TRANSACTION")
        exc_cursor.execute(query, params)
        db.commit()
        exc_log_id = exc_cursor.lastrowid
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while creating exercise log: %s", e)
        raise DatabaseError("Something went wrong while creating exercise log") from e
    finally:
        exc_cursor.close()
        db.close()

    return exc_log_id


def get_exc_logs_by_id(db, patient_id, log_id):
    data = []
    query = "SELECT * FROM exc_logs WHERE patient_id = %s and log_id = %s;"
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, (patient_id, log_id))
        data = cursor.fetchall()

        for row in data:
            if 'exc_date' in row and isinstance(row['exc_date'], date):
                row['exc_date'] = row['exc_date'].isoformat()

        logger.info('get_exc_logs_by_id returns %s exc_logs', len(data))
    except Error as e:
        logger.error("Something went wrong while getting exercise logs for log %s: %s", log_id, e)
        raise DatabaseError(
            f"Something went wrong while getting exercise logs for log {log_id}") from e
    finally:
        cursor.close()
        db.close()
    return data


def update_exc_log_by_id(db, patient_id, data):
    # Prepare the update query dynamically based on provided data
    update_parts = []
    update_params = []

    id = data.pop('id', None)
    if id is None or patient_id is None:
        print("Either patient id or log id wasn't provided for update")
        return False

    for column, value in data.items():
        update_parts.append(f"{column} = %s")
        update_params.append(value)

    if not update_parts:
        print("No data provided for update")
        return False

    update_query = "UPDATE exc_logs SET " + \
        ", ".join(update_parts) + " WHERE id = %s AND patient_id = %s;"
    update_params.extend([id, patient_id])
    update_cursor = db.cursor()

    try:
        update_cursor.execute("START TRANSACTION")
        update_cursor.execute(update_query, tuple(update_params))
        db.commit()
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while updating exercise log: %s", e)
        raise DatabaseError("Something went wrong while updating exercise log") from e
    finally:
        update_cursor.close()
        db.close()

    return True


def create_training_log(db, patient_id, data):
    training_log_id = 0

    data['patient_id'] = patient_id
    columns = data.keys()
    columns_string = ','.join([column for column in columns])

    params = tuple(data.values())
    values_string = ','.join(["%s" for i in range(len(params))])

    query = f"INSERT INTO training_logs ({columns_string}) VALUES ({values_string});"
    training_cursor = db.cursor()
    try:
        training_cursor.execute("START TRANSACTION")
        training_cursor.execute(query, params)
        db.commit()
        training_log_id = training_cursor.lastrowid
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while creating training log: %s", e)
        raise DatabaseError("Something went wrong while creating training log") from e
    finally:
        training_cursor.close()
        db.close()

    return training_log_id


def get_training_logs_by_id(db, patient_id, log_id):
    data = []
    query = "SELECT * FROM training_logs WHERE patient_id = %s and log_id = %s;"
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, (patient_id, log_id))
        data = cursor.fetchall()

        for row in data:
            if isinstance(row['date_entry'], date):
                row['date_entry'] = row['date_entry'].isoformat()

        logger.info('get_training_logs_by_id returns %s training_logs', len(data))
    except Error as e:
        logger.error("Something went wrong while getting training logs for log %s: %s", log_id, e)
        raise DatabaseError(
            f"Something went wrong while getting training logs for log {log_id}") from e
    finally:
        cursor.close()
        db.close()
    return data


def update_training_log_by_id(db, patient_id, data):
    # Prepare the update query dynamically based on provided data
    update_parts = []
    update_params = []

    id = data.pop('id', None)
    if id is None or patient_id is None:
        print("Either patient id or log id wasn't provided for update")
        return False

    for column, value in data.items():
        update_parts.append(f"{column} = %s")
        update_params.append(value)

    if not update_parts:
        print("No data provided for update")
        return False

    update_query = "UPDATE training_logs SET " + \
        ", ".join(update_parts) + " WHERE id = %s AND patient_id = %s;"
    update_params.extend([id, patient_id])

    update_cursor = db.cursor()

    try:
        update_cursor.execute("START TRANSACTION")
        update_cursor.execute(update_query, tuple(update_params))
        db.commit()
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while updating training log %s", e)
        raise DatabaseError(
            f"Something went wrong while updating training logs for log {id}") from e
    finally:
        update_cursor.close()
        db.close()
    return True


def create_reflection_log(db, patient_id, data):
    reflection_log_id = 0

    data['patient_id'] = patient_id
    columns = data.keys()
    columns_string = ','.join([column for column in columns])

    params = tuple(data.values())
    values_string = ','.join(["%s" for i in range(len(params))])

    query = f"INSERT INTO exc_training_reflection_logs ({columns_string}) VALUES ({values_string});"
    reflection_cursor = db.cursor()
    try:
        reflection_cursor.execute("START TRANSACTION")
        reflection_cursor.execute(query, params)
        db.commit()
        reflection_log_id = reflection_cursor.lastrowid
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while creating reflection log: %s", e)
        raise DatabaseError("Something went wrong while creating reflection log") from e
    finally:
        reflection_cursor.close()
        db.close()

    return reflection_log_id


def get_reflection_log_by_id(db, patient_id, log_id):
    data = []
    query = "SELECT * FROM exc_training_reflection_logs WHERE patient_id = %s and log_id = %s LIMIT 1;"
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, (patient_id, log_id))
        data = cursor.fetchone()
        logger.info('get_reflection_log_by_id returns log %s', data)
    except Error as e:
        logger.error("Something went wrong while getting reflection logs for log %s: %s", log_id, e)
        raise DatabaseError(
            f"Something went wrong while getting reflection logs for log {log_id}") from e
        return False
    finally:
        cursor.close()
        db.close()
    return data


def update_reflection_log_by_id(db, patient_id, data):
    # Prepare the update query dynamically based on provided data
    update_parts = []
    update_params = []

    id = data.pop('id', None)
    if id is None or patient_id is None:
        print("Either patient id or log id wasn't provided for update")
        return False

    for column, value in data.items():
        update_parts.append(f"{column} = %s")
        update_params.append(value)

    if not update_parts:
        print("No data provided for update")
        return False

    update_query = "UPDATE exc_training_reflection_logs SET " + \
        ", ".join(update_parts) + " WHERE id = %s AND patient_id = %s;"
    update_params.extend([id, patient_id])

    update_cursor = db.cursor()

    try:
        update_cursor.execute("START TRANSACTION")
        update_cursor.execute(update_query, tuple(update_params))
        db.commit()
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while updating reflection log: %s", e)
        raise DatabaseError(f"Something went wrong while updating reflection log") from e
        return False
    finally:
        update_cursor.close()
        db.close()

    return True


def update_log_statuses(db, patient_id):
    update_cursor = db.cursor(dictionary=True)
    curr_date = str(date.today())
    try:
        # Update logs that have passed their end date to 'Completed - By Expiration'
        update_cursor.execute("SELECT logs_ID FROM logs WHERE patient_id = %s AND logs_enddate < %s AND logs_STATUS = 'Accessible';", (patient_id, curr_date))
        logs_to_update = update_cursor.fetchall()
        update_cursor.execute("START TRANSACTION;")
        for log in logs_to_update:
            update_cursor.execute("UPDATE logs SET logs_STATUS = 'Completed - By Expiration' WHERE logs_ID = %s;", (log['logs_ID'],))
        db.commit()
        # Update logs that have passed their start date but not their end date to 'Accessible'
        update_cursor.execute("SELECT logs_ID FROM logs WHERE patient_id = %s AND logs_startdate <= %s AND logs_enddate >= %s AND logs_STATUS = 'Inaccessible';", (patient_id, curr_date, curr_date))
        logs_to_update = update_cursor.fetchall()
        update_cursor.execute("START TRANSACTION;")
        for log in logs_to_update:
            update_cursor.execute("UPDATE logs SET logs_STATUS = 'Accessible' WHERE logs_ID = %s;", (log['logs_ID'],))
        db.commit()
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while updating log_STATUS for patient %s's logs: %s", patient_id, e)
        raise DatabaseError(f"Something went wrong while updating log_STATUS for patient {patient_id}'s logs") from e
    finally:
        update_cursor.close()
        db.close()


def update_other_exercise(db, patient_id, data):
    print('###### made it to update_other_exercise')
    logs_ID = data.get('logs_ID')
    exercise = data.get('exercise')
    
    print(logs_ID, exercise)
    
    cursor = db.cursor()
    try:
        cursor.execute("START TRANSACTION;")
        cursor.execute("UPDATE logs SET other_exercise_Name = %s WHERE patient_id = %s AND logs_ID = %s;", (exercise, patient_id, logs_ID))
        db.commit()
    except Error as e:
        db.rollback()
        logger.error("Something went wrong while adding other exercise: %s", e)
        raise DatabaseError("Something went wrong while adding other exercise") from e
    finally:
        cursor.close()
        db.close()
    print('###### made it to end of update_other_exercise')
    return


def update_log_status_completed(db, patient_id, log_id):
    cursor = db.cursor()
    cursor.execute("START TRANSACTION")
    try:
        cursor.execute("UPDATE logs SET logs_STATUS = 'Completed' WHERE patient_id = %s AND logs_ID = %s", (patient_id, log_id))
        db.commit()
    except mysql.connector.Error as e:
        db.rollback()
        logger.error('Something went wrong while completing log: %s', e)
        raise DatabaseError('Something went wrong while completing log') from e
    finally:
        cursor.close()
        db.close()