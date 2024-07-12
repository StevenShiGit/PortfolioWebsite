from mysql.connector import Error
from datetime import timedelta, date
from database_error import DatabaseError
"""
Frontend adds this to data:
- food,
- calories
- fat
- protein
- carbs
- total sugar
- serving size chosen
- amount of the given serving size

Backend adds this to data:
- patient_id 

"""


def create_nutrition_log(db, patient_id, data):
    # preprocess empty nutrition metrics
    nutrition_metrics = ['calories', 'fat', 'protein', 'carbs', 'total_sugar']
    for metric in nutrition_metrics:
        if metric not in data:
            data[metric] = 0
        data[metric] *= data['amount']
    data['patient_id'] = patient_id
    data['date'] = str(date.today())

    if 'unit' not in data:
        data['unit'] = '1 Serving'

    nutrition_cursor = db.cursor()

    try:
        query = """ INSERT INTO nutrition_logs 
                    (patient_id, date, food, calories, fat, protein, carbs, total_sugar, amount, unit) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """

        values = (data['patient_id'], data['date'], data['food'], data['calories'], data['fat'],
                  data['protein'], data['carbs'], data['total_sugar'], data['amount'], data['unit'])
        nutrition_cursor.execute("START TRANSACTION")
        nutrition_cursor.execute(query, values)
        db.commit()
        nutrition_id = nutrition_cursor.lastrowid
    except Error as e:
        db.rollback()
        raise DatabaseError("Failed to create exercise log") from e
    finally:
        nutrition_cursor.close()
    return nutrition_id


def get_nutrition_logs_by_patient(db, patient_id, where="1=1"):
    data = []
    query = "SELECT * FROM nutrition_logs WHERE patient_id = %s and " + where + ";"
    try:
        nutrition_cursor = db.cursor(dictionary=True)
        nutrition_cursor.execute(query, (patient_id,))
        data = nutrition_cursor.fetchall()

        for row in data:
            if 'date' in row and isinstance(row['date'], date):
                row['date'] = row['date'].isoformat()

    except Error as e:
        raise DatabaseError("Failed to get nutrition logs") from e
    finally:
        nutrition_cursor.close()
    return data

# not sure if this is ever used


def get_nutrition_log_by_id(db, patient_id, nutrition_id):
    data = []
    query = "SELECT * FROM nutrition_logs WHERE patient_id = %s and id = %s;"
    try:
        nutrition_cursor = db.cursor(dictionary=True)
        nutrition_cursor.execute(query, (patient_id, nutrition_id))
        data = nutrition_cursor.fetchone()

        if data:
            data['date'] = data['date'].isoformat()

    except Error as e:
        raise DatabaseError("Failed to get nutrition log") from e
    finally:
        nutrition_cursor.close()
    return data


def update_nutrition_log_by_id(db, patient_id, data):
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

    update_query = "UPDATE nutrition_logs SET " + \
        ", ".join(update_parts) + " WHERE id = %s AND patient_id = %s;"
    update_params.extend([id, patient_id])
    update_cursor = db.cursor()

    try:
        update_cursor.execute("START TRANSACTION")
        update_cursor.execute(update_query, tuple(update_params))
        db.commit()
    except Error as e:
        db.rollback()
        raise DatabaseError("Failed to update nutrition log") from e
    finally:
        update_cursor.close()

    return True


def delete_nutrition_log_by_id(db, patient_id, nutrition_id):
    query = "DELETE FROM nutrition_logs WHERE patient_id = %s and id = %s;"
    delete_cursor = db.cursor()

    try:
        delete_cursor.execute("START TRANSACTION")
        delete_cursor.execute(query, (patient_id, nutrition_id))
        db.commit()
    except Error as e:
        db.rollback()
        raise DatabaseError("Failed to delete nutrition log") from e
    finally:
        delete_cursor.close()
    return True
