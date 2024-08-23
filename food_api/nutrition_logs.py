from mysql.connector import Error
from datetime import timedelta, date
from datetime import datetime
from logger_config import logger
from errors import InputError, DatabaseError
import json
from food_api.semantic_search import get_openai_embedding
import faiss
import numpy as np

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
    print(data)
    nutrition_metrics = ['calories', 'fat', 'protein', 'carbs', 'total_sugar']
    for metric in nutrition_metrics:
        if metric not in data:
            data[metric] = 0
        data[metric] *= data['amount']
    data['patient_id'] = patient_id

    if "date" in data:
        try:
            # Try parsing the date with time information
            parsed_date = datetime.strptime(
                data['date'], '%Y-%m-%dT%H:%M:%S.%fZ')
        except ValueError:
            # If it fails, try parsing the date without time information
            parsed_date = datetime.strptime(data['date'], '%Y-%m-%d')

        # This converts the datetime object to a date object, removing time information
        sql_date = parsed_date.date()
        data['date'] = sql_date.isoformat()
    else:
        data['date'] = str(date.today())

    if 'unit' not in data:
        data['unit'] = '1 Serving'

    query = """ INSERT INTO nutrition_logs 
                (patient_id, date, food, calories, fat, protein, carbs, total_sugar, amount, unit) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
    values = (data['patient_id'], data['date'], data['food'], data['calories'], data['fat'],
              data['protein'], data['carbs'], data['total_sugar'], data['amount'], data['unit'])
    nutrition_id = None
    with db.cursor() as nutrition_cursor:
        try:
            nutrition_cursor.execute("START TRANSACTION")
            nutrition_cursor.execute(query, values)
            db.commit()
            nutrition_id = nutrition_cursor.lastrowid
        except Error as e:
            db.rollback()
            logger.error(f"Failed to create nutrition log: {e}")
            raise DatabaseError("Failed to create exercise log") from e
    return nutrition_id


def get_nutrition_logs_by_patient(db, patient_id, where="1=1"):
    data = []
    query = "SELECT * FROM nutrition_logs WHERE patient_id = %s and " + where + ";"
    with db.cursor(dictionary=True) as nutrition_cursor:
        try:
            nutrition_cursor.execute(query, (patient_id,))
            data = nutrition_cursor.fetchall()

            for row in data:
                if 'date' in row and isinstance(row['date'], date):
                    row['date'] = row['date'].isoformat()

        except Error as e:
            logger.error(f"Failed to get nutrition logs: {e}")
            raise DatabaseError("Failed to get nutrition logs") from e
    return data


def get_weekly_totals(db, patient_id, start_date, end_date):
    totals = {}
    query = """
        SELECT 
            SUM(calories) as total_calories,
            SUM(fat) as total_fat,
            SUM(protein) as total_protein,
            SUM(carbs) as total_carbs,
            SUM(total_sugar) as total_sugar
        FROM 
            nutrition_logs 
        WHERE 
            patient_id = %s AND date BETWEEN %s AND %s;
    """
    with db.cursor(dictionary=True) as nutrition_cursor:
        try:
            nutrition_cursor.execute(query, (patient_id, start_date, end_date))
            totals = nutrition_cursor.fetchone()
        except Error as e:
            logger.error(f"Failed to get weekly totals: {e}")
            raise DatabaseError("Failed to get weekly totals") from e

    for key in totals:
        if totals[key] in (None, ''):
            totals[key] = 0
        else:
            totals[key] = round(totals[key], 2)
    return totals


def get_nutrition_log_by_id(db, patient_id, nutrition_id):
    data = []
    query = "SELECT * FROM nutrition_logs WHERE patient_id = %s and id = %s;"
    with db.cursor(dictionary=True) as nutrition_cursor:
        try:
            nutrition_cursor.execute(query, (patient_id, nutrition_id))
            data = nutrition_cursor.fetchone()

            if data:
                data['date'] = data['date'].isoformat()

        except Error as e:
            raise DatabaseError("Failed to get nutrition log") from e
    return data


def update_nutrition_log_by_id(db, patient_id, data):
    # Prepare the update query dynamically based on provided data
    update_parts = []
    update_params = []

    id = data.pop('id', None)
    if id is None or patient_id is None:
        logger.error("Either patient id or log id wasn't provided for update")
        raise InputError(
            "Either patient id or log id wasn't provided for update")

    for column, value in data.items():
        update_parts.append(f"{column} = %s")
        update_params.append(value)

    if not update_parts:
        logger.error("No data provided for update")
        raise InputError("No data provided for nutrition log update")

    update_query = "UPDATE nutrition_logs SET " + \
        ", ".join(update_parts) + " WHERE id = %s AND patient_id = %s;"
    update_params.extend([id, patient_id])

    with db.cursor() as update_cursor:
        try:
            update_cursor.execute("START TRANSACTION")
            update_cursor.execute(update_query, tuple(update_params))
            db.commit()
        except Error as e:
            db.rollback()
            logger.error(f"Failed to update nutrition log: {e}")
            raise DatabaseError("Failed to update nutrition log") from e
    return


def delete_nutrition_log_by_id(db, patient_id, nutrition_id):
    query = "DELETE FROM nutrition_logs WHERE patient_id = %s and id = %s;"
    with db.cursor() as delete_cursor:
        try:
            delete_cursor.execute("START TRANSACTION")
            delete_cursor.execute(query, (patient_id, nutrition_id))
            db.commit()
        except Error as e:
            db.rollback()
            logger.error(f"Failed to delete nutrition log: {e}")
            raise DatabaseError("Failed to delete nutrition log") from e
    return True


def find_max_food_code(db):
    query = "SELECT MAX(food_code) FROM food_nutrient_info;"
    with db.cursor() as cursor:
        try:
            cursor.execute(query)
            max_food_code = cursor.fetchone()[0]
        except Error as e:
            logger.error(f"Failed to find max food code: {e}")
            raise DatabaseError("Failed to find max food code") from e
    return max_food_code


def insert_user_created_food(db, data):
    data['food'] = data['food'].strip()
    check_query = "SELECT food_code FROM food_nutrient_info WHERE LOWER(food_description) = LOWER(%s)"
    with db.cursor() as cursor:
        try:
            cursor.execute(check_query, (data['food'],))
            results = cursor.fetchall()
            if results:
                logger.info(f"Food '{data['food']}' already exists in the database with food_codes {[result for result in results]}")
                return False
        except Error as e:
            logger.error(f"Failed to check if food exists in database: {e}")
            raise DatabaseError("Failed to check if food exists in database") from e

    # Fill missing nutrition data with default values
    nutrition_metrics = ['calories', 'fat', 'protein', 'carbs', 'total_sugar']
    for metric in nutrition_metrics:
        if metric not in data:
            data[metric] = 0

    # Generate a new food code
    max_food_code = find_max_food_code(db)
    if max_food_code < 10000:
        data['food_code'] = 10000
    else:
        data['food_code'] = max_food_code + 1

    # Handle serving sizes
    if 'unit' not in data:
        data['unit'] = json.dumps({'1 Serving': 1})
    else:
        data['unit'] = json.dumps({f"{data['unit']}": 1})

    # Get the embedding vector for the new food
    embedding_vector = get_openai_embedding(data['food'])

    # SQL query to insert the new food item into the database
    query = """ 
        INSERT INTO food_nutrient_info 
        (food_code, food_description, calories, fat, protein, carbs, total_sugar, serving_sizes, created_by_user, embedding_vector) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
    """
    values = (
        data['food_code'], data['food'], data['calories'], data['fat'],
        data['protein'], data['carbs'], data['total_sugar'], data['unit'],
        data['created_by_user'], embedding_vector
    )

    nutrition_id = None
    with db.cursor() as food_nutrient_info:
        try:
            food_nutrient_info.execute("START TRANSACTION")
            food_nutrient_info.execute(query, values)
            db.commit()
            nutrition_id = food_nutrient_info.lastrowid

            # Load the existing FAISS index
            index = faiss.read_index("./food_api/food_embeddings.index")

            # Convert the embedding vector to a NumPy array and reshape
            new_embedding = np.frombuffer(embedding_vector, dtype=np.float32).reshape(1, -1)

            # Add the new embedding to the FAISS index with the corresponding food code as ID
            index.add_with_ids(new_embedding, np.array([data['food_code']]))

            # Save the updated index to the file
            faiss.write_index(index, "./food_api/food_embeddings.index")

        except Error as e:
            db.rollback()
            logger.error(f"Failed to add food to database: {e}")
            raise DatabaseError("Failed to add food to database") from e

    return nutrition_id


def get_weekly_macronutrient_totals(db, patient_id, start_date, end_date):
    # Create a dictionary to store totals with default values of 0
    totals = {
        'dates': [],
        'calories': [],
        'protein': [],
        'fat': [],
        'carbs': []
    }

    # Generate a list of all dates in the range
    current_date = start_date
    date_range = {}
    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        date_range[date_str] = {
            'calories': 0,
            'protein': 0,
            'fat': 0,
            'carbs': 0
        }
        current_date += timedelta(days=1)

    # Query to get the nutrition data
    query = """
        SELECT
            date,
            SUM(calories) AS total_calories,
            SUM(protein) AS total_protein,
            SUM(fat) AS total_fat,
            SUM(carbs) AS total_carbs
        FROM 
            nutrition_logs
        WHERE
            patient_id = %s AND date BETWEEN %s AND %s
        GROUP BY 
            date
        ORDER BY
            date;
    """

    with db.cursor(dictionary=True) as cursor:
        try:
            cursor.execute(query, (patient_id, start_date.strftime(
                '%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
            results = cursor.fetchall()

            # Populate the date_range dictionary with actual data
            for row in results:
                date_str = row['date'].strftime('%Y-%m-%d')
                if date_str in date_range:
                    date_range[date_str]['calories'] = row['total_calories']
                    date_range[date_str]['protein'] = row['total_protein']
                    date_range[date_str]['fat'] = row['total_fat']
                    date_range[date_str]['carbs'] = row['total_carbs']

        except Error as e:
            logger.error(f"Failed to get weekly macronutrient totals: {e}")
            raise DatabaseError(
                "Failed to get weekly macronutrient totals") from e

    # Fill the totals dictionary with the date_range data
    totals['dates'] = sorted(date_range.keys())
    totals['calories'] = [date_range[date]['calories']
                          for date in totals['dates']]
    totals['protein'] = [date_range[date]['protein']
                         for date in totals['dates']]
    totals['fat'] = [date_range[date]['fat'] for date in totals['dates']]
    totals['carbs'] = [date_range[date]['carbs'] for date in totals['dates']]

    return totals
