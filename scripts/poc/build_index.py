import argparse
import json
import os
import sys
from typing import List

import numpy as np
import requests
import faiss
import yaml


def load_config(path: str) -> dict:
    if not os.path.isfile(path):
        print(
            f"ERROR: config not found: {path}. Copy scripts/poc/config.example.yaml to scripts/poc/config.yaml",
            file=sys.stderr,
        )
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_chunks(path: str) -> tuple[list[dict], list[str]]:
    if not os.path.isfile(path):
        print(
            f"ERROR: chunks not found: {path}. Provide --chunks_jsonl or run ingest.py.",
            file=sys.stderr,
        )
        sys.exit(1)
    required_fields = {"chunk_id", "content_text", "title_path", "page", "images"}
    chunks: list[dict] = []
    texts: list[str] = []
    skipped = 0
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"ERROR: invalid JSONL at {path}:{line_no}: {exc}", file=sys.stderr)
                sys.exit(1)
            missing = required_fields - set(chunk.keys())
            if missing:
                print(
                    f"ERROR: missing fields at {path}:{line_no}: {sorted(missing)}",
                    file=sys.stderr,
                )
                sys.exit(1)
            content_text = (chunk.get("content_text") or "").strip()
            if not content_text:
                print(
                    f"WARNING: empty content_text at {path}:{line_no}; skipped",
                    file=sys.stderr,
                )
                skipped += 1
                continue
            chunks.append(chunk)
            texts.append(content_text)
    if skipped:
        print(f"WARNING: skipped {skipped} chunks with empty content_text", file=sys.stderr)
    return chunks, texts


def resolve_chunks_path(chunks_jsonl: str | None, data_dir: str) -> str:
    if chunks_jsonl:
        return chunks_jsonl
    dfm_default = os.path.join("data", "dfm_manual", "chunks_pages.jsonl")
    if os.path.isfile(dfm_default):
        return dfm_default
    return os.path.join(data_dir, "chunks.jsonl")


def embed_texts(base_url: str, model: str, texts: List[str], timeout: int = 60) -> List[List[float]]:
    url = base_url.rstrip("/") + "/api/embed"
    payload = {"model": model, "input": texts}
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        print(f"ERROR: failed to call Ollama embed API: {exc}", file=sys.stderr)
        print("Hint: check ollama_base_url and ensure Ollama is running.")
        sys.exit(1)

    if resp.status_code != 200:
        print(f"ERROR: Ollama embed API returned {resp.status_code}", file=sys.stderr)
        print(resp.text[:500], file=sys.stderr)
        print("Hint: check embed_model name and ensure it is pulled.")
        sys.exit(1)

    data = resp.json()
    if "embeddings" in data:
        return data["embeddings"]
    if "embedding" in data:
        return [data["embedding"]]

    print("ERROR: unexpected embed response format", file=sys.stderr)
    print(json.dumps(data, ensure_ascii=False)[:500], file=sys.stderr)
    sys.exit(1)


def l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms


def main() -> int:
    parser = argparse.ArgumentParser(description="Build FAISS index from chunks")
    parser.add_argument("--config", default="scripts/poc/config.yaml", help="Config YAML path")
    parser.add_argument("--data_dir", default=None, help="Override data_dir from config")
    parser.add_argument("--batch_size", type=int, default=32, help="Embedding batch size")
    parser.add_argument("--chunks_jsonl", default=None, help="Chunks JSONL path")
    args = parser.parse_args()

    config = load_config(args.config)
    base_url = config.get("ollama_base_url", "http://localhost:11434")
    embed_model = config.get("embed_model")
    data_dir = args.data_dir or config.get("data_dir", "data")

    if not embed_model:
        print("ERROR: embed_model is missing in config", file=sys.stderr)
        return 1

    chunks_path = resolve_chunks_path(args.chunks_jsonl, data_dir)
    chunks, texts = load_chunks(chunks_path)
    if not texts:
        print("ERROR: no valid chunks to embed", file=sys.stderr)
        return 1

    vectors: list[list[float]] = []
    for i in range(0, len(texts), args.batch_size):
        batch = texts[i : i + args.batch_size]
        vectors.extend(embed_texts(base_url, embed_model, batch))

    if not vectors:
        print("ERROR: no embeddings returned", file=sys.stderr)
        return 1

    vecs = np.array(vectors, dtype=np.float32)
    if vecs.ndim != 2:
        print("ERROR: embeddings must be 2D", file=sys.stderr)
        return 1

    vecs = l2_normalize(vecs)
    dim = vecs.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(vecs)

    dfm_dir = os.path.join(data_dir, "dfm_manual")
    os.makedirs(dfm_dir, exist_ok=True)
    index_path = os.path.join(dfm_dir, "faiss.index")
    faiss.write_index(index, index_path)

    idmap_path = os.path.join(dfm_dir, "idmap.json")
    idmap: list[dict] = []
    for chunk in chunks:
        idmap.append(
            {
                "chunk_id": chunk["chunk_id"],
                "title_path": chunk.get("title_path", "Manual"),
                "page": chunk.get("page"),
                "images": chunk.get("images", []),
                "content_text": chunk.get("content_text", ""),
            }
        )
    with open(idmap_path, "w", encoding="utf-8") as f:
        json.dump(idmap, f, ensure_ascii=False, indent=2)

    print(f"Built FAISS index with {len(idmap)} vectors -> {index_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
