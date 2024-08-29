import json
from datetime import datetime, timedelta
from errors import DatabaseError
from logger_config import logger

def find_patient_id_by_name(db, fname, lname):
    with db.cursor(dictionary=True) as cursor:
        cursor.execute("SELECT id FROM patients WHERE UPPER(first_name) = %s AND UPPER(last_name) = %s", (fname, lname))
        row = cursor.fetchone()
        if not row: return None
        return row['id']


def add_appt(db, info):
    info = json.loads(info)
    next_day = datetime.now() + timedelta(days=1)
    date = next_day.strftime("%Y-%m-%d")

    # adding appts
    for appt in info["patients"]:
        if (len(appt["name"].split(', ')) == 1): continue # skip invalid names / empty names
        [lname, fname] = appt["name"].split(', ')
        lname = lname.strip()
        fname = fname.strip()
        status = appt["status"]
        start_time = appt["startTime"].replace(" ", "")
        reason = appt["reason"]
        patient_id = find_patient_id_by_name(db, fname, lname)
        # skip appt if patient not found
        if not patient_id: continue
        
        print('Adding appointment for patient:', patient_id, fname, lname)
        
        sql = "INSERT INTO appointments (patient_id, status, start_time, date, reason) VALUES (%s, %s, %s, %s, %s)"
        values = (patient_id, status, start_time, date, reason)
        try:
            with db.cursor() as cursor:
                cursor.execute(sql, values)
                db.commit()
        except Exception as e:
            db.rollback()
            logger.error('ERROR while adding appointment from oscar to db: %s', e)
            raise DatabaseError(
                "ERROR while adding appointments from oscar to db") from e
    return


def get_appts_by_patient(db, patient_id, where='1=1'):
    appts = []
    sql = "SELECT * FROM appointments WHERE patient_id = %s AND %s ORDER BY id DESC;"
    with db.cursor(dictionary=True) as cursor:
        cursor.execute(sql, (patient_id, where))
        appts = cursor.fetchall()
    logger.info('Appointments: %s', appts)
    return appts

def get_next_appt(db, patient_id):
    appts = get_appts_by_patient(db, patient_id)
    if len(appts) == 0: return None
    next_appt = appts[0]
    next_appt_date = next_appt['date'].strftime('%Y-%m-%d')
    next_appt_time = next_appt['start_time']
    next_appt = datetime.strptime(next_appt_date + " " + next_appt_time, '%Y-%m-%d %H:%M%p')
    now = datetime.now()
    return {'date': next_appt_date, 'time': next_appt_time} if next_appt > now else None