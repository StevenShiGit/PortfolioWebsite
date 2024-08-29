import mysql.connector
import pandas as pd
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
df_tokens = []
query_old_tokens = "SELECT * FROM expo_token"
with mysql.connector.connect(**db_config_old) as conn_old:
    df_tokens = pd.read_sql(query_old_tokens, conn_old)

# Connect to the new database and fetch patient data
df_patients = []
query_new_patients = "SELECT id AS patient_id, email_address FROM patients"
with mysql.connector.connect(**db_config_new) as conn_new:
    df_patients = pd.read_sql(query_new_patients, conn_new)

# Merge to get patient ID on tokens table
df_tokens_with_id = df_tokens.merge(
    df_patients, how='left', left_on=['email'], right_on=['email_address'])

# Drop unnecessary columns
df_tokens_with_id = df_tokens_with_id.drop(columns=['id', 'email', 'email_address'])
df_final_cleaned = df_tokens_with_id.dropna(subset=['patient_id'])
df_final_cleaned['patient_id'] = df_final_cleaned['patient_id'].astype(int)
print(df_final_cleaned)


# Save the cleaned and renamed dataframe to a CSV file
df_final_cleaned.to_csv('merged_tokens.csv', index=False)

# Prepare for data insertion
columns = ['patient_id', 'token']
insert_query = """
    INSERT INTO expo_token (patient_id, token)
    VALUES (%s, %s)
"""

# Insert data into the new database
with mysql.connector.connect(**db_config_new) as conn_new:
    with conn_new.cursor() as cursor_new:
        for row in df_final_cleaned[columns].itertuples(index=False, name=None):
            cursor_new.execute(insert_query, row)
        conn_new.commit()
