def article_block(art: dict) -> str:
    part = (
        f"Unit {art['unit_number']} – {art['unit_title']}"
        if art.get("unit_number") else "Unit: Not specified"
    )

    return f"""
[PROVISION]
Provision {art['provision_number']}
{art['provision_title']}
{part}
Status: {art.get('status', 'active').capitalize()}
[/PROVISION]

[FULL_TEXT]
{art['full_text']}
[/FULL_TEXT]
""".strip()
