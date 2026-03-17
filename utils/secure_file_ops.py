import os
import sys
import hashlib
import json
import shutil
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('file_operations.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("secure_file_ops")

# Constants
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCUMENTS_DIR = os.path.join(ROOT_DIR, "documents")
QUARANTINE_DIR = os.path.join(ROOT_DIR, "quarantine")
APPROVED_EXTENSIONS = [".txt", ".pdf", ".md", ".csv", ".json"]
CHECKSUM_FILE = os.path.join(ROOT_DIR, "document_checksums.json")

# Ensure directories exist
os.makedirs(DOCUMENTS_DIR, exist_ok=True)
os.makedirs(QUARANTINE_DIR, exist_ok=True)

def calculate_file_hash(file_path: str) -> str:
    """
    Calculate SHA-256 hash of a file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Hexadecimal string representation of the hash
    """
    sha256_hash = hashlib.sha256()
    
    with open(file_path, "rb") as f:
        # Read the file in chunks to handle large files
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    
    return sha256_hash.hexdigest()

def load_checksums() -> Dict[str, Dict[str, Any]]:
    """
    Load file checksums from the checksum file.
    
    Returns:
        Dictionary of file paths to their checksums and metadata
    """
    if os.path.exists(CHECKSUM_FILE):
        try:
            with open(CHECKSUM_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error loading checksums: {str(e)}")
            return {}
    else:
        return {}

def save_checksums(checksums: Dict[str, Dict[str, Any]]) -> None:
    """
    Save file checksums to the checksum file.
    
    Args:
        checksums: Dictionary of file paths to their checksums and metadata
    """
    with open(CHECKSUM_FILE, 'w') as f:
        json.dump(checksums, f, indent=2)

def is_file_allowed(file_path: str) -> bool:
    """
    Check if a file is allowed based on its extension.
    
    Args:
        file_path: Path to the file
        
    Returns:
        True if the file is allowed, False otherwise
    """
    _, ext = os.path.splitext(file_path.lower())
    return ext in APPROVED_EXTENSIONS

def scan_file(file_path: str) -> Dict[str, Any]:
    """
    Scan a file for security issues.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Dictionary with scan results
    """
    # This is a placeholder for a more sophisticated scan
    # In a real system, you might integrate virus scanning, DLP, etc.
    
    file_size = os.path.getsize(file_path)
    file_hash = calculate_file_hash(file_path)
    file_ext = os.path.splitext(file_path)[1].lower()
    
    # Basic checks
    is_allowed_ext = file_ext in APPROVED_EXTENSIONS
    is_reasonable_size = file_size < 50 * 1024 * 1024  # 50MB limit
    
    return {
        "file_path": file_path,
        "hash": file_hash,
        "size": file_size,
        "extension": file_ext,
        "is_allowed_extension": is_allowed_ext,
        "is_reasonable_size": is_reasonable_size,
        "scan_time": datetime.now().isoformat(),
        "is_approved": is_allowed_ext and is_reasonable_size,
        "issues": [] if (is_allowed_ext and is_reasonable_size) else [
            "Disallowed extension" if not is_allowed_ext else None,
            "File too large" if not is_reasonable_size else None
        ]
    }

def quarantine_file(file_path: str, reason: str = "Security scan failed") -> str:
    """
    Move a file to the quarantine directory.
    
    Args:
        file_path: Path to the file
        reason: Reason for quarantining
        
    Returns:
        Path to the quarantined file
    """
    base_name = os.path.basename(file_path)
    quarantine_path = os.path.join(QUARANTINE_DIR, base_name)
    
    # If file with the same name exists in quarantine, add timestamp
    if os.path.exists(quarantine_path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(base_name)
        quarantine_path = os.path.join(QUARANTINE_DIR, f"{name}_{timestamp}{ext}")
    
    # Move the file
    shutil.move(file_path, quarantine_path)
    
    # Log the quarantine
    logger.warning(f"File quarantined: {file_path} -> {quarantine_path} ({reason})")
    
    return quarantine_path

def import_document(source_path: str, force: bool = False) -> Optional[str]:
    """
    Import a document into the documents directory with security checks.
    
    Args:
        source_path: Path to the source file
        force: If True, bypass security checks
        
    Returns:
        Path to the imported document, or None if import failed
    """
    if not os.path.exists(source_path):
        logger.error(f"Source file not found: {source_path}")
        return None
    
    base_name = os.path.basename(source_path)
    target_path = os.path.join(DOCUMENTS_DIR, base_name)
    
    # Check if file is allowed
    if not force and not is_file_allowed(source_path):
        logger.warning(f"File type not allowed: {source_path}")
        return None
    
    # Scan the file
    scan_result = scan_file(source_path)
    
    # If scan failed and not forcing, quarantine
    if not force and not scan_result["is_approved"]:
        issues = [issue for issue in scan_result["issues"] if issue]
        reason = ", ".join(issues)
        quarantine_file(source_path, reason)
        logger.warning(f"File failed security scan: {source_path} ({reason})")
        return None
    
    # If file exists with same name, add timestamp
    if os.path.exists(target_path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(base_name)
        target_path = os.path.join(DOCUMENTS_DIR, f"{name}_{timestamp}{ext}")
    
    # Copy the file
    shutil.copy2(source_path, target_path)
    
    # Update checksums
    checksums = load_checksums()
    rel_path = os.path.relpath(target_path, ROOT_DIR)
    
    checksums[rel_path] = {
        "hash": scan_result["hash"],
        "size": scan_result["size"],
        "import_time": datetime.now().isoformat(),
        "original_path": source_path,
        "scan_result": scan_result
    }
    
    save_checksums(checksums)
    
    logger.info(f"Document imported: {source_path} -> {target_path}")
    
    return target_path

def verify_document_integrity(file_path: str) -> bool:
    """
    Verify the integrity of a document against its stored checksum.
    
    Args:
        file_path: Path to the document
        
    Returns:
        True if the document is intact, False otherwise
    """
    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        return False
    
    checksums = load_checksums()
    rel_path = os.path.relpath(file_path, ROOT_DIR)
    
    if rel_path not in checksums:
        logger.warning(f"No checksum found for file: {file_path}")
        return False
    
    stored_hash = checksums[rel_path]["hash"]
    current_hash = calculate_file_hash(file_path)
    
    is_intact = stored_hash == current_hash
    
    if not is_intact:
        logger.warning(f"File integrity check failed: {file_path}")
        logger.warning(f"  Stored hash: {stored_hash}")
        logger.warning(f"  Current hash: {current_hash}")
    
    return is_intact

def verify_all_documents() -> Dict[str, bool]:
    """
    Verify the integrity of all documents.
    
    Returns:
        Dictionary of file paths to their integrity status
    """
    results = {}
    checksums = load_checksums()
    
    for rel_path in checksums:
        file_path = os.path.join(ROOT_DIR, rel_path)
        if os.path.exists(file_path):
            results[rel_path] = verify_document_integrity(file_path)
        else:
            results[rel_path] = False
            logger.warning(f"File not found: {file_path}")
    
    return results

def list_documents(show_quarantined: bool = False) -> List[Dict[str, Any]]:
    """
    List all documents with their metadata.
    
    Args:
        show_quarantined: If True, also show quarantined files
        
    Returns:
        List of document information dictionaries
    """
    documents = []
    checksums = load_checksums()
    
    # List documents
    for file in os.listdir(DOCUMENTS_DIR):
        file_path = os.path.join(DOCUMENTS_DIR, file)
        if os.path.isfile(file_path):
            rel_path = os.path.relpath(file_path, ROOT_DIR)
            
            doc_info = {
                "file_name": file,
                "file_path": file_path,
                "size": os.path.getsize(file_path),
                "last_modified": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat(),
                "is_quarantined": False
            }
            
            # Add checksum info if available
            if rel_path in checksums:
                doc_info.update({
                    "hash": checksums[rel_path]["hash"],
                    "import_time": checksums[rel_path].get("import_time", "Unknown"),
                    "is_intact": verify_document_integrity(file_path)
                })
            
            documents.append(doc_info)
    
    # List quarantined files
    if show_quarantined:
        for file in os.listdir(QUARANTINE_DIR):
            file_path = os.path.join(QUARANTINE_DIR, file)
            if os.path.isfile(file_path):
                documents.append({
                    "file_name": file,
                    "file_path": file_path,
                    "size": os.path.getsize(file_path),
                    "last_modified": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat(),
                    "is_quarantined": True
                })
    
    return documents

def export_document(file_path: str, target_dir: str) -> Optional[str]:
    """
    Export a document from the documents directory.
    
    Args:
        file_path: Path to the document
        target_dir: Directory to export to
        
    Returns:
        Path to the exported document, or None if export failed
    """
    if not os.path.exists(file_path):
        logger.error(f"Source file not found: {file_path}")
        return None
    
    if not os.path.exists(target_dir):
        os.makedirs(target_dir, exist_ok=True)
    
    base_name = os.path.basename(file_path)
    target_path = os.path.join(target_dir, base_name)
    
    # If file exists with same name, add timestamp
    if os.path.exists(target_path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name, ext = os.path.splitext(base_name)
        target_path = os.path.join(target_dir, f"{name}_{timestamp}{ext}")
    
    # Copy the file
    shutil.copy2(file_path, target_path)
    
    logger.info(f"Document exported: {file_path} -> {target_path}")
    
    return target_path

# Command-line interface
def main():
    """Command-line interface for secure file operations."""
    if len(sys.argv) < 2:
        print("Available commands:")
        print("  import <file_path> [--force] - Import a document")
        print("  verify <file_path> - Verify a document's integrity")
        print("  verify-all - Verify all documents' integrity")
        print("  list [--show-quarantined] - List documents")
        print("  export <file_path> <target_dir> - Export a document")
        return
    
    command = sys.argv[1]
    
    if command == "import":
        if len(sys.argv) < 3:
            print("Usage: import <file_path> [--force]")
            return
        
        file_path = sys.argv[2]
        force = "--force" in sys.argv
        
        result = import_document(file_path, force)
        if result:
            print(f"Document imported successfully: {result}")
        else:
            print("Import failed. Check logs for details.")
    
    elif command == "verify":
        if len(sys.argv) < 3:
            print("Usage: verify <file_path>")
            return
        
        file_path = sys.argv[2]
        is_intact = verify_document_integrity(file_path)
        
        if is_intact:
            print(f"Document integrity verified: {file_path}")
        else:
            print(f"Document integrity check failed: {file_path}")
    
    elif command == "verify-all":
        results = verify_all_documents()
        
        print(f"Verified {len(results)} documents:")
        for file_path, is_intact in results.items():
            status = "OK" if is_intact else "FAILED"
            print(f"  [{status}] {file_path}")
        
        intact_count = sum(1 for is_intact in results.values() if is_intact)
        print(f"\n{intact_count} of {len(results)} documents are intact.")
    
    elif command == "list":
        show_quarantined = "--show-quarantined" in sys.argv
        documents = list_documents(show_quarantined)
        
        print(f"Found {len(documents)} documents:")
        for doc in documents:
            status = "[QUARANTINED]" if doc.get("is_quarantined") else ""
            integrity = ""
            if "is_intact" in doc:
                integrity = "[INTACT]" if doc["is_intact"] else "[MODIFIED]"
            
            print(f"  {doc['file_name']} {status} {integrity}")
            print(f"    Path: {doc['file_path']}")
            print(f"    Size: {doc['size']} bytes")
            print(f"    Last Modified: {doc['last_modified']}")
            if "hash" in doc:
                print(f"    Hash: {doc['hash']}")
            print()
    
    elif command == "export":
        if len(sys.argv) < 4:
            print("Usage: export <file_path> <target_dir>")
            return
        
        file_path = sys.argv[2]
        target_dir = sys.argv[3]
        
        result = export_document(file_path, target_dir)
        if result:
            print(f"Document exported successfully: {result}")
        else:
            print("Export failed. Check logs for details.")
    
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main() 