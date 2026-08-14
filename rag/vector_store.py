import os
from typing import Iterable, List, Optional

try:
    from qdrant_client import QdrantClient
    from qdrant_client.http import models as qmodels
except ImportError:  # pragma: no cover - optional dependency
    QdrantClient = None
    qmodels = None


DEFAULT_COLLECTION = os.getenv("QDRANT_COLLECTION", "navsetu_provisions")


def qdrant_enabled() -> bool:
    return bool(os.getenv("QDRANT_URL")) and QdrantClient is not None


def get_qdrant_client() -> Optional["QdrantClient"]:
    if not qdrant_enabled():
        return None
    return QdrantClient(
        url=os.getenv("QDRANT_URL"),
        api_key=os.getenv("QDRANT_API_KEY") or None,
    )


def ensure_collection(client: "QdrantClient", vector_size: int) -> None:
    if qmodels is None:
        return

    collections = {c.name for c in client.get_collections().collections}
    if DEFAULT_COLLECTION in collections:
        return

    client.create_collection(
        collection_name=DEFAULT_COLLECTION,
        vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
    )


def sync_provisions(
    rows: List[dict],
    embeddings,
    vector_size: int,
) -> bool:
    client = get_qdrant_client()
    if client is None or qmodels is None:
        return False

    ensure_collection(client, vector_size)

    points = []
    for idx, row in enumerate(rows):
        points.append(
            qmodels.PointStruct(
                id=int(row["provision_id"]),
                vector=embeddings[idx].tolist(),
                payload={
                    "provision_id": int(row["provision_id"]),
                    "document_id": int(row["document_id"]),
                    "document_short_name": row.get("document_short_name"),
                    "document_title": row.get("document_title"),
                    "provision_number": row.get("provision_number"),
                    "provision_title": row.get("provision_title"),
                    "unit_number": row.get("unit_number"),
                    "unit_title": row.get("unit_title"),
                    "unit_summary": row.get("unit_summary"),
                },
            )
        )

    for start in range(0, len(points), 256):
        client.upsert(
            collection_name=DEFAULT_COLLECTION,
            points=points[start : start + 256],
        )

    return True


def search_provisions(
    query_vector,
    top_k: int,
    document_short_name: Optional[str] = None,
) -> List[int]:
    client = get_qdrant_client()
    if client is None or qmodels is None:
        return []

    query_filter = None
    if document_short_name:
        query_filter = qmodels.Filter(
            must=[
                qmodels.FieldCondition(
                    key="document_short_name",
                    match=qmodels.MatchValue(value=document_short_name),
                )
            ]
        )

    results = client.search(
        collection_name=DEFAULT_COLLECTION,
        query_vector=query_vector.tolist() if hasattr(query_vector, "tolist") else query_vector,
        limit=top_k,
        query_filter=query_filter,
        with_payload=True,
        with_vectors=False,
    )

    ids = []
    for point in results:
        try:
            ids.append(int(point.id))
        except (TypeError, ValueError):
            continue
    return ids

