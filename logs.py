from datetime import timedelta, date

def get_id_from_username(username, db):
    admin_cursor = db.cursor()
    admin_cursor.execute("SELECT id FROM admin WHERE username = %s", (username,))
    admin_id = admin_cursor.fetchone()
    admin_cursor.close()
    return admin_id if admin_id else None


def get_logs_status(logs_startdate):
    status = 'Inaccessible'
    curr_date = date.today()
    start_date = date.fromisoformat(logs_startdate)
    if curr_date > start_date:
        status = 'Accessible'
    return status
    

def get_end_date(logs_startdate, daysperweek):
    end_date = date.fromisoformat(logs_startdate) + timedelta(days=daysperweek)
    return end_date.isoformat()


def create_log_from_app(data):
    # check for existing valid log
    today = date.today()
    
    # enter this exercise log using existing valid log id
    
    # otherwise
    logs_NAME = data['logs_NAME']
    logs_startdate = data['logs_startdate']
    daysperweek = data['daysperweek']
    target_HR = data['target_HR']
    prescription = data['prescription']
    other_comments = data['other_comments']
    logs_STATUS = get_logs_status(logs_startdate)
    logs_enddate = get_end_date(logs_startdate, daysperweek)
    
    log_query = "INSERT INTO logs (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, target_HR, prescription, other_comments, created_on_app) VALUES (%s, %s ,%s, %s, %s, %s, %s, %s, %s, %s);"
    log_params = (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, target_HR, prescription, other_comments, created_on_app)
    
    log_id = 0


def create_log(data, db):
    patient_id = data['patient_id']
    logs_NAME = data['logs_NAME']
    logs_startdate = data['logs_startdate']
    daysperweek = data['daysperweek']
    target_HR = data['target_HR']
    prescription = data['prescription']
    other_comments = data['other_comments']
    logs_STATUS = get_logs_status(logs_startdate)
    logs_enddate = get_end_date(logs_startdate, daysperweek)
    
    log_query = "INSERT INTO logs (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, target_HR, prescription, other_comments, created_on_app) VALUES (%s, %s ,%s, %s, %s, %s, %s, %s, %s, %s);"
    log_params = (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, target_HR, prescription, other_comments, created_on_app)
    
    log_id = 0

    try:
        log_cursor = db.cursor()
        log_cursor.execute(log_query, log_params)
        db.commit()

        if 'admin_username' in data.keys() and len(data['admin_username']) > 0:
            admin_id = get_id_from_username(data['admin_username'])
            log_cursor.execute("INSERT INTO logs (admin_id) VALUES (%s);", (admin_id,))
            db.commit()
        
        log_id = log_cursor.lastrowid
        print('log_id: ', log_id)
        log_cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong: {e}")
        return False, e
    
    succeeded, log_or_err = get_log(log_id, db)
    if succeeded:
        print('CREATED LOG:', log_or_err)
        return True, log_id
    else:
        print('ERROR:', log_or_err)
        return False, log_or_err

def get_log(log_id, db, where):
    data = []
    query = "SELECT * FROM logs WHERE logs_ID = %s"
    if where:
        query += " AND" + where + ";"
    try:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM logs WHERE logs_ID = %s", (log_id,))
        data = cursor.fetchall()
        print(cursor.fetchall())
        cursor.close()
    except mysql.connector.Error as e:
        print(f"Something went wrong: {e}")
        return False, e
    return True, data        

def create_exercise_log(log_id, db):
    pass

def create_training_log(log_id, db):
    pass

def create_reflection_log(log_id, db):
    pass