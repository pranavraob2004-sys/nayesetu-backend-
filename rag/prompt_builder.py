def build_prompt(question: str, provisions: list[dict]) -> str:
    blocks = []

    for p in provisions:
        blocks.append(f"""
Article {p['provision_number']} – {p['provision_title']}
Status: {p['status']}
Part: {p['unit_number']} – {p['unit_title']}

Text:
{p['full_text']}
""")

    context = "\n\n".join(blocks)

    return f"""
You are an Indian constitutional law assistant.

Use ONLY the text below as legal authority.
Do NOT alter or rewrite the legal text.
Explain the meaning in simple language.

{context}

User question:
{question}
"""
