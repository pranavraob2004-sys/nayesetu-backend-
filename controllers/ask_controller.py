from flask import Blueprint, request, jsonify, Response
import json
from core.intent_router import detect_intent
from core.fact_resolver import (
    get_article,
    get_article_range,
    list_articles_in_part,
    count_articles_in_part
)
from rag.ollama_streamer import stream_llm_answer

ask_bp = Blueprint("ask", __name__)

# -----------------------------
# 1️⃣ ARTICLE / FULL TEXT (DB)
# -----------------------------
@ask_bp.route("/api/article", methods=["GET"])
def get_article_data():
    q = request.args.get("question", "").strip()
    intent = detect_intent(q)

    if intent["type"] == "ARTICLE_SINGLE":
        art = get_article(intent["article"])
        if not art:
            return jsonify({"error": "Article not found"}), 404
        return jsonify({"articles": [art]})

    if intent["type"] == "ARTICLE_RANGE":
        return jsonify({"articles": get_article_range(intent["start"], intent["end"])})

    if intent["type"] == "PART_LIST":
        return jsonify({"articles": list_articles_in_part(intent["part"])})

    if intent["type"] == "PART_COUNT":
        return jsonify({
            "meta": {
                "type": "PART_COUNT",
                "count": count_articles_in_part(intent["part"])
            }
        })

    return jsonify({"error": "Unsupported query"}), 400


# -----------------------------
# 2️⃣ EXPLANATION (SSE – GET)
# -----------------------------
@ask_bp.route("/api/explain/stream", methods=["GET"])
def explain_stream():
    question = request.args.get("question")
    articles_json = request.args.get("articles")

    articles_raw = json.loads(articles_json)

    # ✅ NORMALIZE UI → LLM FORMAT
    provisions = []
    for a in articles_raw:
        provisions.append({
            "provision_number": a["article"]["number"],
            "provision_title": a["article"]["title"],
            "full_text": a["full_text"]
        })

    def gen():
        for token in stream_llm_answer(question, provisions):
            yield f"data: {token}\n\n"
        yield "data: [DONE]\n\n"

    return Response(gen(), mimetype="text/event-stream")


