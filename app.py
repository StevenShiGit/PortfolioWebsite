from flask import Flask, request, jsonify, session, flash, redirect, url_for, render_template
from flask_bcrypt import Bcrypt, generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
from flask_cors import CORS
import mysql.connector
from datetime import timedelta, date

from logs import create_log, create_log_from_app

from dotenv import load_dotenv
from os import getenv
# we dont need the time of the date, we just need YYYY-MM-DD version
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = getenv("FLASK_SECRET_KEY")
app.config['JWT_SECRET_KEY'] = getenv("JWT_SECRET_KEY")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)

CORS(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

# MySQL database connection
mydb = mysql.connector.connect(
    host='localhost',
    user='root',
    password=getenv("MYSQL_PWD"),  # actual password
    database='sampledb'  # actual database name
)
mycursor = mydb.cursor(dictionary=True)


@app.route('/')
def index():
    return 'Welcome to the Flask App!'


@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    email_address = data['email_address']
    password = data['password']
    first_name = data['first_name']
    last_name = data['last_name']
    healthcard_number = data['healthcard_number']
    birth_date = datetime.strptime(data['birth_date'], '%Y-%m-%d').date()
    gender = data['gender']
    phone_number = data['phone_number']
    address = data['address']
    postal_code = data['postal_code']
    biography = data['biography']

    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

    mycursor.execute(
        "SELECT * FROM patients WHERE email_address = %s", (email_address,))
    existing_user = mycursor.fetchone()

    if existing_user:
        return jsonify({"msg": "Email already exists!"}), 400

    try:
        query = """ INSERT INTO patients 
                (email_address, password, first_name, last_name, healthcard_number, birth_date, gender, phone_number, address, postal_code, biography) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """

        values = (email_address, hashed_password, first_name, last_name, healthcard_number,
                  birth_date, gender, phone_number, address, postal_code, biography)

        mycursor.execute(query, values)
        mydb.commit()
    except Exception as e:
        return jsonify({"msg": f"An error occurred: {str(e)}"}), 500

    return jsonify({"msg": "Registration successful!"}), 201


@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if data['login_type'] == 'patient':
        email_address = data['email_address']
        password = data['password']

        mycursor.execute(
            "SELECT * FROM patients WHERE email_address = %s", (email_address,))
        user = mycursor.fetchone()

        if user and bcrypt.check_password_hash(user['password'], password):
            access_token = create_access_token(
                identity=user['id'], additional_claims={"role": "patient"})
            return jsonify(access_token=access_token), 200

        return jsonify({"msg": "Invalid email or password"}), 401
    elif data['login_type'] == 'admin':
        username = data['username']
        password = data['password']

        mycursor.execute(
            "SELECT * FROM admin WHERE username = %s", (username,))
        user = mycursor.fetchone()

        # need to see how we can encrpyt this!
        if user and bcrypt.check_password_hash(user['password'], password):
            access_token = create_access_token(
                identity=user['id'], additional_claims={"role": "admin"})
            return jsonify(access_token=access_token), 200

        return jsonify({"msg": "Invalid email or password"}), 401
    else:
        return jsonify({"msg": "Invalid login type or no login type provided."}), 400


@app.route('/dashboard')
@jwt_required()
def dashboard():
    current_user_id = get_jwt_identity()
    mycursor.execute("SELECT * FROM patients WHERE id = %s",
                     (current_user_id,))
    user = mycursor.fetchone()

    if user:
        print(user)
        return jsonify({"first_name": user['first_name'], "last_name": user['last_name']}), 200

    return jsonify({"msg": "User not found"}), 404


@app.route('/modify-profile', methods=['GET', 'POST'])
@jwt_required()
def modify_profile():
    current_user_id = get_jwt_identity()
    mycursor.execute("SELECT * FROM patients WHERE id = %s",
                     (current_user_id,))
    user = mycursor.fetchone()
    if user:
        if request.method == 'GET':
            user_data = {
                "firstName": user['first_name'],
                "lastName": user['last_name'],
                "email": user['email_address'],
                "phoneNumber": user['phone_number'],
                "address": user['address'],
                "postalCode": user['postal_code'],
                "healthcardNumber": user['healthcard_number'],
                "birthDate": user['birth_date'].strftime('%Y-%m-%d'),
                "gender": user['gender'],
                "biography": user['biography']
            }
            return jsonify(user_data), 200
        if request.method == 'POST':
            data = request.get_json()
            print(data)
            update_fields = ['first_name', 'last_name',
                             'email_address', 'phone_number', 'address', 'postal_code', 'healthcard_number',
                             'birth_date', 'gender', 'biography']
            update_data = {}
            # Iterate over the list of keys and collect the data to update
            for key in update_fields:
                if key in data:
                    update_data[key] = data[key]

            if 'birth_date' in update_data:
                update_data['birth_date'] = datetime.strptime(
                    update_data['birth_date'], '%Y-%m-%d').date()
                print(update_data)
            # Construct the SQL update statement dynamically based on the data provided
            set_clause = ', '.join(
                [f"{key} = %s" for key in update_data.keys()])
            update_values = list(update_data.values())

            if update_data:  # Check if there's any data to update
                try:
                    update_query = f"UPDATE patients SET {
                        set_clause} WHERE id = %s"
                    mycursor.execute(
                        update_query, update_values + [current_user_id])
                    mydb.commit()
                    return jsonify({'message': 'Profile updated successfully'}), 200
                except Exception as e:
                    mydb.rollback()
                    return jsonify({'error': 'Failed to update profile', 'details': str(e)}), 500
            else:
                return jsonify({'message': 'Nothing was updated because there was no new information'}), 200
    else:
        return jsonify({"msg": "User not found"}), 404


@app.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    old_password = data['current_password']
    new_password = data['new_password']

    mycursor.execute("SELECT * FROM patients WHERE id = %s",
                     (current_user_id,))
    user = mycursor.fetchone()

    if user and bcrypt.check_password_hash(user['password'], old_password):
        hashed_password = bcrypt.generate_password_hash(
            new_password).decode('utf-8')
        mycursor.execute(
            "UPDATE patients SET password = %s WHERE id = %s", (hashed_password, current_user_id))
        mydb.commit()
        return jsonify({"msg": "Password changed successfully"}), 200

    return jsonify({"msg": "Invalid password"}), 401


@app.route('/admin-dashboard')
@jwt_required()
def admin_dashboard():
    claims = get_jwt()
    if claims['role'] != 'admin':
        return jsonify({"msg": "Only admins can access this page"}), 403
    current_user_id = get_jwt_identity()
    mycursor.execute("SELECT * FROM admin WHERE id = %s", (current_user_id,))
    user = mycursor.fetchone()

    if user:
        return jsonify({"username": user['username']}), 200

    return jsonify({"msg": "User not found"}), 404


"""
Log actions:

Create (POST)
- assume user provides valid input
- store parsed data in logs table, return logs_ID

Read (GET)
Delete (DELETE)

"""


def get_id_from_username(username):
    admin_cursor = mydb.cursor()
    admin_cursor.execute(
        "SELECT id FROM admin WHERE username = %s", (username,))
    admin_id = admin_cursor.fetchone()
    admin_cursor.close()
    return admin_id if admin_id else None


def get_logs_status(logs_startdate):
    status = 'Inaccessible'
    curr_date = date.today()
    start_date = date.fromisoformat(logs_startdate)
    if curr_date > start_date:
        status = 'Accessible'
    return status


def get_end_date(logs_startdate, daysperweek):
    end_date = date.fromisoformat(logs_startdate) + timedelta(days=daysperweek)
    return end_date.isoformat()


@app.route('/log', methods=['POST', 'GET', 'DELETE'])
@jwt_required()
def log():
    claims = get_jwt()
    data = request.get_json()
    if request.method == 'POST':  # creating new log
        patient_id = get_jwt_identity(
        ) if claims['role'] != 'admin' else data['patient_id']
        logs_NAME = data['logs_NAME']
        logs_startdate = data['logs_startdate']
        daysperweek = data['daysperweek']
        target_HR = data['target_HR']
        prescription = data['prescription']
        other_comments = data['other_comments']
    patient_id = get_jwt_identity(
    ) if claims['role'] != 'admin' else data['patient_id']
    data['patient_id'] = patient_id
    if request.method == 'POST':  # creating new log
        created_on_app = data['created_on_app']

        logs_STATUS = get_logs_status(logs_startdate)
        logs_enddate = get_end_date(logs_startdate, daysperweek)

        log_query = "INSERT INTO logs (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate, daysperweek, target_HR, prescription, other_comments, created_on_app) VALUES (%s, %s ,%s, %s, %s, %s, %s, %s, %s, %s);"
        log_params = (logs_STATUS, logs_NAME, patient_id, logs_startdate, logs_enddate,
                      daysperweek, target_HR, prescription, other_comments, created_on_app)

        log_cursor = mydb.cursor()
        log_id = 0

        try:
            log_cursor.execute(log_query, log_params)
            mydb.commit()

            if 'admin_username' in data.keys() and len(data['admin_username']) > 0:
                admin_id = get_id_from_username(data['admin_username'])
                log_cursor.execute(
                    "INSERT INTO logs (admin_id) VALUES (%s);", (admin_id,))
                mydb.commit()

            log_id = log_cursor.lastrowid
            print('log_id: ', log_id)
            log_cursor.close()
        except Exception as e:
            print(str(e))
            return jsonify({"msg": f"An error occurred: {str(e)}"}), 500

        cursor = mydb.cursor()
        cursor.execute("SELECT * FROM logs WHERE logs_ID = %s", (log_id,))
        print(cursor.fetchall())
        cursor.close()

        return jsonify({"id": log_id}), 201
        succeeded, log_id_or_err = create_log_from_app(
            data, mydb) if created_on_app else create_log(data, mydb)
        if succeeded:
            return jsonify({"id": log_id_or_err}), 201
        else:
            return jsonify({"msg": f"An error occurred: {str(log_id_or_err)}"}), 500

    elif request.method == 'DELETE':
        log_id = data['logs_ID']
        log_cursor = mydb.cursor()
        log_cursor.execute("DELETE FROM logs WHERE logs_ID = %s;", (log_id))
        mydb.commit()
        pass
    elif request.method == 'GET':
        pass


if __name__ == '__main__':
    app.run(debug=True)
