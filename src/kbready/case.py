"""Business case for a knowledge agent, built only from measured demand and labelled assumptions.

Three scopes, each with a low, base and high deflection rate:
- as_is:        tickets answered by articles that are ready today;
- after_fixes:  plus tickets answered by the fix-first articles, once fixed;
- after_gaps:   plus the uncovered tickets in the top gaps, once an article is written for each.
Measured inputs (ticket counts and handle time, annualised from the period in the tickets file)
are kept apart from assumptions (every value in config/business_case.json).
"""
from __future__ import annotations

from datetime import date


def months_covered(tickets: list[dict]) -> float:
    days = [date.fromisoformat(t["opened"]) for t in tickets if t.get("opened")]
    if not days:
        return 0.0
    span = (max(days) - min(days)).days + 1
    return round(span / (365 / 12), 2)


def build(tickets: list[dict], dem: dict, assessed: list[dict], cfg: dict) -> dict:
    months = months_covered(tickets)
    if months <= 0:
        return {"status": "not computed", "reason": "the tickets file has no dates"}
    annual = 12 / months
    match = dem["_match"]
    fix_ids = {f["id"] for f in dem["fix_first"]}
    gap_tickets = {n for g in dem["gaps"] for n in g.get("_numbers", [])}

    minutes = {t["number"]: t["minutes"] for t in tickets}
    scope_sets = {"as_is": set(), "after_fixes": set(), "after_gaps": set()}
    for t in tickets:
        m = match[t["number"]]
        ready = m["coverage"] == "ready"
        fixed = m["article"] in fix_ids
        if ready:
            scope_sets["as_is"].add(t["number"])
        if ready or fixed:
            scope_sets["after_fixes"].add(t["number"])
        if ready or fixed or t["number"] in gap_tickets:
            scope_sets["after_gaps"].add(t["number"])

    ready_articles = sum(a["status"] == "ready" for a in assessed)
    articles_in_scope = {"as_is": ready_articles,
                         "after_fixes": ready_articles + len(fix_ids),
                         "after_gaps": ready_articles + len(fix_ids) + len(dem["gaps"])}
    content_hours = {"as_is": 0.0,
                     "after_fixes": len(fix_ids) * cfg["hours_to_fix_article"],
                     "after_gaps": len(fix_ids) * cfg["hours_to_fix_article"] + len(dem["gaps"]) * cfg["hours_to_write_article"]}
    rate = cfg["loaded_cost_per_agent_hour"]
    scopes = {}
    for scope, numbers in scope_sets.items():
        tickets_year = len(numbers) * annual
        hours_year = sum(minutes[n] for n in numbers) / 60 * annual
        one_off = cfg["build_cost"] + content_hours[scope] * rate
        maintenance = articles_in_scope[scope] * cfg["maintenance_hours_per_article_per_year"] * rate
        rows = {}
        for level, d in cfg["deflection_rate"].items():
            deflected = tickets_year * d
            benefit = hours_year * d * rate
            run = deflected * cfg["conversations_per_deflected_ticket"] * cfg["agent_cost_per_conversation"]
            net_year = benefit - run - maintenance - one_off
            monthly = (benefit - run - maintenance) / 12
            rows[level] = {
                "deflection_rate_pct": round(d * 100, 1),
                "tickets_deflected_per_year": round(deflected),
                "hours_saved_per_year": round(hours_year * d),
                "benefit_per_year": round(benefit),
                "agent_run_cost_per_year": round(run),
                "net_first_year": round(net_year),
                "payback_months": round(one_off / monthly, 1) if monthly > 0 else None,
            }
        scopes[scope] = {
            "tickets_in_scope_per_year": round(tickets_year),
            "handle_hours_in_scope_per_year": round(hours_year),
            "articles_in_scope": articles_in_scope[scope],
            "content_hours_one_off": content_hours[scope],
            "one_off_cost": round(one_off),
            "maintenance_cost_per_year": round(maintenance),
            "scenarios": rows,
        }
    return {
        "status": "estimate",
        "label": "ESTIMATE from measured ticket demand and the assumptions below; nothing here is a measured saving.",
        "currency": cfg["currency"],
        "measured": {"tickets_in_file": len(tickets), "months_covered": months},
        "assumptions": {k: v for k, v in cfg.items() if k not in ("version", "note", "deflection_rate_meaning")},
        "deflection_rate_meaning": cfg.get("deflection_rate_meaning", ""),
        "scopes": scopes,
    }
