import re


def check_answer(submitted: str, expected: str, mode: str) -> bool:
    s = submitted.strip()
    e = expected.strip()

    if mode == "exact":
        return s.lower() == e.lower()
    elif mode == "contains":
        return e.lower() in s.lower()
    elif mode == "regex":
        try:
            return bool(re.search(e, s, re.IGNORECASE))
        except re.error:
            return False
    return False
