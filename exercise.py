# import mysql.connector
# import datetime


# def get_exc_info_day(db, patient_id, date):
#     sql = """
#         SELECT exc_type, exc_resting_hr, exc_active_hr, 
#             exc_resting_bp, exc_active_bp, exc_distance 
#         FROM exc_logs 
#         WHERE patient_id = %s AND exc_date = %s
#         """
#     values = (patient_id, date)
#     cursor = db.cursor()
#     results = None
#     try:
#         cursor.execute(sql, values)
#         results = cursor.fetchall()
#     except mysql.connector.Error as e:
#         print(f"Error while getting exercise info day: {e}")
#     finally:
#         cursor.close()
#     return results

# def get_exc_info_week(db, log_id, patient_id):
#     sql = """
#     SELECT exc_type, exc_resting_hr, exc_active_hr, 
#            exc_resting_bp, exc_active_bp, exc_distance 
#     FROM exc_logs 
#     WHERE patient_id = %s AND log_id = %s
#     """
#     values = (patient_id, log_id)
#     logs = []
#     cursor = db.cursor()
#     try:
#         cursor.execute(sql, values)
#         logs = cursor.fetchall()
#     finally:
#         cursor.close()
    
#     exercise_data = {
#         "Walk": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
#         "Run": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
#         "Jog": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
#     }

#     for log in logs:
#         exc_type = log[0]
#         if exc_type in exercise_data:
#             exercise_data[exc_type]["count"] += 1
#             exercise_data[exc_type]["exc_resting_hr"] += float(log[1])
#             exercise_data[exc_type]["exc_active_hr"] += float(log[2])
#             exercise_data[exc_type]["exc_resting_bp"] += float(log[3])
#             exercise_data[exc_type]["exc_active_bp"] += float(log[4])
#             exercise_data[exc_type]["exc_distance"] += float(log[5])

#     results = []
#     for exc_type, data in exercise_data.items():
#         if data["count"] > 0:
#             avg_resting_hr = data["exc_resting_hr"] / data["count"]
#             avg_active_hr = data["exc_active_hr"] / data["count"]
#             avg_resting_bp = data["exc_resting_bp"] / data["count"]
#             avg_active_bp = data["exc_active_bp"] / data["count"]
#             total_distance = data["exc_distance"]
#             results.append([
#                 exc_type,
#                 avg_resting_hr,
#                 avg_active_hr,
#                 avg_resting_bp,
#                 avg_active_bp,
#                 total_distance
#             ])
#     return [round(result,2) for result in results]



import mysql.connector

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
        rows = cursor.fetchall()
        results = [
            [
                row[0] if row[0] is not None else "--",
                row[1] if row[1] is not None else "--",
                row[2] if row[2] is not None else "--",
                row[3] if row[3] is not None else "--",
                row[4] if row[4] is not None else "--",
                row[5] if row[5] is not None else "--"
            ] 
            for row in rows
        ]
    except mysql.connector.Error as e:
        print(f"Error while getting exercise info day: {e}")
    finally:
        cursor.close()
        db.close()
    return results

# def get_exc_info_week(db, log_id, patient_id):
#     sql = """
#     SELECT exc_type, exc_resting_hr, exc_active_hr, 
#            exc_resting_bp, exc_active_bp, exc_distance 
#     FROM exc_logs 
#     WHERE patient_id = %s AND log_id = %s
#     """
#     values = (patient_id, log_id)
#     logs = []
#     cursor = db.cursor()
#     try:
#         cursor.execute(sql, values)
#         logs = cursor.fetchall()
#     finally:
#         cursor.close()

#     exercise_data = {
#         "Walk": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
#         "Run": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
#         "Jog": {"count": 0, "exc_resting_hr": 0, "exc_active_hr": 0, "exc_resting_bp": 0, "exc_active_bp": 0, "exc_distance": 0},
#     }

#     for log in logs:
#         exc_type, exc_resting_hr, exc_active_hr, exc_resting_bp, exc_active_bp, exc_distance = log
#         if exc_type in exercise_data:
#             if exc_resting_hr is not None:
#                 exercise_data[exc_type]["exc_resting_hr"] += float(exc_resting_hr)
#             if exc_active_hr is not None:
#                 exercise_data[exc_type]["exc_active_hr"] += float(exc_active_hr)
#             if exc_resting_bp is not None:
#                 exercise_data[exc_type]["exc_resting_bp"] += float(exc_resting_bp)
#             if exc_active_bp is not None:
#                 exercise_data[exc_type]["exc_active_bp"] += float(exc_active_bp)
#             if exc_distance is not None:
#                 exercise_data[exc_type]["exc_distance"] += float(exc_distance)
            
#             exercise_data[exc_type]["count"] += 1

#     results = []
#     for exc_type, data in exercise_data.items():
#         if data["count"] > 0:
#             avg_resting_hr = data["exc_resting_hr"] / data["count"] if data["exc_resting_hr"] else "--"
#             avg_active_hr = data["exc_active_hr"] / data["count"] if data["exc_active_hr"] else "--"
#             avg_resting_bp = data["exc_resting_bp"] / data["count"] if data["exc_resting_bp"] else "--"
#             avg_active_bp = data["exc_active_bp"] / data["count"] if data["exc_active_bp"] else "--"
#             total_distance = data["exc_distance"] if data["exc_distance"] else "--"
#             results.append([
#                 exc_type,
#                 avg_resting_hr,
#                 avg_active_hr,
#                 avg_resting_bp,
#                 avg_active_bp,
#                 total_distance
#             ])
    
#     return results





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
        db.close()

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
            if exc_resting_hr is not None:
                exercise_data[exc_type]["exc_resting_hr"] += float(exc_resting_hr)
            if exc_active_hr is not None:
                exercise_data[exc_type]["exc_active_hr"] += float(exc_active_hr)
            if exc_resting_bp is not None:
                resting_systolic, resting_diastolic = map(int, exc_resting_bp.split('/'))
                exercise_data[exc_type]["exc_resting_systolic_bp"] += resting_systolic
                exercise_data[exc_type]["exc_resting_diastolic_bp"] += resting_diastolic
            if exc_active_bp is not None:
                active_systolic, active_diastolic = map(int, exc_active_bp.split('/'))
                exercise_data[exc_type]["exc_active_systolic_bp"] += active_systolic
                exercise_data[exc_type]["exc_active_diastolic_bp"] += active_diastolic
            if exc_distance is not None:
                exercise_data[exc_type]["exc_distance"] += float(exc_distance)
            
            exercise_data[exc_type]["count"] += 1

    results = []
    for exc_type, data in exercise_data.items():
        if data["count"] > 0:
            avg_resting_hr = data["exc_resting_hr"] / data["count"] if data["exc_resting_hr"] else "--"
            avg_active_hr = data["exc_active_hr"] / data["count"] if data["exc_active_hr"] else "--"
            avg_resting_systolic_bp = data["exc_resting_systolic_bp"] / data["count"] if data["exc_resting_systolic_bp"] else "--"
            avg_resting_diastolic_bp = data["exc_resting_diastolic_bp"] / data["count"] if data["exc_resting_diastolic_bp"] else "--"
            avg_active_systolic_bp = data["exc_active_systolic_bp"] / data["count"] if data["exc_active_systolic_bp"] else "--"
            avg_active_diastolic_bp = data["exc_active_diastolic_bp"] / data["count"] if data["exc_active_diastolic_bp"] else "--"
            total_distance = data["exc_distance"] if data["exc_distance"] else "--"
            
            resting_bp = f"{avg_resting_systolic_bp:.0f}/{avg_resting_diastolic_bp:.0f}" if isinstance(avg_resting_systolic_bp, float) and isinstance(avg_resting_diastolic_bp, float) else "--"
            active_bp = f"{avg_active_systolic_bp:.0f}/{avg_active_diastolic_bp:.0f}" if isinstance(avg_active_systolic_bp, float) and isinstance(avg_active_diastolic_bp, float) else "--"
            
            results.append([
                exc_type,
                avg_resting_hr,
                avg_active_hr,
                resting_bp,
                active_bp,
                total_distance
            ])
    
    return results
