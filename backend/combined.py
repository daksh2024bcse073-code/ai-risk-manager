"""Docker entry point for CRUD and ML scoring."""
from app.main import app
from api.main import router, recent_transactions

app.include_router(router)
app.add_api_route("/api/transactions/recent", recent_transactions, methods=["GET"])
