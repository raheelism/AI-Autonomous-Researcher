import os
import ssl
import asyncio
import httpx
from duckduckgo_search import DDGS
import trafilatura
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
from backend.config import CHROMA_PATH, EMBEDDING_MODEL

# Workaround for SSL certificate issues in corporate environments
os.environ['CURL_CA_BUNDLE'] = ''
os.environ['HF_HUB_DISABLE_SSL_VERIFY'] = '1'
os.environ['REQUESTS_CA_BUNDLE'] = ''
ssl._create_default_https_context = ssl._create_unverified_context

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Ensure data directories exist
os.makedirs(os.path.join(os.getcwd(), "data/raw_html"), exist_ok=True)
os.makedirs(os.path.join(os.getcwd(), "data/cleaned"), exist_ok=True)
os.makedirs(CHROMA_PATH, exist_ok=True)

# Initialize Embedding Model (Lazy load could be better but this is fine)
print(f"Loading embedding model: {EMBEDDING_MODEL}...")
try:
    embedder = SentenceTransformer(EMBEDDING_MODEL)
except Exception as e:
    print(f"Error loading embedding model: {e}")
    # Fallback to local path if provided by user manually?
    raise e

# Initialize ChromaDB
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection_name = "research_context"

async def perform_search(keywords: list[str], max_results: int = 10) -> list[dict]:
    """Perform web search with SSL verification disabled for corporate environments.
    
    Args:
        keywords: List of search keywords
        max_results: Maximum results per keyword (default 10)
    
    Returns:
        List of search results with url, title, snippet
    """
    results = []
    print(f"Searching for {len(keywords)} keywords with {max_results} results each...")
    
    # Use DDGS with custom httpx client that disables SSL verification
    try:
        with DDGS(verify=False) as ddgs:
            for keyword in keywords:
                try:
                    def search_sync(k):
                        return list(ddgs.text(k, max_results=max_results))
                    
                    k_results = await asyncio.to_thread(search_sync, keyword)
                    
                    for r in k_results:
                        results.append({
                            "url": r["href"],
                            "title": r["title"],
                            "snippet": r["body"]
                        })
                except Exception as e:
                    print(f"Error searching for {keyword}: {e}")
    except TypeError:
        # Fallback for older DDGS versions that don't support verify parameter
        with DDGS() as ddgs:
            for keyword in keywords:
                try:
                    def search_sync(k):
                        return list(ddgs.text(k, max_results=max_results))
                    
                    k_results = await asyncio.to_thread(search_sync, keyword)
                    
                    for r in k_results:
                        results.append({
                            "url": r["href"],
                            "title": r["title"],
                            "snippet": r["body"]
                        })
                except Exception as e:
                    print(f"Error searching for {keyword}: {e}")
    
    # Deduplicate by URL
    seen_urls = set()
    unique_results = []
    for r in results:
        if r["url"] not in seen_urls:
            seen_urls.add(r["url"])
            unique_results.append(r)
    
    return unique_results

async def scrape_url(url: str) -> dict:
    """Scrape URL with SSL verification disabled."""
    print(f"Scraping {url}...")
    try:
        # Use httpx with SSL disabled for scraping
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.get(url)
            if response.status_code == 200:
                text = trafilatura.extract(response.text)
                if text:
                    return {"url": url, "content": text}
    except Exception as e:
        print(f"Failed to scrape {url}: {e}")
    return None

def index_documents(documents: list[dict], run_id: str):
    # Create or get collection for this run
    collection = chroma_client.get_or_create_collection(name=f"run_{run_id}")
    
    ids = []
    embeddings = []
    metadatas = []
    documents_text = []
    
    for i, doc in enumerate(documents):
        text = doc["content"]
        url = doc["url"]
        
        # Simple chunking
        chunk_size = 1000
        overlap = 100
        start = 0
        
        chunk_idx = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            ids.append(f"{url}_{chunk_idx}")
            documents_text.append(chunk)
            metadatas.append({"url": url, "chunk_index": chunk_idx})
            
            start += (chunk_size - overlap)
            chunk_idx += 1
            
    if documents_text:
        print(f"Embedding {len(documents_text)} chunks...")
        embeddings = embedder.encode(documents_text).tolist()
        collection.add(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents_text
        )

def query_vector_db(query: str, run_id: str, n_results: int = 3) -> list[str]:
    try:
        collection = chroma_client.get_collection(name=f"run_{run_id}")
        query_embedding = embedder.encode([query]).tolist()
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=n_results
        )
        # results['documents'] is a list of lists (one list per query)
        if results['documents']:
            return results['documents'][0]
    except Exception as e:
        print(f"Error querying DB: {e}")
    return []
