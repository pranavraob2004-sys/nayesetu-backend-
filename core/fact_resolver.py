from typing import Optional

from db import get_db
from rag.normalizer import normalize_provision

ROMAN_MAP = {
    1:"I",2:"II",3:"III",4:"IV",5:"V",6:"VI",7:"VII",8:"VIII",9:"IX",10:"X",
    11:"XI",12:"XII",13:"XIII",14:"XIV",15:"XV",16:"XVI",17:"XVII",18:"XVIII",
    19:"XIX",20:"XX",21:"XXI",22:"XXII"
}

def part_to_roman(n: int):
    return ROMAN_MAP.get(n)

# ---------------- ARTICLE ----------------

def get_article(article_no: str, document_short_name: Optional[str] = None):
    db = get_db()
    cur = db.cursor(dictionary=True)

    params = [article_no]
    doc_clause = ""
    if document_short_name:
        doc_clause = " AND d.short_name = %s"
        params.append(document_short_name)

    cur.execute("""
        SELECT
            d.document_id,
            d.short_name AS document_short_name,
            d.title AS document_title,
            p.provision_number,
            p.provision_title,
            p.provision_text AS full_text,
            p.status,
            su.unit_number,
            su.unit_title,
            su.unit_summary
        FROM provisions p
        JOIN documents d ON p.document_id = d.document_id
        LEFT JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='section'
          AND p.provision_number = %s
          """ + doc_clause + """
        LIMIT 1
    """, tuple(params))

    row = cur.fetchone()
    cur.close()

    return normalize_provision(row) if row else None


# ---------------- RANGE ----------------

def get_article_range(start: int, end: int, document_short_name: Optional[str] = None):
    db = get_db()
    cur = db.cursor(dictionary=True)

    params = [start, end]
    doc_clause = ""
    if document_short_name:
        doc_clause = " AND d.short_name = %s"
        params.append(document_short_name)

    cur.execute("""
        SELECT
            d.document_id,
            d.short_name AS document_short_name,
            d.title AS document_title,
            p.provision_number,
            p.provision_title,
            p.provision_text AS full_text,
            p.status,
            su.unit_number,
            su.unit_title,
            su.unit_summary
        FROM provisions p
        JOIN documents d ON p.document_id = d.document_id
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='section'
          AND p.status!='omitted'
          AND CAST(p.provision_number AS UNSIGNED) BETWEEN %s AND %s
          """ + doc_clause + """
        ORDER BY CAST(p.provision_number AS UNSIGNED)
    """, tuple(params))

    rows = cur.fetchall()
    cur.close()

    return [normalize_provision(r) for r in rows]


# ---------------- PART COUNT ----------------

def count_articles_in_part(part_no: int, document_short_name: Optional[str] = None):
    roman = part_to_roman(part_no)
    if not roman:
        return 0

    db = get_db()
    cur = db.cursor()

    params = [roman + "%"]
    doc_clause = ""
    if document_short_name:
        doc_clause = " AND d.short_name = %s"
        params.append(document_short_name)

    cur.execute("""
        SELECT COUNT(*)
        FROM provisions p
        JOIN documents d ON p.document_id = d.document_id
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='section'
          AND p.status!='omitted'
          AND su.unit_type='chapter'
          AND su.unit_number LIKE %s
          """ + doc_clause + """
    """, tuple(params))

    c = cur.fetchone()[0]
    cur.close()
    return c


# ---------------- PART LIST ----------------

def list_articles_in_part(part_no: int, document_short_name: Optional[str] = None):
    roman = part_to_roman(part_no)
    if not roman:
        return []

    db = get_db()
    cur = db.cursor(dictionary=True)

    params = [roman + "%"]
    doc_clause = ""
    if document_short_name:
        doc_clause = " AND d.short_name = %s"
        params.append(document_short_name)

    cur.execute("""
        SELECT
            d.document_id,
            d.short_name AS document_short_name,
            d.title AS document_title,
            p.provision_number,
            p.provision_title,
            p.provision_text AS full_text,
            p.status,
            su.unit_number,
            su.unit_title,
            su.unit_summary
        FROM provisions p
        JOIN documents d ON p.document_id = d.document_id
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='section'
          AND p.status!='omitted'
          AND su.unit_type='chapter'
          AND su.unit_number LIKE %s
          """ + doc_clause + """
        ORDER BY CAST(p.provision_number AS UNSIGNED)
    """, tuple(params))

    rows = cur.fetchall()
    cur.close()

    return [normalize_provision(r) for r in rows]
