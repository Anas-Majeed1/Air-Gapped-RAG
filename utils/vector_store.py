import os
import faiss
import pickle
import numpy as np
from typing import List, Dict, Any, Tuple

from sentence_transformers import SentenceTransformer

# Constants
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "models")
VECTOR_DB_PATH = os.path.join(MODELS_DIR, "faiss_index")
EMBEDDINGS_CACHE_DIR = os.path.join(MODELS_DIR, "embeddings")
EMBEDDING_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"

class FaissVectorStore:
    """Class to handle FAISS vector store operations."""
    
    def __init__(self):
        self.index = None
        self.texts = None
        self.metadatas = None
        self.embedding_model = None
        self.load_resources()
        
    def load_resources(self) -> None:
        """Load the FAISS index and related data."""
        # Load embedding model
        self.embedding_model = SentenceTransformer(
            EMBEDDING_MODEL_ID, 
            cache_folder=EMBEDDINGS_CACHE_DIR
        )
        
        # Load FAISS index
        index_path = f"{VECTOR_DB_PATH}.index"
        if not os.path.exists(index_path):
            raise FileNotFoundError(f"FAISS index not found at {index_path}. Run ingestion first.")
        
        self.index = faiss.read_index(index_path)
        
        # Load texts and metadata
        with open(f"{VECTOR_DB_PATH}_texts.pkl", "rb") as f:
            self.texts = pickle.load(f)
        
        with open(f"{VECTOR_DB_PATH}_metadata.pkl", "rb") as f:
            self.metadatas = pickle.load(f)
    
    def similarity_search(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        """
        Search for similar documents to the query.
        
        Args:
            query: The query string
            k: Number of results to return
            
        Returns:
            List of documents with their content and metadata
        """
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query])[0].astype('float32')
        query_embedding = np.array([query_embedding])
        
        # Search in FAISS
        distances, indices = self.index.search(query_embedding, k)
        
        # Format results
        results = []
        for i, idx in enumerate(indices[0]):
            if idx == -1:  # FAISS returns -1 if there are not enough results
                continue
                
            results.append({
                "content": self.texts[idx],
                "metadata": self.metadatas[idx],
                "score": float(distances[0][i])
            })
            
        return results 