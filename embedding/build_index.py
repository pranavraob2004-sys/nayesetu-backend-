import json
import faiss
import mysql.connector
from sentence_transformers import SentenceTransformer

# -------- CONFIG --------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "1234",
    "database": "indian_legal_db"
}

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
FAISS_FILE = "embeddings.faiss"
MAP_FILE = "article_map.json"
# ------------------------

print("🔹 Loading embedding model...")
model = SentenceTransformer(EMBEDDING_MODEL)

print("🔹 Connecting to MySQL...")
db = mysql.connector.connect(**DB_CONFIG)
cursor = db.cursor(dictionary=True)

print("🔹 Fetching constitutional articles...")
cursor.execute("""
SELECT
    p.provision_id,
    p.provision_number,
    p.provision_title,
    p.full_text,
    su.unit_number,
    su.unit_title
FROM provisions p
JOIN structural_units su ON p.unit_id = su.unit_id
ORDER BY p.provision_id
""")

rows = cursor.fetchall()

texts = []
id_map = []

for r in rows:
    text = (
        f"Article {r['provision_number']}. "
        f"{r['provision_title']}. "
        f"Part {r['unit_number']} – {r['unit_title']}. "
        f"{r['full_text']}"
    )
    texts.append(text)
    id_map.append(r["provision_id"])

print(f"🔹 Creating embeddings for {len(texts)} articles...")
embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=True)

dim = embeddings.shape[1]
index = faiss.IndexFlatL2(dim)
index.add(embeddings)

print("🔹 Writing FAISS index to disk...")
faiss.write_index(index, FAISS_FILE)

print("🔹 Writing article map...")
with open(MAP_FILE, "w") as f:
    json.dump(id_map, f)

cursor.close()
db.close()

print("✅ DONE")
print(f"✔ {FAISS_FILE}")
print(f"✔ {MAP_FILE}")
