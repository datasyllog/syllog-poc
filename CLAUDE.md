# Syllog — Project Conventions for AI Assistants

> North star: **no statistical hallucination.** The SLM only proposes structured
> facts; Datalog *proves* the conclusions. Anything that erodes that contract
> (e.g. a regex shortcut that quietly substitutes for parsing, or a Python loop
> that bypasses the symbolic query) is a regression of intent, not a feature.

## Stack

| Concern | Tool |
|---|---|
| Package / venv | `uv` |
| Lint + format | `ruff` (strict gate) |
| Type check | `ty` (best-effort gate — warnings allowed) |
| Test runner | `pytest` with `--doctest-modules` |
| Property tests | `hypothesis` |
| CLI | `typer` (Annotated-style options only) |
| Schemas | `pydantic` v2 |
| LLM bridge | `instructor` + `openai` SDK pointed at local Ollama |
| Logic engine | `pycozo[embedded]` (Datalog over `mem` or `sqlite`) |

## Coding rules

1. **Type everything.** All public functions/methods carry explicit parameter
   and return type hints. Use `Annotated[...]` for Pydantic and Typer.
2. **Google-style docstrings + executable doctests** on every public function
   and class — `pytest --doctest-modules` is wired in `pyproject.toml`.
3. **No bare `except`.** Catch the narrowest exception that makes sense; let
   programmer errors propagate.
4. **Pathlib over strings** for filesystem paths.
5. **`from __future__ import annotations`** at the top of every module.
6. **CozoScript lives in `_datalog.py`** as named string constants. No inline
   query string literals scattered through `logic.py`.
7. **Determinism in tests.** Hypothesis is seeded; `generate_synthetic()` is
   seeded; doctests are exact.
8. **Don't mock the symbolic core.** `test_logic.py` runs real CozoDB.
9. **Mock the LLM in tests.** `test_llm.py` monkeypatches `_client()` so the
   suite doesn't require Ollama. End-to-end CLI tests use the same fake.
10. **No comments that restate code.** Comments only when *why* is non-obvious
    (e.g. cycle-prevention in the recursive rule).

## Commands cheat-sheet

```bash
uv sync                                    # set up venv from pyproject.toml + uv.lock
uv run ruff check src tests                # strict — must be clean
uv run ruff format src tests               # autofix formatting
uv run ty check src/syllog                 # best-effort
uv run pytest -ra                          # all tests + doctests
uv run syllog --help                       # CLI help
uv run syllog generate-synthetic           # writes data/dummy_logs.txt
uv run syllog verify --file data/dummy_logs.txt
```

## Out of scope for the PoC

- Epistemic-state Datalog (deferred — may never ship).
- A web UI (Phase 2: NiceGUI).
- Fine-tuning (Phase 2: Unsloth/QLoRA on Qwen 2.5 Coder).
- Real-time log streaming. We operate on files only.

## Files of record

- `spec.md` — original project specification (immutable input).
- `PROJECT_STATE.md` — live status tracker (this file's sibling). Update it
  when finishing a milestone or noting a decision worth remembering.
- `CLAUDE.md` — these conventions.
