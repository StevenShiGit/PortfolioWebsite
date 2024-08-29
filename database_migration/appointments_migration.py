import mysql.connector
import pandas as pd
from datetime import datetime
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
df_appointments = []
query_old_appointments = "SELECT * FROM appointments"
with mysql.connector.connect(**db_config_old) as conn_old:
    df_appointments = pd.read_sql(query_old_appointments, conn_old)

# Connect to the new database and fetch patient data
df_patients = []
query_new_patients = "SELECT id AS patient_id, first_name, last_name FROM patients"
with mysql.connector.connect(**db_config_new) as conn_new:
    df_patients = pd.read_sql(query_new_patients, conn_new)

# Merge to get patient ID on appointments table
df_appointments_with_id = df_appointments.merge(
    df_patients, how='left', left_on=['fname', 'lname'], right_on=['first_name', 'last_name'])

# Drop unnecessary columns
df_appointments_with_id = df_appointments_with_id.drop(columns=['id', 'fname', 'lname', 'first_name', 'last_name'])
df_final_cleaned = df_appointments_with_id.dropna(subset=['patient_id'])
df_final_cleaned['patient_id'] = df_final_cleaned['patient_id'].astype(int)
df_final_cleaned['date'] = pd.to_datetime(df_final_cleaned['date'], format='%m-%d-%Y')
print(df_final_cleaned)


# Save the cleaned and renamed dataframe to a CSV file
df_final_cleaned.to_csv('merged_appts.csv', index=False)

# Prepare for data insertion
columns = ['patient_id', 'status', 'startTime', 'reason', 'date']
insert_query = """
    INSERT INTO appointments (patient_id, status, start_time, reason, date)
    VALUES (%s, %s, %s, %s, %s)
"""

# Insert data into the new database
with mysql.connector.connect(**db_config_new) as conn_new:
    with conn_new.cursor() as cursor_new:
        for row in df_final_cleaned[columns].itertuples(index=False, name=None):
            cursor_new.execute(insert_query, row)
        conn_new.commit()

        cursor_new.execute("SELECT * FROM appointments LIMIT 10;")
        print(cursor_new.fetchall())
