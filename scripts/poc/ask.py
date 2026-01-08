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


def chat_completion(base_url: str, model: str, messages: list, timeout: int = 120) -> str:
    url = base_url.rstrip("/") + "/api/chat"
    payload = {"model": model, "messages": messages, "stream": False}
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        print(f"ERROR: failed to call Ollama chat API: {exc}", file=sys.stderr)
        print("Hint: check ollama_base_url and ensure Ollama is running.")
        sys.exit(1)

    if resp.status_code != 200:
        print(f"ERROR: Ollama chat API returned {resp.status_code}", file=sys.stderr)
        print(resp.text[:500], file=sys.stderr)
        print("Hint: check chat_model name and ensure it is pulled.")
        sys.exit(1)

    data = resp.json()
    if "message" in data and "content" in data["message"]:
        return data["message"]["content"]
    if "response" in data:
        return data["response"]
    print("ERROR: unexpected chat response format", file=sys.stderr)
    print(json.dumps(data, ensure_ascii=False)[:500], file=sys.stderr)
    sys.exit(1)


def l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms


def load_idmap(dfm_dir: str) -> list[dict]:
    path = os.path.join(dfm_dir, "idmap.json")
    if not os.path.isfile(path):
        print(f"ERROR: idmap not found: {path}. Run build_index.py", file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        print(f"ERROR: idmap must be a list: {path}", file=sys.stderr)
        sys.exit(1)
    return data


def load_index(dfm_dir: str):
    path = os.path.join(dfm_dir, "faiss.index")
    if not os.path.isfile(path):
        print(f"ERROR: faiss index not found: {path}. Run build_index.py", file=sys.stderr)
        sys.exit(1)
    return faiss.read_index(path)


def make_quote(text: str, max_len: int = 240) -> str:
    text = " ".join(text.strip().split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def write_json(payload: dict) -> None:
    data = json.dumps(payload, ensure_ascii=False) + "\n"
    sys.stdout.buffer.write(data.encode("utf-8", errors="replace"))
    sys.stdout.buffer.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask a question with retrieval and citations")
    parser.add_argument("--question", required=True, help="User question")
    parser.add_argument("--config", default="scripts/poc/config.yaml", help="Config YAML path")
    parser.add_argument("--data_dir", default=None, help="Override data_dir from config")
    parser.add_argument("--top_k", type=int, default=None, help="Override top_k from config")
    parser.add_argument("--score_threshold", type=float, default=None, help="Override score_threshold")
    parser.add_argument(
        "--json-only",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Output JSON only to stdout (default: true)",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    base_url = config.get("ollama_base_url", "http://localhost:11434")
    chat_model = config.get("chat_model")
    embed_model = config.get("embed_model")
    data_dir = args.data_dir or config.get("data_dir", "data")
    dfm_dir = os.path.join(data_dir, "dfm_manual")
    top_k = args.top_k or int(config.get("top_k", 5))
    score_threshold = args.score_threshold
    if score_threshold is None:
        score_threshold = float(config.get("score_threshold", 0.2))

    if not chat_model or not embed_model:
        print("ERROR: chat_model or embed_model missing in config", file=sys.stderr)
        return 1

    index = load_index(dfm_dir)
    idmap = load_idmap(dfm_dir)

    q_vec = embed_texts(base_url, embed_model, [args.question])[0]
    q_vec = l2_normalize(np.array([q_vec], dtype=np.float32))

    scores, indices = index.search(q_vec, top_k)
    scores = scores[0].tolist()
    indices = indices[0].tolist()

    top_score = scores[0] if scores else -1.0
    if top_score < score_threshold:
        out = {
            "answer_status": "REFUSED",
            "answer": "Manual does not contain enough information to answer.",
            "citations": [],
        }
        write_json(out)
        return 0

    retrieved = []
    for score, idx in zip(scores, indices):
        if idx < 0 or idx >= len(idmap):
            continue
        chunk = idmap[idx]
        chunk_id = chunk.get("chunk_id")
        if not chunk_id:
            continue
        retrieved.append(
            {
                "chunk_id": chunk_id,
                "title_path": chunk.get("title_path", "Manual"),
                "page": chunk.get("page"),
                "content_text": chunk.get("content_text", ""),
                "images": chunk.get("images", []),
                "score": float(score),
            }
        )

    context_lines = []
    for item in retrieved:
        header = f"[chunk_id={item['chunk_id']} | title_path={item['title_path']} | score={item['score']:.4f}]"
        context_lines.append(header)
        context_lines.append(item["content_text"].strip())
    context_chunks = "\n".join(context_lines)

    system_prompt = (
        "You are a manual QA assistant. You must only answer using the provided manual chunks. "
        "If the chunks are insufficient, you must answer REFUSED. Output must be JSON with fields: "
        "answer_status (OK or REFUSED), answer, citations (array), notes (optional)."
    )
    user_prompt = f"[Question]\n{args.question}\n\n[Manual Chunks]\n{context_chunks}\n\nReturn JSON only."

    content = chat_completion(
        base_url,
        chat_model,
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    answer_status = "OK"
    answer_text = content.strip()
    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            answer_status = parsed.get("answer_status", answer_status)
            answer_text = parsed.get("answer", answer_text)
    except json.JSONDecodeError:
        pass

    if answer_status != "OK":
        out = {
            "answer_status": "REFUSED",
            "answer": answer_text or "Manual does not contain enough information to answer.",
            "citations": [],
        }
        write_json(out)
        return 0

    citations = []
    for item in retrieved:
        citations.append(
            {
                "chunk_id": item["chunk_id"],
                "title_path": item["title_path"],
                "page": item.get("page"),
                "quote": make_quote(item["content_text"]),
                "images": item["images"],
                "score": item["score"],
            }
        )

    out = {
        "answer_status": "OK",
        "answer": answer_text,
        "citations": citations,
    }
    write_json(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
