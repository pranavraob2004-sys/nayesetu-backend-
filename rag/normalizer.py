def normalize_provision(row: dict) -> dict:
    return {
        "article": {
            "number": row["provision_number"],
            "title": row["provision_title"],
            "part": (
                f"{row['unit_number']} – {row['unit_title']}"
                if row.get("unit_number") and row.get("unit_title")
                else None
            ),
            "status": row.get("status", "active")
        },
        "full_text": row["full_text"]
    }
