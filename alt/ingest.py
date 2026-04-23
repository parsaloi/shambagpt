"""
alt/ingest.py — One-time ingestion script for the Ollama alternative backend.

Reads the same PDF files from ../data/ as extract_text.py but embeds them
with bge-m3 (via Ollama) into a separate ../chroma_db_ollama directory.

Run once before starting alt/main.py:

    # Make sure Ollama is running and bge-m3 is pulled:
    #   ollama pull bge-m3

    # From the repo root:
    python alt/ingest.py
"""

import os
import re
import fitz  # PyMuPDF
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings

SCRIPT_DIR = os.path.dirname(__file__)
PDF_DIR    = os.path.join(SCRIPT_DIR, "..", "data")
CHROMA_DIR = os.path.join(SCRIPT_DIR, "..", "chroma_db_ollama")
MODEL_EMBED = "bge-m3"

# Minimum printable characters a chunk must contain to be embedded.
# Filters out header/footer fragments, page numbers, and garbled extractions.
MIN_CHUNK_CHARS = 40


def _clean(text: str) -> str:
    """
    Remove characters that cause bge-m3/Ollama to return NaN embeddings:
    - Null bytes and other C0/C1 control characters (except newline/tab)
    - Ligatures and private-use Unicode that PyMuPDF sometimes emits
    - Collapse runs of whitespace to a single space
    """
    # Strip null bytes and non-printable control characters (keep \n \t)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", " ", text)
    # Remove Unicode private-use area characters (U+E000–U+F8FF) — PDF ligatures
    text = re.sub(r"[\ue000-\uf8ff]", "", text)
    # Collapse excessive whitespace
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def ingest():
    print(f"Embedding model : {MODEL_EMBED}")
    print(f"PDF source      : {os.path.abspath(PDF_DIR)}")
    print(f"ChromaDB target : {os.path.abspath(CHROMA_DIR)}\n")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    texts, metadatas = [], []
    skipped = 0

    pdf_files = [f for f in os.listdir(PDF_DIR) if f.endswith(".pdf")]
    if not pdf_files:
        raise SystemExit(f"No PDF files found in {PDF_DIR}")

    for filename in pdf_files:
        print(f"  Reading {filename} ...")
        doc = fitz.open(os.path.join(PDF_DIR, filename))
        full_text = "".join(page.get_text() for page in doc)
        raw_chunks = splitter.split_text(full_text)
        for chunk in raw_chunks:
            cleaned = _clean(chunk)
            if len(cleaned) < MIN_CHUNK_CHARS:
                skipped += 1
                continue
            texts.append(cleaned)
            metadatas.append({"source": filename})

    print(f"\nTotal chunks    : {len(texts)}  (skipped {skipped} degenerate chunks)")
    print("Embedding with bge-m3 — embedding one chunk at a time to isolate any NaN failures...")

    embeddings = OllamaEmbeddings(model=MODEL_EMBED)

    # Embed chunk-by-chunk so a single bad chunk doesn't abort the whole run.
    # bge-m3 occasionally returns NaN for chunks with unusual Unicode even after
    # cleaning; catching per-chunk lets us skip those and log them for inspection.
    good_texts, good_metas = [], []
    embed_errors = 0
    for idx, (text, meta) in enumerate(zip(texts, metadatas)):
        try:
            embeddings.embed_query(text)   # probe: raises if NaN
            good_texts.append(text)
            good_metas.append(meta)
        except Exception as exc:
            embed_errors += 1
            print(f"  [skip] chunk {idx} from {meta['source']}: {exc}")
        if (idx + 1) % 50 == 0:
            print(f"  ...probed {idx + 1}/{len(texts)} chunks")

    print(f"\nProbe complete: {len(good_texts)} embeddable, {embed_errors} skipped")
    print("Writing to ChromaDB...")

    # Now add all clean chunks in one shot (they are pre-validated).
    Chroma.from_texts(
        texts=good_texts,
        embedding=embeddings,
        metadatas=good_metas,
        persist_directory=CHROMA_DIR,
    )

    print(f"\nDone. Vector store written to: {os.path.abspath(CHROMA_DIR)}")


if __name__ == "__main__":
    ingest()
