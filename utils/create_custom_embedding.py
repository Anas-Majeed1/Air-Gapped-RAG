import os
import sys
import torch
import numpy as np
from typing import List, Dict, Any
from torch.utils.data import Dataset, DataLoader
from sentence_transformers import SentenceTransformer, InputExample, losses
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Constants
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "models")
EMBEDDING_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDINGS_CACHE_DIR = os.path.join(MODELS_DIR, "embeddings")
CUSTOM_MODEL_PATH = os.path.join(MODELS_DIR, "custom_embeddings")
DOCUMENTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "documents")

class DocumentPairsDataset(Dataset):
    """Dataset for training sentence embeddings with document pairs."""
    
    def __init__(self, document_texts: List[str], num_pairs: int = 1000):
        self.document_texts = document_texts
        self.num_pairs = min(num_pairs, len(document_texts) * 10)
        self.examples = self._create_pairs()
        
    def _create_pairs(self) -> List[InputExample]:
        """Create pairs of sentences for training."""
        examples = []
        
        # Split documents into sentences
        import re
        sentences = []
        for doc in self.document_texts:
            # Simple sentence splitting by common punctuation
            doc_sentences = re.split(r'(?<=[.!?])\s+', doc)
            sentences.extend([s.strip() for s in doc_sentences if len(s.strip()) > 20])
        
        # Use unique sentences
        sentences = list(set(sentences))
        
        if len(sentences) < 10:
            raise ValueError("Not enough sentences found in documents. Need at least 10 sentences.")
        
        # Create similar pairs (sentences from same document should be more similar)
        for i in range(min(self.num_pairs // 2, len(sentences))):
            idx1 = np.random.randint(0, len(sentences))
            # Find a nearby sentence (likely related)
            nearby_range = min(10, len(sentences))
            offset = np.random.randint(1, nearby_range)
            idx2 = (idx1 + offset) % len(sentences)
            
            examples.append(InputExample(
                texts=[sentences[idx1], sentences[idx2]],
                label=0.8 + np.random.random() * 0.2  # High similarity score (0.8-1.0)
            ))
        
        # Create dissimilar pairs (random sentences should be less similar)
        for i in range(min(self.num_pairs // 2, len(sentences))):
            idx1 = np.random.randint(0, len(sentences))
            idx2 = np.random.randint(0, len(sentences))
            # Ensure they're far apart
            while abs(idx1 - idx2) < 20 and len(sentences) > 40:
                idx2 = np.random.randint(0, len(sentences))
                
            examples.append(InputExample(
                texts=[sentences[idx1], sentences[idx2]],
                label=np.random.random() * 0.5  # Low similarity score (0.0-0.5)
            ))
        
        return examples
    
    def __len__(self) -> int:
        return len(self.examples)
    
    def __getitem__(self, idx: int) -> InputExample:
        return self.examples[idx]

def load_document_texts() -> List[str]:
    """Load text from documents in the documents directory."""
    document_texts = []
    
    for file in os.listdir(DOCUMENTS_DIR):
        file_path = os.path.join(DOCUMENTS_DIR, file)
        
        if file.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                document_texts.append(f.read())
        elif file.endswith('.pdf'):
            try:
                from langchain.document_loaders import PyPDFLoader
                loader = PyPDFLoader(file_path)
                pages = loader.load()
                document_texts.append("\n".join([page.page_content for page in pages]))
            except ImportError:
                print("PyPDFLoader not available. Skipping PDF files.")
    
    return document_texts

def fine_tune_embedding_model(
    document_texts: List[str],
    num_pairs: int = 1000,
    batch_size: int = 16,
    epochs: int = 1,
    learning_rate: float = 2e-5
) -> None:
    """Fine-tune the embedding model on the document texts."""
    # Load base model
    print("Loading base embedding model...")
    model = SentenceTransformer(EMBEDDING_MODEL_ID, cache_folder=EMBEDDINGS_CACHE_DIR)
    
    # Create dataset
    print("Creating training dataset from documents...")
    train_dataset = DocumentPairsDataset(document_texts, num_pairs=num_pairs)
    train_dataloader = DataLoader(train_dataset, shuffle=True, batch_size=batch_size)
    
    # Use cosine similarity loss
    train_loss = losses.CosineSimilarityLoss(model)
    
    # Create evaluator
    # Use 10% of the dataset for evaluation
    eval_size = max(10, len(train_dataset) // 10)
    eval_examples = train_dataset.examples[-eval_size:]
    evaluator = EmbeddingSimilarityEvaluator.from_input_examples(eval_examples, name='document-similarity-eval')
    
    # Train the model
    print(f"Training model for {epochs} epochs with {len(train_dataset)} example pairs...")
    model.fit(
        train_objectives=[(train_dataloader, train_loss)],
        evaluator=evaluator,
        epochs=epochs,
        evaluation_steps=100,
        warmup_steps=100,
        output_path=CUSTOM_MODEL_PATH,
        show_progress_bar=True,
        learning_rate=learning_rate
    )
    
    print(f"Model fine-tuning complete. Saved to {CUSTOM_MODEL_PATH}")

def main():
    """Main function to run the custom embedding model creation."""
    os.makedirs(CUSTOM_MODEL_PATH, exist_ok=True)
    
    # Load document texts
    document_texts = load_document_texts()
    
    if not document_texts:
        print("No documents found. Please add documents to the 'documents' directory.")
        return
    
    print(f"Loaded {len(document_texts)} documents for fine-tuning.")
    
    # Fine-tune the model
    fine_tune_embedding_model(document_texts)
    
    print("\nCustom embedding model has been created successfully.")
    print(f"Model saved to: {CUSTOM_MODEL_PATH}")
    print("You can use this model by changing EMBEDDING_MODEL_ID in utils/vector_store.py to:")
    print(f"EMBEDDING_MODEL_ID = '{CUSTOM_MODEL_PATH}'")
    print("\nDon't forget to re-ingest your documents after changing the model.")

if __name__ == "__main__":
    main() 