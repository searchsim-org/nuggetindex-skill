# The `nuggetindex` package: CLI and API reference

Escalation target for corpora beyond the in-context/ledger rungs. PyPI: `nuggetindex`
(Python 3.11+). Source: https://github.com/searchsim-org/nuggetindex

## Install

```bash
pip install nuggetindex                 # core: rule-based extraction, BM25, SQLite
pip install "nuggetindex[openai]"       # or [anthropic] [google] — LLM extraction
pip install "nuggetindex[dense]"        # FAISS + sentence-transformers hybrid retrieval
pip install "nuggetindex[serve]"        # FastAPI HTTP sidecar
pip install "nuggetindex[langchain]"    # or [llamaindex] [haystack]
pip install "nuggetindex[all]"
```

API keys via env: `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY`; Ollama needs
none (defaults to `http://localhost:11434`). Rule-based extraction needs no key at all.
If LLM extraction is requested but no key/provider is reachable, stop and tell the user —
never substitute fabricated output.

## CLI surface

| Command | Use |
|---|---|
| `nuggetindex audit passages.jsonl --query "..." --time 2024-06-01` | Zero-index audit of retriever output (no DB) |
| `nuggetindex estimate-cost corpus.jsonl --provider openai --model gpt-4o-mini` | Project LLM cost before ingesting |
| `nuggetindex schema discover ./corpus --out schema.yaml` | Auto-propose domain predicates + cardinality |
| `nuggetindex build ./corpus --db index.db [--model gpt-4o-mini]` | Ingest `.txt`/`.md` corpus into a new store |
| `nuggetindex ingest --db index.db --doc new.txt [--folder dir]` | Append-only incremental ingest |
| `nuggetindex query "CEO Apple" --db index.db --time 2010-06-01 [--top-k 10] [--view active\|active_contested\|all]` | Point-in-time hybrid retrieval |
| `nuggetindex inspect --db index.db` | Store stats: counts by status, contested keys |
| `nuggetindex resolve --store index.db` | Human-in-the-loop contested-key adjudication |
| `nuggetindex doctor --index index.db --mode fast\|deep` | Health scorecard: drift, conflict surface, renames |
| `nuggetindex chain "Twitter Inc." --db index.db --kind rename\|succession\|join` | Walk temporal provenance chains |
| `nuggetindex diff --a old.db --b new.db` | Compare snapshots: added / deprecated / resolved |
| `nuggetindex review ~/.nuggetindex/deferred.jsonl` | Approve low-confidence deferred extractions |
| `nuggetindex judge-replay ~/.nuggetindex/judge_log.jsonl` | Summarize LLM-judge decisions |
| `nuggetindex eval <dataset> --db index.db --baseline hybrid_passage` | Benchmark vs. a baseline retriever |
| `nuggetindex serve --db index.db --port 8080` | FastAPI sidecar: `/v1/query` `/v1/ingest` `/v1/doctor` `/v1/stats` |
| `nuggetindex auto --corpus-url ... --corpus-name ... --db out.db` | One-call: discovery → seeds → ingest → sidecar config |

Global flags: `--log-level`, `--no-color`, `--config config.yaml`.

## Recommended build workflow

```bash
nuggetindex estimate-cost corpus.jsonl --provider openai --model gpt-4o-mini   # 1. cost check
nuggetindex schema discover ./corpus --out schema.yaml                          # 2. domain predicates (review the YAML)
nuggetindex build ./corpus --db index.db --model gpt-4o-mini                    # 3. ingest
nuggetindex inspect --db index.db                                               # 4. sanity check
nuggetindex resolve --store index.db                                            # 5. user adjudicates contested keys
nuggetindex doctor --index index.db --mode fast                                 # 6. scorecard
nuggetindex query "..." --db index.db --time 2024-06-01                         # 7. use it
```

## Python API

```python
from datetime import UTC, datetime
from nuggetindex import NuggetStore, Sidecar, audit

# Zero-index audit
report = await audit(query="Who is Apple CEO?", passages=passages,
                     query_time=datetime(2024, 6, 1, tzinfo=UTC))
print(report.summary())        # "2 stale passages, 1 cross-source conflict"
report.to_markdown()

# Store
store = NuggetStore(db_path="index.db")
await store.aingest(doc)                                   # sync: store.ingest(doc)
results = await store.aretrieve("CEO Apple",
                                query_time=datetime(2024, 6, 1, tzinfo=UTC), top_k=10)
await store.amark_preferred(nugget_id, set_active=True)    # resolve a contest

# Sidecar (wrap any RAG stack)
sidecar = Sidecar(store=store, mode="offline-curated")     # or "just-in-time"
response = await sidecar.ahandle("CEO Apple", query_time=..., top_k=10)
prompt = f"{response.context_block}\n\nUser: ..."          # inject governed facts

# Framework integration (also: llamaindex, haystack)
from nuggetindex.integrations.langchain import GovernancePostProcessor
chain = retriever | GovernancePostProcessor() | prompt_template | llm
```

Sync wrappers exist for every `a*` method (`store.ingest`, `store.retrieve`, …) but cannot
be called from inside a running event loop.

## Custom predicate schema

```yaml
version: 1
predicates:
  chiefExecutiveOfficer:
    functional: true            # single-valued → conflicts detected
    aliases: [ceo, "chief executive officer"]
  founder:
    functional: false           # multi-valued → coexist
  announced:
    cardinality: event_log      # event stream → never conflicts
```

Load with `RelationSchema.from_yaml("schema.yaml")` or pass to `build` via config. Unknown
predicates default to multi-valued.

## Importing a hand-built ledger

See [ledger-format.md](ledger-format.md) — the ledger is the package's own `Nugget` JSON,
so `Nugget.model_validate_json(line)` + `store.add(...)` is the whole migration.
