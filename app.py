from flask import Flask, request, jsonify, session, flash, redirect, url_for, render_template
from flask_bcrypt import Bcrypt, generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
from flask_cors import CORS
import mysql.connector
from datetime import timedelta
from dotenv import load_dotenv
from os import getenv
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
    password=getenv("MYSQL_PWD"), # actual password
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
    birth_date = data['birth_date']
    gender = data['gender']
    phone_number = data['phone_number']
    address = data['address']
    postal_code = data['postal_code']
    biography = data['biography']
    
    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

    mycursor.execute("SELECT * FROM patients WHERE email_address = %s", (email_address,))
    existing_user = mycursor.fetchone()

    if existing_user:
        return jsonify({"msg": "Email already exists!"}), 400

    try:
        query = """ INSERT INTO patients 
                (email_address, password, first_name, last_name, healthcard_number, birth_date, gender, phone_number, address, postal_code, biography) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
        
        values = (email_address, hashed_password, first_name, last_name, healthcard_number, birth_date, gender, phone_number, address, postal_code, biography)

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

        mycursor.execute("SELECT * FROM patients WHERE email_address = %s", (email_address,))
        user = mycursor.fetchone()

        if user and bcrypt.check_password_hash(user['password'], password):
            access_token = create_access_token(identity=user['id'], additional_claims={"role": "patient"})
            return jsonify(access_token=access_token), 200

        return jsonify({"msg": "Invalid email or password"}), 401
    elif data['login_type'] == 'admin':
        username = data['username']
        password = data['password']

        mycursor.execute("SELECT * FROM admin WHERE username = %s", (username,))
        user = mycursor.fetchone()

        if user and bcrypt.check_password_hash(user['password'], password): # need to see how we can encrpyt this!
            access_token = create_access_token(identity=user['id'], additional_claims={"role": "admin"})
            return jsonify(access_token=access_token), 200

        return jsonify({"msg": "Invalid email or password"}), 401
    else:
        return jsonify({"msg": "Invalid login type or no login type provided."}), 400


@app.route('/dashboard')
@jwt_required()
def dashboard():
    current_user_id = get_jwt_identity()
    mycursor.execute("SELECT * FROM patients WHERE id = %s", (current_user_id,))
    user = mycursor.fetchone()

    if user:
        print(user)
        return jsonify({"first_name": user['first_name'], "last_name": user['last_name']}), 200
    
    return jsonify({"msg": "User not found"}), 404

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

if __name__ == '__main__':
    app.run(debug=True)
