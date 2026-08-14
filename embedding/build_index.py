import json
import sys
from pathlib import Path

import faiss
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import get_db
from rag.vector_store import sync_provisions


EMBEDDING_MODEL = "all-MiniLM-L6-v2"
FAISS_FILE = BASE_DIR / "provisions.faiss"
MAP_FILE = BASE_DIR / "provision_map.json"


def main():
    print("Loading embedding model...")
    model = SentenceTransformer(EMBEDDING_MODEL)

    print("Connecting to MySQL...")
    db = get_db()
    cursor = db.cursor(dictionary=True)

    print("Fetching provisions...")
    cursor.execute(
        """
        SELECT
            p.provision_id,
            p.provision_number,
            p.provision_title,
            p.provision_text,
            su.unit_number,
            su.unit_title,
            su.unit_summary
        FROM provisions p
        LEFT JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type = 'section'
        ORDER BY p.provision_id
        """
    )

    rows = cursor.fetchall()
    texts = []
    id_map = []

    for row in rows:
        unit_text = ""
        if row.get("unit_number") or row.get("unit_title"):
            unit_text = f"{row.get('unit_number') or ''} {row.get('unit_title') or ''}".strip()
        if row.get("unit_summary"):
            unit_text = f"{unit_text} {row.get('unit_summary')}".strip()

        text = (
            f"Section {row['provision_number']}. "
            f"{row['provision_title']}. "
            f"{unit_text}. "
            f"{row['provision_text']}"
        )
        texts.append(text)
        id_map.append(row["provision_id"])

    print(f"Creating embeddings for {len(texts)} provisions...")
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=True)

    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)

    print("Writing FAISS index...")
    faiss.write_index(index, str(FAISS_FILE))

    print("Writing provision map...")
    with open(MAP_FILE, "w", encoding="utf-8") as f:
        json.dump(id_map, f)

    print("Syncing Qdrant if configured...")
    synced = sync_provisions(rows, embeddings, embeddings.shape[1])
    if synced:
        print("Qdrant sync completed.")
    else:
        print("Qdrant not configured; kept FAISS as the active local index.")

    cursor.close()
    db.close()
    print("DONE")
    print(FAISS_FILE)
    print(MAP_FILE)


if __name__ == "__main__":
    main()
