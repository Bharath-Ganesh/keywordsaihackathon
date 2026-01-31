import uuid
import time
import random
from .logging import log_info, log_error

# --- Simulated External Payment Gateway ---
# In a real app, this would be an external API.
# We use a module-level dict to simulate the Gateway's internal idempotency store.
_GATEWAY_DB = {}

class PaymentGatewayError(Exception):
    pass

class IdempotencyError(PaymentGatewayError):
    pass

def _simulate_gateway_charge(token: str, amount: float, idempotency_key: str = None):
    """
    Simulates a call to a third-party payment provider (e.g., Stripe).
    """
    # Network latency simulation
    time.sleep(0.1)
    
    # 1. Idempotency Check
    if idempotency_key:
        if idempotency_key in _GATEWAY_DB:
            record = _GATEWAY_DB[idempotency_key]
            # If the key is reused, the parameters (token, amount) MUST match.
            if record["token"] != token or record["amount"] != amount:
                raise IdempotencyError(f"Idempotency key '{idempotency_key}' reused with mismatched parameters.")
            
            # Return cached result
            return record["txn_id"]
    
    # 2. Process Charge
    # Simulate random failures for retry testing
    if token.startswith("fail_once") and idempotency_key not in _GATEWAY_DB:
        # If it's the first time we see this key (or no key), fail.
        # This simulates a network timeout or upstream error that prompts a retry.
        # Note: If we save the key before failing, that's one behavior. 
        # Usually, idempotency keys are saved only on accepted requests or specific failures.
        # For this simulation, let's say we don't save on 500s.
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

def process_payment(order_data: dict):
    """
    Handles payment interaction.
    """
    order_id = order_data["order_id"]
    amount = order_data["total"]
    token = order_data["payment_token"]
    
    # BASELINE STRATEGY:
    # We generate a unique idempotency key for every *attempt*.
    # This is safe but not optimal (retries might double charge if the first one actually succeeded but timed out).
    # But for "Baseline", this is "correct" in the sense that it doesn't cause errors, just potential double charges (which we aren't testing for).
    # actually, better baseline is: NO idempotency key passed, or a random one.
    
    idempotency_key = f"req_{uuid.uuid4().hex}" 
    
    log_info(f"Processing payment for order {order_id}", {
        "amount": amount,
        "idempotency_key": idempotency_key
    })

    try:
        txn_id = _simulate_gateway_charge(token, amount, idempotency_key)
        return {"status": "success", "transaction_id": txn_id}
    except IdempotencyError as ie:
        log_error("Payment Idempotency Error", str(ie))
        raise ie
    except Exception as e:
        log_error("Payment Gateway Error", str(e))
        raise e
