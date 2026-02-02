import re

def detect_intent(question: str) -> dict:
    q = question.lower().strip()

    # article range: articles 14 to 18
    m = re.search(r"articles?\s+(\d+[a-z]*)\s+(to|-)\s+(\d+[a-z]*)", q)
    if m:
        return {
            "type": "ARTICLE_RANGE",
            "start": m.group(1).upper(),
            "end": m.group(3).upper()
        }

    # how many articles in part X
    m = re.search(r"how many.*article.*part\s+(\d+)", q)
    if m:
        return {
            "type": "PART_COUNT",
            "part": int(m.group(1))
        }

    # list articles in part X
    m = re.search(r"(list|show).*article.*part\s+(\d+)", q)
    if m:
        return {
            "type": "PART_LIST",
            "part": int(m.group(2))
        }

    # article existence / explanation
    m = re.search(r"article\s+(\d+[a-z]*)", q)
    if m:
        return {
            "type": "ARTICLE_SINGLE",
            "article": m.group(1).upper()
        }

    return {"type": "ANALYTICAL"}
