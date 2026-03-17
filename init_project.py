import os
import sys

def create_directories():
    """Create the necessary directories for the project."""
    # List of directories to create
    directories = [
        "api",
        "app",
        "app/models",
        "app/models/llm",
        "app/models/embeddings",
        "documents",
        "utils",
    ]
    
    # Create each directory
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"Created directory: {directory}")

def check_dependencies():
    """Check if all required packages are installed."""
    try:
        import fastapi
        import uvicorn
        import streamlit
        import langchain
        import faiss
        import sentence_transformers
        import torch
        import transformers
        import pypdf
        print("All required packages are installed.")
        return True
    except ImportError as e:
        print(f"Missing dependency: {str(e)}")
        print("Please run 'pip install -r requirements.txt' to install all dependencies.")
        return False

def create_placeholder_files():
    """Create placeholder files in the documents directory."""
    if not os.path.exists("documents/sample.txt"):
        with open("documents/sample.txt", "w") as f:
            f.write("This is a sample document for testing.\n\nAdd your own documents to this folder.")
        print("Created placeholder document file.")

def print_next_steps():
    """Print instructions for next steps."""
    print("\nProject directories created successfully!")
    print("\nNext steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Download models: python download_models.py")
    print("3. Add your documents to the 'documents' folder")
    print("4. Ingest documents: python -m utils.ingest")
    print("5. Start the system: python run_system.py")

if __name__ == "__main__":
    print("Initializing Air-Gapped RAG System")
    print("=================================")
    
    # Create the directory structure
    create_directories()
    
    # Create placeholder files
    create_placeholder_files()
    
    # Check dependencies
    check_dependencies()
    
    # Print next steps
    print_next_steps() 