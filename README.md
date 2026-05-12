# Syllog

**Neurosymbolic system-log verifier.** Small Language Models extract structured
facts from unstructured logs; an embedded Datalog database then *formally
proves* multi-hop attack paths — no statistical hallucination at the
conclusions layer.

> Status: **early PoC**, scaffolding and symbolic core complete; LLM bridge,
> CLI, and dataset fetchers landing next. See [`PROJECT_STATE.md`](PROJECT_STATE.md)
> for the live milestone tracker and [`spec.md`](spec.md) for the full design.

## Architecture

```
                +-------------------------+
raw log lines ->|  Ollama  (qwen2.5-coder)|
                |   + instructor + pydantic|
                +-----------+-------------+
                            | typed events
                            v
                +-------------------------+
                |  CozoDB (embedded)      |
                |  Datalog rules:         |
                |    - reachable / hop    |
                |    - strict-user variant|
                +-----------+-------------+
                            | proven paths
                            v
                       Rich terminal output
```

The LLM only proposes structured tuples (constrained to a `pydantic` schema by
`instructor`). All claims about attack paths come from running a recursive
Datalog query against those tuples in CozoDB — i.e. they are mathematically
verified, not generated.

## Prerequisites

- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (package manager)
- [Ollama](https://ollama.com/) running locally with `qwen2.5-coder:7b` pulled
- (Optional) Kaggle CLI auth at `~/.kaggle/kaggle.json` or `~/.kaggle/access_token`
  for the BETH fetcher

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5-coder:7b
```

## Quickstart

```bash
git clone git@github.com:datasyllog/syllog-poc.git
cd syllog-poc
uv sync

# Run the full test suite (unit + hypothesis property tests + doctests)
uv run pytest -ra

# Lint
uv run ruff check src tests

# Type-check (best-effort)
uv run ty check src/syllog
```

End-to-end CLI commands (`syllog verify`, `syllog generate-synthetic`,
`syllog fetch-dataset`) are coming in the next milestone. See
[`PROJECT_STATE.md`](PROJECT_STATE.md) for what's complete and what's next.

## What's working today

- `syllog.schema` — Pydantic models for log events (`ConnectionAttempt`,
  `ExtractionResult`) with strict validation and IPv4 normalisation.
- `syllog.logic` — CozoDB engine setup (in-memory **or** SQLite-backed
  persistence via `open_db(db_path=...)`), idempotent schema, batch insert,
  and the recursive lateral-movement query.
- `syllog._datalog` — CozoScript rules in one place: a **lenient** rule
  (any successful SSH hop counts) and a **strict-user** rule (same username
  across every hop). Same data, swap rule, different conclusion — the
  symbolic-reasoning value proposition in one flag.
- Test suite: 24 tests + doctests, including a Hypothesis property test that
  validates the Datalog transitive closure against a `networkx`
  oracle over randomly generated directed graphs (~60 examples per run).

## Roadmap

Phase 1 (this PoC):

- [x] Project scaffolding, conventions, CI-grade tooling
- [x] Pydantic schemas
- [x] CozoDB engine + recursive Datalog queries
- [x] Hypothesis property tests against a `networkx` oracle
- [ ] Synthetic dataset generator (`syllog generate-synthetic`)
- [ ] Ollama + `instructor` SLM bridge (`syllog.llm`)
- [ ] Typer CLI (`syllog verify`, `fetch-dataset`, `init-db`)
- [ ] LANL data-fence fetcher
- [ ] BETH (Kaggle) fetcher
- [ ] End-to-end acceptance run on the synthetic dataset

Phase 2 (separate effort):

- NiceGUI dashboard for interactive log triage and graph visualisation.
- Fine-tune a "Syllog Specialist" via Unsloth/QLoRA on a GPT-4o-generated
  golden dataset of BETH extractions.
- Explicit APT (Advanced Persistent Threat) example queries.

## License

See [`LICENSE`](LICENSE).
