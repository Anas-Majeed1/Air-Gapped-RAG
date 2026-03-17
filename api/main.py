import os
import sys
import time
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Add parent directory to path so we can import utils
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.vector_store import FaissVectorStore
from utils.llm import LocalLLM

# Models for request/response
class QueryRequest(BaseModel):
    query: str = Field(..., description="User query")
    use_rag: bool = Field(True, description="Whether to use RAG or just the LLM")
    max_context_docs: int = Field(4, description="Maximum number of context documents to retrieve")
    temperature: float = Field(0.7, description="Temperature for generation")
    max_tokens: int = Field(512, description="Maximum tokens to generate")

class QueryResponse(BaseModel):
    answer: str = Field(..., description="Generated answer")
    context: Optional[List[Dict[str, Any]]] = Field(None, description="Context used for generation")
    processing_time: float = Field(..., description="Processing time in seconds")

# Initialize the application
app = FastAPI(
    title="Air-Gapped RAG API",
    description="API for air-gapped RAG system using Llama, SentenceTransformers, and FAISS",
    version="1.0.0",
)

# Add CORS middleware to allow cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Dependency to get vector store
def get_vector_store():
    try:
        return FaissVectorStore()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load vector store: {str(e)}")

# Dependency to get LLM
def get_llm():
    try:
        return LocalLLM()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load LLM: {str(e)}")

# Routes
@app.get("/")
async def root():
    return {"message": "Air-Gapped RAG API is running"}

@app.post("/query", response_model=QueryResponse)
async def query(
    request: QueryRequest,
    vector_store: FaissVectorStore = Depends(get_vector_store),
    llm: LocalLLM = Depends(get_llm)
):
    """
    Process a user query using the RAG system.
    """
    start_time = time.time()
    
    try:
        # Get context from vector store if RAG is enabled
        context = None
        if request.use_rag:
            context = vector_store.similarity_search(
                request.query, 
                k=request.max_context_docs
            )
        
        # Generate answer using LLM
        answer = llm.generate_response(
            prompt=request.query,
            context=context,
            max_new_tokens=request.max_tokens,
            temperature=request.temperature
        )
        
        # Calculate processing time
        processing_time = time.time() - start_time
        
        return QueryResponse(
            answer=answer,
            context=context,
            processing_time=processing_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

# Health check endpoint
@app.get("/health")
async def health():
    return {"status": "healthy"} 