import mysql.connector
import datetime
from os import getenv

def get_food_info_week(data, patient_id):
    conn = mysql.connector.connect(
        host='localhost',
        user=getenv("MYSQL_USER"),
        password=getenv("MYSQL_PWD"),
        database=getenv("DATABASE")
    )

    cursor = conn.cursor()
    now = datetime.datetime.now()
    today = now.strftime("%Y-%m-%d")
    week_start = now + datetime.timedelta(days = -now.weekday())
    first_day = week_start.strftime("%Y-%m-%d")
    print(first_day)
    sql = "SELECT * FROM nutrition_logs WHERE patient_id = %s AND date between %s AND %s"
    values = [patient_id, first_day, today]
    cursor.execute(sql, values)
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results

def get_food_info_day(data, patient_id):
    conn = mysql.connector.connect(
        host='localhost',
        user=getenv("MYSQL_USER"),
        password=getenv("MYSQL_PWD"),
        database=getenv("DATABASE")
    )
   
    cursor = conn.cursor()
    sql = "SELECT * FROM nutrition_logs WHERE patient_id = %s AND date = %s"
    values = [patient_id, data["date"]]
    cursor.execute(sql, values)
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def submit_food_info(data, patient_id):
    conn = mysql.connector.connect(
        host='localhost',
        user=getenv("MYSQL_USER"),
        password=getenv("MYSQL_PWD"),
        database=getenv("DATABASE")
    )

    cursor = conn.cursor()
    sql = "INSERT INTO nutrition_logs (patient_id, date, food, calories, fat, protein, carbs, total_sugar, amount, unit) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
    values = [patient_id, data["date"], data["food"], data["calories"], data["fat"], data["protein"], data["carbs"], data["total_sugar"], data["amount"], data["unit"]]
    cursor.execute(sql, values)
    conn.commit()
    cursor.close()
    conn.close()

