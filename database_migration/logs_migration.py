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
conn_old = mysql.connector.connect(**db_config_old)
query_old_logs = "SELECT * FROM logs"
query_old_patients = "SELECT * FROM patients"
df_logs = pd.read_sql(query_old_logs, conn_old)
df_patients = pd.read_sql(query_old_patients, conn_old)
conn_old.close()

# Map patient_id from logs table to new patient table's id using healthcard_number
patient_id_map = df_patients.set_index('healthcard_number')['id'].to_dict()
df_logs['patient_id'] = df_logs['patientHealthnum'].map(patient_id_map)

# Manipulate the data to fit the new schema
df_logs['logs_NAME'] = df_logs['logs_NAME'].fillna(
    df_logs['logs_startdate'].apply(lambda x: f"Log starting on {x}"))
df_logs['logs_startdate'] = pd.to_datetime(df_logs['logs_startdate'])
df_logs['logs_enddate'] = pd.to_datetime(df_logs['logs_enddate'])
df_logs['created_on_app'] = False
df_logs['hospital_visit_status'] = None
df_logs['final_comments'] = None

# Select and rename the necessary columns
df_logs = df_logs.rename(columns={
    'logs_STATUS': 'logs_STATUS',
    'logs_NAME': 'logs_NAME',
    'logs_startdate': 'logs_startdate',
    'logs_enddate': 'logs_enddate',
    'daysperweek': 'daysperweek',
    'target_HR': 'target_HR',
    'prescription': 'prescription',
    'other_comments': 'other_comments'
})

# Drop any columns not needed in the new schema
df_logs = df_logs[['logs_STATUS', 'logs_NAME', 'admin_id', 'patient_id', 'logs_startdate', 'logs_enddate', 'daysperweek',
                   'target_HR', 'prescription', 'other_comments', 'created_on_app', 'hospital_visit_status', 'final_comments']]

print(df_logs)

# # Connect to the new database and insert data
# conn_new = mysql.connector.connect(**db_config_new)
# cursor = conn_new.cursor()

# # Create the new table if it doesn't exist
# create_table_query = """
# CREATE TABLE IF NOT EXISTS logs (
#   logs_ID INT PRIMARY KEY AUTO_INCREMENT,
#   logs_STATUS VARCHAR(255) NOT NULL,
#   logs_NAME VARCHAR(255) NOT NULL,
#   admin_id INT,
#   patient_id INT NOT NULL,
#   logs_startdate DATE NOT NULL DEFAULT (CURRENT_TIMESTAMP),
#   logs_enddate DATE NOT NULL,
#   daysperweek INT NOT NULL DEFAULT 7,
#   target_HR VARCHAR(255),
#   prescription VARCHAR(255),
#   other_comments MEDIUMTEXT,
#   created_on_app BOOLEAN NOT NULL DEFAULT FALSE,
#   hospital_visit_status VARCHAR(5),
#   final_comments MEDIUMTEXT
# );
# """
# cursor.execute(create_table_query)

# # Insert the data into the new table
# insert_query = """
# INSERT INTO logs (logs_STATUS, logs_NAME, admin_id, patient_id, logs_startdate, logs_enddate, daysperweek,
#                   target_HR, prescription, other_comments, created_on_app, hospital_visit_status, final_comments)
# VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
# """
# for _, row in df_logs.iterrows():
#     cursor.execute(insert_query, tuple(row))

# conn_new.commit()
# cursor.close()
# conn_new.close()
