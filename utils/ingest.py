import os
import faiss
import pickle
import numpy as np
from tqdm import tqdm
from typing import List, Dict, Any
from langchain.docstore.document import Document
from langchain.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter

from sentence_transformers import SentenceTransformer

# Constants
DOCUMENTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "documents")
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "models")
VECTOR_DB_PATH = os.path.join(MODELS_DIR, "faiss_index")
EMBEDDINGS_CACHE_DIR = os.path.join(MODELS_DIR, "embeddings")
EMBEDDING_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

def load_documents() -> List[Document]:
    """Load documents from the documents directory."""
    documents = []
    
    for file in os.listdir(DOCUMENTS_DIR):
        file_path = os.path.join(DOCUMENTS_DIR, file)
        
        if file.endswith('.pdf'):
            loader = PyPDFLoader(file_path)
            documents.extend(loader.load())
        elif file.endswith('.txt'):
            loader = TextLoader(file_path)
            documents.extend(loader.load())
        else:
            print(f"Unsupported file format: {file}")
    
    return documents

def split_documents(documents: List[Document]) -> List[Document]:
    """Split documents into chunks."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""]
    )
    
    return text_splitter.split_documents(documents)

def get_embedding_model():
    """Load the embedding model from local cache."""
    return SentenceTransformer(EMBEDDING_MODEL_ID, cache_folder=EMBEDDINGS_CACHE_DIR)

def create_faiss_index(documents: List[Document]) -> None:
    """Create FAISS index from documents."""
    os.makedirs(os.path.dirname(VECTOR_DB_PATH), exist_ok=True)
    
    # Load embedding model
    print("Loading embedding model...")
    embedding_model = get_embedding_model()
    
    # Extract texts and their metadata
    texts = [doc.page_content for doc in documents]
    metadatas = [doc.metadata for doc in documents]
    
    # Generate embeddings
    print("Generating embeddings...")
    embeddings = []
    batch_size = 32
    for i in tqdm(range(0, len(texts), batch_size)):
        batch_texts = texts[i:i+batch_size]
        batch_embeddings = embedding_model.encode(batch_texts)
        embeddings.extend(batch_embeddings)
    
    # Convert to numpy array
    embeddings_np = np.array(embeddings).astype('float32')
    
    # Create FAISS index
    print("Creating FAISS index...")
    dimension = embeddings_np.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings_np)
    
    # Save index and associated data
    print(f"Saving index to {VECTOR_DB_PATH}")
    faiss.write_index(index, f"{VECTOR_DB_PATH}.index")
    
    # Save the texts and metadata separately
    with open(f"{VECTOR_DB_PATH}_texts.pkl", "wb") as f:
        pickle.dump(texts, f)
    
    with open(f"{VECTOR_DB_PATH}_metadata.pkl", "wb") as f:
        pickle.dump(metadatas, f)
    
    print(f"Successfully created FAISS index with {len(documents)} chunks")

def ingest_documents() -> None:
    """Main ingestion function."""
    print("Starting document ingestion process...")
    
    # Load and split documents
    print("Loading documents...")
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")
    
    print("Splitting documents into chunks...")
    chunks = split_documents(documents)
    print(f"Created {len(chunks)} chunks")
    
    # Create FAISS index
    create_faiss_index(chunks)
    
    print("Document ingestion complete!")

if __name__ == "__main__":
    ingest_documents() 