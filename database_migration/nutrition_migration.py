import mysql.connector
import pandas as pd
from datetime import datetime
import numpy as np
# Database connection configuration
db_config_old = {
    'user': 'orhc-app',
    'password': 'orhc',
    'host': 'localhost',
    'database': 'oscar'
}

db_config_new = {
    'user': 'admin',
    'password': 'orhc',
    'host': 'localhost',
    'database': 'patientportal'
}

# Connect to the old database and fetch data
conn_old = mysql.connector.connect(**db_config_old)
query_old_exc_logs = "SELECT * FROM nutrition"
nutrition_logs = pd.read_sql(query_old_exc_logs, conn_old)

nutrition_logs = nutrition_logs.drop(columns=['patient_id'])
conn_old.close()

# Connect to the new database and fetch patient data
conn_new = mysql.connector.connect(**db_config_new)
query_new_patients = "SELECT id, healthcard_number FROM patients"
df_patients = pd.read_sql(query_new_patients, conn_new)

# Map patient_id from logs table to new patient table's id using healthcard_number
patient_id_map = df_patients.set_index('healthcard_number')['id'].to_dict()
nutrition_logs['patient_id'] = nutrition_logs['username'].map(
    patient_id_map)
nutrition_logs.drop(columns=['username', 'id'], inplace=True)
nutrition_logs.dropna(subset=['patient_id'], inplace=True)

nutrition_logs['patient_id'] = nutrition_logs['patient_id'].astype(int)

print(nutrition_logs)

# Define the columns in the correct order for insertion
columns = [
    'patient_id', 'date', 'food', 'calories', 'fat', 'protein', 'carbs',
    'total_sugar', 'amount', 'unit'
]

# Prepare the insert query
insert_query = """
    INSERT INTO nutrition_logs (
        patient_id, date, food, calories, fat, protein, carbs, 
        total_sugar, amount, unit
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# Insert data into the new database
cursor_new = conn_new.cursor()

for row in nutrition_logs[columns].itertuples(index=False, name=None):
    cursor_new.execute(insert_query, row)

conn_new.commit()
cursor_new.close()
conn_new.close()
