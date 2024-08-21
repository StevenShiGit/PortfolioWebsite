import mysql.connector
from openai import OpenAI
import json
from os import getenv
import nltk
from nltk.corpus import stopwords
from tqdm import tqdm
import numpy as np
from dotenv import load_dotenv

load_dotenv()

# Set up OpenAI API key
client = OpenAI(
    api_key=getenv("OPENAI_API_KEY"))

# Download stop words list
nltk.download('stopwords')
stop_words = set(stopwords.words('english'))


def preprocess_text(text):
    # Tokenize and remove stop words
    tokens = text.split()
    filtered_tokens = [
        word for word in tokens if word.lower() not in stop_words]
    return ' '.join(filtered_tokens)


def get_openai_embedding(text):
    response = client.embeddings.create(
        input=[text],
        model="text-embedding-3-small"
    )
    # Extract the embedding vector from the response
    embedding = response.data[0].embedding
    return np.array(embedding, dtype=np.float32).tobytes()


def update_embeddings():
    with mysql.connector.connect(
        host='localhost',
        user=getenv("MYSQL_USER"),
        password=getenv("MYSQL_PWD"),
        database=getenv("DATABASE")
    ) as connection:
        with connection.cursor() as cursor:
            # Select food descriptions from the database
            cursor.execute(
                "SELECT food_code, food_description FROM food_nutrient_info")
            rows = cursor.fetchall()

            # Iterate over each row and generate the embedding
            for food_code, food_description in tqdm(rows, desc="Processing rows"):
                # Preprocess the description
                preprocessed_description = preprocess_text(food_description)

                # Generate the embedding using OpenAI
                embedding = get_openai_embedding(preprocessed_description)

                # Update the database with the embedding
                cursor.execute("""
                UPDATE food_nutrient_info
                SET embedding_vector = %s
                WHERE food_code = %s
                """, (embedding, food_code))

            # Commit the transaction
            connection.commit()


if __name__ == "__main__":
    update_embeddings()
