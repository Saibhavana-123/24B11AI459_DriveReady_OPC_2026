"""Day 5 Part 2 - RAG over a PDF: Fresh_Sip_Guide.pdf.
Pipeline: read PDF (OCR fallback) -> chunk (500 chars, 100 overlap) -> embed (all-MiniLM-L6-v2, 384 dims)
-> FAISS index -> retrieve top 3 -> model answers ONLY from that context."""
import os
import sys

import fitz  # pymupdf
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from openai import OpenAI

PDF_PATH = sys.argv[1] if len(sys.argv) > 1 else "Fresh_Sip_Guide.pdf"
CHUNK_SIZE, OVERLAP, TOP_K = 500, 100, 3
NOT_FOUND = "The answer is not available in the PDF."

# ---------- 1. Read the PDF (OCR fallback for scanned pages) ----------
def read_pdf(path: str) -> str:
    pages = []
    with fitz.open(path) as doc:
        for n, page in enumerate(doc, start=1):
            text = page.get_text().strip()
            if not text:  # scanned page: try OCR (needs Tesseract installed)
                try:
                    text = page.get_textpage_ocr().extractText().strip()
                except Exception:
                    print(f"[warn] page {n} has no text and OCR is unavailable (install Tesseract).")
            pages.append(text)
    return "\n".join(pages)

# ---------- 2. Chunk: 500 characters, 100 overlap ----------
def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = OVERLAP) -> list[str]:
    text = " ".join(text.split())
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks

# ---------- 3 & 4. Embed + FAISS index ----------
def build_index(chunks: list[str], embedder: SentenceTransformer):
    vectors = embedder.encode(chunks, normalize_embeddings=True).astype("float32")  # 384 dims
    index = faiss.IndexFlatIP(vectors.shape[1])  # inner product = cosine on normalized vectors
    index.add(vectors)
    return index

# ---------- 5. Retrieve top 3 ----------
def retrieve(question: str, chunks, index, embedder, k: int = TOP_K) -> list[str]:
    q = embedder.encode([question], normalize_embeddings=True).astype("float32")
    _, ids = index.search(q, k)
    return [chunks[i] for i in ids[0] if i != -1]

# ---------- 6. Generate: answer only from the context ----------
def get_llm_client():
    if os.getenv("GROQ_API_KEY"):
        return (OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1"),
                "llama-3.3-70b-versatile")
    if os.getenv("GOOGLE_API_KEY"):
        return (OpenAI(api_key=os.environ["GOOGLE_API_KEY"],
                       base_url="https://generativelanguage.googleapis.com/v1beta/openai/"),
                "gemini-2.5-flash")
    raise SystemExit("Set GROQ_API_KEY or GOOGLE_API_KEY first.")

def answer(client, model: str, question: str, context: list[str]) -> str:
    system = ("You answer questions about a PDF. Use ONLY the context below. "
              f"If the answer is not in the context, reply exactly: {NOT_FOUND}\n\n"
              "CONTEXT:\n" + "\n---\n".join(context))
    r = client.chat.completions.create(
        model=model, temperature=0,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": question}])
    return r.choices[0].message.content.strip()

def main() -> None:
    text = read_pdf(PDF_PATH)
    if not text.strip():
        raise SystemExit("No text could be read from the PDF.")
    chunks = chunk_text(text)
    print(f"Read {len(text)} characters -> {len(chunks)} chunks. Loading embedding model...")
    embedder = SentenceTransformer("all-MiniLM-L6-v2")
    index = build_index(chunks, embedder)
    client, model = get_llm_client()
    print("Ask about the PDF (type 'quit' to stop).\n")
    while True:
        q = input("Question: ").strip()
        if q.lower() in ("quit", "exit"):
            break
        if not q:
            continue
        ctx = retrieve(q, chunks, index, embedder)
        print("Answer:", answer(client, model, q, ctx), "\n")

if __name__ == "__main__":
    main()
