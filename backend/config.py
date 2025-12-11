import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    print("WARNING: GROQ_API_KEY is not set.")

# Model Constants
MODEL_OUTLINE_1 = "llama-3.3-70b-versatile"
MODEL_OUTLINE_2 = "meta-llama/llama-4-scout-17b-16e-instruct"
MODEL_OUTLINE_3 = "qwen/qwen3-32b"
MODEL_OUTLINE_4 = "openai/gpt-oss-20b"
MODEL_AGGREGATOR = "openai/gpt-oss-120b"

# Section Writers - Dedicated models for different parts
MODEL_WRITER_SIMPLE = "llama-3.1-8b-instant" 
MODEL_WRITER_MEDIUM = "meta-llama/llama-4-scout-17b-16e-instruct"
MODEL_WRITER_COMPLEX = "llama-3.3-70b-versatile"

# Report Structure Models - Each handles a specific part
MODEL_INTRO_WRITER = "llama-3.3-70b-versatile"      # Writes introduction
MODEL_CONCLUSION_WRITER = "llama-3.3-70b-versatile"  # Writes conclusion  
MODEL_SUMMARY_WRITER = "llama-3.3-70b-versatile"     # Writes executive summary
MODEL_MERGER = "meta-llama/llama-4-maverick-17b-128e-instruct"  # Final polish/stitch

# Persistence
CHROMA_PATH = os.path.join(os.getcwd(), "data/chroma_db")
# Use local model path to avoid SSL issues in corporate environments
EMBEDDING_MODEL = os.path.join(os.path.dirname(__file__), "models", "all-MiniLM-L6-v2") 