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
    text = preprocess_text(text)
    response = client.embeddings.create(
        input=[text],
        model="text-embedding-3-small"
    )
    # Extract the embedding vector from the response
    embedding = response.data[0].embedding
    return np.array(embedding, dtype=np.float32).tobytes()
