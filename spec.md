# Project Specification: Syllog

## 1. Project Overview
**Name:** Syllog (Neurosymbolic System Log Verifier)
**Description:** A modern Python tool that uses Small Language Models (SLMs) to parse unstructured system logs into deterministic, relational facts. These facts are then loaded into an embedded Datalog database to formally verify cyber attack paths and multi-agent epistemic states without statistical hallucination.
**Goal:** Build a rapid, working Proof of Concept (PoC) for an NGI Zero grant application, followed by an interactive local UI and a fine-tuned proprietary model.

## 2. Tech Stack & Tooling
* **Language:** Python 3.12+ (Strict adherence to Python's `typing` module).
* **Package Manager:** `uv` (for ultra-fast virtual environment and dependency management).
* **Linting & Formatting:** `ruff`.
* **Static Type Checking:** `ty` (Astral's blazing-fast Rust-based type checker). 
* **CLI Framework:** `typer` (for building a clean, modern terminal interface).
* **LLM Pipeline:** `instructor` + `pydantic` + `openai` (configured to hit a local Ollama instance running `qwen2.5-coder:7b`).
* **Logic / Datalog Engine:** `cozodb` (A fast, embeddable Datalog database with native Python bindings and standard Datalog syntax).
* **Testing & QA:** `pytest` (unit/integration) and `hypothesis` (property-based testing for logic rule validation). Every function/method must include Google-style or NumPy-style docstrings with executable `doctests`.

## 3. Core Architecture & Data Flow
1.  **Ingestion:** The Typer CLI reads log files (starting with dummy data, moving to real datasets).
2.  **Neuro-Parsing:** The tool sends the log text to the local Ollama model. `instructor` uses strict `pydantic` schemas to physically constrain the LLM, forcing it to extract entities into perfect JSON (e.g., source IP, target IP, action).
3.  **Symbolic Reasoning:** The Pydantic objects are translated into tuples and inserted into an in-memory CozoDB instance.
4.  **Fixpoint Verification:** A Datalog query containing recursive rules (e.g., finding a transitive attack path) is executed against the database.
5.  **Output:** The CLI prints the mathematically proven path to the terminal.

## 4. Repository Structure
syllog/
├── pyproject.toml             # uv project file with all dependencies
├── claude.md                  # Project memory/state tracker for AI coding assistants
├── data/
│   ├── dummy_logs.txt         # Initial unstructured fake SSH/firewall logs
│   ├── lanl/                  # Target directory for LANL dataset
│   └── beth/                  # Target directory for BETH dataset
├── src/
│   └── syllog/
│       ├── __init__.py
│       ├── cli.py             # Typer app entrypoint
│       ├── schema.py          # Pydantic models & Type aliases
│       ├── llm.py             # Instructor/Ollama extraction logic
│       └── logic.py           # CozoDB setup, schema creation, and Datalog queries
├── tests/
│   ├── test_logic.py          # Hypothesis property-based tests for Datalog rules
│   └── test_llm.py            # Pytest mocks for Ollama extraction
└── README.md                  # Project documentation

## 5. Implementation Steps for AI Assistant
1.  **Initialize Project & Memory:** Create the directory structure. Create `claude.md` and document the neurosymbolic goal and current state. Initialize with `uv init` and add `typer`, `instructor`, `pydantic`, `cozodb`, `ruff`, `ty`, `pytest`, and `hypothesis`.
2.  **Define Schemas (`schema.py`):** Create heavily type-hinted Pydantic models (e.g., `ConnectionFact`). 
3.  **Dataset Preparation:** Add a python script or Typer command to download/extract samples of the BETH and LANL datasets into the `data/` directory.
4.  **Build the LLM Bridge (`llm.py`):** Configure the `instructor` client to patch the standard OpenAI client, pointing to `http://localhost:11434/v1`. Implement type-hinted functions with strict docstrings and doctests to parse raw strings into Pydantic objects.
5.  **Build the Datalog Engine (`logic.py`):** Initialize an in-memory CozoDB client. Write functions to insert Pydantic objects into a CozoDB relation. Write a recursive Datalog query (`?-`) to calculate multi-hop lateral movement. 
6.  **Wire the CLI (`cli.py`):** Create a Typer command `syllog verify --file <path>` that ties the pipeline together.

## 6. Phase 2: Roadmap & Next Steps
* **Local Web UI:** Build a highly responsive, reactive localhost dashboard using **NiceGUI** to allow non-technical users to search logs, trigger the LLM extraction, and visualize the Datalog graph connections.
* **SLM Fine-Tuning:** Create a "Syllog Specialist" model by fine-tuning Qwen 2.5 Coder. Use a larger frontier model (e.g., GPT-4o) to generate a "Golden Dataset" of perfect JSON extractions from the BETH dataset, then train a LoRA adapter locally using **Unsloth** / QLoRA for private, lightning-fast edge inference.
* **Examples Documentation:** Formulate and document explicit examples of Datalog queries mapping to specific APT (Advanced Persistent Threat) behaviors.