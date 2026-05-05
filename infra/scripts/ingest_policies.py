import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from dotenv import load_dotenv
load_dotenv()

import chromadb
from chromadb.config import Settings

POLICIES_DIR = "data/policies"
CHROMA_PATH  = os.getenv("CHROMA_PATH", "./data/embeddings")

def chunk_text(text, size=600, overlap=100):
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        start += size - overlap
    return chunks

def ingest():
    os.makedirs(CHROMA_PATH, exist_ok=True)

    # Use new chromadb 0.5.x API
    client = chromadb.PersistentClient(path=os.path.abspath(CHROMA_PATH))

    # Delete and recreate collection to avoid schema conflicts
    try:
        client.delete_collection("policy_docs")
        print("  Cleared existing collection")
    except Exception:
        pass

    col   = client.create_collection("policy_docs")
    total = 0

    for fname in os.listdir(POLICIES_DIR):
        if not fname.endswith(".md"):
            continue
        text   = open(os.path.join(POLICIES_DIR, fname)).read()
        chunks = chunk_text(text)
        ids    = [f"{fname}-chunk-{i}" for i in range(len(chunks))]
        metas  = [{"source": fname, "chunk_index": i} for i in range(len(chunks))]
        col.upsert(documents=chunks, ids=ids, metadatas=metas)
        total += len(chunks)
        print(f"  {fname}: {len(chunks)} chunks")

    print(f"Ingested {total} total chunks into ChromaDB")

if __name__ == "__main__":
    ingest()