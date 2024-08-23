import pandas as pd
import json
import mysql.connector
import numpy as np
from dotenv import load_dotenv
from os import getenv
load_dotenv()

# Load the embeddings from the JSON file
with open('./utils/data/embeddings.json', 'r') as f:
    embeddings_data = json.load(f)

# Convert the embeddings JSON data to a dictionary for quick lookup by food_code
embeddings_dict = {item['food_code']: item['embedding'] for item in embeddings_data}

# Load the CSV data into a pandas DataFrame
final_dataset = pd.read_csv('./utils/data/final_dataset.csv')

# Connect to the MySQL database
with mysql.connector.connect(
    host='localhost',
    user=getenv("MYSQL_USER"),
    password=getenv("MYSQL_PWD"),
    database=getenv("DATABASE")
) as connection:
    with connection.cursor() as cursor:
        try:
            # Create the table if it doesn't already exist
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS food_nutrient_info (
                food_code INT PRIMARY KEY,
                food_description TEXT,
                calories FLOAT,
                fat FLOAT,
                protein FLOAT,
                carbs FLOAT,
                total_sugar FLOAT,
                serving_sizes TEXT,
                created_by_user BOOLEAN DEFAULT 0, 
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                embedding_vector BLOB
            )
            """)

            # Prepare the insert query
            insert_query = """
            INSERT INTO food_nutrient_info (food_code, food_description, calories, fat, protein, carbs, total_sugar, serving_sizes, embedding_vector)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            # Iterate over the rows in the DataFrame
            for _, row in final_dataset.iterrows():
                food_code = row['FoodCode']

                # Find the corresponding embedding from the dictionary
                embedding_vector = embeddings_dict.get(food_code)
                if embedding_vector is not None:
                    # Convert the embedding list to a BLOB
                    embedding_blob = np.array(embedding_vector, dtype=np.float32).tobytes()
                else:
                    embedding_blob = None  # No embedding found for this food_code

                # Insert the record into the table
                cursor.execute(insert_query, (
                    food_code, row['FoodDescription'], row['Calories'], row['Fat'], row['Protein'],
                    row['Carbs'], row['Total Sugar'], row['serving_sizes'], embedding_blob
                ))

            # Commit the transaction
            connection.commit()

        except Exception as e:
            # Rollback the transaction in case of an error
            connection.rollback()
            print("Error while creating table or inserting data:", e)
