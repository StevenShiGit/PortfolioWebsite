# this file is for any database calls you want to make!
import json
import mysql.connector
from dotenv import load_dotenv
from os import getenv
load_dotenv()

with open('foods.json') as f:
    foods = json.load(f)

connection = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"),  # or some other password
    database='sampledb'
)

cursor = connection.cursor()

# Create table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS food (
        food_code INT PRIMARY KEY NOT NULL,
        food_description VARCHAR(255) NOT NULL
    )
""")

# Insert data
for food in foods:
    cursor.execute("""
        INSERT INTO food (food_code, food_description)
        VALUES (%s, %s)
    """, (food["food_code"], food["food_description"]))

# Commit changes and close connection
connection.commit()
cursor.close()
connection.close()

print("Table created and data inserted successfully!")
