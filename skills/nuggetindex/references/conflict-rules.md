# Conflict detection and lifecycle rules

The package's Algorithm 2, executed by you. Run this whenever a new fact meets existing
facts (in-context audit across passages, or on every ledger append).

## Keys and cardinality

- **Conflict key**: `(subject, predicate, scope)`. Facts with different keys never conflict.
  (`scope` is `global` unless you are tracking user- or group-specific facts.)
- **Cardinality** decides whether same-key facts with different objects can coexist:
  - `functional` — one value at a time. Different objects + overlapping validity = conflict.
  - `multi_valued` — values coexist (board members, founders, subsidiaries). Never conflicts.
  - `event_log` — a stream of events (`announced`, `said`, `published`). Never conflicts.
  - **Unknown predicates default to `multi_valued`** (conservative; avoids over-flagging).

Functional predicates (default schema): `chiefExecutiveOfficer`, `chairperson`, `president`,
`chiefTechnologyOfficer`, `chiefFinancialOfficer`, `chiefOperatingOfficer`, `dateOfBirth`,
`dateOfDeath`, `placeOfBirth`, `placeOfDeath`, `nationality`, `gender`, `headquarteredIn`,
`foundedIn`, `corporateName`, `renamedTo`, `formerlyKnownAs`, `parentCompany`, `employer`,
`employeeCount`, `revenue`, `ticker`, `locatedIn`, `country`, `capital`, `population`,
`currency`, `startDate`, `endDate`, `eventLocation`.
Multi-valued: `founder`, `occupation`, `educatedAt`, `industry`, `subsidiary`,
`officialLanguage`, `participant`, `organizer`.

Interval overlap: `[a_start, a_end)` overlaps `[b_start, b_end)` unless one ends at or
before the other starts (`null` end = extends forever).

## The algorithm (incoming fact vs. existing same-key facts)

1. **New key** → incoming stays `active`. Done.
2. **Multi-valued or event-log predicate** → coexist, all `active`. Done.
3. **Functional but no validity overlap** → succession (CEO in 2010 vs. CEO in 2020), both
   `active`. Done.
4. **Functional + overlap + different objects** — a real collision. Compare evidence
   (number of independent provenance sources per side):
   - **Asymmetric** (≥2 sources on one side, <2 on the other, and the better-evidenced fact
     is also the newer one): the winner stays `active`; the loser becomes `deprecated`, and
     if the loser is the older fact, tighten its `end` to the winner's `start` so
     point-in-time queries still return the right historical answer.
   - **Symmetric** (1-vs-1 or otherwise balanced): mark **both** `contested`. As the
     resident judge, you may adjudicate a 1-vs-1 contest only when one side is clearly
     wrong (typo, superseded rename, evidence span doesn't support the claim); otherwise
     the verdict is *genuinely contested* — leave both `contested` and report to the user.

## Lifecycle semantics

| Status | Meaning | Retrievable at time t? |
|---|---|---|
| `active` | current, canonical | yes, if validity contains t |
| `contested` | sources disagree, unresolved | yes — **flagged as disputed** |
| `deprecated` | obsolete or lost a conflict | no |

When presenting contested facts, always show both sides with provenance and intervals:

```
Apple · chiefExecutiveOfficer — CONTESTED
  claim A: "Tim Cook"    [2014-08-24 → open)   source: doc_31
  claim B: "John Sculley" [2013-01-01 → open)  source: doc_87
```

Human resolution: the user picks a winner → winner becomes `active` (rank `preferred`),
loser `deprecated` with `end` tightened to the winner's `start`.

## Audit verdicts (Rung 1)

Per passage, relative to query time `t`:

- **stale** — the passage's fact was true once but its validity ended before `t`, or it has
  been superseded by a newer functional value.
- **contested** — the passage disagrees with another passage on a functional key with
  overlapping validity.
- **consistent** — neither of the above.

Summarize like the package does: `"2 stale passages, 1 cross-source conflict"` — then the
per-passage detail with evidence spans.
