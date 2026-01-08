# PoC: Single-Manual RAG (Ollama Embeddings + FAISS + Local LLM)

Purpose
- Minimal runnable pipeline for a single manual: ingest -> index -> retrieve -> answer with citations.
- Enforces refusal when retrieval confidence is below a threshold.
- Provides a batch evaluation script for a fixed question set.

Directory structure
- scripts/poc/ingest.py: split manual into chunks and write data/chunks.jsonl
- scripts/poc/build_index.py: embed chunks and build FAISS index
- scripts/poc/ask.py: retrieve, enforce refusal, call local LLM, return JSON
- scripts/poc/eval.py: batch evaluation over eval questions
- scripts/poc/config.example.yaml: config template
- scripts/poc/requirements.txt: Python dependencies
- data/: runtime outputs (chunks.jsonl, faiss.index, idmap.json, eval_results.*)

Quick start
1) Install dependencies
   python -m pip install -r scripts/poc/requirements.txt

2) Prepare config
   Copy scripts/poc/config.example.yaml to scripts/poc/config.yaml and edit:
   - chat_model and embed_model must be pulled in Ollama.

3) Place the manual
   Put your manual file somewhere, for example:
   - scripts/poc/manuals/manual.txt
   - scripts/poc/manuals/manual.md

4) Ingest
   python scripts/poc/ingest.py --manual_path scripts/poc/manuals/manual.txt --data_dir data --chunk_size 500

5) Build index
   python scripts/poc/build_index.py --config scripts/poc/config.yaml --data_dir data

6) Ask a question
   python scripts/poc/ask.py --config scripts/poc/config.yaml --data_dir data --question "How do I reset a password?"

7) Evaluate
   python scripts/poc/eval.py --config scripts/poc/config.yaml --data_dir data
   If parsing docs/01-requirements/eval-questions.md fails, provide a JSON file:
   - scripts/poc/eval-questions.json
   and re-run with --questions_json.

Example: use extracted chunks (dfm_manual_extracted)
1) Unzip the package into data/
2) Build index from JSONL
   python scripts/poc/build_index.py --chunks_jsonl data/dfm_manual_extracted/chunks_pages.jsonl
3) Ask a question
   python scripts/poc/ask.py --question "How do I reset a password?"

DFM PDF manual PoC
1) Unzip the package into data/dfm_manual/
2) Build index (auto-detects data/dfm_manual/chunks_pages.jsonl)
   python scripts/poc/build_index.py --config scripts/poc/config.example.yaml
3) Ask a question
   python scripts/poc/ask.py --config scripts/poc/config.example.yaml --question "..."

Troubleshooting
- Ollama not running: start it with `ollama serve` and confirm http://localhost:11434 is reachable.
- Model not pulled: run `ollama pull <model>` for both chat_model and embed_model.
- Non-200 from Ollama: check model name, base URL, and response body.
- FAISS import error: ensure `faiss-cpu` is installed for your Python version.
- Empty index: verify the manual was ingested and data/chunks.jsonl is non-empty.
