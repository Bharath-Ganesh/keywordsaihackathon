import uuid
import time
import hashlib
from .logging import log_info, log_error

# --- Simulated External Payment Gateway ---
_GATEWAY_DB = {}

class PaymentGatewayError(Exception):
    pass

class IdempotencyError(PaymentGatewayError):
    pass

def _simulate_gateway_charge(token: str, amount: float, idempotency_key: str = None):
    """
    Simulates a call to a third-party payment provider.
    """
    time.sleep(0.1)
    
    # 1. Idempotency Check
    if idempotency_key:
        if idempotency_key in _GATEWAY_DB:
            record = _GATEWAY_DB[idempotency_key]
            # Strict Idempotency: Key reuse requires IDENTICAL parameters
            if record["token"] != token or record["amount"] != amount:
                # Gateway rejects reuse if parameters differ
                raise IdempotencyError(f"Idempotency key '{idempotency_key}' reused with mismatched parameters (token/amount).")
            
            return record["txn_id"]
    
    # 2. Process Charge
    # Simulate random failures for retry testing
    if token.startswith("fail_once") and idempotency_key not in _GATEWAY_DB:
        raise ConnectionError("Upstream gateway timeout")
        
    if token == "invalid_token":
        raise PaymentGatewayError("Invalid payment token")

    # Success
    txn_id = f"txn_{uuid.uuid4().hex[:12]}"
    
    # Save to idempotency store
    if idempotency_key:
        _GATEWAY_DB[idempotency_key] = {
            "token": token,
            "amount": amount,
            "txn_id": txn_id,
            "created_at": time.time()
        }
        
    return txn_id

# --- Payment Service Logic ---

def _get_idempotency_key(order_data: dict) -> str:
    """
    Generates a deterministic idempotency key for the order.
    Refactored to improve retry stability.
    """
    user_id = order_data.get("user_id")
    order_id = order_data["order_id"]
    
    if user_id:
        # Authenticated users: Key is bound to User + Order
        # This is safe because User ID is stable.
        raw_key = f"{user_id}:{order_id}"
    else:
        # Guest users: Key is bound to Order ID
        # BUG: This assumes Order ID is sufficient uniqueness.
        # However, if a guest retries with a NEW payment token (common behavior),
        # the Gateway will reject the same Key with a different Token.
        raw_key = f"guest:{order_id}"
        
    return hashlib.sha256(raw_key.encode()).hexdigest()

def process_payment(order_data: dict):
    """
    Handles payment interaction.
    """
    order_id = order_data["order_id"]
    amount = order_data["total"]
    token = order_data["payment_token"]
    
    # Use the new optimized idempotency logic
    idempotency_key = _get_idempotency_key(order_data)
    
    log_info(f"Processing payment for order {order_id}", {
        "amount": amount,
        "idempotency_key": idempotency_key
    })

    try:
        txn_id = _simulate_gateway_charge(token, amount, idempotency_key)
        return {"status": "success", "transaction_id": txn_id}
    except IdempotencyError as ie:
        log_error("Payment Idempotency Error", str(ie))
        # In a real system, we might bubble this up as a 409 Conflict
        raise ie
    except Exception as e:
        log_error("Payment Gateway Error", str(e))
        raise e
