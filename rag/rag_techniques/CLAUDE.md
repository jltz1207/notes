# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A curated collection of ~40 standalone Jupyter notebooks (`all_rag_techniques/`), each demonstrating one Retrieval-Augmented Generation (RAG) technique in isolation (chunking strategies, query transformation, reranking, graph RAG, self-RAG, evaluation methods, etc.). It is an educational reference, not an application — there is no single entry point or service; each notebook/script is a self-contained demo of one idea.

## Commands

Run all commands from the repo root (this directory), with a `.env` file containing `OPENAI_API_KEY` (and any other provider keys a given technique needs — Cohere, Bedrock, Groq, Anthropic).

```bash
# Run the (lightweight) test suite — verifies every notebook/script's import
# statements execute without error; it does NOT run notebook logic or hit APIs
pytest

# Exclude specific notebooks/scripts (comma-separated, matched by filename)
pytest --exclude=simple_rag.ipynb,crag.py

# Run a single runnable script locally (must cd into the scripts folder —
# scripts resolve `../data/...` and `sys.path` relative to that directory)
cd all_rag_techniques_runnable_scripts
python simple_rag.py --query "What is the main cause of climate change?" --evaluate
```

There is no `requirements.txt` committed to this repo (CI's `github-test.yml`/`local-test.yml` expect one but it isn't tracked). Dependencies are declared per-notebook instead — see "Notebooks are Colab-first" below. When working on a given notebook/script, install the packages from its own `!pip install` cells (or the equivalent imports at the top of the runnable script).

## Architecture

### Two parallel implementations per technique

- `all_rag_techniques/*.ipynb` — the canonical, documented version of each technique. **Colab-first**: each notebook pip-installs its own pinned dependencies, `git clone`s this repo to get `helper_functions.py`/`evaluation/`, and downloads sample data from `raw.githubusercontent.com` rather than relying on local relative imports.
- `all_rag_techniques_runnable_scripts/*.py` — plain-Python equivalents for a *subset* of the notebooks (19 of ~40), meant to be run locally against the checked-out repo (`sys.path.append('..')`, reads `../data/...`). These are structured as a class (e.g. `SimpleRAG`) with a `run()` method plus an `argparse` CLI. Not every notebook has a script counterpart, and the two can drift — check both when changing shared logic.

### Shared modules imported by nearly everything

- `helper_functions.py` — the common toolkit: `encode_pdf`/`encode_from_string` (chunk + embed text into a FAISS store), `retrieve_context_per_question`, `get_langchain_embedding_provider` (dispatches on the `EmbeddingProvider` enum: OpenAI / Cohere / Amazon Bedrock), `bm25_retrieval`, `retry_with_exponential_backoff`, and the QA-from-context chain used for answer generation. Changing this file affects essentially every notebook and script.
- `evaluation/evalute_rag.py` — `evaluate_rag(retriever)`: generates test questions, retrieves context, and scores it with an LLM judge (via `deepeval` metrics: correctness, faithfulness, contextual relevancy). Also imported by most notebooks/scripts.
- `data/` — shared sample documents (`Understanding_Climate_Change.pdf`, CSVs, JSON QA sets) that techniques encode/query against.

### Tests are import smoke tests only

`tests/test_imports.py` parses each notebook/script for `import`/`from ... import` lines and `exec`s just those lines — it does not execute notebook cell logic or call any LLM. `tests/conftest.py` supplies the `notebook_paths`/`script_paths` fixtures (all files in `all_rag_techniques/` / `all_rag_techniques_runnable_scripts/`, minus `--exclude`) plus some unused fixtures (`llm`, `embeddings`, `vector_store`, etc.) for potential future tests.

## Contribution conventions (from CONTRIBUTING.md)

When adding a new technique notebook to `all_rag_techniques/`:
- Update **both** the numbered list and the table in the top-level `README.md`, keeping technique numbers sequential and matching between the two.
- Follow the standard notebook structure: title/overview → detailed explanation → Mermaid diagram (rendered to SVG and stored in `images/`) → step-by-step implementation → usage example → comparison to basic RAG → limitations → references.
- Precede each code cell with a markdown cell describing its purpose; clear all cell outputs before committing.
