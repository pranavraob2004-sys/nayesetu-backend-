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

def get_article(article_no: str):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("""
        SELECT
            p.provision_number,
            p.provision_title,
            p.full_text,
            p.status,
            su.unit_number,
            su.unit_title
        FROM provisions p
        LEFT JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='article'
          AND p.provision_number = %s
        LIMIT 1
    """, (article_no,))

    row = cur.fetchone()
    cur.close()

    return normalize_provision(row) if row else None


# ---------------- RANGE ----------------

def get_article_range(start: int, end: int):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("""
        SELECT
            p.provision_number,
            p.provision_title,
            p.full_text,
            p.status,
            su.unit_number,
            su.unit_title
        FROM provisions p
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='article'
          AND p.status!='omitted'
          AND CAST(p.provision_number AS UNSIGNED) BETWEEN %s AND %s
        ORDER BY CAST(p.provision_number AS UNSIGNED)
    """, (start, end))

    rows = cur.fetchall()
    cur.close()

    return [normalize_provision(r) for r in rows]


# ---------------- PART COUNT ----------------

def count_articles_in_part(part_no: int):
    roman = part_to_roman(part_no)
    if not roman:
        return 0

    db = get_db()
    cur = db.cursor()

    cur.execute("""
        SELECT COUNT(*)
        FROM provisions p
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='article'
          AND p.status!='omitted'
          AND su.unit_type='part'
          AND su.unit_number LIKE %s
    """, (roman + "%",))

    c = cur.fetchone()[0]
    cur.close()
    return c


# ---------------- PART LIST ----------------

def list_articles_in_part(part_no: int):
    roman = part_to_roman(part_no)
    if not roman:
        return []

    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("""
        SELECT
            p.provision_number,
            p.provision_title,
            p.full_text,
            p.status,
            su.unit_number,
            su.unit_title
        FROM provisions p
        JOIN structural_units su ON p.unit_id = su.unit_id
        WHERE p.provision_type='article'
          AND p.status!='omitted'
          AND su.unit_type='part'
          AND su.unit_number LIKE %s
        ORDER BY CAST(p.provision_number AS UNSIGNED)
    """, (roman + "%",))

    rows = cur.fetchall()
    cur.close()

    return [normalize_provision(r) for r in rows]
