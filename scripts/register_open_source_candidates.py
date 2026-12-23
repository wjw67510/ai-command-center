#!/usr/bin/env python3
"""Persist metadata-only open-source discoveries in an isolated review registry."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "open-source-radar-report" / "candidates.json"
DEFAULT_OUTPUT = ROOT / "config" / "isolated_open_source_candidates.json"


def utc_day() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def merge_candidates(discovery: dict, existing: dict | None = None, today: str | None = None) -> dict:
    """Merge discoveries without changing human review or integration decisions."""
    today = today or utc_day()
    existing = existing or {}
    registry = {
        "schema_version": 1,
        "policy": (
            "Metadata-only candidate registry. Registration is not approval, installation, "
            "execution, or integration. Unknown licenses and paid dependencies remain blocked."
        ),
        "candidates": {},
    }
    for item in existing.get("candidates", []):
        name = item.get("name")
        if name:
            registry["candidates"][name] = dict(item)

    for item in discovery.get("projects", []):
        name = item.get("name")
        if not name:
            continue
        previous = registry["candidates"].get(name, {})
        license_id = item.get("license") or "UNCONFIRMED"
        merged = dict(previous)
        merged.update({
            "name": name,
            "url": item.get("url"),
            "description": item.get("description", ""),
            "language": item.get("language"),
            "stars": item.get("stars", 0),
            "forks": item.get("forks", 0),
            "license": license_id,
            "pushed_at": item.get("pushed_at"),
            "score": item.get("score", 0),
            "categories": sorted(set(item.get("categories", []))),
            "capability_gaps": sorted(set(item.get("capability_gaps", []))),
            "first_seen": previous.get("first_seen", today),
            "last_seen": today,
            "source": "GitHub public repository search API",
        })
        merged.setdefault("review_status", "candidate")
        merged.setdefault("integration_status", "not_integrated")
        merged.setdefault("execution_status", "not_run")
        merged.setdefault(
            "license_status",
            "identified" if license_id not in ("UNCONFIRMED", "NOASSERTION") else "unknown",
        )
        registry["candidates"][name] = merged

    # Keep the registry bounded while preserving all non-default human decisions.
    candidates = list(registry["candidates"].values())
    candidates.sort(
        key=lambda x: (
            x.get("review_status") not in ("candidate", "rejected"),
            x.get("last_seen", x.get("first_seen", "")),
            x.get("score", 0),
        ),
        reverse=True,
    )
    registry["candidates"] = candidates[:500]
    registry["candidate_count"] = len(registry["candidates"])
    return registry


def main() -> int:
    source = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    target = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUTPUT
    if not source.is_file():
        print(f"Discovery input not found: {source}", file=sys.stderr)
        return 2
    try:
        discovery = json.loads(source.read_text(encoding="utf-8"))
        if not isinstance(discovery, dict) or not isinstance(discovery.get("projects"), list):
            raise ValueError("discovery payload must contain a projects list")
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Invalid discovery payload: {exc}", file=sys.stderr)
        return 2

    existing = {}
    if target.is_file():
        try:
            existing = json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"Existing candidate registry is invalid JSON: {exc}", file=sys.stderr)
            return 2
    result = merge_candidates(discovery, existing)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Registered {len(discovery['projects'])} discoveries; registry now has {result['candidate_count']} candidates.")
    print("No candidate code was cloned, installed, executed, or integrated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
