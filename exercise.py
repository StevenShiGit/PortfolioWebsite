import mysql.connector
from logger_config import logger
from errors import DatabaseError


def get_exc_info_day(db, patient_id, date):
    sql = """
        SELECT exc_type, exc_resting_hr, exc_active_hr, 
            exc_resting_bp, exc_active_bp, exc_distance 
        FROM exc_logs 
        WHERE patient_id = %s AND exc_date = %s
        """
    values = (patient_id, date)
    results = None
    with db.cursor() as cursor:
        try:
            cursor.execute(sql, values)
            rows = cursor.fetchall()
            results = [[item if item not in (None, '') else "--" for item in row] for row in rows]
        except mysql.connector.Error as e:
            logger.error(f"Error while getting exercise info day: {e}")
            raise DatabaseError("Error while getting exercise info day")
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
    with db.cursor() as cursor:
        try:
            cursor.execute(sql, values)
            logs = cursor.fetchall()
        except mysql.connector.Error as e:
            logger.error(f"Error while getting exercise info week: {e}")
            raise DatabaseError("Error while getting exercise info week")

    exercise_data = {
        "Walk": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_systolic_bp": 0, "exc_resting_diastolic_bp": 0,
                 "exc_active_systolic_bp": 0, "exc_active_diastolic_bp": 0, "exc_distance": 0},
        "Run": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_systolic_bp": 0, "exc_resting_diastolic_bp": 0,
                "exc_active_systolic_bp": 0, "exc_active_diastolic_bp": 0, "exc_distance": 0},
        "Jog": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_systolic_bp": 0, "exc_resting_diastolic_bp": 0,
                "exc_active_systolic_bp": 0, "exc_active_diastolic_bp": 0, "exc_distance": 0},
    }

    for log in logs:
        exc_type, exc_resting_hr, exc_active_hr, exc_resting_bp, exc_active_bp, exc_distance = log
        if exc_type in exercise_data:
            if exc_resting_hr not in (None, ''):
                exercise_data[exc_type]["exc_resting_hr"] += float(
                    exc_resting_hr)
            if exc_active_hr not in (None, ''):
                exercise_data[exc_type]["exc_active_hr"] += float(
                    exc_active_hr)
            if exc_resting_bp not in (None, ''):
                resting_systolic, resting_diastolic = map(
                    int, exc_resting_bp.split('/'))
                exercise_data[exc_type]["exc_resting_systolic_bp"] += resting_systolic
                exercise_data[exc_type]["exc_resting_diastolic_bp"] += resting_diastolic
            if exc_active_bp not in (None, ''):
                active_systolic, active_diastolic = map(
                    int, exc_active_bp.split('/'))
                exercise_data[exc_type]["exc_active_systolic_bp"] += active_systolic
                exercise_data[exc_type]["exc_active_diastolic_bp"] += active_diastolic
            if exc_distance not in (None, ''):
                exercise_data[exc_type]["exc_distance"] += float(exc_distance)

            exercise_data[exc_type]["count"] += 1

    results = []
    for exc_type, data in exercise_data.items():
        if data["count"] > 0:
            avg_resting_hr = data["exc_resting_hr"] / \
                data["count"] if data["exc_resting_hr"] else "--"
            avg_active_hr = data["exc_active_hr"] / \
                data["count"] if data["exc_active_hr"] else "--"
            avg_resting_systolic_bp = data["exc_resting_systolic_bp"] / \
                data["count"] if data["exc_resting_systolic_bp"] else "--"
            avg_resting_diastolic_bp = data["exc_resting_diastolic_bp"] / \
                data["count"] if data["exc_resting_diastolic_bp"] else "--"
            avg_active_systolic_bp = data["exc_active_systolic_bp"] / \
                data["count"] if data["exc_active_systolic_bp"] else "--"
            avg_active_diastolic_bp = data["exc_active_diastolic_bp"] / \
                data["count"] if data["exc_active_diastolic_bp"] else "--"
            total_distance = data["exc_distance"] if data["exc_distance"] else "--"

            resting_bp = f"{avg_resting_systolic_bp:.0f}/{avg_resting_diastolic_bp:.0f}" if isinstance(
                avg_resting_systolic_bp, float) and isinstance(avg_resting_diastolic_bp, float) else "--"
            active_bp = f"{avg_active_systolic_bp:.0f}/{avg_active_diastolic_bp:.0f}" if isinstance(
                avg_active_systolic_bp, float) and isinstance(avg_active_diastolic_bp, float) else "--"

            results.append([
                exc_type,
                avg_resting_hr,
                avg_active_hr,
                resting_bp,
                active_bp,
                total_distance
            ])

    return results
