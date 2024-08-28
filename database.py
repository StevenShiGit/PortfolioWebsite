# to start or stop server from my terminal:
# sudo /usr/local/mysql-8.4.0-macos14-arm64/support-files/mysql.server start
# sudo /usr/local/mysql-8.4.0-macos14-arm64/support-files/mysql.server stop
# sudo /usr/local/mysql-8.4.0-macos14-arm64/support-files/mysql.server restart

# this file is for any database calls you want to make!
import json
import mysql.connector
from dotenv import load_dotenv
from os import getenv
load_dotenv()


def clear_table(db, table):
    cursor = db.cursor()
    try:
        cursor.execute("START TRANSACTION;")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        print(cursor.fetchall())
        cursor.execute(f"TRUNCATE TABLE {table};")
        print(cursor.fetchall())
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
        print(cursor.fetchall())
        db.commit()
    except:
        db.rollback()
    finally:
        cursor.close()


def select_table(db, table):
    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT * FROM {table};")
        res = cursor.fetchall()
        if res:
            print(res)
        return res or None
    except mysql.connector.Error as e:
        print(str(e))
    finally:
        cursor.close()


def clear_all_tables(db):
    for table in ['admin', 'patients', 'logs', 'exc_logs', 'training_logs', 'exc_training_reflection_logs']:
        has_entries = select_table(db, table)
        if has_entries:
            clear_table(db, table)


# queries
with mysql.connector.connect(
    host='localhost',
    user=getenv("MYSQL_USER"),
    password=getenv("MYSQL_PWD"),  # actual password
    database='sampledb'  # actual database name
) as connection:
    with connection.cursor(dictionary=True) as cursor:
        #         cursor.execute("""CREATE TABLE IF NOT EXISTS `medications` (
        #   `id` INT PRIMARY KEY AUTO_INCREMENT,
        #   `label` VARCHAR(100) NOT NULL,
        #   `dosages` JSON
        # );""")
        
        cursor.execute("SELECT * FROM medications WHERE dosages NOT NULL LIMIT 1")
        print(cursor.fetchall())
        # cursor.execute("DROP TABLE medications")
        # try:
        #     for med in medications:
        #         if med.get('dosages'):
        #             cursor.execute(
        #                 "INSERT INTO medications (label, dosages) VALUES (%s, %s)", (med['label'], json.dumps(med['dosages'])))
        #         else:
        #             cursor.execute(
        #                 "INSERT INTO medications (label) VALUES (%s)", (med['label'],))
        #         cursor.fetchall()
        #     connection.commit()
        # except mysql.connector.Error as e:
        #     print(str(e))
        #     connection.rollback()
        # select_table(connection, 'patients')
