import os
import fitz  # PyMuPDF
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_google_vertexai import VertexAIEmbeddings

# 1. Extract and Chunk
def ingest_manuals(pdf_dir="data/"):
    documents = []
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    
    for file in os.listdir(pdf_dir):
        if file.endswith(".pdf"):
            doc = fitz.open(os.path.join(pdf_dir, file))
            text = ""
            for page in doc:
                text += page.get_text()
            
            # Split and add metadata
            chunks = splitter.split_text(text)
            for chunk in chunks:
                documents.append({"text": chunk, "metadata": {"source": file}})
    return documents

# 2. Store in Chroma using Google Cloud Credits
# embeddings = VertexAIEmbeddings(model_name="text-embedding-004")
# You'll need documents = ingest_manuals() here
# vector_db = Chroma.from_texts(texts=[d['text'] for d in documents], ...)