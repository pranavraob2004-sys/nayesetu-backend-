import faiss
import json
from sentence_transformers import SentenceTransformer
from db import get_db
from rag.normalizer import normalize_provision
# -------- CONFIG --------
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
FAISS_INDEX_PATH = "embedding/embeddings.faiss"
MAP_FILE_PATH = "embedding/article_map.json"
TOP_K = 3
# ------------------------

print("🔹 Loading embedding model...")
_model = SentenceTransformer(EMBEDDING_MODEL)

print("🔹 Loading FAISS index...")
_index = faiss.read_index(FAISS_INDEX_PATH)

print("🔹 Loading article map...")
with open(MAP_FILE_PATH, "r") as f:
    _ID_MAP = json.load(f)


def retrieve_relevant_provisions(question: str):
    # 1️⃣ Embed user question
    query_vec = _model.encode([question], convert_to_numpy=True)

    # 2️⃣ FAISS search
    _, indices = _index.search(query_vec, TOP_K)

    provision_ids = [
        _ID_MAP[i] for i in indices[0] if i < len(_ID_MAP)
    ]

    if not provision_ids:
        return []

    # 3️⃣ Fetch full rows from DB
    db = get_db()
    cur = db.cursor(dictionary=True)

    placeholders = ",".join(["%s"] * len(provision_ids))

    cur.execute(f"""
        SELECT
            p.provision_id,
            p.provision_number,
            p.provision_title,
            p.full_text,
            p.status,
            su.unit_number,
            su.unit_title
        FROM provisions p
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_id IN ({placeholders})
    """, tuple(provision_ids))

    rows = cur.fetchall()
    cur.close()

    # 4️⃣ Preserve FAISS ranking order BEFORE normalization
    order = {pid: i for i, pid in enumerate(provision_ids)}
    rows.sort(key=lambda r: order.get(r["provision_id"], 999))

    # 5️⃣ Normalize once, at the end
    return [normalize_provision(r) for r in rows]

