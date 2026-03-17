import os
import sys
import json
import shutil
from typing import Dict, List, Any
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Constants
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "models")
LLM_CACHE_DIR = os.path.join(MODELS_DIR, "llm")
EMBEDDINGS_CACHE_DIR = os.path.join(MODELS_DIR, "embeddings")
CUSTOM_MODELS_DIR = os.path.join(MODELS_DIR, "custom_models")
MODEL_REGISTRY_FILE = os.path.join(MODELS_DIR, "model_registry.json")

# Ensure directories exist
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(LLM_CACHE_DIR, exist_ok=True)
os.makedirs(EMBEDDINGS_CACHE_DIR, exist_ok=True)
os.makedirs(CUSTOM_MODELS_DIR, exist_ok=True)

class ModelManager:
    """Class to manage models in the air-gapped system."""
    
    def __init__(self):
        self.registry = self._load_registry()
    
    def _load_registry(self) -> Dict[str, Any]:
        """Load the model registry from disk."""
        if os.path.exists(MODEL_REGISTRY_FILE):
            try:
                with open(MODEL_REGISTRY_FILE, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading model registry: {str(e)}")
                return self._create_default_registry()
        else:
            return self._create_default_registry()
    
    def _create_default_registry(self) -> Dict[str, Any]:
        """Create a default model registry structure."""
        return {
            "llm_models": [],
            "embedding_models": [],
            "custom_models": [],
            "active": {
                "llm": "",
                "embedding": ""
            },
            "last_updated": datetime.now().isoformat()
        }
    
    def _save_registry(self) -> None:
        """Save the model registry to disk."""
        with open(MODEL_REGISTRY_FILE, 'w') as f:
            self.registry["last_updated"] = datetime.now().isoformat()
            json.dump(self.registry, f, indent=2)
    
    def register_model(self, model_type: str, model_id: str, local_path: str, metadata: Dict[str, Any] = None) -> None:
        """
        Register a model in the registry.
        
        Args:
            model_type: Type of model ('llm', 'embedding', or 'custom')
            model_id: Identifier of the model (e.g., repo_id or name)
            local_path: Path to the model on disk
            metadata: Additional metadata about the model
        """
        if model_type not in ["llm", "embedding", "custom"]:
            raise ValueError("Model type must be 'llm', 'embedding', or 'custom'")
        
        registry_key = f"{model_type}_models"
        
        # Check if model already exists
        for i, model in enumerate(self.registry[registry_key]):
            if model["model_id"] == model_id:
                # Update existing model
                self.registry[registry_key][i] = {
                    "model_id": model_id,
                    "local_path": local_path,
                    "registered_at": datetime.now().isoformat(),
                    "metadata": metadata or {}
                }
                self._save_registry()
                return
        
        # Add new model
        self.registry[registry_key].append({
            "model_id": model_id,
            "local_path": local_path,
            "registered_at": datetime.now().isoformat(),
            "metadata": metadata or {}
        })
        
        # If this is the first model of its type, set it as active
        if len(self.registry[registry_key]) == 1:
            self.set_active_model(model_type, model_id)
        
        self._save_registry()
    
    def set_active_model(self, model_type: str, model_id: str) -> None:
        """
        Set a model as the active model for its type.
        
        Args:
            model_type: Type of model ('llm' or 'embedding')
            model_id: Identifier of the model to set as active
        """
        if model_type not in ["llm", "embedding"]:
            raise ValueError("Model type must be 'llm' or 'embedding'")
        
        registry_key = f"{model_type}_models"
        
        # Check if model exists
        model_exists = False
        for model in self.registry[registry_key]:
            if model["model_id"] == model_id:
                model_exists = True
                break
        
        if not model_exists:
            raise ValueError(f"Model '{model_id}' not found in registry")
        
        # Set as active
        self.registry["active"][model_type] = model_id
        self._save_registry()
        
        print(f"Set {model_id} as active {model_type} model")
    
    def get_active_model(self, model_type: str) -> Dict[str, Any]:
        """
        Get the active model for a type.
        
        Args:
            model_type: Type of model ('llm' or 'embedding')
            
        Returns:
            The active model info
        """
        if model_type not in ["llm", "embedding"]:
            raise ValueError("Model type must be 'llm' or 'embedding'")
        
        active_id = self.registry["active"].get(model_type, "")
        if not active_id:
            raise ValueError(f"No active {model_type} model set")
        
        registry_key = f"{model_type}_models"
        
        for model in self.registry[registry_key]:
            if model["model_id"] == active_id:
                return model
        
        raise ValueError(f"Active {model_type} model '{active_id}' not found in registry")
    
    def list_models(self, model_type: str = None) -> List[Dict[str, Any]]:
        """
        List all models or models of a specific type.
        
        Args:
            model_type: Optional type of models to list ('llm', 'embedding', or 'custom')
            
        Returns:
            List of model information
        """
        if model_type is None:
            # Return all models
            all_models = []
            for model_type in ["llm", "embedding", "custom"]:
                registry_key = f"{model_type}_models"
                all_models.extend([(model_type, model) for model in self.registry[registry_key]])
            return all_models
        
        if model_type not in ["llm", "embedding", "custom"]:
            raise ValueError("Model type must be 'llm', 'embedding', or 'custom'")
        
        registry_key = f"{model_type}_models"
        return self.registry[registry_key]
    
    def export_model(self, model_type: str, model_id: str, export_path: str) -> str:
        """
        Export a model to a specified path.
        
        Args:
            model_type: Type of model ('llm', 'embedding', or 'custom')
            model_id: Identifier of the model to export
            export_path: Path to export the model to
            
        Returns:
            Path to the exported model
        """
        if model_type not in ["llm", "embedding", "custom"]:
            raise ValueError("Model type must be 'llm', 'embedding', or 'custom'")
        
        registry_key = f"{model_type}_models"
        
        # Find the model
        model_info = None
        for model in self.registry[registry_key]:
            if model["model_id"] == model_id:
                model_info = model
                break
        
        if model_info is None:
            raise ValueError(f"Model '{model_id}' not found in registry")
        
        # Create export directory
        os.makedirs(export_path, exist_ok=True)
        
        # Copy the model files
        source_path = model_info["local_path"]
        target_path = os.path.join(export_path, model_id.replace("/", "_"))
        
        print(f"Exporting model from {source_path} to {target_path}")
        if os.path.isdir(source_path):
            shutil.copytree(source_path, target_path, dirs_exist_ok=True)
        else:
            shutil.copy2(source_path, target_path)
        
        # Export the model metadata
        metadata_path = os.path.join(target_path, "metadata.json")
        with open(metadata_path, 'w') as f:
            metadata = {
                "model_id": model_id,
                "model_type": model_type,
                "exported_at": datetime.now().isoformat(),
                **model_info.get("metadata", {})
            }
            json.dump(metadata, f, indent=2)
        
        return target_path
    
    def import_model(self, import_path: str) -> Dict[str, Any]:
        """
        Import a model from a specified path.
        
        Args:
            import_path: Path to import the model from
            
        Returns:
            Information about the imported model
        """
        # Check if the path exists
        if not os.path.exists(import_path):
            raise ValueError(f"Import path '{import_path}' does not exist")
        
        # Check for metadata file
        metadata_path = os.path.join(import_path, "metadata.json")
        if not os.path.exists(metadata_path):
            raise ValueError(f"Metadata file not found at '{metadata_path}'")
        
        # Load metadata
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        
        model_id = metadata.get("model_id")
        model_type = metadata.get("model_type")
        
        if not model_id or not model_type:
            raise ValueError("Invalid metadata: missing model_id or model_type")
        
        if model_type not in ["llm", "embedding", "custom"]:
            raise ValueError(f"Invalid model type: {model_type}")
        
        # Determine target path
        if model_type == "llm":
            target_dir = LLM_CACHE_DIR
        elif model_type == "embedding":
            target_dir = EMBEDDINGS_CACHE_DIR
        else:  # custom
            target_dir = CUSTOM_MODELS_DIR
        
        target_path = os.path.join(target_dir, model_id.replace("/", "_"))
        
        # Copy the model files
        print(f"Importing model from {import_path} to {target_path}")
        if os.path.isdir(import_path):
            shutil.copytree(import_path, target_path, dirs_exist_ok=True)
        else:
            shutil.copy2(import_path, target_path)
        
        # Register the model
        self.register_model(
            model_type=model_type,
            model_id=model_id,
            local_path=target_path,
            metadata=metadata
        )
        
        return {
            "model_id": model_id,
            "model_type": model_type,
            "local_path": target_path
        }

    def print_model_info(self) -> None:
        """Print information about registered models."""
        print("\n--- Model Registry Information ---\n")
        
        print("Active Models:")
        for model_type in ["llm", "embedding"]:
            try:
                active_model = self.get_active_model(model_type)
                print(f"  - {model_type.upper()}: {active_model['model_id']}")
            except ValueError:
                print(f"  - {model_type.upper()}: None")
        
        print("\nRegistered Models:")
        for model_type in ["llm", "embedding", "custom"]:
            models = self.list_models(model_type)
            print(f"  {model_type.upper()} Models ({len(models)}):")
            for model in models:
                print(f"    - {model['model_id']}")
                print(f"      Path: {model['local_path']}")
                print(f"      Registered: {model['registered_at']}")
                if model.get("metadata"):
                    print(f"      Metadata: {json.dumps(model['metadata'], indent=2)}")
        
        print(f"\nLast Updated: {self.registry['last_updated']}")

# Simple command-line interface
def main():
    """Command-line interface for the model manager."""
    manager = ModelManager()
    
    if len(sys.argv) < 2:
        print("Available commands:")
        print("  list [llm|embedding|custom] - List models")
        print("  info - Print detailed model information")
        print("  active [llm|embedding] [model_id] - Get or set active model")
        print("  export [llm|embedding|custom] [model_id] [path] - Export a model")
        print("  import [path] - Import a model")
        print("  register [llm|embedding|custom] [model_id] [path] - Register a model")
        return
    
    command = sys.argv[1]
    
    if command == "list":
        model_type = sys.argv[2] if len(sys.argv) > 2 else None
        models = manager.list_models(model_type)
        print(f"Found {len(models)} models")
        for i, model in enumerate(models):
            if model_type is None:
                model_type, model = model
                print(f"{i+1}. [{model_type.upper()}] {model['model_id']}")
            else:
                print(f"{i+1}. {model['model_id']}")
    
    elif command == "info":
        manager.print_model_info()
    
    elif command == "active":
        if len(sys.argv) < 3:
            print("Usage: active [llm|embedding] [model_id]")
            return
        
        model_type = sys.argv[2]
        
        if len(sys.argv) < 4:
            # Get active model
            try:
                active_model = manager.get_active_model(model_type)
                print(f"Active {model_type.upper()} model: {active_model['model_id']}")
            except ValueError as e:
                print(f"Error: {str(e)}")
        else:
            # Set active model
            model_id = sys.argv[3]
            try:
                manager.set_active_model(model_type, model_id)
                print(f"Set {model_id} as active {model_type} model")
            except ValueError as e:
                print(f"Error: {str(e)}")
    
    elif command == "export":
        if len(sys.argv) < 5:
            print("Usage: export [llm|embedding|custom] [model_id] [path]")
            return
        
        model_type = sys.argv[2]
        model_id = sys.argv[3]
        export_path = sys.argv[4]
        
        try:
            export_path = manager.export_model(model_type, model_id, export_path)
            print(f"Exported {model_id} to {export_path}")
        except ValueError as e:
            print(f"Error: {str(e)}")
    
    elif command == "import":
        if len(sys.argv) < 3:
            print("Usage: import [path]")
            return
        
        import_path = sys.argv[2]
        
        try:
            model_info = manager.import_model(import_path)
            print(f"Imported {model_info['model_id']} to {model_info['local_path']}")
        except ValueError as e:
            print(f"Error: {str(e)}")
    
    elif command == "register":
        if len(sys.argv) < 5:
            print("Usage: register [llm|embedding|custom] [model_id] [path]")
            return
        
        model_type = sys.argv[2]
        model_id = sys.argv[3]
        local_path = sys.argv[4]
        
        try:
            manager.register_model(model_type, model_id, local_path)
            print(f"Registered {model_id} as {model_type} model")
        except ValueError as e:
            print(f"Error: {str(e)}")
    
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main() 