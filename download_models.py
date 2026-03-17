import os
import torch
from huggingface_hub import snapshot_download
from transformers import AutoTokenizer, AutoModelForCausalLM
from sentence_transformers import SentenceTransformer

# Set cache directories for models
MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "models")
LLM_CACHE_DIR = os.path.join(MODELS_DIR, "llm")
EMBEDDING_CACHE_DIR = os.path.join(MODELS_DIR, "embeddings")

# Create directories if they don't exist
os.makedirs(LLM_CACHE_DIR, exist_ok=True)
os.makedirs(EMBEDDING_CACHE_DIR, exist_ok=True)

# Define model IDs
LLM_MODEL_ID = "TheBloke/Llama-2-7B-GGUF" # Using GGUF format for compatibility
EMBEDDING_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"

def download_llm():
    """Download the LLM model files"""
    print(f"Downloading LLM model: {LLM_MODEL_ID}")
    
    # Use snapshot_download to get all model files
    snapshot_download(
        repo_id=LLM_MODEL_ID,
        local_dir=LLM_CACHE_DIR,
        local_dir_use_symlinks=False
    )
    
    print(f"LLM model downloaded to {LLM_CACHE_DIR}")

def download_embedding_model():
    """Download the embedding model"""
    print(f"Downloading embedding model: {EMBEDDING_MODEL_ID}")
    
    # Load model to cache it
    model = SentenceTransformer(EMBEDDING_MODEL_ID, cache_folder=EMBEDDING_CACHE_DIR)
    
    print(f"Embedding model downloaded to {EMBEDDING_CACHE_DIR}")

if __name__ == "__main__":
    print("Starting downloads of models for air-gapped usage...")
    download_llm()
    download_embedding_model()
    print("All models have been downloaded successfully.") 