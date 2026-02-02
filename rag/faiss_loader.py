import faiss
import json
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

index = faiss.read_index("embedding/embeddings.faiss")

with open("embedding/article_map.json") as f:
    ARTICLE_IDS = json.load(f)
