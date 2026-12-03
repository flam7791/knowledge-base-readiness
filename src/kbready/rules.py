"""Readiness rules for one knowledge article, plus near-duplicate detection across articles.

Findings name the rule and the reason. They never quote personal data or secrets back: R09 says
what kind of value was found, not the value.
"""
from __future__ import annotations

import re
from datetime import date

EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE = re.compile(r"(?<![\w-])\+?\d{1,3}[ .-]?\(?\d{2,4}\)?[ .-]?\d{3,4}[ .-]?\d{3,4}(?![\w-])")
SECRET = re.compile(r"\b(password|passcode|pin|wi-?fi key)\s*[:=]\s*\S+", re.I)
WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")


def words(text: str) -> list[str]:
    return WORD.findall(text)


def _rule(cfg: dict, rid: str) -> dict:
    return next(r for r in cfg["rules"] if r["id"] == rid)


def _contains(text: str, phrases: list[str]) -> list[str]:
    low = text.lower()
    return [p for p in phrases if p.lower() in low]


def check_article(a: dict, cfg: dict, as_of: date) -> list[dict]:
    """Return failed rules: {"rule", "severity", "weight", "reason"}."""
    failed = []

    def fail(rid, reason):
        r = _rule(cfg, rid)
        failed.append({"rule": rid, "name": r["name"], "severity": r["severity"], "weight": r.get("weight", 0), "reason": reason})

    body = a["body"]
    # R01 owner
    if not a["owner"]:
        fail("R01", "no owner recorded")
    # R02 review age
    r = _rule(cfg, "R02")
    if not a["reviewed"]:
        fail("R02", "no review date recorded")
    else:
        try:
            age = (as_of - date.fromisoformat(a["reviewed"])).days
            if age > r["max_age_days"]:
                fail("R02", f"last reviewed {age} days ago (limit {r['max_age_days']})")
        except ValueError:
            fail("R02", "review date is not a valid date")
    # R03 status
    r = _rule(cfg, "R03")
    if a["status"] not in r["usable_statuses"]:
        fail("R03", f"status is {a['status'] or 'missing'}")
    # R04 title
    r = _rule(cfg, "R04")
    tw = words(a["title"])
    vague = [w for w in tw if w.lower() in r["vague_titles"]]
    if len(tw) < r["min_words"] or len(tw) > r["max_words"] or vague or (a["title"].isupper() and len(tw) > 1):
        fail("R04", f"title has {len(tw)} word(s)" + (f" and vague word(s): {', '.join(sorted(set(v.lower() for v in vague)))}" if vague else ""))
    # R05 length
    r = _rule(cfg, "R05")
    n = len(words(body))
    if n < r["min_words"]:
        fail("R05", f"{n} words (minimum {r['min_words']})")
    elif n > r["max_words"]:
        fail("R05", f"{n} words (maximum {r['max_words']}): split by topic")
    # R06 steps for a task
    r = _rule(cfg, "R06")
    is_task = a["kind"].lower() in r["task_types"] or a["title"].lower().startswith(tuple(r["task_title_starts"]))
    has_steps = len(re.findall(r"^\s*\d+[.)]\s+\S", body, re.M)) >= 2
    if is_task and not has_steps:
        fail("R06", "a task article without numbered steps")
    # R07 self-contained
    hits = _contains(body, _rule(cfg, "R07")["phrases"])
    if hits:
        fail("R07", "points outside itself: " + ", ".join(f"'{h}'" for h in hits))
    # R08 relative dates
    hits = [h for h in _contains(body, _rule(cfg, "R08")["phrases"])
            if re.search(rf"\b{re.escape(h)}\b", body, re.I)]
    if hits:
        fail("R08", "relative date(s): " + ", ".join(f"'{h}'" for h in hits))
    # R09 personal data and secrets (kinds only, never the value)
    kinds = []
    if EMAIL.search(body):
        kinds.append("an email address")
    if PHONE.search(body):
        kinds.append("a phone number")
    if SECRET.search(body):
        kinds.append("a password or secret")
    if kinds:
        fail("R09", "contains " + " and ".join(kinds))
    # R10 acronyms
    r = _rule(cfg, "R10")
    glossary = set(cfg.get("glossary", []))
    found = []
    text = "\n".join(line for line in body.splitlines() if not line.lstrip().startswith("#"))
    for tok in re.findall(r"\b[A-Z]{2,6}\b(?!-\d)", text):
        if tok in glossary or tok in found:
            continue
        defined = re.search(rf"\({tok}\)|\b{tok}\s*\(|\b{tok}\s+(means|stands for|is the)\b", body)
        if not defined:
            found.append(tok)
    if found:
        fail("R10", "undefined acronym(s): " + ", ".join(found[: r["max_reported"]]))
    return failed


def shingles(text: str, k: int = 3) -> set[tuple]:
    w = [x.lower() for x in words(text)]
    return {tuple(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def duplicates(articles: list[dict], cfg: dict) -> dict[str, str]:
    """Map article id -> id of the newer near-duplicate it should be merged into (the older one is flagged)."""
    thr = _rule(cfg, "R11")["similarity"]
    sh = {a["id"]: shingles(a["body"]) for a in articles}
    flagged: dict[str, str] = {}
    for i, a in enumerate(articles):
        for b in articles[i + 1:]:
            sa, sb = sh[a["id"]], sh[b["id"]]
            if not sa or not sb:
                continue
            jac = len(sa & sb) / len(sa | sb)
            if jac >= thr:
                older, newer = (a, b) if (a["reviewed"] or "") < (b["reviewed"] or "") else (b, a)
                flagged.setdefault(older["id"], newer["id"])
    return flagged


def assess(articles: list[dict], cfg: dict, as_of: date) -> list[dict]:
    """Score every article and decide ready / fix / not usable."""
    rules = cfg
    dup = duplicates(articles, rules)
    out = []
    for a in articles:
        failed = check_article(a, rules, as_of)
        if a["id"] in dup:
            r = _rule(rules, "R11")
            failed.append({"rule": "R11", "name": r["name"], "severity": "fix", "weight": r["weight"],
                           "reason": f"near-duplicate of {dup[a['id']]}, which was reviewed more recently"})
        score = max(0, 100 - sum(f["weight"] for f in failed if f["severity"] == "fix"))
        if any(f["severity"] == "blocker" for f in failed):
            status = "not usable"
        elif score >= rules["ready_threshold"]:
            status = "ready"
        else:
            status = "fix"
        out.append({"id": a["id"], "title": a["title"], "category": a["category"], "owner": a["owner"] or None,
                    "status": status, "score": score, "failed": failed})
    return out
