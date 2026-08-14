#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from db import get_db


OUTPUT_DIR = ROOT_DIR / "crawl_output" / "bnss"
RAW_HTML_PATH = OUTPUT_DIR / "bnss_raw.html"
PARSED_JSON_PATH = OUTPUT_DIR / "bnss_parsed.json"
SOURCE_URL = "https://indialawacts.in/bnss.php"
SOURCE_DOMAIN = "indialawacts.in"
DOCUMENT_SHORT_NAME = "BNSS"
DOCUMENT_TITLE = "Bharatiya Nagarik Suraksha Sanhita, 2023"
DOCUMENT_SLUG = "bharatiya-nagarik-suraksha-sanhita-2023"


ROMAN_TO_INT = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
    "XI": 11,
    "XII": 12,
    "XIII": 13,
    "XIV": 14,
    "XV": 15,
    "XVI": 16,
    "XVII": 17,
    "XVIII": 18,
    "XIX": 19,
    "XX": 20,
    "XXI": 21,
    "XXII": 22,
    "XXIII": 23,
    "XXIV": 24,
    "XXV": 25,
    "XXVI": 26,
    "XXVII": 27,
    "XXVIII": 28,
    "XXIX": 29,
    "XXX": 30,
    "XXXI": 31,
    "XXXII": 32,
    "XXXIII": 33,
    "XXXIV": 34,
    "XXXV": 35,
    "XXXVI": 36,
    "XXXVII": 37,
    "XXXVIII": 38,
    "XXXIX": 39,
    "XL": 40,
}


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\xa0", " ")).strip()


def roman_to_int(value: str) -> Optional[int]:
    return ROMAN_TO_INT.get((value or "").strip().upper())


def fetch_html_with_browser(url: str) -> str:
    async def _run() -> str:
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright is required for BNSS crawling. Install it and run `python -m playwright install chromium`."
            ) from exc

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1440, "height": 1200})
            await page.goto(url, wait_until="networkidle", timeout=120000)
            html = await page.content()
            await browser.close()
            return html

    return asyncio.run(_run())


def fetch_html(url: str) -> str:
    try:
        response = requests.get(
            url,
            timeout=60,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
                "Referer": "https://indialawacts.in/",
            },
        )
        if response.status_code == 200 and response.text.strip():
            return response.text
    except Exception:
        pass

    return fetch_html_with_browser(url)


def parse_title_button(text: str, prefix: str) -> Dict[str, str]:
    text = clean_text(text)
    m = re.match(rf"^{prefix}\s+([IVXLC]+)\s*:\s*(.+)$", text, re.I)
    if not m:
        return {"number": "", "title": text}
    return {"number": m.group(1).upper(), "title": clean_text(m.group(2))}


def parse_section_button(text: str) -> Dict[str, str]:
    text = clean_text(text)
    m = re.match(r"^Section\s+(\d+[A-Za-z]?)\s*:\s*(.+)$", text, re.I)
    if not m:
        return {"number": "", "title": text}
    return {"number": m.group(1).upper(), "title": clean_text(m.group(2))}


def infer_clause_type(text: str) -> str:
    lowered = text.lower()
    if lowered.startswith("illustration"):
        return "illustration"
    if lowered.startswith("exception"):
        return "exception"
    if lowered.startswith("proviso"):
        return "proviso"
    if lowered.startswith("note"):
        return "note"
    if lowered.startswith("description"):
        return "note"
    return "clause"


def infer_clause_label(text: str) -> Optional[str]:
    m = re.match(r"^\(?([a-zivx0-9]+)\)?[.)]\s+", text, re.I)
    if m:
        return m.group(1)
    return None


def is_site_explanatory_paragraph(text: str) -> bool:
    lowered = clean_text(text).lower()
    return lowered.startswith(
        (
            "explanation",
            "description",
            "source:",
            "source :",
            "overview",
            "faq",
            "note",
            "references",
            "reference",
        )
    )


SITE_EXPLANATION_TAIL_RE = re.compile(
    r"\s*Explanation\s*:.*?Source:\s*Bharatiya Nagarik Suraksha Sanhita,\s*2023,\s*Section\s+\d+\.?\s*$",
    re.I | re.S,
)


def strip_site_explanation_tail(text: str) -> str:
    text = clean_text(text)
    match = SITE_EXPLANATION_TAIL_RE.search(text)
    if match:
        text = text[: match.start()]
    return clean_text(text)


def strip_site_label(text: str) -> str:
    text = clean_text(text)
    text = re.sub(r"^(Clause|Clause\s*:)\s*", "", text, flags=re.I)
    text = re.sub(r"^Description\s*:?\s*", "", text, flags=re.I)
    text = re.sub(r"^:\s*", "", text)
    return clean_text(text)


def extract_clause_entries(section_body: Tag) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []

    def add_entry(text: str, raw_html: str) -> None:
        text = strip_site_explanation_tail(text)
        text = strip_site_label(text)
        if not text:
            return
        entries.append(
            {
                "clause_type": infer_clause_type(text),
                "clause_label": infer_clause_label(text),
                "clause_number": infer_clause_label(text),
                "clause_text": text,
                "raw_html": raw_html,
            }
        )

    for child in section_body.children:
        if isinstance(child, NavigableString):
            continue
        if not isinstance(child, Tag):
            continue
        if child.name == "p":
            raw_text = child.get_text(" ", strip=True)
            cleaned_text = strip_site_explanation_tail(raw_text)
            if is_site_explanatory_paragraph(cleaned_text):
                break
            add_entry(cleaned_text, str(child))
            continue
        if child.name == "ul":
            li_items = child.find_all("li", recursive=False)
            if not li_items:
                add_entry(child.get_text(" ", strip=True), str(child))
                continue
            for li in li_items:
                add_entry(li.get_text(" ", strip=True), str(li))
            continue
        if child.name == "div":
            nested = child.find_all(["p", "li"], recursive=False)
            if nested:
                for node in nested:
                    add_entry(node.get_text(" ", strip=True), str(node))
            else:
                add_entry(child.get_text(" ", strip=True), str(child))
            continue

    if not entries:
        text = section_body.get_text("\n", strip=True)
        if text and not is_site_explanatory_paragraph(text):
            add_entry(text, str(section_body))

    return entries


def extract_original_section_text(section_body: Tag) -> str:
    paragraphs: List[str] = []

    for child in section_body.find_all("p", recursive=False):
        raw = child.get_text(" ", strip=True)
        if not raw:
            continue
        raw = strip_site_explanation_tail(raw)
        if is_site_explanatory_paragraph(raw):
            break
        raw = strip_site_label(raw)
        if raw:
            paragraphs.append(raw)

    if not paragraphs:
        return ""

    return "\n\n".join(paragraphs).strip()


def extract_chapter_summary(chapter_body: Tag) -> Optional[str]:
    first_para = chapter_body.find("p", recursive=False)
    if not first_para:
        return None
    raw = strip_site_explanation_tail(first_para.get_text(" ", strip=True))
    raw = strip_site_label(raw)
    if not raw:
        return None
    return raw


def parse_bnss(html: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    result: Dict[str, Any] = {
        "document": {
            "title": DOCUMENT_TITLE,
            "short_name": DOCUMENT_SHORT_NAME,
            "slug": DOCUMENT_SLUG,
            "source_url": SOURCE_URL,
            "source_domain": SOURCE_DOMAIN,
            "document_type": "code",
            "law_category": "criminal_procedure",
            "year": 2023,
            "jurisdiction": "India",
            "effective_from": "2024-07-01",
            "status": "active",
        },
        "chapters": [],
    }

    for chapter_card in soup.select("#bnss-chapters > div.chapter-card"):
        chapter_h2 = chapter_card.select_one("h2.accordion-header")
        chapter_body = chapter_card.select_one("div.accordion-body")
        if not chapter_h2 or not chapter_body:
            continue

        chapter_button = chapter_h2.select_one("button.accordion-button")
        if not chapter_button:
            continue

        button_text = chapter_button.get_text(" ", strip=True)
        if not button_text.lower().startswith("chapter "):
            continue

        chapter_info = parse_title_button(button_text, "Chapter")
        chapter_num = roman_to_int(chapter_info["number"])
        if not chapter_num:
            continue

        chapter_record: Dict[str, Any] = {
            "chapter_number": chapter_num,
            "chapter_roman": chapter_info["number"],
            "chapter_title": chapter_info["title"],
            "chapter_summary": extract_chapter_summary(chapter_body),
            "sections": [],
        }

        for section_card in chapter_body.find_all("div", class_="section-card"):
            section_h2 = section_card.select_one("h2.accordion-header")
            section_body = section_card.select_one("div.accordion-body")
            if not section_h2 or not section_body:
                continue

            section_button = section_h2.select_one("button.accordion-button")
            if not section_button:
                continue

            section_info = parse_section_button(section_button.get_text(" ", strip=True))
            if not section_info["number"]:
                continue

            section_text = extract_original_section_text(section_body)
            clause_entries = extract_clause_entries(section_body)

            chapter_record["sections"].append(
                {
                    "section_number": section_info["number"],
                    "section_title": section_info["title"],
                    "section_text": section_text,
                    "section_html": str(section_body),
                    "clauses": clause_entries,
                }
            )

        result["chapters"].append(chapter_record)

    return result


def upsert_document(cur, document: Dict[str, Any]) -> int:
    cur.execute(
        """
        INSERT INTO documents (
            title, short_name, slug, document_type, law_category, year,
            jurisdiction, source_url, source_domain, effective_from, status, crawl_status
        ) VALUES (
            %(title)s, %(short_name)s, %(slug)s, %(document_type)s, %(law_category)s, %(year)s,
            %(jurisdiction)s, %(source_url)s, %(source_domain)s, %(effective_from)s, %(status)s, 'pending'
        )
        ON DUPLICATE KEY UPDATE
            title = VALUES(title),
            document_type = VALUES(document_type),
            law_category = VALUES(law_category),
            year = VALUES(year),
            jurisdiction = VALUES(jurisdiction),
            source_url = VALUES(source_url),
            source_domain = VALUES(source_domain),
            effective_from = VALUES(effective_from),
            status = VALUES(status)
        """,
        document,
    )
    cur.execute("SELECT document_id FROM documents WHERE short_name = %s", (document["short_name"],))
    row = cur.fetchone()
    return int(row["document_id"])


def delete_document_graph(cur, document_id: int) -> None:
    cur.execute(
        """
        DELETE pc FROM provision_clauses pc
        JOIN provisions p ON p.provision_id = pc.provision_id
        WHERE p.document_id = %s
        """,
        (document_id,),
    )
    cur.execute(
        """
        DELETE sp FROM sub_provisions sp
        JOIN provisions p ON p.provision_id = sp.provision_id
        WHERE p.document_id = %s
        """,
        (document_id,),
    )
    cur.execute(
        """
        DELETE cr FROM cross_references cr
        JOIN provisions p ON p.provision_id = cr.source_provision_id
        WHERE p.document_id = %s
        """,
        (document_id,),
    )
    cur.execute(
        """
        DELETE e FROM embeddings e
        JOIN provisions p ON p.provision_id = e.provision_id
        WHERE p.document_id = %s
        """,
        (document_id,),
    )
    cur.execute("DELETE FROM provisions WHERE document_id = %s", (document_id,))
    cur.execute("DELETE FROM structural_units WHERE document_id = %s", (document_id,))
    cur.execute("DELETE FROM source_pages WHERE document_id = %s", (document_id,))
    cur.execute("DELETE FROM crawl_runs WHERE document_id = %s", (document_id,))


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    html = fetch_html(SOURCE_URL)
    RAW_HTML_PATH.write_text(html, encoding="utf-8")
    parsed = parse_bnss(html)

    parsed_json = {
        "source_url": SOURCE_URL,
        "document": parsed["document"],
        "chapter_count": len(parsed["chapters"]),
        "section_count": sum(len(ch["sections"]) for ch in parsed["chapters"]),
        "chapters": parsed["chapters"],
    }
    PARSED_JSON_PATH.write_text(json.dumps(parsed_json, ensure_ascii=False, indent=2), encoding="utf-8")

    db = get_db()
    cur = db.cursor(dictionary=True)

    document_id = upsert_document(cur, parsed["document"])
    delete_document_graph(cur, document_id)

    cur.execute(
        """
        INSERT INTO crawl_runs (document_id, run_label, seed_url, crawl_scope, status, pages_fetched, pages_parsed, errors_count, notes)
        VALUES (%s, %s, %s, %s, 'running', %s, %s, 0, %s)
        """,
        (
            document_id,
            "bnss-pilot",
            SOURCE_URL,
            "single-act",
            1,
            1,
            "Pilot crawl for BNSS raw extraction",
        ),
    )
    crawl_run_id = cur.lastrowid

    content_hash = hashlib.sha256(html.encode("utf-8")).hexdigest()
    cur.execute(
        """
        INSERT INTO source_pages (
            document_id, crawl_run_id, page_url, page_type, page_title, http_status,
            content_hash, raw_html_path, raw_json_path, parsed_json_path, parse_status, fetched_at, parsed_at, notes
        ) VALUES (
            %s, %s, %s, 'chapter_list', %s, %s,
            %s, %s, %s, %s, 'parsed', NOW(), NOW(), %s
        )
        """,
        (
            document_id,
            crawl_run_id,
            SOURCE_URL,
            DOCUMENT_TITLE,
            200,
            content_hash,
            str(RAW_HTML_PATH),
            str(PARSED_JSON_PATH),
            str(PARSED_JSON_PATH),
            "BNSS pilot landing page",
        ),
    )
    source_page_id = cur.lastrowid

    section_count = 0
    for chapter in parsed["chapters"]:
        sections = chapter["sections"]
        if not sections:
            continue

        cur.execute(
            """
            INSERT INTO structural_units (
                document_id, parent_unit_id, source_page_id, unit_type, unit_number, unit_roman,
                unit_title, unit_summary, source_url, source_anchor, start_provision_number,
                end_provision_number, sort_order, status
            ) VALUES (
                %s, NULL, %s, 'chapter', %s, %s, %s, %s, %s, %s, %s, %s, %s, 'active'
            )
            """,
            (
                document_id,
                source_page_id,
                chapter["chapter_roman"],
                chapter["chapter_roman"],
                chapter["chapter_title"],
                chapter.get("chapter_summary"),
                SOURCE_URL,
                f"bnss-chapter-{chapter['chapter_number']}",
                sections[0]["section_number"],
                sections[-1]["section_number"],
                chapter["chapter_number"],
            ),
        )
        unit_id = cur.lastrowid

        for section_order, section in enumerate(sections, start=1):
            section_count += 1
            cur.execute(
                """
                INSERT INTO provisions (
                    document_id, unit_id, source_page_id, provision_type, provision_number,
                    provision_title, provision_text, provision_summary, sort_order, html_anchor,
                    source_url, status
                ) VALUES (
                    %s, %s, %s, 'section', %s, %s, %s, %s, %s, %s, %s, 'active'
                )
                """,
                (
                    document_id,
                    unit_id,
                    source_page_id,
                    section["section_number"],
                    section["section_title"],
                    section["section_text"],
                    None,
                    section_order,
                    f"bnss-section-{section['section_number'].lower()}",
                    SOURCE_URL,
                ),
            )
            provision_id = cur.lastrowid

            used_sub_numbers = set()
            for clause_order, clause in enumerate(section["clauses"], start=1):
                sub_number = clause["clause_label"] or str(clause_order)
                if sub_number in used_sub_numbers:
                    sub_number = f"{sub_number}-{clause_order}"
                used_sub_numbers.add(sub_number)

                cur.execute(
                    """
                    INSERT INTO provision_clauses (
                        provision_id, clause_type, clause_label, clause_number, clause_text,
                        raw_html, sort_order, source_anchor
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        provision_id,
                        clause["clause_type"],
                        clause["clause_label"],
                        clause["clause_number"],
                        clause["clause_text"],
                        clause["raw_html"],
                        clause_order,
                        f"bnss-section-{section['section_number'].lower()}",
                    ),
                )
                cur.execute(
                    """
                    INSERT INTO sub_provisions (provision_id, sub_number, sub_text, sort_order)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        provision_id,
                        sub_number,
                        clause["clause_text"],
                        clause_order,
                    ),
                )

    cur.execute(
        """
        UPDATE documents
        SET crawl_status = 'loaded', last_crawled_at = NOW()
        WHERE document_id = %s
        """,
        (document_id,),
    )
    cur.execute(
        """
        UPDATE crawl_runs
        SET status = 'completed', finished_at = NOW(), pages_fetched = %s, pages_parsed = %s
        WHERE crawl_run_id = %s
        """,
        (1, 1, crawl_run_id),
    )

    db.commit()
    cur.close()
    db.close()

    print(
        json.dumps(
            {
                "document_id": document_id,
                "crawl_run_id": crawl_run_id,
                "raw_html_path": str(RAW_HTML_PATH),
                "parsed_json_path": str(PARSED_JSON_PATH),
                "chapter_count": len(parsed["chapters"]),
                "section_count": section_count,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
