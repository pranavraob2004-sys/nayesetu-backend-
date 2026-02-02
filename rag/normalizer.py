def normalize_provision(row: dict) -> dict:
    return {
        "provision_number": row["provision_number"],
        "provision_title": row["provision_title"],
        "full_text": row["full_text"],
        "status": row.get("status", "active"),
        "unit_number": row.get("unit_number"),
        "unit_title": row.get("unit_title"),
    }
