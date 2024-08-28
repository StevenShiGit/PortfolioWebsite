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
df_appointments = []
query_old_appointments = "SELECT * FROM appointments"
with mysql.connector.connect(**db_config_old) as conn_old:
    df_appointments = pd.read_sql(query_old_appointments, conn_old)

# Connect to the new database and fetch patient data
df_patients = []
query_new_patients = "SELECT id, first_name, last_name FROM patients"
with mysql.connector.connect(**db_config_new) as conn_new:
    df_patients = pd.read_sql(query_new_patients, conn_new)

# Merge to get patient ID on appointments table
df_appointments_with_id = df_appointments.merge(
    df_patients, how='left', left_on=['fname', 'lname'], right_on=['first_name', 'last_name'])

# Drop unnecessary columns
df_appointments_with_id = df_appointments_with_id.drop(columns=['fname', 'lname', 'first_name', 'last_name'])
print(df_appointments_with_id)

# # Fetch data from the new logs table
# query_new_logs = "SELECT * FROM logs"
# df_new_logs = pd.read_sql(query_new_logs, conn_new)

# # Select necessary columns from df_new_logs
# df_new_logs = df_new_logs[['logs_ID', 'logs_STATUS', 'patient_id',
#                            'logs_startdate', 'logs_enddate', 'daysperweek', 'target_HR', 'other_comments']]
# print(df_new_logs)

# # Now merge df_merged_exc with df_new_logs based on 'logs_ID' and 'patient_id'
# # Since 'logs_ID' and 'patient_id' are unique in df_new_logs, you can use them to align data

# # Here, you will use an appropriate merging key that suits your requirement. Adjust this as needed.
# df_final_merged = df_merged_exc.merge(df_new_logs, how='left', on=[
#                                       'patient_id', 'logs_STATUS', 'logs_startdate', 'logs_enddate', 'daysperweek', 'target_HR', 'other_comments'])

# print(df_final_merged)

# # Drop columns that are not needed
# columns_to_drop = [
#     'exclogSTATUS', 'adminusername', 'patientHealthnum',
#     'patientfname', 'patientlname', 'exc_RPE', 'exc_RTC',
#     'exc_row_comments', 'exc_pre_BS', 'exc_post_BS',
#     'hospital_visit_status', 'final_comments', 'exclogID'
# ]
# df_final_cleaned = df_final_merged.drop(columns=columns_to_drop)

# # Rename columns to align with the new schema
# column_rename_map = {
#     'logs_ID': 'log_id',
#     'patient_id': 'patient_id',
#     'day_number_entry': 'day_number_entry',
#     'exc_date': 'exc_date',
#     'exc_weight': 'exc_weight',
#     'exc_type': 'exc_type',
#     'exc_distance': 'exc_distance',
#     'exc_duration': 'exc_duration',
#     'exc_resting_hr': 'exc_resting_hr',
#     'exc_active_hr': 'exc_active_hr',
#     'exc_resting_bp': 'exc_resting_bp',
#     'exc_active_bp': 'exc_active_bp',
#     'exc_RPE': 'exc_RPE',
#     'exc_RTC': 'exc_RTC',
#     'exc_row_comments': 'exc_row_comments',
#     'exc_pre_BS': 'exc_pre_BS',
#     'exc_post_BS': 'exc_post_BS'
# }

# df_final_cleaned = df_final_cleaned.rename(columns=column_rename_map)

# df_final_cleaned = df_final_cleaned.iloc[:907]

# df_final_cleaned['patient_id'] = df_final_cleaned['patient_id'].astype(int)
# df_final_cleaned['log_id'] = df_final_cleaned['log_id'].astype(int)
# df_final_cleaned['admin_id'] = None

# df_final_cleaned['logs_startdate'] = pd.to_datetime(
#     df_final_cleaned['logs_startdate'])
# df_final_cleaned['logs_enddate'] = pd.to_datetime(
#     df_final_cleaned['logs_enddate'])


# df_final_cleaned = df_final_cleaned.replace({np.nan: None})
# print(df_final_cleaned)


# # Save the cleaned and renamed dataframe to a CSV file
# df_final_cleaned.to_csv('merged_test.csv', index=False)

# # Prepare for data insertion
# columns = ['log_id', 'admin_id', 'patient_id', 'day_number_entry', 'exc_date', 'exc_weight', 'exc_type',
#            'exc_distance', 'exc_duration', 'exc_resting_hr', 'exc_active_hr', 'exc_resting_bp', 'exc_active_bp']
# insert_query = """
#     INSERT INTO exc_logs (log_id, admin_id, patient_id, day_number_entry, exc_date, exc_weight, exc_type, exc_distance, exc_duration, exc_resting_hr, exc_active_hr, exc_resting_bp, exc_active_bp)
#     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
# """

# # Insert data into the new database
# cursor_new = conn_new.cursor()

# for row in df_final_cleaned[columns].itertuples(index=False, name=None):
#     cursor_new.execute(insert_query, row)

# conn_new.commit()
# cursor_new.close()
# conn_new.close()
