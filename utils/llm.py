import os
import sys
from typing import List, Dict, Any, Optional

from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from transformers import BitsAndBytesConfig

# Constants
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "models")
LLM_CACHE_DIR = os.path.join(MODELS_DIR, "llm")
LLM_MODEL_ID = "TheBloke/Llama-2-7B-GGUF"  # Using GGUF format

class LocalLLM:
    """Class to handle local LLM operations."""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.pipe = None
        self.load_model()
    
    def load_model(self) -> None:
        """Load the LLM model from local cache."""
        if not os.path.exists(LLM_CACHE_DIR):
            raise FileNotFoundError(f"LLM cache directory not found at {LLM_CACHE_DIR}. Run download script first.")
        
        # Configure quantization to reduce memory usage
        quantization_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype="float16"
        )
        
        print("Loading LLM model from local cache...")
        
        # Use local cache directory to load model
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(
                LLM_CACHE_DIR,
                trust_remote_code=False
            )
            
            self.model = AutoModelForCausalLM.from_pretrained(
                LLM_CACHE_DIR,
                device_map="auto",
                trust_remote_code=False,
                quantization_config=quantization_config
            )
            
            self.pipe = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer
            )
            
            print("LLM model loaded successfully")
        except Exception as e:
            print(f"Error loading LLM model: {str(e)}")
            raise
    
    def generate_response(
        self, 
        prompt: str, 
        context: Optional[List[Dict[str, Any]]] = None,
        max_new_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.95,
    ) -> str:
        """
        Generate a response from the LLM using the given prompt and context.
        
        Args:
            prompt: The user's prompt
            context: Optional context from vector search
            max_new_tokens: Maximum number of tokens to generate
            temperature: Controls randomness (higher = more random)
            top_p: Controls diversity
            
        Returns:
            The generated response
        """
        if not self.pipe:
            raise ValueError("LLM model not loaded. Initialize properly first.")
        
        # Format context if provided
        context_str = ""
        if context and len(context) > 0:
            context_str = "Context information:\n\n"
            for i, doc in enumerate(context, 1):
                context_str += f"[{i}] {doc['content']}\n\n"
        
        # Create full prompt with context
        full_prompt = f"""
{context_str}
User: {prompt}
Assistant: """

        # Generate response
        try:
            result = self.pipe(
                full_prompt,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            generated_text = result[0]['generated_text']
            
            # Extract just the Assistant's response
            response = generated_text.split("Assistant: ")[-1].strip()
            return response
            
        except Exception as e:
            print(f"Error generating response: {str(e)}")
            return f"Error generating response: {str(e)}" 