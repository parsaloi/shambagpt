"""
extract_text.py — One-time ingestion script for the primary (Vertex AI) backend.

Reads PDFs from ./data/, chunks them, embeds with VertexAI text-embedding-004,
and persists to ./chroma_db.  Subsequent runs are skipped automatically unless
you pass --force, so embedding API calls (and their quota cost) are only made once.

Usage
-----
    # First time / after adding new PDFs:
    python extract_text.py

    # Force a full rebuild (e.g. after changing chunk_size):
    python extract_text.py --force
"""

import argparse
import os
import shutil

import fitz  # PyMuPDF
from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_google_vertexai import VertexAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

PDF_DIR    = "data/"
CHROMA_DIR = "./chroma_db"
MODEL_EMBED = "text-embedding-004"


# ---------------------------------------------------------------------------
# 1. Extract and chunk
# ---------------------------------------------------------------------------
def ingest_manuals(pdf_dir: str = PDF_DIR) -> tuple[list[str], list[dict]]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    texts, metadatas = [], []

    pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
    if not pdf_files:
        raise SystemExit(f"No PDF files found in {pdf_dir}")

    for filename in pdf_files:
        print(f"  Reading {filename} ...")
        doc = fitz.open(os.path.join(pdf_dir, filename))
        full_text = "".join(page.get_text() for page in doc)
        chunks = splitter.split_text(full_text)
        texts.extend(chunks)
        metadatas.extend([{"source": filename}] * len(chunks))

    return texts, metadatas


# ---------------------------------------------------------------------------
# 2. Embed and persist
# ---------------------------------------------------------------------------
def _chroma_has_data(chroma_dir: str) -> bool:
    """Return True if a non-empty ChromaDB already exists at chroma_dir."""
    sqlite_path = os.path.join(chroma_dir, "chroma.sqlite3")
    return os.path.isfile(sqlite_path) and os.path.getsize(sqlite_path) > 0


def build_vectorstore(force: bool = False) -> None:
    print(f"Embedding model : {MODEL_EMBED}")
    print(f"PDF source      : {os.path.abspath(PDF_DIR)}")
    print(f"ChromaDB target : {os.path.abspath(CHROMA_DIR)}\n")

    if _chroma_has_data(CHROMA_DIR) and not force:
        print(
            "Vector store already exists — skipping ingestion to avoid quota spend.\n"
            "Run with --force to rebuild from scratch."
        )
        return

    if force and os.path.isdir(CHROMA_DIR):
        print("--force: removing existing vector store...")
        shutil.rmtree(CHROMA_DIR)

    texts, metadatas = ingest_manuals()
    print(f"\nTotal chunks    : {len(texts)}")
    print("Embedding with Vertex AI (this uses text-embedding-004 quota)...")

    # VertexAIEmbeddings uses Application Default Credentials — no API key needed.
    # Two limits apply per API call:
    #   - Max 250 instances (chunks)
    #   - Max 20,000 tokens total  (~267 tokens/chunk → safe limit ~74 chunks)
    # Use 50 to stay well clear of both.
    BATCH_SIZE = 50
    embeddings = VertexAIEmbeddings(model_name=MODEL_EMBED)

    # Create the collection with the first batch, then append the rest.
    db = Chroma.from_texts(
        texts=texts[:BATCH_SIZE],
        embedding=embeddings,
        metadatas=metadatas[:BATCH_SIZE],
        persist_directory=CHROMA_DIR,
    )
    for i in range(BATCH_SIZE, len(texts), BATCH_SIZE):
        batch_end = i + BATCH_SIZE
        print(f"  ...batch {i}–{min(batch_end, len(texts))} of {len(texts)}")
        db.add_texts(
            texts=texts[i:batch_end],
            metadatas=metadatas[i:batch_end],
        )

    print(f"\nDone. Vector store written to: {os.path.abspath(CHROMA_DIR)}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest PDFs into ChromaDB via Vertex AI embeddings.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Delete and rebuild the vector store even if one already exists.",
    )
    args = parser.parse_args()
    build_vectorstore(force=args.force)