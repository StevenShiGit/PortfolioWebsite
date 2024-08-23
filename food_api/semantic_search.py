import mysql.connector
from openai import OpenAI
import json
from os import getenv
import nltk
from nltk.corpus import stopwords
from tqdm import tqdm
import numpy as np
from dotenv import load_dotenv
import faiss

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
    text = preprocess_text(text)
    response = client.embeddings.create(
        input=[text],
        model="text-embedding-3-small"
    )
    # Extract the embedding vector from the response
    embedding = response.data[0].embedding
    return np.array(embedding, dtype=np.float32).tobytes()


def faiss_init(db):
    def load_embeddings_and_ids_from_db():
        # Load embeddings and their respective food codes from the database
        with db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT food_code, embedding_vector FROM food_nutrient_info")
            rows = cursor.fetchall()

        embeddings = []
        ids = []

        for row in rows:
            embeddings.append(np.frombuffer(row['embedding_vector'], dtype=np.float32))
            ids.append(row['food_code'])

        return np.array(embeddings), np.array(ids)

    # Load embeddings and their IDs
    embedding_dim = 1536  # Dimension of your embeddings (e.g., OpenAI embeddings)
    index = faiss.IndexIDMap(faiss.IndexFlatL2(embedding_dim))  # Use IndexIDMap for custom IDs

    embeddings, ids = load_embeddings_and_ids_from_db()

    # Check shape before adding
    if embeddings.ndim == 1:
        embeddings = embeddings.reshape(-1, embedding_dim)  # Reshape if necessary

    index.add_with_ids(embeddings, ids)  # Add embeddings with custom IDs (food codes)

    # Save the index to a file for persistence
    faiss.write_index(index, "./food_api/food_embeddings.index")


def search_food(index, query_embedding, top_k=10):
    # Perform search using the FAISS index
    D, I = index.search(query_embedding, top_k)  # D contains distances, I contains food codes
    return I, D
