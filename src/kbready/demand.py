"""Match tickets to articles and find the demand no ready article answers.

Ticket text is used only inside this module to match and to count terms. It never leaves it:
outputs carry ticket numbers, categories, minutes and single-word terms (letters only).
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

TOKEN = re.compile(r"[a-z]{3,}")


def tokens(text: str, stop: set[str]) -> list[str]:
    out = []
    for t in TOKEN.findall(text.lower()):
        if t in stop:
            continue
        if len(t) > 4 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        out.append(t)
    return out


class Index:
    """TF-IDF over article titles (counted twice) and bodies; cosine similarity for a query."""

    def __init__(self, articles: list[dict], stop: set[str]):
        self.stop = stop
        self.ids = [a["id"] for a in articles]
        self.cat = {a["id"]: a["category"] for a in articles}
        docs = [Counter(tokens(a["title"] + " " + a["title"] + " " + a["body"], stop)) for a in articles]
        df = Counter(t for d in docs for t in d)
        n = len(docs)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = []
        for d in docs:
            v = {t: (1 + math.log(c)) * self.idf[t] for t, c in d.items()}
            norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
            self.vecs.append({t: x / norm for t, x in v.items()})

    def best(self, text: str, category: str | None = None) -> tuple[str | None, float]:
        q = Counter(tokens(text, self.stop))
        v = {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in q.items()}
        norm = math.sqrt(sum(x * x for x in v.values()))
        if not norm:
            return None, 0.0
        best_id, best_sim = None, 0.0
        for aid, vec in zip(self.ids, self.vecs):
            if category is not None and self.cat[aid] != category:
                continue
            sim = sum(x * vec.get(t, 0.0) for t, x in v.items()) / norm
            if sim > best_sim:
                best_id, best_sim = aid, sim
        return best_id, round(best_sim, 4)


def analyse(tickets: list[dict], articles: list[dict], assessed: list[dict], cfg: dict) -> dict:
    stop = set(cfg["stopwords"])
    status = {a["id"]: a["status"] for a in assessed}
    index = Index(articles, stop)
    match = {}
    for t in tickets:
        if t["kb_article"] in status:
            aid, how, sim = t["kb_article"], "linked", None
        else:
            aid, sim = index.best(t["text"], t["category"] if cfg["same_category_only"] else None)
            how = "matched"
            if sim < cfg["min_similarity"]:
                aid, how = None, "none"
        cover = "ready" if aid and status[aid] == "ready" else ("not ready" if aid else "none")
        match[t["number"]] = {"article": aid, "how": how, "similarity": sim, "coverage": cover}

    by_cat = defaultdict(lambda: {"tickets": 0, "minutes": 0.0, "ready": 0, "not ready": 0, "none": 0})
    for t in tickets:
        c = by_cat[t["category"]]
        c["tickets"] += 1
        c["minutes"] += t["minutes"]
        c[match[t["number"]]["coverage"]] += 1
    categories = []
    for name in sorted(by_cat):
        c = by_cat[name]
        categories.append({
            "category": name, "tickets": c["tickets"], "handle_hours": round(c["minutes"] / 60, 1),
            "covered_ready_pct": round(c["ready"] * 100 / c["tickets"], 1),
            "covered_not_ready_pct": round(c["not ready"] * 100 / c["tickets"], 1),
            "uncovered_pct": round(c["none"] * 100 / c["tickets"], 1),
        })

    # Gaps: uncovered tickets, grouped within their category by the category's most frequent term they contain.
    uncovered = defaultdict(list)
    for t in tickets:
        if match[t["number"]]["coverage"] == "none":
            uncovered[t["category"]].append(t)
    gaps = []
    for cat, ts in uncovered.items():
        freq = Counter(x for t in ts for x in set(tokens(t["text"], stop)))
        clusters = defaultdict(list)
        for t in ts:
            toks = set(tokens(t["text"], stop))
            key = max(toks, key=lambda x: (freq[x], x)) if toks else "(no terms)"
            clusters[key].append(t)
        # Merge a smaller cluster into a larger one whose leading terms include its key.
        order = sorted(clusters, key=lambda k: (-len(clusters[k]), k))
        for small in reversed(order):
            for big in order:
                if big == small or big not in clusters or small not in clusters:
                    continue
                if len(clusters[big]) < len(clusters[small]):
                    continue
                lead_big = [w for w, _ in Counter(x for t in clusters[big] for x in tokens(t["text"], stop)).most_common(5)]
                lead_small = [w for w, _ in Counter(x for t in clusters[small] for x in tokens(t["text"], stop)).most_common(5)]
                if small in lead_big or big in lead_small:
                    clusters[big].extend(clusters.pop(small))
                    break
        for key, members in clusters.items():
            terms = Counter(x for t in members for x in tokens(t["text"], stop))
            ordered = [key] + [w for w, _ in terms.most_common() if w != key]
            gaps.append({
                "category": cat,
                "terms": ordered[: cfg["gap_terms"]],
                "tickets": len(members),
                "handle_hours": round(sum(t["minutes"] for t in members) / 60, 1),
                "example_tickets": sorted(t["number"] for t in members)[: cfg["gap_examples"]],
                "_numbers": sorted(t["number"] for t in members),
            })
    gaps.sort(key=lambda g: (-g["handle_hours"], g["category"]))
    gaps = gaps[: cfg["top_gaps"]]

    # Fix first: articles not ready, ranked by the demand they would answer.
    demand = defaultdict(lambda: [0, 0.0])
    for t in tickets:
        aid = match[t["number"]]["article"]
        if aid:
            demand[aid][0] += 1
            demand[aid][1] += t["minutes"]
    fix_first = []
    for a in assessed:
        if a["status"] != "ready" and a["id"] in demand:
            fix_first.append({"id": a["id"], "title": a["title"], "status": a["status"],
                              "tickets": demand[a["id"]][0], "handle_hours": round(demand[a["id"]][1] / 60, 1),
                              "rules": [f["rule"] for f in a["failed"]]})
    fix_first.sort(key=lambda f: (-f["handle_hours"], f["id"]))

    article_demand = {aid: {"tickets": d[0], "handle_hours": round(d[1] / 60, 1)} for aid, d in demand.items()}
    total = len(tickets)
    counts = Counter(m["coverage"] for m in match.values())
    return {
        "tickets": total,
        "handle_hours": round(sum(t["minutes"] for t in tickets) / 60, 1),
        "linked_to_article": sum(m["how"] == "linked" for m in match.values()),
        "coverage_pct": {k: round(counts.get(k, 0) * 100 / total, 1) if total else 0.0 for k in ("ready", "not ready", "none")},
        "categories": categories,
        "gaps": gaps,
        "fix_first": fix_first[: cfg["fix_first"]],
        "article_demand": article_demand,
        "_match": match,
    }
