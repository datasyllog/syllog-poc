# Syllog — Live State

> The AI-assistant memory tracker the spec called `claude.md`. Update this when
> a milestone moves or a non-obvious decision is taken. Treat as append-only
> with section rewrites; old decisions stay readable.

## Where we are

**2026-05-12** — PoC scaffolding in progress.

### Done

- Project layout: `pyproject.toml`, `src/syllog/`, `tests/`, `data/`.
- Runtime deps (`typer`, `pydantic>=2.13`, `instructor>=1.15`, `openai>=2`,
  `pycozo[embedded]>=0.7.6,<0.8`, `httpx>=0.28`, `rich>=13`, `kaggle>=1.6`)
  and dev deps (`pytest`, `hypothesis`, `networkx`, `ruff`, `ty`, `pytest-cov`)
  installed via `uv add`.
- Environment verified:
  - `uv` 0.11.7
  - Python 3.12
  - Ollama 0.23.2 daemon running on `localhost:11434`
  - `qwen2.5-coder:7b` (Q4_K_M, 4.68 GB) pulled
  - Kaggle CLI 2.1.2 authenticated via `~/.kaggle/access_token`
  - CozoDB `mem` + `sqlite` engines round-tripped a `?[a] := a = 1` query.

### Next

1. `schema.py` — Pydantic models (`ConnectionAttempt`, `ExtractionResult`).
2. `_datalog.py` + `logic.py` — CozoDB engine + recursive lateral-movement query.
3. `datasets.generate_synthetic()` and `data/dummy_logs.txt`.
4. `llm.py` (Instructor + Ollama) and mocked tests.
5. `cli.py` (Typer commands).
6. Dataset fetchers for LANL (data-fence) and BETH (Kaggle).
7. Final lint / type / test pass + end-to-end acceptance run.

## Decisions worth remembering

- **Endpoint type**: store IPs as `str` in Cozo (not `IPv4Address`) so LANL
  asset IDs like `C625` fit the same column. `IPv4Address` normalisation
  happens at the Pydantic boundary in `schema.field_validator`.
- **Persistence flag**: `--db-path FILE` switches Cozo from `mem` to `sqlite`.
  SQLite (not RocksDB) because it ships in the `cozo-embedded` wheel with zero
  extra system deps.
- **Cycle prevention**: the recursive `reachable[]` rule uses
  `not is_in(dst, prev_path)` to terminate. If Cozo refuses negation inside
  recursion at runtime, fallback is to materialise without protection and
  filter cycles in Python.
- **Two lateral-movement rules ship together**: lenient (any successful SSH
  hop) and strict-user (same username across hops). Default is lenient;
  `--strict-user` switches.
- **LLM provider idiom**: `instructor.from_provider("ollama/qwen2.5-coder:7b",
  mode=Mode.JSON)`. Override via `SYLLOG_MODEL` env var.
- **BETH automation**: uses the `kaggle` PyPI package, expects either
  `~/.kaggle/kaggle.json` or `~/.kaggle/access_token`. LANL automation goes
  through the data-fence form with `--email`.

## Out of scope (Phase 2+)

- NiceGUI dashboard.
- Unsloth/QLoRA fine-tune of `qwen2.5-coder:7b` on a GPT-4o-generated
  "Golden Dataset" of BETH extractions.
- Epistemic-state Datalog (multi-agent "A knows B knows X").
- Real-time stream ingestion.
- APT-mapped example queries documentation.
