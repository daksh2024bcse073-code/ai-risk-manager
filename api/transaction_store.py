from datetime import datetime, timezone
from itertools import count
from typing import Any


_ids = count(1)
transactions: list[dict[str, Any]] = []


def save_transaction(
    transaction_reference: str | None,
    amount: float,
    fraud_probability: float,
    risk_level: str,
    recommended_action: str,
) -> dict[str, Any]:
    """Save a scored transaction in memory."""

    transaction = {
        "id": next(_ids),
        "transaction_reference": transaction_reference,
        "amount": amount,
        "fraud_probability": fraud_probability,
        "risk_level": risk_level,
        "recommended_action": recommended_action,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    # Latest transactions should appear first
    transactions.insert(0, transaction)

    # Keep only the latest 100 transactions
    if len(transactions) > 100:
        transactions.pop()

    return transaction


def get_recent_transactions(limit: int = 10) -> list[dict[str, Any]]:
    """Return the most recently scored transactions."""

    return transactions[:limit]