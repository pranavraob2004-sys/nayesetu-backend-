def build_prompt(question: str, provisions: list) -> str:
    context_blocks = []

    for p in provisions:
        context_blocks.append(f"""
Article {p['provision_number']}: {p['provision_title']}

FULL TEXT (for context only, do not repeat):
{p['full_text']}
""")

    context = "\n\n".join(context_blocks)

    return f"""
You are an AI legal assistant explaining the Constitution of India.

STRICT RULES:
- Do NOT repeat or paraphrase the article text.
- Do NOT restate clauses verbatim.
- Do NOT invent legal content.
- Explain the meaning in clear, simple terms.
- Assume the reader is an informed citizen or law student.

Context:
{context}

User Question:
{question}

Provide ONLY the explanation.
"""
