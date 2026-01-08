import argparse
import json
import os
import sys
import re


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def split_into_chunks(text: str, chunk_size: int) -> list[str]:
    text = text.replace("\r\n", "\n")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    buf = ""

    def flush_buf():
        nonlocal buf
        if buf.strip():
            chunks.append(buf.strip())
        buf = ""

    for p in paragraphs:
        if len(buf) + len(p) + 2 <= chunk_size:
            buf = f"{buf}\n\n{p}".strip()
            continue
        flush_buf()
        if len(p) <= chunk_size:
            buf = p
        else:
            for i in range(0, len(p), chunk_size):
                seg = p[i : i + chunk_size].strip()
                if seg:
                    chunks.append(seg)
    flush_buf()
    return chunks


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ingest a single manual and write chunks to data/chunks.jsonl"
    )
    parser.add_argument("--manual_path", required=True, help="Path to .md or .txt manual")
    parser.add_argument("--data_dir", default="data", help="Output data directory")
    parser.add_argument(
        "--chunk_size",
        type=int,
        default=500,
        help="Chunk size in characters (suggested 300-600)",
    )
    args = parser.parse_args()

    if not os.path.isfile(args.manual_path):
        print(f"ERROR: manual_path not found: {args.manual_path}", file=sys.stderr)
        return 1

    ext = os.path.splitext(args.manual_path)[1].lower()
    if ext not in {".md", ".txt"}:
        print("ERROR: manual_path must be .md or .txt", file=sys.stderr)
        return 1

    if args.chunk_size < 100:
        print("ERROR: chunk_size too small; use >= 100", file=sys.stderr)
        return 1

    text = read_text(args.manual_path)
    if not text.strip():
        print("ERROR: manual is empty", file=sys.stderr)
        return 1

    chunks = split_into_chunks(text, args.chunk_size)
    if not chunks:
        print("ERROR: failed to produce any chunks", file=sys.stderr)
        return 1

    os.makedirs(args.data_dir, exist_ok=True)
    out_path = os.path.join(args.data_dir, "chunks.jsonl")

    with open(out_path, "w", encoding="utf-8") as f:
        for i, chunk in enumerate(chunks, start=1):
            record = {
                "chunk_id": i,
                "title_path": "Manual",
                "content_text": chunk,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Wrote {len(chunks)} chunks to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
