# Fact extraction and temporal inference

The same procedure the nuggetindex package runs via its LLM extractor — you execute it
directly. Be literal: do not invent facts, do not paraphrase away the original wording,
omit facts you are not confident about.

## 1. Extract triples

Each fact is `(subject, predicate, object)` plus the exact evidence span from the source.

### Predicate normalization (strict)

Normalize every predicate to a canonical camelCase English form, even if the source text is
in another language. Never emit a natural-language phrase or a source-language word as the
predicate. Prefer these canonical predicates when the fact matches:

| Canonical             | Example text form (any language)                         |
|-----------------------|----------------------------------------------------------|
| chiefExecutiveOfficer | "is CEO of", "é o CEO de", "adalah CEO"                  |
| founder               | "founded", "is a founder of", "co-founded"               |
| foundedIn             | "was founded in <year>", "established in <year>"         |
| headquarteredIn       | "is headquartered in", "HQ is in", "ma siedzibę w"       |
| employer              | "works at", "employed by", "joined <company>"            |
| educatedAt            | "studied at", "graduated from", "alumnus of"             |
| dateOfBirth           | "born on", "né le"                                       |
| dateOfDeath           | "died on", "mort le"                                     |
| parentCompany         | "owned by", "subsidiary of", "parent company"            |
| subsidiary            | "owns", "acquired <X>"                                   |
| succeededBy           | "succeeded by", "was replaced by"                        |
| precededBy            | "succeeded", "replaced", "took over from"                |
| renamedTo             | "rebranded as", "renamed to", "now known as"             |

When none matches, emit a concise camelCase name (`announced`, `acquired`, `mergedWith`).
Short verbs; never multi-word phrases.

### Entity types

Annotate each subject and object with exactly one label:
`PERSON` `ORG` `GPE` (country/region/city) `LOC` `PRODUCT` `EVENT` `WORK_OF_ART` `DATE`
`QUANTITY` `OTHER`. If uncertain, use `OTHER` rather than guessing. A year like `2000` is
`DATE`. A company is `ORG` even if its name matches a place. A title is `WORK_OF_ART` even
if it contains a person's name.

### One fact per (subject, object) pair

"Apple, Google and Mozilla cooperate on X" ⇒ three separate facts, not one fact with a
compound subject. Same rule for compound objects.

## 2. Canonicalize entities

Resolve surface forms to one canonical name per entity ("Apple Inc." / "Apple" → one form,
used consistently). When a rename is known or asserted in the text (Twitter → X), record it
as its own `renamedTo` fact and index new facts under the current canonical name.

## 3. Infer validity intervals

Given the evidence text and the document's date (`source_date`), produce `[start, end)`.
Apply the first matching rule (precedence order):

| Cue in evidence text                              | Interval                        | Confidence |
|---------------------------------------------------|---------------------------------|------------|
| "from A to B" / "YYYY–YYYY"                       | `[A, B)`                        | 1.0 |
| "until <date>"                                    | `[source_date, date)`           | 1.0 |
| "since / starting / from <date>"                  | `[date, null)`                  | 1.0 |
| "became / resumed / retook / took over ... in <date>" | `[date, null)`              | 1.0 |
| generic "in <year>"                               | `[year, null)`                  | 1.0 |
| bare year, no trigger phrase                      | `[source_date, null)`, `validity_known: false` | 0.75 |
| no temporal cue at all                            | `[source_date, null)`, `validity_known: false` | 1.0 |

Multiply the ambiguity confidence (0.75) into the fact's overall confidence. All datetimes
timezone-aware UTC; `end` strictly after `start`; `end = null` means open-ended.

## 4. Confidence

Rate extraction confidence in [0, 1]: how directly the evidence span asserts the triple.
Hedged or inferred claims ("reportedly", "is expected to") get lower confidence; drop
anything you would not defend from the span alone.
