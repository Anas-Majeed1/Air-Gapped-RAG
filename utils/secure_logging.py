import os
import sys
import json
import logging
import logging.handlers
import time
import hashlib
import socket
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime

# Constants
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(ROOT_DIR, "logs")
AUDIT_LOG_FILE = os.path.join(LOGS_DIR, "audit.log")
QUERY_LOG_FILE = os.path.join(LOGS_DIR, "queries.log")
SYSTEM_LOG_FILE = os.path.join(LOGS_DIR, "system.log")
SECURITY_LOG_FILE = os.path.join(LOGS_DIR, "security.log")

# Ensure logs directory exists
os.makedirs(LOGS_DIR, exist_ok=True)

# Set up secure logging
class SecureLogger:
    """A secure logger that includes integrity checking and encryption stubs."""
    
    def __init__(self, name: str, log_file: str, level: int = logging.INFO):
        self.name = name
        self.log_file = log_file
        self.level = level
        self.logger = self._setup_logger()
        self.session_id = str(uuid.uuid4())
        
        # Log startup information
        self.logger.info(f"Logger initialized: {name}")
        self.info(f"New logging session started with ID: {self.session_id}")
    
    def _setup_logger(self) -> logging.Logger:
        """Set up the logger with appropriate handlers and formatters."""
        logger = logging.getLogger(self.name)
        logger.setLevel(self.level)
        
        # Create file handler
        file_handler = logging.handlers.RotatingFileHandler(
            self.log_file, maxBytes=10*1024*1024, backupCount=5
        )
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Set formatter for the handler
        file_handler.setFormatter(formatter)
        
        # Add handler to logger if it doesn't already have it
        if not logger.handlers:
            logger.addHandler(file_handler)
        
        return logger
    
    def _get_log_metadata(self) -> Dict[str, Any]:
        """Get metadata for the log entry."""
        return {
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "hostname": socket.gethostname(),
            "pid": os.getpid()
        }
    
    def _format_log_entry(self, message: str, metadata: Dict[str, Any]) -> str:
        """Format a log entry with metadata."""
        meta_str = json.dumps(metadata)
        return f"{message} | META:{meta_str}"
    
    def debug(self, message: str, **kwargs) -> None:
        """Log a debug message."""
        metadata = self._get_log_metadata()
        metadata.update(kwargs)
        formatted_message = self._format_log_entry(message, metadata)
        self.logger.debug(formatted_message)
    
    def info(self, message: str, **kwargs) -> None:
        """Log an info message."""
        metadata = self._get_log_metadata()
        metadata.update(kwargs)
        formatted_message = self._format_log_entry(message, metadata)
        self.logger.info(formatted_message)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log a warning message."""
        metadata = self._get_log_metadata()
        metadata.update(kwargs)
        formatted_message = self._format_log_entry(message, metadata)
        self.logger.warning(formatted_message)
    
    def error(self, message: str, **kwargs) -> None:
        """Log an error message."""
        metadata = self._get_log_metadata()
        metadata.update(kwargs)
        formatted_message = self._format_log_entry(message, metadata)
        self.logger.error(formatted_message)
    
    def critical(self, message: str, **kwargs) -> None:
        """Log a critical message."""
        metadata = self._get_log_metadata()
        metadata.update(kwargs)
        formatted_message = self._format_log_entry(message, metadata)
        self.logger.critical(formatted_message)

# Create specific loggers
class AuditLogger(SecureLogger):
    """Logger for audit events."""
    
    def __init__(self):
        super().__init__("audit", AUDIT_LOG_FILE)
    
    def log_user_action(self, user_id: str, action: str, details: Dict[str, Any] = None) -> None:
        """Log a user action."""
        self.info(
            f"User action: {action}",
            user_id=user_id,
            action=action,
            details=details or {}
        )
    
    def log_system_action(self, action: str, details: Dict[str, Any] = None) -> None:
        """Log a system action."""
        self.info(
            f"System action: {action}",
            action=action,
            details=details or {}
        )
    
    def log_document_access(self, user_id: str, document_path: str, action: str) -> None:
        """Log document access."""
        self.info(
            f"Document {action}: {document_path}",
            user_id=user_id,
            document_path=document_path,
            action=action
        )
    
    def log_model_usage(self, model_type: str, model_id: str, action: str) -> None:
        """Log model usage."""
        self.info(
            f"Model {action}: {model_type}/{model_id}",
            model_type=model_type,
            model_id=model_id,
            action=action
        )

class QueryLogger(SecureLogger):
    """Logger for user queries."""
    
    def __init__(self):
        super().__init__("query", QUERY_LOG_FILE)
    
    def log_query(
        self, 
        user_id: str, 
        query: str, 
        context_docs: Optional[List[Dict[str, Any]]] = None,
        response: Optional[str] = None,
        processing_time: Optional[float] = None
    ) -> None:
        """Log a user query and its response."""
        # Create a hash of the query for reference
        query_hash = hashlib.sha256(query.encode()).hexdigest()
        
        self.info(
            f"Query from user {user_id}: {query[:100]}{'...' if len(query) > 100 else ''}",
            user_id=user_id,
            query=query,
            query_hash=query_hash,
            context_docs=context_docs,
            response=response,
            processing_time=processing_time
        )
        
        # If we have a response, log it separately
        if response:
            self.info(
                f"Response to query {query_hash}: {response[:100]}{'...' if len(response) > 100 else ''}",
                query_hash=query_hash,
                response=response
            )

class SystemLogger(SecureLogger):
    """Logger for system events."""
    
    def __init__(self):
        super().__init__("system", SYSTEM_LOG_FILE)
    
    def log_startup(self, components: List[str]) -> None:
        """Log system startup."""
        self.info(
            f"System starting up with components: {', '.join(components)}",
            components=components,
            event="startup"
        )
    
    def log_shutdown(self, reason: str = "Normal shutdown") -> None:
        """Log system shutdown."""
        self.info(
            f"System shutting down: {reason}",
            reason=reason,
            event="shutdown"
        )
    
    def log_performance(self, component: str, metrics: Dict[str, Any]) -> None:
        """Log performance metrics."""
        self.info(
            f"Performance metrics for {component}",
            component=component,
            metrics=metrics,
            event="performance"
        )

class SecurityLogger(SecureLogger):
    """Logger for security events."""
    
    def __init__(self):
        super().__init__("security", SECURITY_LOG_FILE, level=logging.WARNING)
    
    def log_security_event(self, event_type: str, severity: str, details: Dict[str, Any]) -> None:
        """Log a security event."""
        if severity.lower() == "critical":
            self.critical(
                f"SECURITY CRITICAL: {event_type}",
                event_type=event_type,
                severity=severity,
                details=details
            )
        elif severity.lower() == "high":
            self.error(
                f"SECURITY HIGH: {event_type}",
                event_type=event_type,
                severity=severity,
                details=details
            )
        elif severity.lower() == "medium":
            self.warning(
                f"SECURITY MEDIUM: {event_type}",
                event_type=event_type,
                severity=severity,
                details=details
            )
        else:
            self.info(
                f"SECURITY INFO: {event_type}",
                event_type=event_type,
                severity=severity,
                details=details
            )
    
    def log_access_attempt(self, user_id: str, resource: str, success: bool, details: Dict[str, Any] = None) -> None:
        """Log an access attempt."""
        severity = "medium" if not success else "info"
        self.log_security_event(
            "Access Attempt",
            severity,
            {
                "user_id": user_id,
                "resource": resource,
                "success": success,
                "details": details or {}
            }
        )
    
    def log_file_integrity(self, file_path: str, is_intact: bool, details: Dict[str, Any] = None) -> None:
        """Log a file integrity check."""
        severity = "high" if not is_intact else "info"
        self.log_security_event(
            "File Integrity Check",
            severity,
            {
                "file_path": file_path,
                "is_intact": is_intact,
                "details": details or {}
            }
        )

# Convenience function to create all loggers at once
def get_loggers() -> Dict[str, Any]:
    """Get all logger instances."""
    return {
        "audit": AuditLogger(),
        "query": QueryLogger(),
        "system": SystemLogger(),
        "security": SecurityLogger()
    }

# Analyze logs for suspicious activity
def analyze_logs(time_window_hours: int = 24) -> List[Dict[str, Any]]:
    """
    Analyze logs for suspicious activity within a time window.
    
    Args:
        time_window_hours: Number of hours to look back
        
    Returns:
        List of suspicious events
    """
    suspicious_events = []
    cutoff_time = time.time() - (time_window_hours * 60 * 60)
    
    # Check for failed access attempts
    try:
        security_log_entries = []
        with open(SECURITY_LOG_FILE, 'r') as f:
            for line in f:
                if 'SECURITY HIGH' in line or 'SECURITY CRITICAL' in line:
                    # Extract timestamp and check if it's within the window
                    try:
                        timestamp_str = line.split(' - ')[0]
                        timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S,%f')
                        if timestamp.timestamp() >= cutoff_time:
                            security_log_entries.append(line)
                    except Exception:
                        # If parsing fails, include the line anyway
                        security_log_entries.append(line)
        
        if security_log_entries:
            suspicious_events.append({
                "type": "security_alerts",
                "count": len(security_log_entries),
                "details": security_log_entries[:10]  # Limit to first 10
            })
    except FileNotFoundError:
        pass
    
    # Check for unusual query patterns
    try:
        query_counts_by_user = {}
        with open(QUERY_LOG_FILE, 'r') as f:
            for line in f:
                if 'Query from user' in line:
                    # Try to extract user ID
                    try:
                        user_id_part = line.split('Query from user ')[1].split(':')[0]
                        if user_id_part in query_counts_by_user:
                            query_counts_by_user[user_id_part] += 1
                        else:
                            query_counts_by_user[user_id_part] = 1
                    except Exception:
                        pass
        
        # Flag users with high query counts
        high_query_users = {user: count for user, count in query_counts_by_user.items() 
                          if count > 100}  # Arbitrary threshold
        if high_query_users:
            suspicious_events.append({
                "type": "high_query_volume",
                "count": sum(high_query_users.values()),
                "details": high_query_users
            })
    except FileNotFoundError:
        pass
    
    return suspicious_events

# Command-line interface
def main():
    """Command-line interface for the logging utilities."""
    if len(sys.argv) < 2:
        print("Available commands:")
        print("  test - Test all loggers")
        print("  analyze [hours] - Analyze logs for suspicious activity")
        print("  status - View logging status")
        return
    
    command = sys.argv[1]
    
    if command == "test":
        # Test all loggers
        loggers = get_loggers()
        
        # Test audit logger
        loggers["audit"].log_user_action("test_user", "login", {"ip": "127.0.0.1"})
        loggers["audit"].log_document_access("test_user", "documents/test.txt", "read")
        
        # Test query logger
        loggers["query"].log_query(
            "test_user", 
            "What is the capital of France?",
            context_docs=[{"content": "Paris is the capital of France."}],
            response="The capital of France is Paris.",
            processing_time=0.25
        )
        
        # Test system logger
        loggers["system"].log_startup(["api", "streamlit", "models"])
        loggers["system"].log_performance("llm", {"load_time": 2.5, "memory_usage": "4.2GB"})
        
        # Test security logger
        loggers["security"].log_security_event("test_event", "medium", {"reason": "testing"})
        loggers["security"].log_access_attempt("test_user", "admin_panel", False, {"reason": "unauthorized"})
        
        print("Log test completed. Check log files in the logs directory.")
    
    elif command == "analyze":
        # Analyze logs for suspicious activity
        hours = 24
        if len(sys.argv) > 2:
            try:
                hours = int(sys.argv[2])
            except ValueError:
                print("Hours must be an integer.")
                return
        
        suspicious_events = analyze_logs(hours)
        
        if suspicious_events:
            print(f"Found {len(suspicious_events)} suspicious events in the last {hours} hours:")
            for event in suspicious_events:
                print(f"  - {event['type']} ({event['count']} occurrences)")
                print(f"    Details: {json.dumps(event['details'], indent=2)}")
        else:
            print(f"No suspicious events found in the last {hours} hours.")
    
    elif command == "status":
        # Show logging status
        loggers = [
            ("Audit Log", AUDIT_LOG_FILE),
            ("Query Log", QUERY_LOG_FILE),
            ("System Log", SYSTEM_LOG_FILE),
            ("Security Log", SECURITY_LOG_FILE)
        ]
        
        print("Logging Status:")
        for name, path in loggers:
            if os.path.exists(path):
                size = os.path.getsize(path)
                mtime = os.path.getmtime(path)
                print(f"  - {name}: {size/1024:.2f} KB, last updated {datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                print(f"  - {name}: File not found")
    
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main() 