def validate_order(order_data: dict):
    """
    Validates the order data structure and contents.
    Ensures all required fields are present and valid.
    """
    required_fields = ["order_id", "items", "total", "payment_token"]
    
    for field in required_fields:
        if field not in order_data:
            raise ValueError(f"Missing required field: {field}")
            
    if not isinstance(order_data["items"], list) or len(order_data["items"]) == 0:
        raise ValueError("Order must contain at least one item")
        
    if order_data["total"] <= 0:
        raise ValueError("Order total must be positive")
        
    return True
