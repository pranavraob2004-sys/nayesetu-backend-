def article_block(art: dict) -> str:
    part = (
        f"Part {art['unit_number']} – {art['unit_title']}"
        if art.get("unit_number") else "Part: Not specified"
    )

    return f"""
[ARTICLE]
Article {art['provision_number']}
{art['provision_title']}
{part}
Status: {art.get('status', 'active').capitalize()}
[/ARTICLE]

[FULL_TEXT]
{art['full_text']}
[/FULL_TEXT]
""".strip()
