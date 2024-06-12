import mysql.connector
from dotenv import load_dotenv
from os import getenv
load_dotenv()
"""
Current Parameters:
    id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    birth_date DATE NOT NULL,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    healthcard_number VARCHAR(20) NOT NULL,
    phone_number VARCHAR(15) NOT NULL,
    email_address VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    address VARCHAR(255) NOT NULL,
    postal_code VARCHAR(10) NOT NULL,
    biography TEXT
"""

mydb = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"), # or some other password
    # database='sampledb'
)

# first create the database
mycursor = mydb.cursor()
mycursor.execute("CREATE DATABASE sampledb")

# then connect into the database
mydb = mysql.connector.connect(
    host='localhost',
    user='root',
    password='1234', # or some other password
    database='sampledb'
)

mycursor = mydb.cursor()

# then make the necessary tables (update the parameters as needed)
mycursor.execute("CREATE TABLE patients (id INT AUTO_INCREMENT PRIMARY KEY, first_name VARCHAR(50) NOT NULL, last_name VARCHAR(50) NOT NULL, birth_date DATE NOT NULL, gender ENUM('Male', 'Female', 'Other') NOT NULL, healthcard_number VARCHAR(20) NOT NULL, phone_number VARCHAR(15) NOT NULL, email_address VARCHAR(100) NOT NULL, password VARCHAR(255) NOT NULL,address VARCHAR(255) NOT NULL, postal_code VARCHAR(10) NOT NULL, biography TEXT)")
mycursor.execute("CREATE TABLE admin (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(100) NOT NULL, password VARCHAR(255) NOT NULL)")
mycursor.execute("INSERT INTO admin (username, password) VALUES ('admin', '$2b$12$QpVsROklMPOQ7YsnhQJ6h.Mqr89zA59Xag9DEQj4Ow9Wld7PKLLXG')")

mydb.commit()
