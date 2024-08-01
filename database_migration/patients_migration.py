import mysql.connector
import pandas as pd

db_config_new = {
    'user': 'new_user',
    'password': 'new_password',
    'host': 'new_host',
    'database': 'new_database'
}

# Connect to the old database and fetch data
conn_old = mysql.connector.connect(host='localhost',
                                   user='orhc-app',
                                   password='orhc',
                                   database='oscar')
query = "SELECT * FROM patients"
df = pd.read_sql(query, conn_old)
conn_old.close()

# Manipulate the data to fit the new schema
df['gender'] = df['gender'].str.capitalize()  # Ensure gender is capitalized
df = df.rename(columns={
    'id': 'id',
    'first_name': 'first_name',
    'last_name': 'last_name',
    'birth_date': 'birth_date',
    'gender': 'gender',
    'healthcard_number': 'healthcard_number',
    'phone_number': 'phone_number',
    'email_address': 'email_address',
    'password': 'password',
    'address': 'address',
    'postal_code': 'postal_code',
    'biography': 'biography'
})

# Drop any columns not needed in the new schema (if any)
df = df[['id', 'first_name', 'last_name', 'birth_date', 'gender', 'healthcard_number',
         'phone_number', 'email_address', 'password', 'address', 'postal_code', 'biography']]

print(df)

# # Connect to the new database and insert data
# conn_new = mysql.connector.connect(**db_config_new)
# cursor = conn_new.cursor()

# # Insert the data into the new table
# insert_query = """
# INSERT INTO patients (first_name, last_name, birth_date, gender, healthcard_number, phone_number, email_address, password, address, postal_code, biography)
# VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
# """
# for _, row in df.iterrows():
#     cursor.execute(insert_query, tuple(row))

# conn_new.commit()
# cursor.close()
# conn_new.close()
