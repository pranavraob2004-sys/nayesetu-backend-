import re
from typing import Optional

SECTION_REF_RE = re.compile(r"\b(?:article|articles|section|sections)\s+(\d+[a-z]?)\b", re.I)
SECTION_LIST_RE = re.compile(
    r"\b(?:article|articles|section|sections)\s+((?:\d+[a-z]?)(?:\s*,\s*\d+[a-z]?)*(?:\s*,?\s*(?:and|or)\s*\d+[a-z]?)?)",
    re.I,
)
SECTION_RANGE_RE = re.compile(r"\b(?:articles?|sections?)\s+(\d+[a-z]?)\s*(?:to|-)\s*(\d+[a-z]?)\b", re.I)
PART_COUNT_RE = re.compile(r"\bhow many\b.*?\b(?:article|articles|section|sections)\b.*?\bchapter\s+([ivxlcdm]+|\d+)\b", re.I)
PART_LIST_RE = re.compile(r"\b(?:list|show|give me)\b.*?\b(?:article|articles|section|sections)\b.*?\bchapter\s+([ivxlcdm]+|\d+)\b", re.I)
COMPARE_RE = re.compile(r"\b(?:compare|difference between|difference b/w|vs\.?|versus)\b", re.I)
STRUCTURAL_LOOKUP_RE = re.compile(
    r"\bwhich\b.*\b(?:chapter|part|subheading)\b.*\b(?:contain|contains|has|include|includes)\b"
    r"|\bwhich\b.*\bsection\b.*\b(?:chapter|part|subheading)\b",
    re.I,
)
SCENARIO_HINT_RE = re.compile(
    r"\b(if|suppose|scenario|when|where|someone|somebody|intending|intends|intended|intend|accidentally|instead|but)\b",
    re.I,
)
CASE_HINT_RE = re.compile(
    r"\b(case|judgment|held|decided|holding|ratio|supreme court|high court|air\s*\d|scc\s*\d|manu|versus)\b|(?:\bv\.?\s)",
    re.I,
)
MISSING_CORPUS_HINT_RE = re.compile(
    r"\b(not yet indexed|not indexed|not in corpus|not in the corpus|not in database|unknown act|unknown statute)\b",
    re.I,
)
STATUTE_HINTS = {
    "BNSS": re.compile(r"\b(bnss|bharatiya\s+nagarik\s+suraksha\s+sanhita)\b", re.I),
    "BNS": re.compile(r"\b(bns|bharatiya\s+nyaya\s+sanhita)\b", re.I),
    "BSA": re.compile(r"\b(bsa|bharatiya\s+sakshya\s+adhiniyam)\b", re.I),
    "IPC": re.compile(r"\b(ipc|indian\s+penal\s+code)\b", re.I),
    "CRPC": re.compile(r"\b(crpc|code\s+of\s+criminal\s+procedure)\b", re.I),
    "CPC": re.compile(r"\b(cpc|code\s+of\s+civil\s+procedure)\b", re.I),
    "TPA": re.compile(r"\b(tpa|transfer\s+of\s+property\s+act)\b", re.I),
    "COI": re.compile(r"\b(constitution|constitution\s+of\s+india|article\s+\d+)\b", re.I),
}
SCENARIO_102_HINT_RE = re.compile(
    r"\b(intended to kill|intend(?:ed)? to kill|did not intend to kill|accidentally killed|bullet hits|kills?\s+\w+\s+instead|instead killed|person other than|death of a person he did not intend to kill)\b",
    re.I,
)


def _extract_section_refs(question: str) -> list[str]:
    refs = []
    for match in SECTION_LIST_RE.finditer(question):
        chunk = match.group(1)
        for ref in re.findall(r"\d+[a-z]?", chunk, flags=re.I):
            ref = ref.upper()
            if ref not in refs:
                refs.append(ref)
    for match in SECTION_REF_RE.finditer(question):
        ref = match.group(1).upper()
        if ref not in refs:
            refs.append(ref)
    return refs


def _detect_document_short_name(question: str) -> Optional[str]:
    q = question or ""
    matches = [short_name for short_name, pattern in STATUTE_HINTS.items() if pattern.search(q)]
    if len(matches) == 1:
        return matches[0]
    return None


def _parse_part_token(token: str) -> Optional[int]:
    token = (token or "").strip()
    if token.isdigit():
        return int(token)
    roman_map = {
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
    }
    return roman_map.get(token.upper())


def detect_intent(question: str) -> dict:
    q = (question or "").lower().strip()
    refs = _extract_section_refs(question)
    document_short_name = _detect_document_short_name(question)

    range_match = SECTION_RANGE_RE.search(question)
    if range_match:
        return {
            "type": "SECTION_RANGE",
            "start": range_match.group(1).upper(),
            "end": range_match.group(2).upper(),
            "refs": refs,
            "document_short_name": document_short_name or ("BNS" if refs else None),
        }

    count_match = PART_COUNT_RE.search(question)
    if count_match:
        part = _parse_part_token(count_match.group(1))
        if part:
            return {
                "type": "PART_COUNT",
                "part": part,
                "refs": refs,
                "document_short_name": document_short_name or "BNS",
            }

    list_match = PART_LIST_RE.search(question)
    if list_match:
        part = _parse_part_token(list_match.group(1))
        if part:
            return {
                "type": "PART_LIST",
                "part": part,
                "refs": refs,
                "document_short_name": document_short_name or "BNS",
            }

    if COMPARE_RE.search(question) and len(refs) >= 2:
        return {
            "type": "COMPARE",
            "sections": refs[:4],
            "document_short_name": document_short_name or ("BNS" if refs else None),
        }

    if STRUCTURAL_LOOKUP_RE.search(question):
        return {
            "type": "STRUCTURAL_LOOKUP",
            "refs": refs,
            "document_short_name": document_short_name or ("BNS" if refs else None),
        }

    if CASE_HINT_RE.search(question) and not refs:
        return {
            "type": "UNSUPPORTED",
            "reason": "Looks like a case-law query, but the current corpus is statute text only.",
        }

    if MISSING_CORPUS_HINT_RE.search(question) and not refs:
        return {
            "type": "UNSUPPORTED",
            "reason": "That appears to refer to material that is not in the current indexed corpus.",
        }

    if len(refs) == 1:
        return {
            "type": "SECTION_SINGLE",
            "section": refs[0],
            "document_short_name": document_short_name or "BNS",
        }

    if refs:
        return {
            "type": "MULTI_SECTION",
            "sections": refs,
            "document_short_name": document_short_name or "BNS",
        }

    if SCENARIO_HINT_RE.search(question):
        if SCENARIO_102_HINT_RE.search(question):
            return {
                "type": "SCENARIO",
                "sections": ["102"],
                "document_short_name": document_short_name or "BNS",
            }
        return {
            "type": "SCENARIO",
            "document_short_name": document_short_name,
        }

    return {
        "type": "ANALYTICAL",
        "document_short_name": document_short_name,
    }
