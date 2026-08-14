import json
from pathlib import Path
from typing import Optional

import faiss
from sentence_transformers import SentenceTransformer

from db import get_db
from rag.normalizer import normalize_provision
from rag.vector_store import search_provisions


BASE_DIR = Path(__file__).resolve().parents[1]
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
FAISS_INDEX_PATH = BASE_DIR / "embedding" / "provisions.faiss"
MAP_FILE_PATH = BASE_DIR / "embedding" / "provision_map.json"
TOP_K = 3

_model = None
_index = None
_id_map = None


def _ensure_loaded():
    global _model, _index, _id_map

    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)

    if _index is None:
        if not FAISS_INDEX_PATH.exists():
            return False
        _index = faiss.read_index(str(FAISS_INDEX_PATH))

    if _id_map is None:
        if not MAP_FILE_PATH.exists():
            return False
        with open(MAP_FILE_PATH, "r", encoding="utf-8") as f:
            _id_map = json.load(f)

    return True


def retrieve_relevant_provisions(question: str, document_short_name: Optional[str] = None):
    if not _ensure_loaded():
        return []

    query_vec = _model.encode([question], convert_to_numpy=True)
    provision_ids = search_provisions(query_vec[0], TOP_K, document_short_name=document_short_name)

    if not provision_ids:
        _, indices = _index.search(query_vec, TOP_K)
        for idx in indices[0]:
            if 0 <= idx < len(_id_map):
                provision_ids.append(_id_map[idx])

    if not provision_ids:
        return []

    db = get_db()
    cur = db.cursor(dictionary=True)
    placeholders = ",".join(["%s"] * len(provision_ids))

    doc_clause = ""
    params = list(provision_ids)
    if document_short_name:
        doc_clause = " AND d.short_name = %s"
        params.append(document_short_name)

    cur.execute(
        f"""
        SELECT
            p.provision_id,
            d.document_id,
            d.short_name AS document_short_name,
            d.title AS document_title,
            p.provision_number,
            p.provision_title,
            p.provision_text AS full_text,
            p.status,
            su.unit_number,
            su.unit_title,
            su.unit_summary
        FROM provisions p
        JOIN documents d ON p.document_id = d.document_id
        LEFT JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_id IN ({placeholders})
        {doc_clause}
        """,
        tuple(params),
    )
    rows = cur.fetchall()
    cur.close()
    db.close()

    order = {pid: i for i, pid in enumerate(provision_ids)}
    rows.sort(key=lambda r: order.get(r["provision_id"], 999))
    return [normalize_provision(r) for r in rows]
