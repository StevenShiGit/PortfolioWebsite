# Flask imports
from flask import Flask, request, jsonify
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
from flask_cors import CORS

# MySQL imports
from httpx import get
import mysql.connector
from mysql.connector import pooling

# Scheduler imports
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import atexit

# Log imports
from logs import (
    create_log, get_log_by_id, delete_log_by_id, get_logs_by_patient, update_log_by_id, update_log_statuses, update_log_status_completed,
    create_log_for_app,
    create_exc_log, get_exc_logs_by_id, get_day_number_entry, update_exc_log_by_id,
    create_training_log, get_training_logs_by_id, update_training_log_by_id, update_other_exercise,
    create_reflection_log, get_reflection_log_by_id, update_reflection_log_by_id
)
from exercise import get_exc_info_day, get_exc_info_week
from food_api.nutrition_logs import create_nutrition_log, get_nutrition_logs_by_patient, update_nutrition_log_by_id, delete_nutrition_log_by_id, get_weekly_totals, insert_user_created_food, get_weekly_macronutrient_totals
from nutrition import get_food_info_day, get_food_info_week, submit_food_info

# Semantic Search imports
from food_api.semantic_search import get_openai_embedding, faiss_init, search_food
import faiss

# OpenAI Nutrient Generation imports
from openai import OpenAI
from werkzeug.utils import secure_filename
import tempfile

# Appointment imports
from from_oscar import add_oscar_appts_to_db
from push_notification import push_notifications, email_notifications
from appointments import get_appts_by_patient, get_next_appt

# Debugging and Logging imports
from logger_config import logger
from errors import DatabaseError, InputError

# Environment imports
import os
from os import getenv
from dotenv import load_dotenv

# Other Utilities
from datetime import timedelta, date, datetime
import numpy as np
import requests
import base64
import re
import json


load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = getenv("FLASK_SECRET_KEY")
app.config['JWT_SECRET_KEY'] = getenv("JWT_SECRET_KEY")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(days=int(getenv("TOKEN_EXPIRY")))
app.config['DEBUG'] = False

CORS(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)
client = OpenAI(api_key=getenv("OPENAI_API_KEY"))

dbconfig = {
    "host": 'localhost',
    "user": getenv("MYSQL_USER"),
    "password": getenv("MYSQL_PWD"),
    "database": getenv("DATABASE")  # replace with actual db name
}

pool = pooling.MySQLConnectionPool(
    pool_name="mypool",
    pool_size=10,
    **dbconfig
)
with pool.get_connection() as db:
    faiss_init(db)
index = faiss.read_index("./food_api/food_embeddings.index")
print("faiss loaded")

def daily_oscar_appts_job():
    with pool.get_connection() as db:
        # Update appointments database with today's appointments
        add_oscar_appts_to_db(db)
        # Send push notifications to any patients with an appointment tomorrow
        push_notifications(db)
        # Send email notifications to any patients with an appointment tomorrow
        email_notifications(db)

scheduler = BackgroundScheduler()
eight_am_daily = CronTrigger(hour=8, minute=0)
scheduler.add_job(func=daily_oscar_appts_job, trigger=eight_am_daily)
# Runs daily
scheduler.start()
# Shuts down the scheduler when exiting the app
atexit.register(lambda: scheduler.shutdown())

@app.errorhandler(DatabaseError)
def handle_database_error(error):
    return jsonify({"msg": str(error)}), 500


@app.errorhandler(InputError)
def handle_input_error(error):
    return jsonify({"msg": str(error)}), 400

# Custom response for expired tokens
@jwt.expired_token_loader
def expired_token_callback(header, expired_token):
    logger.info('User token is expired! Header: %s', header)
    return jsonify({
        'status': 401,
        'sub_status': 42,
        'message': f'The token has expired'
    }), 401


# Custom response for invalid tokens
@jwt.invalid_token_loader
def invalid_token_callback(error):
    logger.info('User token is invalid: %s', error)
    return jsonify({
        'status': 422,
        'sub_status': 42,
        'message': 'Invalid token'
    }), 422


# Custom response for unauthorized access
@jwt.unauthorized_loader
def unauthorized_callback(error):
    logger.info('User is unauthorized to access this: %s', error)
    return jsonify({
        'status': 401,
        'sub_status': 42,
        'message': 'Missing authorization header'
    }), 401


@app.route('/')
def homepage():
    return 'Welcome to the Flask App!'


@app.route('/delete-patient', methods=['DELETE'])
@jwt_required()
def delete_patient():
    claims = get_jwt()
    if claims['role'] != 'admin':
        return jsonify({"msg": "Only admins can access this page"}), 403

    data = request.get_json()
    patient_id = data['patient_id']

    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            try:
                cursor.execute(
                    "SELECT * FROM patients WHERE id = %s", (patient_id,))
                patient = cursor.fetchone()

                if not patient:
                    return jsonify({"msg": "Patient not found!"}), 404

                cursor.execute(
                    "DELETE FROM patients WHERE id = %s", (patient_id,))
                db.commit()
            except Exception as e:
                return jsonify({"msg": f"An error occurred: {str(e)}"}), 500
    return jsonify({"msg": "Patient deleted successfully!"}), 200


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
    # make users change password yearly since we don't use 2FA
    change_password_date = date.today() + timedelta(days=365)

    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:

            cursor.execute(
                "SELECT * FROM patients WHERE email_address = %s", (email_address,))
            existing_user = cursor.fetchone()

            if existing_user:
                return jsonify({"msg": "Email already exists!"}), 400
            if existing_user:
                return jsonify({"msg": "Email already exists!"}), 400

            try:
                query = """ INSERT INTO patients
                        (email_address, password, first_name, last_name, healthcard_number, birth_date,
                         gender, phone_number, address, postal_code, biography, change_password_date)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """

                values = (email_address, hashed_password, first_name, last_name, healthcard_number,
                          birth_date, gender, phone_number, address, postal_code, biography, change_password_date)

                cursor.execute(query, values)
                db.commit()
            except Exception as e:
                return jsonify({"msg": f"An error occurred: {str(e)}"}), 500

    return jsonify({"msg": "Registration successful!"}), 201


@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            if data['login_type'] == 'patient':
                email_address = data['email_address']
                password = data['password']

                cursor.execute(
                    "SELECT * FROM patients WHERE email_address = %s", (email_address,))
                user = cursor.fetchone()

                if not user:
                    return jsonify({"msg": "Email not found"}), 401

                if user and bcrypt.check_password_hash(user['password'], password):
                    access_token = create_access_token(
                        identity=user['id'], additional_claims={"role": "patient"})
                    # update log statuses before user logs in
                    update_log_statuses(db, user['id'])
                    return jsonify(access_token=access_token), 200

                return jsonify({"msg": "Invalid email or password"}), 401
            elif data['login_type'] == 'admin':
                username = data['username']
                password = data['password']

                cursor.execute(
                    "SELECT * FROM admin WHERE username = %s", (username,))
                user = cursor.fetchone()

                # need to see how we can encrpyt this!
                if user and bcrypt.check_password_hash(user['password'], password):
                    access_token = create_access_token(
                        identity=user['id'], additional_claims={"role": "admin"})
                    return jsonify(access_token=access_token), 200

                return jsonify({"msg": "Invalid email or password"}), 401
            else:
                return jsonify({"msg": "Invalid login type or no login type provided."}), 400


@app.route('/get_name', methods=['GET'])
@jwt_required()
def get_name():
    patient_id = get_jwt_identity()
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            try:
                sql = "SELECT first_name, last_name FROM patients where id = %s"
                values = [patient_id]
                cursor.execute(sql, values)
                data = cursor.fetchone()
                return jsonify(data)
            except Exception as e:
                logger.error(
                    "ERROR at /get_name fetching patient data: %s", e)
                raise DatabaseError(
                    "ERROR at /get_name fetching patient data") from e


@app.route('/modify-profile', methods=['GET', 'POST'])
@jwt_required()
def modify_profile():
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            current_user_id = get_jwt_identity()
            cursor.execute("SELECT * FROM patients WHERE id = %s",
                           (current_user_id,))
            user = cursor.fetchone()
            if not user:
                return jsonify({"msg": "User not found"}), 404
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
                update_fields = ['first_name', 'last_name',
                                 'email_address', 'phone_number', 'address', 'postal_code', 'healthcard_number',
                                 'birth_date', 'gender', 'biography']
                update_data = {key: data[key]
                               for key in update_fields if key in data}

                if 'birth_date' in update_data:
                    update_data['birth_date'] = datetime.strptime(
                        update_data['birth_date'], '%Y-%m-%d').date()
                if not update_data:
                    return jsonify({'message': 'Nothing was updated because there was no new information'}), 200
                # Construct the SQL update statement dynamically based on the data provided
                set_clause = ', '.join(
                    [f"{key} = %s" for key in update_data.keys()])
                update_values = list(update_data.values())

                update_query = f"UPDATE patients SET {set_clause} WHERE id = %s"
                try:
                    cursor.execute(
                        update_query, update_values + [current_user_id])
                    db.commit()
                    return jsonify({'message': 'Profile updated successfully'}), 200
                except Exception as e:
                    db.rollback()
                    return jsonify({'error': 'Failed to update profile', 'details': str(e)}), 500


@app.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    old_password = data.get('current_password')
    new_password = data.get('new_password')
    force_change = data.get('force_change')

    if not (old_password and new_password):
        return jsonify({"msg": "Missing old or new password"}), 400

    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT * FROM patients WHERE id = %s",
                           (current_user_id,))
            user = cursor.fetchone()

            if not user:
                return jsonify({"msg": "User not found"}), 404

            if bcrypt.check_password_hash(user['password'], new_password):
                return jsonify({"msg": "New password cannot be the same as the old password"}), 400

            can_change_password = bcrypt.check_password_hash(
                user['password'], old_password) or force_change

            if not can_change_password:
                return jsonify({"msg": "Incorrect old password"}), 401

            hashed_password = bcrypt.generate_password_hash(
                new_password).decode('utf-8')
            change_password_date = date.today() + timedelta(days=365)
            try:
                cursor.execute("START TRANSACTION")
                cursor.execute(
                    "UPDATE patients SET password = %s, change_password_date = %s WHERE id = %s", (hashed_password, change_password_date, current_user_id))
                db.commit()
            except mysql.connector.Error as e:
                db.rollback()
                logger.error("Error changing password: %s", e)
                return jsonify({"msg": "An error occurred while changing password"}), 500
            return jsonify({"msg": "Password changed successfully"}), 200


@app.route('/log', methods=['POST', 'GET', 'PUT', 'DELETE'])
@jwt_required()
def log():
    claims = get_jwt()
    if request.method == "GET":  # making a new log
        logs_ID = request.args.get('logs_ID')
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')

        # input validation
        if not logs_ID:
            return jsonify({"msg": "Missing logs_ID"}), 400
        if not patient_id:
            return jsonify({"msg": "Missing patient_id"}), 400

        with pool.get_connection() as db:
            with db.cursor(dictionary=True) as cursor:
                # get logs
                log = get_log_by_id(db, patient_id, logs_ID)
                if not log:
                    return jsonify({"msg": f"Log with id {logs_ID} not found"}), 404
                exc_logs = get_exc_logs_by_id(db, patient_id, logs_ID)
                training_logs = get_training_logs_by_id(
                    db, patient_id, logs_ID)
                reflection_log = get_reflection_log_by_id(
                    db, patient_id, logs_ID)

                return jsonify({
                    "log": log,
                    "exc_logs": exc_logs,
                    "training_logs": training_logs,
                    "reflection_log": reflection_log
                }), 200

    data = request.get_json()
    patient_id = get_jwt_identity(
    ) if claims['role'] == 'patient' else request.args.get('patient_id')
    if not patient_id:
        return jsonify({"msg": "Missing patient_id"}), 400

    if request.method == 'POST':  # creating new log
        mandatory_fields = ['logs_startdate', 'daysperweek']
        for field in mandatory_fields:
            if field not in data:
                return jsonify({"msg": f"Missing {field}"}), 400

        with pool.get_connection() as db:
            with db.cursor(dictionary=True) as cursor:
                log_id = create_log(db, patient_id, data)
                curr_date = date.fromisoformat(data['logs_startdate'])

                # pre-populate logs
                for day in range(1, data['daysperweek']+1):
                    exc_data = {
                        "patient_id": patient_id,
                        "log_id": log_id,
                        "day_number_entry": day,
                        "exc_date": curr_date,
                    }
                    create_exc_log(db, patient_id, exc_data)

                    training_data = {
                        "patient_id": patient_id,
                        "log_id": log_id,
                        "day_number_entry": day,
                        "date_entry": curr_date
                    }
                    create_training_log(db, patient_id, training_data)

                    curr_date += timedelta(days=1)

                reflection_data = {
                    'patient_id': patient_id,
                    'log_id': log_id,
                }
                create_reflection_log(db, patient_id, reflection_data)

                return jsonify({"id": log_id}), 201

    if request.method == 'PUT':  # updating log
        logs_ID = data.get('logs_ID', None)
        if not logs_ID:
            return jsonify({"msg": "Missing logs_ID"}), 400
        with pool.get_connection() as db:
            log = get_log_by_id(db, patient_id, logs_ID)
            if not log:
                return jsonify({"msg": f"Log with id {logs_ID} not found"}), 404
            update_log_by_id(db, patient_id, data)
        return jsonify({"msg": "Successfully updated log"}), 200

    if request.method == 'DELETE':
        logs_ID = data.get('logs_ID', None)
        if not logs_ID:
            return jsonify({"msg": "Missing logs_ID"}), 400

        with pool.get_connection() as db:
            log = get_log_by_id(db, patient_id, logs_ID)
            if not log:
                return jsonify({"msg": f"Log with id {logs_ID} not found"}), 404
            delete_log_by_id(db, patient_id, logs_ID)
        return jsonify({"msg": f"Successfully deleted log {logs_ID}"}), 200


@app.route('/logs', methods=['GET'])
@jwt_required()
def logs():
    claims = get_jwt()
    patient_id = get_jwt_identity(
    ) if claims['role'] == 'patient' else request.args.get('patient_id')

    if not patient_id:
        return jsonify({"msg": "Missing patient_id"}), 400
    with pool.get_connection() as db:
        logs = get_logs_by_patient(db, patient_id)
        return jsonify({"data": logs}), 200


@app.route('/exc_log', methods=["GET", "POST", "PUT"])
@jwt_required()
def exc_log():
    claims = get_jwt()
    if request.method == "POST":
        data = request.get_json()
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')

        if not patient_id:
            return jsonify({"msg": "Missing patient_id"}), 400

        # logic so that app does not need to supply "log_id" or "day_number_entry" as input
        created_on_app = data.pop('created_on_app', False)
        log_id = 0
        if created_on_app:
            current_date = data.get('exc_date', date.today().isoformat())
            with pool.get_connection() as db:
                logs = get_logs_by_patient(db, patient_id, f"created_on_app = TRUE AND '{current_date}' BETWEEN logs_startdate AND logs_enddate")
                if len(logs) > 0:
                    log_id = logs[-1]['logs_ID']  # get latest valid result
                # otherwise create new log
                else:
                    log_id = create_log_for_app(db, patient_id, current_date)
                data['log_id'] = log_id
                data['day_number_entry'] = get_day_number_entry(db, patient_id, log_id)

        mandatory_fields = ['log_id', 'day_number_entry']
        for field in mandatory_fields:
            if field not in data:
                return jsonify({"msg": f"Missing {field}"}), 400

        with pool.get_connection() as db:
            exc_log_id = create_exc_log(db, patient_id, data)
            return jsonify({"exc_log_id": exc_log_id}), 201

    if request.method == "GET":
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')
        log_id = request.args.get('log_id')

        if not (patient_id and log_id):
            return jsonify({"msg": f"Missing patient_id or log_id"}), 400

        with pool.get_connection() as db:
            exc_logs = get_exc_logs_by_id(db, patient_id, log_id)
            return jsonify({"exc_logs": exc_logs})

    if request.method == "PUT":
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')
        data = request.get_json()
        with pool.get_connection() as db:
            if (isinstance(data, list)):
                for row in data:
                    update_exc_log_by_id(db, patient_id, row)
            else:
                update_exc_log_by_id(db, patient_id, data)
        return jsonify({"msg": "Successfully updated exercise log"}), 200


@app.route('/other_exercise', methods=["PUT"])
@jwt_required()
def other_exercise():
    claims = get_jwt()
    if request.method == "PUT":
        data = request.get_json()
        logs_ID = data.get('logs_ID')
        exercise = data.get('exercise')
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')

        mandatory_fields = [logs_ID, exercise, patient_id]
        for field in mandatory_fields:
            if not field:
                return jsonify({"msg": f"Missing {field}"}), 400

        with pool.get_connection() as db:
            update_other_exercise(db, patient_id, data)
        return jsonify({"msg": "Successfully updated other exercise name"}), 201


@app.route('/training_log', methods=["GET", "POST", "PUT"])
@jwt_required()
def training_log():
    claims = get_jwt()
    if request.method == "POST":
        data = request.get_json()
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')

        if not patient_id:
            return jsonify({"msg": "Missing patient_id"}), 400

        mandatory_fields = ['log_id', 'day_number_entry']
        for field in mandatory_fields:
            if field not in data:
                return jsonify({"msg": f"Missing {field}"}), 400

        with pool.get_connection() as db:
            training_log_id = create_training_log(db, patient_id, data)
            if not training_log_id:
                return jsonify({"msg": "An error occurred while creating training log"}), 500
            return jsonify({"training_log_id": training_log_id}), 201

    if request.method == "GET":
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')
        log_id = request.args.get('log_id')

        if not (patient_id and log_id):
            return jsonify({"msg": f"Missing patient_id or log_id"}), 400

        with pool.get_connection() as db:
            training_logs = get_training_logs_by_id(db, patient_id, log_id)
            if not training_logs:
                return jsonify({"msg": "An error occurred while getting training logs"}), 500
            return jsonify({"exc_logs": training_logs})

    if request.method == "PUT":
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')
        data = request.get_json()
        with pool.get_connection() as db:
            if (isinstance(data, list)):
                for row in data:
                    update_training_log_by_id(db, patient_id, row)
            else:
                update_training_log_by_id(db, patient_id, data)
        return jsonify({"msg": "Successfully updated training log"}), 200


@app.route('/reflection_log', methods=["GET", "PUT", "POST"])
@jwt_required()
def reflection_log():
    claims = get_jwt()
    if request.method == "POST":
        data = request.get_json()
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')

        if not patient_id:
            return jsonify({"msg": "Missing patient_id"}), 400

        mandatory_fields = ['log_id']
        for field in mandatory_fields:
            if field not in data:
                return jsonify({"msg": f"Missing {field}"}), 400

        with pool.get_connection() as db:
            reflection_log_id = create_reflection_log(db, patient_id, data)
            if not reflection_log_id:
                return jsonify({"msg": "An error occurred while creating reflection log"}), 500
            return jsonify({"reflection_log_id": reflection_log_id}), 201

    if request.method == "GET":
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')
        id = request.args.get('id')

        if not (patient_id and id):
            return jsonify({"msg": f"Missing patient_id or log_id"}), 400

        with pool.get_connection() as db:
            reflection_logs = get_reflection_log_by_id(db, patient_id, id)
            if not reflection_logs:
                return jsonify({"msg": "An error occurred while getting reflection logs"}), 500
            return jsonify({"reflection_logs": reflection_logs}), 200

    if request.method == "PUT":
        patient_id = get_jwt_identity(
        ) if claims['role'] == 'patient' else request.args.get('patient_id')
        data = request.get_json()

        with pool.get_connection() as db:
            update_reflection_log_by_id(db, patient_id, data)
            return jsonify({"msg": "Successfully updated reflection log"}), 200


@app.route('/log/<int:log_id>/complete', methods=['PATCH'])
@jwt_required()
def complete_log(log_id):
    claims = get_jwt()
    patient_id = get_jwt_identity(
    ) if claims['role'] == 'patient' else request.args.get('patient_id')

    if not patient_id:
        return jsonify({"msg": "Missing parameter 'patient_id'"}), 400

    with pool.get_connection() as db:
        update_log_status_completed(db, patient_id, log_id)
    return jsonify({"msg": "Successfully completed log"}), 200


@app.route('/exercise_info_day', methods=['GET'])
@jwt_required()
def get_daily_exc_info():
    patient_id = get_jwt_identity()
    date = request.args.get("date")
    with pool.get_connection() as db:
        results = get_exc_info_day(db, patient_id, date)
        return (results)


@app.route('/exercise_info_week', methods=['GET'])
@jwt_required()
def get_weekly_exc_info():
    patient_id = get_jwt_identity()

    log_id = 0
    current_date = request.args.get('date')
    if not current_date:
        return jsonify({"msg": "Missing parameter 'date'"}), 400
    
    with pool.get_connection() as db:
        logs = get_logs_by_patient(db, patient_id, f"created_on_app = TRUE AND '{current_date}' BETWEEN logs_startdate AND logs_enddate")
        if len(logs) > 0:
            log_id = logs[-1]['logs_ID']  # get latest valid result
        # otherwise create new log
        else:
            log_id = create_log_for_app(db, patient_id, current_date)
        results = get_exc_info_week(db, log_id, patient_id)
        return (results)


@app.route('/food_list', methods=['GET'])
@jwt_required()
def get_food_list():
    search_query = request.args.get('search', '')
    hide_user_created = request.args.get('hide_user_created', '')
    show_all = request.args.get('show_all', '')

    # Get the embedding for the search query
    query_embedding = get_openai_embedding(search_query)
    query_embedding = np.array([np.frombuffer(query_embedding, dtype=np.float32)])  # Reshape for FAISS

    # Perform FAISS search
    top_k = 30 if show_all == 'true' else 10
    food_codes, distances = search_food(index, query_embedding, top_k=top_k)

    # Fetch the corresponding food items from the database using the food codes
    if len(food_codes) == 0:
        return jsonify([])  # Return an empty list if no food codes are found

    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            try:
                # Query the database for the food items with the found food codes
                query = """
                    SELECT * FROM food_nutrient_info
                    WHERE food_code IN (%s)
                """ % ','.join(map(str, food_codes.flatten()))

                # Execute the query
                cursor.execute(query)
                foods = cursor.fetchall()

                # Remove the embedding vector from the response
                foods = [{k: v for k, v in food.items() if k != "embedding_vector"} for food in foods]

                return jsonify(foods)

            except Exception as e:
                logger.error("ERROR at /food_list fetching food data: %s", e)
                raise DatabaseError("ERROR at /food_list fetching food data") from e


@app.route('/food_nutrient_info', methods=['GET'])
@jwt_required()
def get_food_nutrient_info():
    food_code = request.args.get('food_code')
    query = "SELECT food_code, food_description, calories, fat, protein, carbs, total_sugar, serving_sizes, created_by_user FROM food_nutrient_info WHERE food_code = %s"
    nutrient_info = {}
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            try:
                cursor.execute(query, (food_code,))
                nutrient_info = cursor.fetchone()
            except Exception as e:
                logger.error(
                    "ERROR at /food_nutrient_info fetching food data: %s", e)
                raise DatabaseError(
                    "ERROR at /food_nutrient_info fetching food data") from e

        if "serving_sizes" in nutrient_info:
            nutrient_info["serving_sizes"] = json.loads(
                nutrient_info["serving_sizes"])
        return jsonify(nutrient_info)


@app.route('/weekly_macronutrient_data', methods=['GET'])
@jwt_required()
def weekly_nutrition_data():
    claims = get_jwt()
    patient_id = get_jwt_identity(
    ) if claims['role'] == 'patient' else request.args.get('patient_id')
    if not patient_id:
        return jsonify({"msg": "Missing patient_id"}), 400

    # Calculate the start and end dates for the last 7 days, including today
    end_date = datetime.now()
    start_date = end_date - timedelta(days=6)
    with pool.get_connection() as db:
        weekly_totals = get_weekly_macronutrient_totals(
            db, patient_id, start_date, end_date)
        return jsonify(weekly_totals), 200


@app.route('/nutrition_logs', methods=['POST', 'GET', 'PUT', 'DELETE'])
@jwt_required()
def nutrition_logs():
    claims = get_jwt()
    patient_id = get_jwt_identity(
    ) if claims['role'] == 'patient' else request.args.get('patient_id')
    if not patient_id:
        return jsonify({"msg": "Missing patient_id"}), 400

    if request.method == "GET":
        date = request.args.get('date')
        if not date:
            return jsonify({"msg": "Missing date"}), 400

        # Corrected from data['date'] to date
        parsed_date = datetime.strptime(date, '%Y-%m-%d')
        sql_date = parsed_date.strftime('%Y-%m-%d')
        # Handling 'weekly' as a query parameter
        weekly = request.args.get('weekly', 'false').lower() == 'true'
        if weekly:
            week_start = parsed_date - timedelta(days=parsed_date.weekday())
            week_end = week_start + timedelta(days=6)
            week_start_sql = week_start.strftime('%Y-%m-%d')
            week_end_sql = week_end.strftime('%Y-%m-%d')

            with pool.get_connection() as db:
                weekly_totals = get_weekly_totals(
                    db, patient_id, week_start_sql, week_end_sql)
                return jsonify({"weekly_totals": weekly_totals}), 200
        else:
            with pool.get_connection() as db:
                logs = get_nutrition_logs_by_patient(
                    db, patient_id, f"date = '{sql_date}'")
                return jsonify({"data": logs}), 200

    if request.method == "POST":
        data = request.get_json()
        if isinstance(data, dict):
            # Convert single dictionary to a list of one dictionary
            data = [data]

        mandatory_fields = ['food', 'amount']
        for entry in data:
            for field in mandatory_fields:
                if field not in entry:
                    return jsonify({"msg": f"Missing {field}"}), 400
                if field == 'amount' and int(entry['amount']) <= 0:
                    return jsonify({"msg": "Amount must be greater than 0"}), 400

        with pool.get_connection() as db:
            log_ids = []
            for entry in data:
                if "created_by_user" in entry and entry["created_by_user"]:
                    entry_copy = entry.copy()
                    food_created = insert_user_created_food(db, entry_copy)
                    if food_created:
                        logger.info("User created food uploaded successfully")

                log_id = create_nutrition_log(db, patient_id, entry)
                log_ids.append(log_id)

            return jsonify({"log_ids": log_ids}), 201

    if request.method == "PUT":
        data = request.get_json()

        mandatory_fields = ['id']
        for field in mandatory_fields:
            if field not in data:
                return jsonify({"msg": f"Missing {field}"}), 400

        with pool.get_connection() as db:
            success = update_nutrition_log_by_id(db, patient_id, data)
        return jsonify({"msg": "Successfully updated nutrition log"}), 200

    if request.method == "DELETE":
        log_id = request.args.get('id', None)

        if not log_id:
            return jsonify({"msg": "Missing id"}), 400

        with pool.get_connection() as db:
            success = delete_nutrition_log_by_id(db, patient_id, log_id)
            if not success:
                return jsonify({"msg": "An error occurred while deleting nutrition log"}), 500
        return jsonify({"msg": "Successfully deleted nutrition log"}), 200


@app.route('/nutrition_info_week', methods=['GET'])
@jwt_required()
def nutrition_info_week():
    patient_id = get_jwt_identity()
    date = request.args.get('date')
    if not date:
        return jsonify({"msg": "Missing parameter 'date'"}), 400
    with pool.get_connection() as db:
        return get_food_info_week(db, patient_id, date)


@app.route('/nutrition_info_day', methods=['GET'])
@jwt_required()
def nutrition_info_day():
    patient_id = get_jwt_identity()
    date = request.args.get('date')
    if not date:
        return jsonify({"msg": "Missing date"}), 400
    with pool.get_connection() as db:
        return get_food_info_day(db, patient_id, date)


@app.route('/submit_nutrition_info', methods=['POST'])
@jwt_required()
def submit_nutrition_info():
    patient_id = get_jwt_identity()
    data = request.json
    with pool.get_connection() as db:
        submit_food_info(db, patient_id, data)
    return "food item submitted!"


@app.route('/get_patients_admin', methods=['GET'])
@jwt_required()
def get_patients_admin():
    claims = get_jwt()
    if claims['role'] != 'admin':
        return jsonify({"msg": "Only admins can access this page"}), 403
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            try:
                cursor.execute("SELECT * FROM patients")
                patients = cursor.fetchall()
                return jsonify(patients)
            except Exception as e:
                logger.error(
                    "ERROR at /get_patients_admin fetching patient data: %s", e)
                raise DatabaseError(
                    "ERROR at /get_patients_admin fetching patient data") from e


@app.route('/openai_input', methods=['POST'])
@jwt_required()
def openai_input():
    data = request.get_json()

    if 'prompt' not in data:
        return jsonify({'error': 'No prompt provided'}), 400

    prompt = data['prompt']

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system",
                 "content": "You are a nutrient info bot. You will receive a prompt detailing a meal they ate and you will provide the nutritional information for that meal. Some prompts will only contain one food item, but some will contain multiple food items. Use your best judgement to segment the food items (i.e., salad with ranch dressing and croutons should be classified as 'Caeser Salad'.  Output a json file in the form [{food: 'food_name', 'calories': 'calories_per_serving', 'fat': 'fat_per_serving', 'protein': 'protein_per_serving', 'carbs': 'carbs_per_serving', 'total_sugar': 'total_sugar_per_serving', 'unit': 'name_of_portion_type_for_1_serving_of_food'}]. Macronutrients should just be integer values. Assume SI units are grams. Append one dictionary for each food item in the list. "},
                {"role": "user", "content": prompt}
            ]
        )
        # Extract content as string
        result_content = response.choices[0].message.content
        result_content = re.search(r'```json(.*?)```', result_content, re.DOTALL)
        if result_content:
            result_content = result_content.group(1).strip()
        else:
            result_content = ""
        food_data = json.loads(result_content)

        print(food_data)

        if not isinstance(food_data, list) or not food_data:
            return jsonify({'error': 'No foods detected in the prompt'}), 400

        return jsonify(food_data)

    except Exception as e:
        logger.error(
            "ERROR at /openai_input fetching chatgpt response: %s", e)
        raise DatabaseError(
            "ERROR at /openai_input fetching chatgpt response") from e


def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


@app.route('/openai_image_analysis', methods=['POST'])
@jwt_required()
def openai_image_analysis():
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400

    image_file = request.files['image']

    if image_file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if image_file:
        filename = secure_filename(image_file.filename)

        # Print out the size of the file
        file_size = len(image_file.read())
        print(f"Received file size: {file_size} bytes")

        # Reset the file stream position to the beginning
        image_file.seek(0)

        try:
            # Create a temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as temp_file:
                filepath = temp_file.name
                image_file.save(filepath)

            # Encode the image to base64
            base64_image = encode_image(filepath)

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {getenv('OPENAI_API_KEY')}"
            }

            payload = {
                "model": "gpt-4o-mini",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "You are a nutrient info bot. You will receive an image of a meal they ate, and you will analyze the image to provide nutritional information for that meal. Output a JSON file in the form [{food: 'food_name', 'calories': 'calories_per_serving', 'fat': 'fat_per_serving', 'protein': 'protein_per_serving', 'carbs': 'carbs_per_serving', 'total_sugar': 'total_sugar_per_serving', 'unit': 'name_of_portion_type_for_1_serving_of_food'}]. Macronutrients should just be integer values. Assume SI units are grams. Append one dictionary for each food item in the list. Only output the json file. The file should start with ```json and end with ```."
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
            }

            # Make the request to OpenAI
            response = requests.post(
                "https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            response_data = response.json()

            # Process the response
            print(response_data)
            result_content = response_data.get('choices', [{}])[0].get(
                'message', {}).get('content', '')
            result_content = re.search(
                r'```json(.*?)```', result_content, re.DOTALL)
            if result_content:
                result_content = result_content.group(1).strip()
            else:
                result_content = ""

            food_data = json.loads(result_content)
            print(food_data)

            if not isinstance(food_data, list) or not food_data:
                return jsonify({'error': 'No foods detected in the prompt'}), 400

            return jsonify(food_data)

        except Exception as e:
            logger.error(
                "ERROR at /openai_image_analysis fetching chatgpt response: %s", e)
            raise DatabaseError(
                "ERROR at /openai_image_analysis fetching chatgpt response") from e

        finally:
            # Clean up the temporary file
            if os.path.exists(filepath):
                os.remove(filepath)

    else:
        return jsonify({'error': 'Invalid file type'}), 400


@app.route('/get_quickadd_foods', methods=['GET'])
@jwt_required()
def get_recent_nutrition_logs():
    patient_id = get_jwt_identity()
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            try:
                cursor.execute(
                    "SELECT * FROM nutrition_logs WHERE patient_id = %s AND date < CURRENT_DATE ORDER BY date DESC LIMIT 10", (patient_id,))
                logs = cursor.fetchall()
                return jsonify(logs)
            except Exception as e:
                logger.error(
                    "ERROR at /get_recent_nutrition_logs fetching nutrition logs: %s", e)
                raise DatabaseError(
                    "ERROR at /get_recent_nutrition_logs fetching nutrition logs") from e


@app.route('/appointments', methods=['GET'])
@jwt_required()
def oscar_appointments():
    patient_id = get_jwt_identity() if claims['role'] == 'patient' else request.args.get('patient_id')
    if not patient_id:
        return jsonify({"msg": "Missing patient_id"}), 400
    with pool.get_connection() as db:
        return jsonify({'appts': get_appts_by_patient(db, patient_id)}), 200


@app.route('/day_appointments', methods=['GET'])
@jwt_required()
def day_appointments():
    patient_id = get_jwt_identity()
    appt_date = request.args.get('date', date.today().isoformat())
    with pool.get_connection() as db:
        return jsonify({'appts': get_appts_by_patient(db, patient_id, f'date = {appt_date}')}), 200


@app.route('/next_appointment', methods=['GET'])
@jwt_required()
def next_appointment():
    patient_id = get_jwt_identity()
    with pool.get_connection() as db:
        appt = get_next_appt(db, patient_id)
        if appt:
            return jsonify(appt), 200
        else:
            return jsonify({"msg": "No upcoming appointments"}), 204


@app.route('/submit_expo_token', methods=['POST'])
@jwt_required()
def submit_expo_token():
    patient_id = get_jwt_identity()
    data = request.get_json()
    if 'token' not in data:
        return jsonify({'msg': "Missing param 'token' for expo token"}), 400
    
    with pool.get_connection() as db:
        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT token FROM expo_token WHERE patient_id = %s", (patient_id,))
            rows = cursor.fetchall()
            for row in rows:
                if data['token'] == row['token']:
                    return jsonify({'msg': "Expo token already exists"}), 204
            try:
                cursor.execute("START TRANSACTION")
                cursor.execute("INSERT INTO expo_token (patient_id, token) VALUES (%s, %s)", (patient_id, data['token']))
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error("Error inserting expo token: %s", e)
                return jsonify({'msg': "Failed to submit expo token"}), 500
    return jsonify({'msg': "Expo token submitted!"}), 201


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
