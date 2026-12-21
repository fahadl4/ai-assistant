import math
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

if not API_KEY:
    raise ValueError("OPENROUTER_API_KEY is missing from .env")


client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=API_KEY,
)

MODEL = "nvidia/nemotron-3.5-embed-8b:free"

texts = [
    "Employees are entitled to 20 days of annual leave.",
    "ملازمین سالانہ بیس دن کی چھٹی کے حقدار ہیں۔",
]

response = client.embeddings.create(
    model=MODEL,
    input=texts,
)

for item in response.data:
    embedding = item.embedding

    print(f"Input index: {item.index}")
    print(f"Embedding dimensions: {len(embedding)}")
    print(f"First five values: {embedding[:5]}")
    print("-" * 40)

def cosine_similarity(vector_a, vector_b):
    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    return dot_product / (magnitude_a * magnitude_b)

english_embedding = response.data[0].embedding
urdu_embedding = response.data[1].embedding

similarity = cosine_similarity(
    english_embedding,
    urdu_embedding,
)

print(f"Cross-language similarity: {similarity:.4f}")