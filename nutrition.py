from mysql.connector import Error
from datetime import datetime, timedelta
from logger_config import logger
from errors import DatabaseError


def get_food_info_week(db, patient_id):
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")
    week_start = now + timedelta(days = -now.weekday())
    first_day = week_start.strftime("%Y-%m-%d")
    sql = "SELECT * FROM nutrition_logs WHERE patient_id = %s AND date between %s AND %s"
    values = [patient_id, first_day, today]
    with db.cursor() as cursor:
        try:
            cursor.execute(sql, values)
            results = cursor.fetchall()
            return results
        except Error as e:
            logger.error("Error getting food_info_week from app: %s", e)
            raise DatabaseError("Error getting food_info_week from app") from e

def get_food_info_day(db, patient_id, date):
    sql = "SELECT * FROM nutrition_logs WHERE patient_id = %s AND date = %s"
    values = [patient_id, date]
    with db.cursor() as cursor:
        try:
            cursor.execute(sql, values)
            results = cursor.fetchall()
            return results
        except Error as e:
            logger.error("Error getting food_info_day from app: %s", e)
            raise DatabaseError("Error getting food_info_day from app") from e


def submit_food_info(db, patient_id, data):
    sql = "INSERT INTO nutrition_logs (patient_id, date, food, calories, fat, protein, carbs, total_sugar, amount, unit) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
    values = [patient_id, data["date"], data["food"], data["calories"], data["fat"], data["protein"], data["carbs"], data["total_sugar"], data["amount"], data["unit"]]
    with db.cursor() as cursor:
        try:
            cursor.execute(sql, values)
            db.commit()
        except Error as e:
            logger.error("Error submitting food info from app: %s", e)
            raise DatabaseError("Error submitting food info from app") from e
            db.rollback()
