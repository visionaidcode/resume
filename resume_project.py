# --------------------------------------------------------
# resume_builder.py  (Core Logic)
# --------------------------------------------------------

import os
import hashlib
import traceback
import pdfplumber
from dotenv import load_dotenv
from pymongo import MongoClient
from openai import OpenAI

# --------------------------------------------------------
# Load environment variables
# --------------------------------------------------------
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MONGO_URI = os.getenv("MONGO_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "visionaid")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "resume_embeddings")
VECTOR_INDEX_NAME = os.getenv("VECTOR_INDEX_NAME", "vector_index")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", 3072))
DEFAULT_K = 3
DEFAULT_TOP_K_CONTEXT = 3

# --------------------------------------------------------
# Setup Clients
# --------------------------------------------------------
client = OpenAI(api_key=OPENAI_API_KEY)
mongo_client = MongoClient(MONGO_URI)
db = mongo_client[DATABASE_NAME]
collection = db[COLLECTION_NAME]

# --------------------------------------------------------
# Helpers
# --------------------------------------------------------
def compute_hash(text: str) -> str:
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def chunk_text(text, chunk_size=2000):  # smaller chunks for better context
    chunks, current = [], ""
    for line in text.splitlines():
        if len(current) + len(line) < chunk_size:
            current += line + " "
        else:
            chunks.append(current.strip())
            current = line + " "
    if current:
        chunks.append(current.strip())
    return chunks

# --------------------------------------------------------
# Process PDFs
# --------------------------------------------------------
def process_pdfs(resumes_folder="resumes"):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    resumes_path = os.path.join(script_dir, resumes_folder)

    if not os.path.exists(resumes_path):
        print(f"❌ Folder not found: {resumes_path}")
        return

    pdf_files = [f for f in os.listdir(resumes_path) if f.lower().endswith(".pdf")]
    if not pdf_files:
        print(f"❌ No PDF files found in {resumes_path}")
        return

    for pdf_file in pdf_files:
        pdf_path = os.path.join(resumes_path, pdf_file)
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text = "\n".join([page.extract_text() or "" for page in pdf.pages])
        except Exception as e:
            print(f"⚠️ Error reading {pdf_file}: {e}")
            continue

        if not text.strip():
            print(f"⚠️ Skipping {pdf_file} (empty text)")
            continue

        pdf_hash = compute_hash(text)
        existing = collection.find_one({"file_hash": pdf_hash})
        if existing:
            print(f"⏭️ Skipping duplicate: {pdf_file}")
            continue

        text_chunks = chunk_text(text)
        for i, chunk in enumerate(text_chunks, start=1):
            try:
                response = client.embeddings.create(model=EMBEDDING_MODEL, input=chunk)
                embedding = response.data[0].embedding
                collection.insert_one({
                    "filename": pdf_file,
                    "chunk_index": i,
                    "chunk": chunk,
                    "embedding": embedding,
                    "file_hash": pdf_hash
                })
                print(f"✅ Inserted chunk {i} from {pdf_file}")
            except Exception as e:
                print(f"⚠️ Error embedding chunk {i}: {e}")

# --------------------------------------------------------
# Create Embedding for Query
# --------------------------------------------------------
def create_query_embedding(query_text):
    try:
        resp = client.embeddings.create(model=EMBEDDING_MODEL, input=query_text)
        emb = resp.data[0].embedding
        print(f"✅ Query embedding created ({len(emb)} dimensions)")
        return emb
    except Exception as e:
        print("⚠️ embeddings.create failed:", e)
        raise

# --------------------------------------------------------
# Vector Search
# --------------------------------------------------------
def vector_search(query_emb, k=DEFAULT_K):
    print("\n🚀 Running vector search...")
    print("Index name:", VECTOR_INDEX_NAME)
    print("Embedding length:", len(query_emb))

    pipeline = [
        {
            "$vectorSearch": {
                "index": VECTOR_INDEX_NAME,
                "path": "embedding",
                "queryVector": query_emb,
                "numCandidates": 100,
                "limit": k
            }
        },
        {
            "$project": {
                "_id": 0,
                "chunk": 1,
                "score": {"$meta": "vectorSearchScore"}
            }
        }
    ]

    try:
        results = list(collection.aggregate(pipeline))
        print(f"🔍 Found {len(results)} matching chunks.")
        for r in results:
            print("Score:", r.get("score"), "→", r.get("chunk", "")[:120])
        return results
    except Exception as e:
        print("❌ Error in vector search:", e)
        traceback.print_exc()
        return []

# --------------------------------------------------------
# Build Context
# --------------------------------------------------------
def build_context(results, top_k=DEFAULT_TOP_K_CONTEXT):
    if not results:
        return ""
    parts = []
    for i, doc in enumerate(results[:top_k], start=1):
        chunk = doc.get("chunk", "")
        score = doc.get("score", 0)
        parts.append(f"--- Chunk {i} (score: {score:.4f}) ---\n{chunk}\n")
    return "\n".join(parts)

# --------------------------------------------------------
# Call LLM
# --------------------------------------------------------
def call_llm(query, context):
    messages = [
        {"role": "system", "content": "You are a precise and concise assistant.""Answer ONLY using the information in the context. "
                "If the question asks for specific data such as an email, phone number, or address, "
                "return ONLY that value exactly as it appears in the context, without extra words."
                "If the answer is not found, reply with: 'No relevant information found.'"
            },
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"}
    ]
    try:
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            max_tokens=150,
            temperature=0.0
        )
        ans = resp.choices[0].message.content.strip()
        print("🧠 LLM Answer:", ans)
        return ans
    except Exception as e:
        print("⚠️ LLM call failed:", e)
        return "LLM failed to generate a response."

# --------------------------------------------------------
# Script Entry
# --------------------------------------------------------
if __name__ == '__main__':
    print("Processing PDFs...")
    process_pdfs()
    print("✅ PDF processing complete.")
