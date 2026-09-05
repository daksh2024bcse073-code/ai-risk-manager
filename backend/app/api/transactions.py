from fastapi import APIRouter, Query

# Adjust this import if your file has a different name/location
from app.services.transaction_store import get_recent_transactions

router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"],
)


@router.get("/recent")
def recent_transactions(
    limit: int = Query(default=10, ge=1, le=100),
):
    """
    Return the most recently analyzed transactions.
    """

    transactions = get_recent_transactions(limit)

    return {
        "count": len(transactions),
        "transactions": transactions,
    }