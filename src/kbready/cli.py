"""kbready command line: sample, check, run."""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import case, data, demand, report, rules, sample


def cmd_sample(args) -> int:
    sample.write(args.out, seed=args.seed)
    print(f"Wrote {len(sample.ARTICLES)} articles and {len(sample.tickets(args.seed))} tickets to {args.out}")
    return 0


def _articles(args, cfg):
    arts = data.load_articles(args.articles)
    if not arts:
        print(f"No articles found in {args.articles}")
        return None
    return arts


def cmd_check(args) -> int:
    cfg = data.load_config(args.config)
    arts = _articles(args, cfg)
    if arts is None:
        return 1
    assessed = rules.assess(arts, cfg["rules"], date.fromisoformat(args.as_of))
    for a in assessed:
        print(f"{a['id']}: {a['status']} ({a['score']}) {a['title']}")
        for f in a["failed"]:
            print(f"  {f['rule']} {f['name']}: {f['reason']}")
    ready = sum(a["status"] == "ready" for a in assessed)
    print(f"\n{ready} of {len(assessed)} articles ready.")
    return 0


def cmd_run(args) -> int:
    cfg = data.load_config(args.config)
    arts = _articles(args, cfg)
    if arts is None:
        return 1
    try:
        tickets = data.load_tickets(args.tickets)
    except (OSError, data.InputError) as exc:
        print(f"Cannot read tickets: {exc}")
        return 1
    assessed = rules.assess(arts, cfg["rules"], date.fromisoformat(args.as_of))
    dem = demand.analyse(tickets, arts, assessed, cfg["demand"])
    months = case.months_covered(tickets)
    bc = case.build(tickets, dem, assessed, cfg["case"])
    f = report.facts(args.as_of, assessed, dem, months, bc, cfg["rules"], sample=args.sample)
    report.write_all(f, dem["_match"], tickets, args.out)
    kb = f["knowledge_base"]
    print(f"{kb['ready']} of {kb['total']} articles ready; {f['demand']['coverage_pct']['ready']}% of tickets have a ready "
          f"article. Reports in {args.out}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="kbready", description=__doc__)
    ap.add_argument("--config", default=str(data.CONFIG), help="configuration folder")
    sp = ap.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("sample", help="write the synthetic Harbour Shared Services knowledge base and tickets")
    s.add_argument("--out", default="data/sample")
    s.add_argument("--seed", type=int, default=2026)
    s.set_defaults(fn=cmd_sample)

    c = sp.add_parser("check", help="score articles only (no tickets needed)")
    c.add_argument("--articles", default="data/sample/kb", help="folder of Markdown articles, or a CSV export with a body column")
    c.add_argument("--as-of", default=date.today().isoformat())
    c.set_defaults(fn=cmd_check)

    r = sp.add_parser("run", help="score articles, match tickets, find gaps, build the business case")
    r.add_argument("--articles", default="data/sample/kb")
    r.add_argument("--tickets", default="data/sample/tickets.csv")
    r.add_argument("--as-of", default=date.today().isoformat())
    r.add_argument("--out", default="reports/latest")
    r.add_argument("--sample", action="store_true", help="label the outputs as sample data")
    r.set_defaults(fn=cmd_run)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
