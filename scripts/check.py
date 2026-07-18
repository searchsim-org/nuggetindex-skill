#!/usr/bin/env python3
"""Repo self-check: SKILL.md frontmatter is well-formed and the ledger example's
content-hash id matches the recipe documented in ledger-format.md.

Stdlib only. Run: python3 scripts/check.py
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "nuggetindex" / "SKILL.md"
LEDGER = ROOT / "skills" / "nuggetindex" / "references" / "ledger-format.md"


def _nugget_id(fact: dict, validity: dict) -> str:
    # Recipe from ledger-format.md: SHA-256 over
    # "{subject}|{predicate}|{object}|{validity.start}|{scope}", first 16 hex chars.
    content = (
        f"{fact['subject']}|{fact['predicate']}|{fact['object']}|"
        f"{validity['start']}|{validity['scope']}"
    )
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


def check_frontmatter() -> None:
    text = SKILL.read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert m, "SKILL.md must open with a YAML frontmatter block"
    fm = m.group(1)
    name = re.search(r"^name:\s*(.+)$", fm, re.MULTILINE)
    desc = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)
    assert name and name.group(1).strip() == "nuggetindex", "name: must be 'nuggetindex'"
    assert desc and len(desc.group(1).strip()) > 0, "description: must be non-empty"


def check_ledger_hash() -> None:
    block = re.search(r"```json\n(.*?)\n```", LEDGER.read_text(), re.DOTALL)
    assert block, "ledger-format.md must contain a ```json example record"
    rec = json.loads(block.group(1))
    got = _nugget_id(rec["fact"], rec["validity"])
    assert got == rec["id"], f"ledger id mismatch: doc says {rec['id']!r}, recipe gives {got!r}"


if __name__ == "__main__":
    try:
        check_frontmatter()
        check_ledger_hash()
    except AssertionError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        sys.exit(1)
    print("ok")
