from datetime import datetime
from typing import List, Dict, Any

transactions: List[Dict[str, Any]] = []


def save_transaction(
    transaction_reference: str,
    amount: float,
    fraud_probability: float,
    risk_level: str,
    recommended_action: str,
):
    transaction = {
        "id": len(transactions) + 1,
        "transaction_reference": transaction_reference,
        "amount": amount,
        "fraud_probability": fraud_probability,
        "risk_level": risk_level,
        "recommended_action": recommended_action,
        "created_at": datetime.utcnow().isoformat(),
    }

    transactions.insert(0, transaction)

    # Keep only latest 100 transactions
    if len(transactions) > 100:
        transactions.pop()

    return transaction


def get_recent_transactions(limit: int = 10):
    return transactions[:limit]