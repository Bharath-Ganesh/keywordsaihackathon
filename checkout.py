from .validation import validate_order
from .payments import process_payment
from .logging import log_info, log_error

def handle_checkout_request(request: dict):
    """
    Main entry point for checkout.
    """
    log_info("Checkout request received", {"order_id": request.get("order_id")})
    
    try:
        # 1. Validate
        validate_order(request)
        
        # 2. Process Payment
        result = process_payment(request)
        
        log_info("Checkout successful", result)
        return result
        
    except ValueError as e:
        log_error("Validation Failed", str(e))
        return {"error": str(e), "code": 400}
    except Exception as e:
        log_error("Checkout Failed", str(e))
        # Determine error code based on exception type if needed
        return {"error": "Payment processing failed", "details": str(e), "code": 500}
