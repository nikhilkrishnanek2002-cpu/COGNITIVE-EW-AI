import time
from datetime import datetime
from threading import Lock
from typing import Dict, Any, Callable, Optional

class HeartbeatManager:
    """
    Centralized heartbeat manager for tracking system health across modules.
    Follows singleton pattern to provide a global access point.
    """
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(HeartbeatManager, cls).__new__(cls)
                cls._instance.modules = {}
                cls._instance.listeners = []
        return cls._instance
    
    def register_listener(self, callback: Callable[[str, str, str], None]):
        """Register a callback to receive heartbeat events"""
        with self._lock:
            self.listeners.append(callback)
            
    def emit(self, module_name: str, status: str = "ALIVE", details: Optional[Dict[str, Any]] = None):
        """
        Record a heartbeat from a module.
        Logs to terminal and notifies all listeners.
        """
        timestamp = datetime.now().isoformat()
        
        # Terminal log
        log_msg = f"💓 [{timestamp}] HEARTBEAT - {module_name}: {status}"
        if details:
            log_msg += f" ({details})"
        print(log_msg)
        
        # Update internal state
        with self._lock:
            self.modules[module_name] = {
                "timestamp": timestamp,
                "status": status,
                "details": details
            }
            
            # Notify listeners (e.g., Tactical Dashboard)
            for listener in self.listeners:
                try:
                    listener(module_name, status, timestamp)
                except Exception as e:
                    print(f"Error notifying heartbeat listener: {e}")

# Global instance for easy access
heartbeat = HeartbeatManager()
