"""Load knowledge articles (Markdown folder or CSV export) and tickets (CSV export)."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"


def load_json(path: Path | str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_config(config_dir: Path | str = CONFIG) -> dict:
    d = Path(config_dir)
    return {
        "rules": load_json(d / "rules.json"),
        "demand": load_json(d / "demand.json"),
        "case": load_json(d / "business_case.json"),
    }


# ----------------------------------------------------------------------------- front matter

def _scalar(value: str):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    if value.startswith("[") and value.endswith("]"):
        return [_scalar(v) for v in value[1:-1].split(",") if v.strip()]
    if value.startswith("{") and value.endswith("}"):
        out = {}
        for part in value[1:-1].split(","):
            if ":" in part:
                k, v = part.split(":", 1)
                out[k.strip()] = _scalar(v)
        return out
    return value


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Flat YAML-style front matter between '---' lines. Nested blocks are skipped, inline maps kept."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[3:end].splitlines():
        if not line.strip() or line.startswith((" ", "\t", "-")):
            continue
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = _scalar(value) if value.strip() else ""
    return meta, text[end + 4:].lstrip("\n")


def _first_date(*values) -> str:
    for v in values:
        if isinstance(v, dict):
            v = v.get("date", "")
        m = re.search(r"\d{4}-\d{2}-\d{2}", str(v or ""))
        if m:
            return m.group(0)
    return ""


def _article(meta: dict, body: str, fallback_id: str, fallback_title: str, file: str) -> dict:
    title = str(meta.get("title") or "").strip()
    if not title:
        m = re.search(r"^#\s+(.+)$", body, re.M)
        title = m.group(1).strip() if m else fallback_title
    return {
        "id": str(meta.get("article_id") or meta.get("id") or fallback_id),
        "title": title,
        "body": body,
        "category": str(meta.get("category") or meta.get("type") or ""),
        "kind": str(meta.get("kind") or meta.get("type") or ""),
        "owner": str(meta.get("owner") or "").strip(),
        "status": str(meta.get("status") or "published").strip().lower(),
        "reviewed": _first_date(meta.get("last_reviewed"), meta.get("verified"), meta.get("updated")),
        "file": file,
    }


def load_articles(path: Path | str) -> list[dict]:
    """A folder of .md files (recursively, front matter optional) or a CSV with a body column."""
    path = Path(path)
    if path.is_file() and path.suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8") as fh:
            return [_article(row, row.get("body", ""), f"ROW-{i:04d}", f"Untitled {i}", path.name)
                    for i, row in enumerate(csv.DictReader(fh), 1)]
    out = []
    for i, md in enumerate(sorted(path.rglob("*.md")), 1):
        if md.name.lower() in {"readme.md", "index.md"}:
            continue
        meta, body = parse_front_matter(md.read_text(encoding="utf-8", errors="replace"))
        out.append(_article(meta, body, md.stem.split(" ")[0] or f"DOC-{i:04d}", md.stem, str(md.relative_to(path))))
    return out


TICKET_FIELDS = ("number", "opened", "category", "short_description", "handle_minutes")


class InputError(ValueError):
    pass


def load_tickets(path: Path | str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = set(TICKET_FIELDS) - set(reader.fieldnames or [])
        if missing:
            raise InputError(f"tickets file is missing column(s): {', '.join(sorted(missing))}")
        rows = []
        for row in reader:
            try:
                minutes = float(row["handle_minutes"] or 0)
            except ValueError as exc:
                raise InputError(f"ticket {row.get('number')}: handle_minutes is not a number") from exc
            rows.append({
                "number": row["number"], "opened": row["opened"][:10], "category": row["category"],
                "text": row["short_description"], "minutes": minutes,
                "kb_article": (row.get("kb_article") or "").strip(),
                "channel": row.get("channel", ""),
            })
    return rows
