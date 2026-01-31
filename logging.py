import json
import sys
from datetime import datetime

SERVICE_NAME = "checkout-service"

def log_info(message: str, data: dict = None):
    """
    Logs an info event with structured JSON.
    """
    entry = {
        "service": SERVICE_NAME,
        "level": "INFO",
        "timestamp": datetime.now().isoformat(),
        "message": message,
        "data": data or {}
    }
    sys.stdout.write(json.dumps(entry) + "\n")

def log_error(message: str, error: str):
    """
    Logs an error event with structured JSON.
    """
    entry = {
        "service": SERVICE_NAME,
        "level": "ERROR",
        "timestamp": datetime.now().isoformat(),
        "message": message,
        "error": error
    }
    sys.stderr.write(json.dumps(entry) + "\n")
