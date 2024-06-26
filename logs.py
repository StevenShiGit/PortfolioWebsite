from datetime import timedelta, date
import mysql.connector


def get_admin_id_from_username(db, username):
    admin_cursor = db.cursor(dictionary=True)
    row = ()
    try:
        admin_cursor.execute(
            "SELECT id FROM admin WHERE username = %s", (username,))
        row = admin_cursor.fetchone()
    except mysql.connector.Error as e:
        print(f"Something went wrong: {e}")
        return None
    finally:
        admin_cursor.close()

    if row:
        return row['id']
    else:
        return None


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


def get_log_id_for_app(db, patient_id):
    # check for existing valid log
    current_date = date.today().isoformat()
    success, res = get_logs_by_patient(
        db, patient_id, f"created_on_app = TRUE AND logs_startdate <= '{current_date}' AND logs_enddate >= '{current_date}'")
    if len(res) > 0:
        log_id = res[-1]['logs_ID']  # get latest result
        return log_id

    # otherwise create new log
    data = {
        "patient_id": patient_id,
        "logs_startdate": current_date,
        "daysperweek": 7,
        "other_comments": "Made on app",
        "created_on_app": True
    }

    success, log_id_or_err = create_log(db, data)
    return success, log_id_or_err


def get_day_number_entry_for_app(db, patient_id, log_id):
    new_day_number = 0
    query = "SELECT day_number_entry FROM exc_logs WHERE patient_id = %s AND log_id = %s ORDER BY day_number_entry DESC LIMIT 1"
    params = (patient_id, log_id)
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(query, params)
        row = cursor.fetchone()
        new_day_number = row['day_number_entry'] + 1 if row else 1
    except mysql.connector.Error as e:
        print(f"Something went wrong {e}")
    finally:
        cursor.close()
    return new_day_number


def create_log(db, data):
    patient_id = data['patient_id']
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
    except mysql.connector.Error as e:
        print(f"Something went wrong: {e}")
        db.rollback()
        return False, e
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
            except mysql.connector.Error as e:
                print(f"Something went wrong: {e}")
                db.rollback()
                return False, e
            finally:
                admin_cursor.close()

    succeeded, log_or_err = get_log_by_id(db, patient_id, log_id)
    if succeeded:
        print('CREATED LOG:', log_or_err)
        return True, log_id
    else:
        print('ERROR:', log_or_err)
        return False, log_or_err


def get_logs_by_patient(db, patient_id, where="1=1"):
    data = []
    query = "SELECT * FROM logs WHERE patient_id = %s and " + where + ";"
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(query, (patient_id,))
        data = cursor.fetchall()
        print(data)
        cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong: {e}")
        return False, e
    return True, data


def get_log_by_id(db, patient_id, log_id):
    succeeded, logs_or_err = get_logs_by_patient(
        db, patient_id, where=f"logs_id = {log_id}")
    if succeeded:
        return True, logs_or_err[0] if len(logs_or_err) > 0 else None
    else:
        return False, logs_or_err


def delete_log_by_id(db, patient_id, log_id):
    log_cursor = db.cursor()
    try:
        log_cursor.execute("START TRANSACTION")
        log_cursor.execute(
            "DELETE FROM logs WHERE patient_id = %s AND logs_ID = %s;", (patient_id, log_id,))
        db.commit()
        return True, log_id
    except mysql.connector.Error as e:
        print(f"Delete log by id failed: {e}")
        db.rollback()
        return False, e
    finally:
        log_cursor.close()


def create_exc_log(db, patient_id, data):    
    exc_log_id = 0
    
    data['patient_id'] = patient_id
    columns = data.keys()
    columns_string = ','.join([column for column in columns])
    
    params = tuple(data.values())
    values_string = ','.join(["%s" for i in range(len(params))])
    
    query = f"INSERT INTO exc_logs ({columns_string}) VALUES ({values_string});"
    exc_cursor = db.cursor()
    try:
        exc_cursor.execute("START TRANSACTION")
        exc_cursor.execute(query, params)
        db.commit()
        exc_log_id = exc_cursor.lastrowid
    except mysql.connector.Error as e:
        db.rollback()
        print(f"Something went wrong while creating exc log: {e}")
        return False
    finally:
        exc_cursor.close()

    return exc_log_id
    
    
def get_exc_logs_by_id(db, patient_id, log_id):
    data = []
    query = "SELECT * FROM exc_logs WHERE patient_id = %s and log_id = %s;"
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(query, (patient_id, log_id))
        data = cursor.fetchall()
        print('get_exc_logs_by_id: ', data)
        cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong while getting exc logs for log {log_id}: {e}")
        return False
    return data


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
    except mysql.connector.Error as e:
        db.rollback()
        print(f"Something went wrong while creating training log: {e}")
        return False
    finally:
        training_cursor.close()

    return training_log_id


def get_training_logs_by_id(db, patient_id, log_id):
    data = []
    query = "SELECT * FROM training_logs WHERE patient_id = %s and log_id = %s;"
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(query, (patient_id, log_id))
        data = cursor.fetchall()
        print('get_training_logs_by_id: ', data)
        cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong while getting training logs for log {log_id}: {e}")
        return False
    return data
    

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
    except mysql.connector.Error as e:
        db.rollback()
        print(f"Something went wrong while creating reflection log: {e}")
        return False
    finally:
        reflection_cursor.close()

    return reflection_log_id


def get_reflection_logs_by_id(db, patient_id, log_id):
    data = []
    query = "SELECT * FROM exc_training_reflection_logs WHERE patient_id = %s and log_id = %s;"
    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute(query, (patient_id, log_id))
        data = cursor.fetchall()
        print('get_reflection_logs_by_id: ', data)
        cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong while getting reflection logs for log {log_id}: {e}")
        return False
    return data