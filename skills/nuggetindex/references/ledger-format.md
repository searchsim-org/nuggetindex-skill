# Ledger format: `nuggets.jsonl`

One nugget per line. This is the exact JSON serialization of the pip package's `Nugget`
Pydantic model — a hand-maintained ledger imports into a real nuggetindex store unchanged.

## Record schema

(Illustrative record — always compute the real `id` with the recipe in the table below.)

```json
{
  "id": "f0e5a2b4c8d11a37",
  "kind": "semantic_fact",
  "fact": {
    "subject": "Apple",
    "predicate": "chiefExecutiveOfficer",
    "object": "Tim Cook",
    "text": "Tim Cook became Apple CEO in August 2014.",
    "subject_type": "ORG",
    "object_type": "PERSON"
  },
  "validity": {
    "start": "2014-08-24T00:00:00+00:00",
    "end": null,
    "scope": "global",
    "source_type": "document",
    "validity_known": true
  },
  "epistemic": {
    "status": "active",
    "rank": "normal",
    "confidence": 0.95
  },
  "provenance": [
    {
      "source_id": "press_release_2014.md",
      "evidence_span": "Tim Cook became Apple CEO in August 2014.",
      "char_start": 0,
      "char_end": 41,
      "created_at": "2026-07-18T10:30:00+00:00"
    }
  ],
  "parent_id": null,
  "extraction_confidence": 0.95,
  "created_at": "2026-07-18T10:30:00+00:00",
  "updated_at": "2026-07-18T10:30:00+00:00"
}
```

## Field rules

| Field | Values / constraints |
|---|---|
| `id` | first 16 hex chars of SHA-256 over `"{subject}|{predicate}|{object}|{validity.start ISO-8601}|{scope}"` (UTF-8). Compute it exactly — this is what makes re-ingestion idempotent and the ledger package-compatible. `python3 -c 'import hashlib,sys; print(hashlib.sha256(sys.argv[1].encode()).hexdigest()[:16])' 'Apple\|chiefExecutiveOfficer\|Tim Cook\|2014-08-24T00:00:00+00:00\|global'` |
| `kind` | `semantic_fact` \| `episodic_event` \| `instruction` \| `user_preference` |
| `fact.subject_type`, `fact.object_type` | NER label from extraction.md, or `null` |
| `validity.start` / `end` | ISO-8601, timezone-aware; `end` is `null` (open) or strictly after `start`; interval is `[start, end)` |
| `validity.scope` | `global` \| `user` \| `group` |
| `validity.source_type` | `document` (normal), or the origin of the interval |
| `validity.known` → `validity_known` | `false` when the interval is just a source-date fallback |
| `epistemic.status` | `active` \| `deprecated` \| `contested` |
| `epistemic.rank` | `preferred` \| `normal` \| `deprecated` (set `preferred` on conflict winners chosen by the user) |
| `provenance` | ≥1 record; same fact from a new source ⇒ append a provenance record to the existing line, don't add a new line |
| `extraction_confidence`, `epistemic.confidence` | 0.0–1.0 |
| timestamps | ISO-8601 UTC |

## Maintaining the ledger

- **Append protocol**: extract → canonicalize → infer validity → compute `id` → if `id`
  already present, merge provenance and bump `updated_at`; else run conflict detection
  (conflict-rules.md) against all same-key lines, rewrite any lines whose status or
  validity changed, then append.
- **Updates rewrite the line in place** (status change, end-tightening, provenance merge);
  `updated_at` records when.
- **Never delete** a deprecated nugget — it is the historical answer for point-in-time
  queries.
- **Querying the ledger at time t**: keep facts whose validity contains `t` and status is
  `active` or `contested`; present contested ones as disputes.

## Escalating to the package

```python
import json
from nuggetindex import Nugget, NuggetStore

store = NuggetStore(db_path="index.db")
with open("nuggets.jsonl") as f:
    for line in f:
        store.add(Nugget.model_validate_json(line))
```

Validate a hand-built ledger any time with `Nugget.model_validate_json` — it enforces every
constraint above.
