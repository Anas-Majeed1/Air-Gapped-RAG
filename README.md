# Air-Gapped RAG System

A completely air-gapped Retrieval Augmented Generation (RAG) system that works without an internet connection. Once you've downloaded the required models, this system provides a secure way to query your documents using LLM technology without any external API calls.

## Features

- **Fully Air-Gapped**: Works completely offline after initial model downloads
- **Document Ingestion**: Processes PDF and text documents using LangChain
- **Vector Storage**: Uses FAISS for efficient similarity search
- **Local LLM**: Runs Llama 2 locally for generating responses
- **Local Embeddings**: Uses Sentence Transformers for document embeddings
- **FastAPI Backend**: Provides a clean API for the RAG system
- **Streamlit Frontend**: User-friendly chat interface

## System Requirements

- Python 3.8+
- 8GB+ RAM (16GB+ recommended)
- GPU recommended but not required
- Sufficient disk space for models (~10GB)

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/air-gapped-rag.git
   cd air-gapped-rag
   ```

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Download the required models (this requires internet connection and is a one-time step):
   ```bash
   python download_models.py
   ```

## Preparing Documents

1. Place your PDF and text documents in the `documents` directory.

2. Ingest the documents to create the vector store:
   ```bash
   python -m utils.ingest
   ```

## Running the System

Run the entire system with a single command:
```bash
python run_system.py
```

This will start both the FastAPI backend and Streamlit frontend, and open your browser to the web interface automatically.

- FastAPI backend: http://localhost:8000
- Streamlit frontend: http://localhost:8501

## Security Considerations

This system is designed to be air-gapped, but you should still follow best security practices:

1. **Network Isolation**: After downloading the models, disconnect the machine from the internet or run in an isolated network.
2. **Access Control**: Limit physical and network access to the machine running the system.
3. **Sensitive Documents**: Be cautious with sensitive information, as it will be stored on disk in the vector store.
4. **Updated Dependencies**: Use the latest secure versions of all dependencies.

## Advanced Usage

### API Endpoints

The FastAPI backend provides the following endpoints:

- `GET /`: Root endpoint (health check)
- `GET /health`: Health check endpoint
- `POST /query`: Main query endpoint for RAG

Example query:
```json
{
  "query": "What is the capital of France?",
  "use_rag": true,
  "max_context_docs": 4,
  "temperature": 0.7,
  "max_tokens": 512
}
```

### Configuration

You can modify the following settings in the respective files:

- **LLM Model**: Change `LLM_MODEL_ID` in `utils/llm.py`
- **Embedding Model**: Change `EMBEDDING_MODEL_ID` in `utils/vector_store.py`
- **Chunk Size**: Modify `CHUNK_SIZE` and `CHUNK_OVERLAP` in `utils/ingest.py`

## Troubleshooting

### Common Issues

1. **Out of Memory**: Try a smaller/more quantized model or reduce batch sizes.
2. **Model Loading Errors**: Ensure the model was downloaded correctly and the path is correct.
3. **Document Ingestion Fails**: Check document format compatibility and disk space.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Llama by Meta
- Sentence Transformers by UKPLab
- LangChain
- FAISS by Facebook Research
- FastAPI and Streamlit 