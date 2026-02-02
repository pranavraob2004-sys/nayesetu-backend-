def article_block(a):
    return f"""
Article {a['provision_number']} – {a['provision_title']}
Status: {a['status'].upper()}

Full Text:
{a['full_text']}
""".strip()
