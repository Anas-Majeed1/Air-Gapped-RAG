import os
import sys
import subprocess
import time
import webbrowser
from threading import Thread

def check_directory_structure():
    """Check if all necessary directories and files exist."""
    # Check necessary directories
    required_dirs = ["app", "app/models", "documents", "utils", "api"]
    for dir_path in required_dirs:
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
            print(f"Created directory: {dir_path}")
    
    # Check if models are downloaded
    models_dir = os.path.join("app", "models")
    llm_dir = os.path.join(models_dir, "llm")
    embedding_dir = os.path.join(models_dir, "embeddings")
    
    if not os.path.exists(llm_dir) or not os.path.exists(embedding_dir):
        print("Warning: Model directories not found. You need to download the models first.")
        print("Run 'python download_models.py' to download the required models.")
        return False
    
    return True

def run_fastapi():
    """Run the FastAPI server."""
    try:
        print("Starting FastAPI server...")
        subprocess.run(
            ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"],
            check=True
        )
    except KeyboardInterrupt:
        print("FastAPI server stopped by user.")
    except Exception as e:
        print(f"Error running FastAPI server: {str(e)}")

def run_streamlit():
    """Run the Streamlit app."""
    try:
        print("Starting Streamlit app...")
        subprocess.run(
            ["streamlit", "run", "app/streamlit_app.py", "--server.port", "8501"],
            check=True
        )
    except KeyboardInterrupt:
        print("Streamlit app stopped by user.")
    except Exception as e:
        print(f"Error running Streamlit app: {str(e)}")

def open_browser():
    """Open web browser to Streamlit app after a delay."""
    time.sleep(5)
    try:
        print("Opening Streamlit UI in web browser...")
        webbrowser.open("http://localhost:8501")
    except Exception as e:
        print(f"Error opening browser: {str(e)}")
        print("Please manually navigate to http://localhost:8501 in your browser.")

if __name__ == "__main__":
    print("Air-Gapped RAG System Startup")
    print("=============================")
    
    # Check directories and model files
    if not check_directory_structure():
        print("Please fix the issues and run again.")
        sys.exit(1)
    
    # Check for documents
    docs_dir = "documents"
    if len(os.listdir(docs_dir)) == 0:
        print("Warning: No documents found in the 'documents' directory.")
        print("Please add some PDF or text files to the documents directory.")
    
    # Check if the vector store exists
    vector_store_path = os.path.join("app", "models", "faiss_index.index")
    if not os.path.exists(vector_store_path):
        print("Warning: Vector store not found. You need to ingest documents first.")
        print("Run 'python -m utils.ingest' to ingest your documents.")
        user_input = input("Would you like to continue anyway? (y/n): ")
        if user_input.lower() != 'y':
            sys.exit(0)
    
    # Start servers in threads
    fastapi_thread = Thread(target=run_fastapi)
    streamlit_thread = Thread(target=run_streamlit)
    browser_thread = Thread(target=open_browser)
    
    # Start as daemon threads so they exit when the main program exits
    fastapi_thread.daemon = True
    streamlit_thread.daemon = True
    browser_thread.daemon = True
    
    fastapi_thread.start()
    streamlit_thread.start()
    browser_thread.start()
    
    try:
        # Keep the main thread running to allow the daemon threads to continue
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down the system...")
        print("Please wait for all processes to terminate.") 