"""Matching a free-text question to the FAQ that answers it.

Two things make this more than a keyword count. The same question is stored
twice with different answers, and the newer row is the true one, so entries are
de-duplicated by question first. And some entries are written for staff, so the
audience decides whether an entry is a candidate at all.
"""

import re

from . import normalize

STOPWORDS = frozenset(
    """a an the is are was were be been am do does did i my me we you your he she it
    they them this that these those to of for in on at and or but if there here what
    which who when where how why can could should would will shall may might must
    about with from by as not no yes please tell give get""".split()
)


def _tokens(text):
    cleaned = re.sub(r"[^a-z0-9]+", " ", text.lower())
    return [token for token in cleaned.split() if token not in STOPWORDS and len(token) > 1]


def has_content(query):
    """False for a query made only of filler, which cannot be searched for."""
    return bool(_tokens(query))


def _same_word(left, right):
    """'session' matches 'sessions', 'pause' matches 'paused'."""
    if left == right:
        return True
    if len(left) >= 3 and len(right) >= 3:
        return left.startswith(right) or right.startswith(left)
    return False


def _contains(tokens, wanted):
    return any(_same_word(wanted, token) for token in tokens)


def search(faqs, query, allow_internal):
    asked = _tokens(query)
    if not asked:
        return []

    # One row per question: the most recently updated one wins.
    current = {}
    for row in faqs:
        if row.get("audience") == "internal" and not allow_internal:
            continue
        key = normalize.name_key(row["question"])
        seen = current.get(key)
        if seen is None or row["updated_at"] > seen["updated_at"]:
            current[key] = row

    scored = []
    for row in current.values():
        question_tokens = _tokens(row["question"])
        answer_tokens = _tokens(row["answer"])
        category_tokens = _tokens(row.get("category", ""))
        # Every word the caller used has to appear somewhere, so a partial
        # match is never offered as the answer.
        if not all(
            _contains(question_tokens, word)
            or _contains(answer_tokens, word)
            or _contains(category_tokens, word)
            for word in asked
        ):
            continue
        score = 0
        for word in asked:
            if _contains(question_tokens, word):
                score += 3
            elif _contains(answer_tokens, word):
                score += 1
            else:
                score += 1
        scored.append((score, row))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["updated_at"], pair[1]["faq_id"]))
    if not scored:
        return []
    # Keep entries in the same league as the best one, so an answer that merely
    # mentions a word in passing is not offered next to the one that answers it.
    best = scored[0][0]
    return [row for score, row in scored if score >= best * 0.6]
