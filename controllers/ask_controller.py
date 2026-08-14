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
from rag.retriever import retrieve_relevant_provisions

ask_bp = Blueprint("ask", __name__)


def _fetch_sections(section_numbers, document_short_name=None):
    articles = []
    seen = set()
    for section_no in section_numbers:
        section_no = str(section_no).upper()
        if section_no in seen:
            continue
        seen.add(section_no)
        art = get_article(section_no, document_short_name=document_short_name)
        if art:
            articles.append(art)
    return articles


def _build_retrieved_articles(question: str, intent: dict):
    intent_type = intent.get("type")
    document_short_name = intent.get("document_short_name")

    if intent_type == "SECTION_SINGLE":
        return _fetch_sections([intent["section"]], document_short_name=document_short_name)

    if intent_type == "SECTION_RANGE":
        return get_article_range(intent["start"], intent["end"], document_short_name=document_short_name)

    if intent_type == "PART_LIST":
        return list_articles_in_part(intent["part"], document_short_name=document_short_name)

    if intent_type == "COMPARE":
        articles = _fetch_sections(intent.get("sections", []), document_short_name=document_short_name)
        if articles:
            return articles
        return retrieve_relevant_provisions(question, document_short_name=document_short_name)

    if intent_type == "STRUCTURAL_LOOKUP":
        refs = intent.get("refs", []) or intent.get("sections", [])
        articles = _fetch_sections(refs, document_short_name=document_short_name)
        if articles:
            return articles
        return retrieve_relevant_provisions(question, document_short_name=document_short_name)

    if intent_type in {"MULTI_SECTION", "SCENARIO", "ANALYTICAL"}:
        articles = _fetch_sections(intent.get("sections", []), document_short_name=document_short_name)
        if articles:
            return articles
        return retrieve_relevant_provisions(question, document_short_name=document_short_name)

    return []


def _articles_to_stream_provisions(articles):
    provisions = []
    for a in articles:
        article_meta = a.get("article", {})
        provisions.append(
            {
                "provision_number": article_meta.get("number") or a.get("provision_number"),
                "provision_title": article_meta.get("title") or a.get("provision_title"),
                "full_text": a.get("full_text", ""),
                "document_title": a.get("document_title") or a.get("document_short_name"),
                "document_short_name": a.get("document_short_name"),
                "document_id": a.get("document_id"),
                "unit_number": article_meta.get("part"),
                "unit_title": None,
                "unit_summary": article_meta.get("summary"),
            }
        )
    return provisions

# -----------------------------
# 1️⃣ ARTICLE / FULL TEXT (DB)
# -----------------------------
@ask_bp.route("/api/article", methods=["GET"])
def get_article_data():
    q = request.args.get("question", "").strip()
    if not q:
        return jsonify({"error": "question is required"}), 400

    intent = detect_intent(q)
    document_short_name = intent.get("document_short_name")

    if intent["type"] == "SECTION_SINGLE":
        art = get_article(intent["section"], document_short_name=document_short_name)
        if not art:
            return jsonify({"error": "Section not found"}), 404
        return jsonify({"meta": intent, "articles": [art]})

    if intent["type"] == "SECTION_RANGE":
        return jsonify({"meta": intent, "articles": get_article_range(intent["start"], intent["end"], document_short_name=document_short_name)})

    if intent["type"] == "PART_LIST":
        return jsonify({"meta": intent, "articles": list_articles_in_part(intent["part"], document_short_name=document_short_name)})

    if intent["type"] == "PART_COUNT":
        meta = dict(intent)
        meta["count"] = count_articles_in_part(intent["part"], document_short_name=document_short_name)
        return jsonify({"meta": meta, "articles": []})

    if intent["type"] == "UNSUPPORTED":
        return jsonify({
            "meta": intent,
            "articles": [],
            "error": intent.get("reason", "Unsupported query")
        })

    articles = _build_retrieved_articles(q, intent)
    if not articles:
        return jsonify({
            "meta": intent,
            "articles": [],
            "error": "No matching provision found in the indexed corpus."
        })

    return jsonify({"meta": intent, "articles": articles})


# -----------------------------
# 2️⃣ EXPLANATION (SSE – GET)
# -----------------------------
@ask_bp.route("/api/explain/stream", methods=["GET"])
def explain_stream():
    question = request.args.get("question", "").strip()
    articles_json = request.args.get("articles")

    provisions = []
    if articles_json:
        articles_raw = json.loads(articles_json)

        for a in articles_raw:
            article_meta = a.get("article", {})
            provisions.append(
                {
                    "provision_number": article_meta.get("number"),
                    "provision_title": article_meta.get("title"),
                    "full_text": a["full_text"],
                    "document_title": article_meta.get("document_title") or a.get("document_title"),
                    "document_short_name": article_meta.get("document_short_name") or a.get("document_short_name"),
                    "document_id": article_meta.get("document_id") or a.get("document_id"),
                    "unit_number": article_meta.get("unit_number") or article_meta.get("part"),
                    "unit_title": article_meta.get("unit_title"),
                    "unit_summary": article_meta.get("summary"),
                }
            )
    elif question:
        intent = detect_intent(question)
        if intent.get("type") == "UNSUPPORTED":
            provisions = []
        else:
            provisions = _articles_to_stream_provisions(_build_retrieved_articles(question, intent))

    if not provisions:
        def empty_gen():
            yield "data: I couldn't find a matching provision in the indexed corpus.\n\n"
            yield "data: [DONE]\n\n"

        return Response(empty_gen(), mimetype="text/event-stream")

    def gen():
        intent = detect_intent(question) if question else {}
        intent_type = intent.get("type") if question else None
        for token in stream_llm_answer(question, provisions, intent_type=intent_type):
            yield f"data: {token}\n\n"
        yield "data: [DONE]\n\n"

    return Response(gen(), mimetype="text/event-stream")
