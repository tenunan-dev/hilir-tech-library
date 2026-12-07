"""Shared text ranking for the catalog browse (list_*) tools.

The SQLite and Postgres paths must rank the same way. A plain substring test is
wrong: "urea" would match "bureau". This helper scores a word-boundary phrase
match first, then token coverage.
"""
import re

_WORD_RE = re.compile(r"[a-z0-9]+")


def word_tokens(text):
    return _WORD_RE.findall((text or "").lower())


def text_score(query, name, aliases=(), text=""):
    """Rank one listing row against a browse query.

    Returns 0 when the query is empty or no query token occurs. A name/alias
    phrase match scores 100; all query tokens in the name add 40; token coverage
    of the name and the rest of the record add up to 50 more.
    """
    q = (query or "").strip().lower()
    if not q:
        return 0.0
    name_text = " ".join([name or "", " ".join(aliases or [])]).lower()
    hay = " ".join([name_text, text or ""]).lower()
    q_tokens = word_tokens(q)
    if not q_tokens:
        return 0.0
    name_tokens = set(word_tokens(name_text))
    hay_tokens = set(word_tokens(hay))
    score = 0.0
    if re.search(rf"(?<![a-z0-9]){re.escape(q)}(?![a-z0-9])", name_text):
        score += 100
    name_hits = sum(1 for token in q_tokens if token in name_tokens)
    hay_hits = sum(1 for token in q_tokens if token in hay_tokens)
    if name_hits == len(q_tokens):
        score += 40
    score += 30 * name_hits / len(q_tokens)
    score += 20 * hay_hits / len(q_tokens)
    return score
