import argparse
import csv
import json
import os
import re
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
        raise RuntimeError(f"Ollama embed API error: {exc}")

    if resp.status_code != 200:
        raise RuntimeError(
            f"Ollama embed API returned {resp.status_code}: {resp.text[:300]}"
        )

    data = resp.json()
    if "embeddings" in data:
        return data["embeddings"]
    if "embedding" in data:
        return [data["embedding"]]

    raise RuntimeError("Unexpected embed response format")


def chat_completion(base_url: str, model: str, messages: list, timeout: int = 120) -> str:
    url = base_url.rstrip("/") + "/api/chat"
    payload = {"model": model, "messages": messages, "stream": False}
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        raise RuntimeError(f"Ollama chat API error: {exc}")

    if resp.status_code != 200:
        raise RuntimeError(
            f"Ollama chat API returned {resp.status_code}: {resp.text[:300]}"
        )

    data = resp.json()
    if "message" in data and "content" in data["message"]:
        return data["message"]["content"]
    if "response" in data:
        return data["response"]
    raise RuntimeError("Unexpected chat response format")


def l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms


def load_chunks(data_dir: str) -> dict:
    path = os.path.join(data_dir, "chunks.jsonl")
    if not os.path.isfile(path):
        raise RuntimeError(f"chunks not found: {path}")
    chunks = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            chunks[obj["chunk_id"]] = obj
    return chunks


def load_idmap(data_dir: str) -> list:
    path = os.path.join(data_dir, "idmap.json")
    if not os.path.isfile(path):
        raise RuntimeError(f"idmap not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_index(data_dir: str):
    path = os.path.join(data_dir, "faiss.index")
    if not os.path.isfile(path):
        raise RuntimeError(f"faiss index not found: {path}")
    return faiss.read_index(path)


def make_quote(text: str, max_len: int = 200) -> str:
    text = " ".join(text.strip().split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def parse_questions_md(path: str) -> list[dict]:
    if not os.path.isfile(path):
        raise RuntimeError(f"questions markdown not found: {path}")
    items = []
    current_id = None
    current_question = None

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            m_id = re.search(r"\bid:\s*([A-Za-z0-9_-]+)", line)
            m_q = re.search(r"\bquestion:\s*[\"\u201c\u201d]?([^\"\u201c\u201d]+)", line)
            if m_id:
                current_id = m_id.group(1).strip()
            if m_q:
                current_question = m_q.group(1).strip()
            if current_id and current_question:
                items.append({"id": current_id, "question": current_question})
                current_id = None
                current_question = None

    return items


def answer_question(question: str, config: dict, data_dir: str) -> dict:
    base_url = config.get("ollama_base_url", "http://localhost:11434")
    chat_model = config.get("chat_model")
    embed_model = config.get("embed_model")
    top_k = int(config.get("top_k", 5))
    score_threshold = float(config.get("score_threshold", 0.2))

    if not chat_model or not embed_model:
        raise RuntimeError("chat_model or embed_model missing in config")

    index = load_index(data_dir)
    idmap = load_idmap(data_dir)
    chunks = load_chunks(data_dir)

    q_vec = embed_texts(base_url, embed_model, [question])[0]
    q_vec = l2_normalize(np.array([q_vec], dtype=np.float32))

    scores, indices = index.search(q_vec, top_k)
    scores = scores[0].tolist()
    indices = indices[0].tolist()

    top_score = scores[0] if scores else -1.0
    if top_score < score_threshold:
        return {
            "answer_status": "REFUSED",
            "answer": "Manual does not contain enough information to answer.",
            "citations": [],
            "top_score": top_score,
        }

    retrieved = []
    for score, idx in zip(scores, indices):
        if idx < 0 or idx >= len(idmap):
            continue
        chunk_id = idmap[idx]
        chunk = chunks.get(chunk_id)
        if not chunk:
            continue
        retrieved.append(
            {
                "chunk_id": chunk_id,
                "title_path": chunk.get("title_path", "Manual"),
                "content_text": chunk.get("content_text", ""),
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
    user_prompt = f"[Question]\n{question}\n\n[Manual Chunks]\n{context_chunks}\n\nReturn JSON only."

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
        return {
            "answer_status": "REFUSED",
            "answer": answer_text or "Manual does not contain enough information to answer.",
            "citations": [],
            "top_score": top_score,
        }

    citations = []
    for item in retrieved:
        citations.append(
            {
                "chunk_id": item["chunk_id"],
                "title_path": item["title_path"],
                "quote": make_quote(item["content_text"]),
                "score": item["score"],
            }
        )

    return {
        "answer_status": "OK",
        "answer": answer_text,
        "citations": citations,
        "top_score": top_score,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch evaluation for a question set")
    parser.add_argument("--config", default="scripts/poc/config.yaml", help="Config YAML path")
    parser.add_argument("--data_dir", default=None, help="Override data_dir from config")
    parser.add_argument(
        "--questions_md",
        default="docs/01-requirements/eval-questions.md",
        help="Markdown question file",
    )
    parser.add_argument("--questions_json", default=None, help="JSON question file")
    parser.add_argument(
        "--out_json",
        default="data/eval_results.json",
        help="Output JSON path",
    )
    parser.add_argument(
        "--out_csv",
        default="data/eval_results.csv",
        help="Output CSV path",
    )
    parser.add_argument("--limit", type=int, default=None, help="Limit questions")
    args = parser.parse_args()

    config = load_config(args.config)
    data_dir = args.data_dir or config.get("data_dir", "data")

    if args.questions_json:
        if not os.path.isfile(args.questions_json):
            print(f"ERROR: questions_json not found: {args.questions_json}", file=sys.stderr)
            return 1
        with open(args.questions_json, "r", encoding="utf-8") as f:
            questions = json.load(f)
    else:
        try:
            questions = parse_questions_md(args.questions_md)
        except RuntimeError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

    if not questions:
        template_path = "scripts/poc/eval-questions.template.json"
        os.makedirs(os.path.dirname(template_path), exist_ok=True)
        template = [
            {
                "id": "Q001",
                "question": "Example question",
                "expected_section": "",
                "must_include": "",
                "type": "HOWTO",
                "notes": "",
            }
        ]
        with open(template_path, "w", encoding="utf-8") as f:
            json.dump(template, f, ensure_ascii=False, indent=2)
        print("ERROR: failed to parse questions from markdown.")
        print(f"Generated template: {template_path}")
        print("Please provide scripts/poc/eval-questions.json and retry with --questions_json.")
        return 1

    if args.limit:
        questions = questions[: args.limit]

    results = []
    refused_count = 0
    with_citations = 0
    errors = 0

    for item in questions:
        qid = item.get("id", "")
        question = item.get("question", "")
        if not question:
            continue
        try:
            answer = answer_question(question, config, data_dir)
        except RuntimeError as exc:
            answer = {
                "answer_status": "ERROR",
                "answer": "",
                "citations": [],
                "top_score": None,
                "error": str(exc),
            }
            errors += 1

        if answer.get("answer_status") != "OK":
            refused_count += 1
        if answer.get("citations"):
            with_citations += 1

        results.append(
            {
                "id": qid,
                "question": question,
                "answer_status": answer.get("answer_status"),
                "answer": answer.get("answer"),
                "num_citations": len(answer.get("citations", [])),
                "top_score": answer.get("top_score"),
                "error": answer.get("error", ""),
            }
        )

    total = len(results)
    summary = {
        "total": total,
        "refused_rate": (refused_count / total) if total else 0.0,
        "citation_coverage": (with_citations / total) if total else 0.0,
        "errors": errors,
    }

    os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=2)

    os.makedirs(os.path.dirname(args.out_csv), exist_ok=True)
    with open(args.out_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "id",
                "question",
                "answer_status",
                "num_citations",
                "top_score",
                "answer",
                "error",
            ],
        )
        writer.writeheader()
        for row in results:
            writer.writerow(row)

    print(json.dumps(summary, ensure_ascii=False))
    print(f"Wrote: {args.out_json}")
    print(f"Wrote: {args.out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
