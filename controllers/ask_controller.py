from flask import Blueprint, request, Response
from core.intent_router import detect_intent
from core.fact_resolver import *
from core.response_builder import article_block
from rag.retriever import retrieve_relevant_provisions
from rag.ollama_streamer import stream_llm_answer

ask_bp = Blueprint("ask", __name__)

@ask_bp.route("/api/ask/stream", methods=["GET"])
def ask_stream():
    q = request.args.get("question","").strip()
    intent = detect_intent(q)

    def stream(text):
        yield "data: Thinking...\n\n"
        yield f"data: {text}\n\n"
        yield "data: [DONE]\n\n"

    # -------- ARTICLE SINGLE --------
    if intent["type"] == "ARTICLE_SINGLE":
        art = get_article(intent["article"])
        if not art:
            return Response(stream(f"Article {intent['article']} does not exist."),
                            mimetype="text/event-stream")

        def gen():
            yield "data: Thinking...\n\n"
            yield f"data: {article_block(art)}\n\n"
            for t in stream_llm_answer(q, [art]):
                yield f"data: {t}\n\n"

        return Response(gen(), mimetype="text/event-stream")

    # -------- RANGE --------
    if intent["type"] == "ARTICLE_RANGE":
        rows = get_article_range(intent["start"], intent["end"])
        if not rows:
            return Response(stream("No articles found."),
                            mimetype="text/event-stream")

        def gen():
            yield "data: Thinking...\n\n"
            for r in rows:
                yield f"data: {article_block(r)}\n\n"
                for t in stream_llm_answer(q, [r]):
                    yield f"data: {t}\n\n"

        return Response(gen(), mimetype="text/event-stream")

    # -------- PART COUNT --------
    if intent["type"] == "PART_COUNT":
        c = count_articles_in_part(intent["part"])
        return Response(stream(
            f"There are {c} articles in Part {intent['part']} of the Constitution of India."
        ), mimetype="text/event-stream")

    # -------- PART LIST --------
    if intent["type"] == "PART_LIST":
        rows = list_articles_in_part(intent["part"])

        def gen():
            yield "data: Thinking...\n\n"
            for r in rows:
                yield f"data: {article_block(r)}\n\n"
                for t in stream_llm_answer(q, [r]):
                    yield f"data: {t}\n\n"

        return Response(gen(), mimetype="text/event-stream")

    # -------- ANALYTICAL --------
    provs = retrieve_relevant_provisions(q)
    if not provs:
        return Response(stream("No relevant provisions found."),
                        mimetype="text/event-stream")

    def gen():
        yield "data: Thinking...\n\n"
        for t in stream_llm_answer(q, provs):
            yield f"data: {t}\n\n"

    return Response(gen(), mimetype="text/event-stream")
