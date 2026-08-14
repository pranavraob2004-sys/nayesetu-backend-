def normalize_provision(row: dict) -> dict:
    text = row.get("full_text")
    if text is None:
        text = row.get("provision_text", "")

    document_id = row.get("document_id")
    document_short_name = row.get("document_short_name")
    document_title = row.get("document_title")
    unit_number = row.get("unit_number")
    unit_title = row.get("unit_title")
    unit_summary = row.get("unit_summary")

    return {
        "document_id": document_id,
        "document_short_name": document_short_name,
        "document_title": document_title,
        "provision_number": row["provision_number"],
        "provision_title": row["provision_title"],
        "article": {
            "document_id": document_id,
            "document_short_name": document_short_name,
            "document_title": document_title,
            "number": row["provision_number"],
            "title": row["provision_title"],
            "part": (
                f"{unit_number} – {unit_title}"
                if unit_number and unit_title
                else None
            ),
            "summary": unit_summary,
            "status": row.get("status", "active")
        },
        "full_text": text
    }
