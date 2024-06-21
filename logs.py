from datetime import timedelta, date
import mysql.connector

def get_id_from_username(username, db):
    admin_cursor = db.cursor()
    admin_cursor.execute("SELECT id FROM admin WHERE username = %s", (username,))
    admin_id = admin_cursor.fetchone()[0]
    admin_cursor.close()
    return admin_id if admin_id else None


def get_logs_status(logs_startdate):
    status = 'Inaccessible'
    curr_date = date.today()
    start_date = date.fromisoformat(logs_startdate)
    if curr_date >= start_date:
        status = 'Accessible'
    return status
    

def get_end_date(logs_startdate, daysperweek):
    daysperweek -= 1 # include current date
    end_date = date.fromisoformat(logs_startdate) + timedelta(days=daysperweek)
    return end_date.isoformat()


def get_log_id_for_app(db, patient_id):
    # check for existing valid log
    current_date = date.today().isoformat()
    success, res = get_logs(db, f"patient_id = {patient_id} AND created_on_app = TRUE AND logs_startdate <= '{current_date}' AND logs_enddate >= '{current_date}'")
    if len(res) > 0:
        log_id_index = 0
        log_id = res[-1][log_id_index] # get latest result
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
    if success:
        return log_id_or_err
    else:
        print(f"Something went wrong: {log_id_or_err}")
        return None


def create_log(db, data):
    patient_id = data['patient_id']
    logs_startdate = data['logs_startdate']
    logs_NAME = data.get('logs_NAME', 'Log starting on ' + logs_startdate) # default to 'Log starting on [MM-DD-YYYY]'
    daysperweek = data['daysperweek']
    target_HR = data.get('target_HR', None) # default to None if not provided
    prescription = data.get('prescription', None)
    other_comments = data.get('other_comments', None)
    logs_STATUS = get_logs_status(logs_startdate)
    logs_enddate = get_end_date(logs_startdate, daysperweek)
    created_on_app = data.get('created_on_app', False) # default to False if not provided
    
    optional_params = [x for x in [target_HR, prescription, other_comments] if x != None]
    optional_params_count = len(optional_params)
    
    log_query = ("INSERT INTO logs (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, created_on_app" + 
        (target_HR and ", target_HR" or "") + (prescription and ", prescription" or "") + (other_comments and ", other_comments" or "") + 
        ") VALUES (%s, %s, %s, %s, %s, %s, %s" + ", %s"*optional_params_count + ");")
    log_params = tuple([logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, created_on_app] + optional_params)
    
    log_id = 0
    log_cursor = db.cursor()
    
    try:
        log_cursor.execute("START TRANSACTION")
        log_cursor.execute(log_query, log_params)
        db.commit()
        log_id = log_cursor.lastrowid
        log_cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong: {e}")
        db.rollback()
        return False, e
    finally:
        log_cursor.close()
    
    if 'admin_username' in data.keys() and len(data['admin_username']) > 0:
        admin_id = get_id_from_username(data['admin_username'], db)
        if admin_id:
            try:
                admin_cursor = db.cursor()
                admin_cursor.execute("START TRANSACTION")
                admin_cursor.execute("UPDATE logs SET admin_id = %s WHERE logs_ID = %s;", (admin_id, log_id))
                db.commit()
                admin_cursor.close()
            except mysql.connector.Error as e:
                print(f"Something went wrong: {e}")
                db.rollback()
                return False, e
    
    succeeded, log_or_err = get_log_by_id(db, log_id)
    if succeeded:
        print('CREATED LOG:', log_or_err)
        return True, log_id
    else:
        print('ERROR:', log_or_err)
        return False, log_or_err


def get_logs(db, where="1=1"):
    data = []
    query = f"SELECT * FROM logs WHERE {where};"
    try:
        cursor = db.cursor()
        cursor.execute(query)
        data = cursor.fetchall()
        cursor.close()
    except mysql.connector.Error as e:
        return False, e
    return True, data        


def get_log_by_id(db, log_id):
    return get_logs(db, where=f"logs_id = {log_id}")


def create_exercise_log(log_id, db):
    pass


def create_training_log(log_id, db):
    pass


def create_reflection_log(log_id, db):
    pass