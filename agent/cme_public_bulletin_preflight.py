#!/usr/bin/env python3
"""Read-only gate for a candidate public CME bulletin, not an analysis runner."""

from __future__ import annotations

import argparse
from datetime import date, datetime, time
import json
from pathlib import Path
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ccvm" / "src" / "ccvm" / "workflow"))
from freshness import trade_date_guard

CT = ZoneInfo("America/Chicago")
CUTOVER = date(2027, 1, 1)
NEW_YEAR = date(2027, 1, 1)
WEEKDAY = re.compile(
    r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),\s+"
    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),\s+(\d{4})\b"
)
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SECTION = re.compile(r"\bPG\s*([0-9]{1,3}[A-Z]?)\s+BULLETIN\b", re.I)


def check_window(expected: date, publication: date, now: datetime) -> dict | None:
    if expected == NEW_YEAR:
        return {"result": "NO_SETTLEMENT", "expected_trade_date": expected.isoformat()}
    if publication <= expected or publication.weekday() >= 5 or publication == NEW_YEAR:
        raise ValueError("publication_date must be a verified business date after the settlement")
    if now.utcoffset() is None:
        raise ValueError("now requires an explicit UTC offset")
    # A 15-minute operator buffer is not a promise of actual CME availability.
    gate = datetime.combine(publication, time(7, 15) if publication >= CUTOVER else time(0, 15), CT)
    if now < gate:
        return {"result": "WAIT_FOR_PUBLICATION", "not_before": gate.isoformat()}
    return None


def identify_header(header: str, expected_section: str) -> date:
    lines = header.splitlines()
    if not any("DAILY INFORMATION BULLETIN" in line.upper() for line in lines):
        raise ValueError("unrecognized CME bulletin heading")
    identities = set()
    for line in lines:
        section = SECTION.search(line)
        if not section:
            continue
        matches = WEEKDAY.findall(line)
        if len(matches) != 1:
            raise ValueError("missing or ambiguous date on the CME section banner")
        month, day, year = matches[0]
        identities.add((section[1].upper(), date(int(year), MONTHS.index(month) + 1, int(day))))
    if len(identities) != 1:
        raise ValueError("missing or conflicting CME section banners")
    section, internal_date = identities.pop()
    if section != expected_section.upper():
        raise ValueError(f"expected section {expected_section}, found {section}")
    return internal_date


def pdf_header(path: Path) -> str:
    if not path.is_file() or path.stat().st_size > 40_000_000:
        raise ValueError("expected a local PDF of at most 40 MB")
    with path.open("rb") as handle:
        if handle.read(5) != b"%PDF-":
            raise ValueError("input is not a PDF")
    return subprocess.run(
        ["pdftotext", "-layout", "-f", "1", "-l", "1", str(path.resolve()), "-"],
        check=True, capture_output=True, text=True, timeout=20,
    ).stdout


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--expected-trade-date", type=date.fromisoformat, required=True)
    p.add_argument("--publication-date", type=date.fromisoformat, required=True,
                   help="independently verified CME publication business date")
    p.add_argument("--section", required=True, help="section observed on CME's public page, without PG")
    p.add_argument("--pdf", type=Path, required=True)
    p.add_argument("--now", type=datetime.fromisoformat, help="testing override, requires UTC offset")
    args = p.parse_args()
    try:
        result = check_window(args.expected_trade_date, args.publication_date, args.now or datetime.now(CT))
        if result is None:
            actual = identify_header(pdf_header(args.pdf), args.section)
            result = trade_date_guard(actual.isoformat(), args.expected_trade_date.isoformat())
            if result is None:
                result = {"result": "HEADER_VERIFIED", "trade_date": actual.isoformat(),
                          "section": args.section.upper(), "parser_acceptance_verified": False}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        result = {"result": "BULLETIN_PREFLIGHT_BLOCKED", "detail": str(exc)}
    print(json.dumps(result))
    return 0 if result["result"] == "HEADER_VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
