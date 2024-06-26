import mysql.connector
import datetime


def get_exc_info_day(db, patient_id, date):
    sql = """
        SELECT exc_type, exc_resting_hr, exc_active_hr, 
            exc_resting_bp, exc_active_bp, exc_distance 
        FROM exc_logs 
        WHERE patient_id = %s AND exc_date = %s
        """
    values = (patient_id, date)
    cursor = db.cursor()
    results = None
    try:
        cursor.execute(sql, values)
        results = cursor.fetchall()
    except mysql.connector.Error as e:
        print(f"Error while getting exercise info day: {e}")
    finally:
        cursor.close()
    return results

def get_exc_info_week(db, log_id, patient_id):
    sql = """
    SELECT exc_type, exc_resting_hr, exc_active_hr, 
           exc_resting_bp, exc_active_bp, exc_distance 
    FROM exc_logs 
    WHERE patient_id = %s AND log_id = %s
    """
    values = (patient_id, log_id)
    logs = []
    cursor = db.cursor()
    try:
        cursor.execute(sql, values)
        logs = cursor.fetchall()
    finally:
        cursor.close()
    
    exercise_data = {
        "Walk": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
        "Run": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
        "Jog": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
    }

    for log in logs:
        exc_type = log[0]
        if exc_type in exercise_data:
            exercise_data[exc_type]["count"] += 1
            exercise_data[exc_type]["exc_resting_hr"] += float(log[1])
            exercise_data[exc_type]["exc_active_hr"] += float(log[2])
            exercise_data[exc_type]["exc_resting_bp"] += float(log[3])
            exercise_data[exc_type]["exc_active_bp"] += float(log[4])
            exercise_data[exc_type]["exc_distance"] += float(log[5])

    results = []
    for exc_type, data in exercise_data.items():
        if data["count"] > 0:
            avg_resting_hr = data["exc_resting_hr"] / data["count"]
            avg_active_hr = data["exc_active_hr"] / data["count"]
            avg_resting_bp = data["exc_resting_bp"] / data["count"]
            avg_active_bp = data["exc_active_bp"] / data["count"]
            total_distance = data["exc_distance"]
            results.append([
                exc_type,
                avg_resting_hr,
                avg_active_hr,
                avg_resting_bp,
                avg_active_bp,
                total_distance
            ])
    return round(results,2)
