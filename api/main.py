"""FastAPI application for AI Risk Manager."""

from __future__ import annotations

import sys
from pathlib import Path

# ---------------------------------------------------------
# Repository Path Setup
# ---------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


# ---------------------------------------------------------
# Imports
# ---------------------------------------------------------

import pandas as pd

from fastapi import FastAPI, HTTPException, APIRouter
from fastapi.middleware.cors import CORSMiddleware

from api.transaction_store import (
    get_recent_transactions,
    save_transaction,
)

from api.schemas import (
    BatchScoreRequest,
    BatchScoreResponse,
    HealthResponse,
    ScoreResponse,
    TransactionFeatures,
)

from ml.inference.config import InferenceConfig
from ml.inference.service import InferenceService


# ---------------------------------------------------------
# Application
# ---------------------------------------------------------

app = FastAPI(
    title="AI Risk Manager API",
    description=(
        "Production API for AI-powered transaction fraud "
        "risk scoring and decisioning."
    ),
    version="1.0.0",
)


# ---------------------------------------------------------
# CORS Configuration
# ---------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------
# Initialize Production Inference Service
# ---------------------------------------------------------

config = InferenceConfig()
service = InferenceService(config)


# ---------------------------------------------------------
# Health Check
# ---------------------------------------------------------

@app.get(
    "/health",
    response_model=HealthResponse,
)
def health_check():
    """Check whether the API service is running."""

    return {
        "status": "healthy",
        "service": "AI Risk Manager",
        "model": config.primary_model,
    }


# ---------------------------------------------------------
# Model Information
# ---------------------------------------------------------

router = APIRouter()


@router.get("/model-info")
def model_info():
    """Return information about the production model."""

    metadata = service.loader.get_metadata(
        config.primary_model
    )

    return {
        "review_threshold": service.decision_engine.review_threshold,
        "block_threshold": service.decision_engine.block_threshold,
        "primary_model": config.primary_model,
        "version": metadata.get("version"),
        "trained_at": metadata.get("trained_at"),
        "feature_count": len(
            metadata.get("feature_columns", [])
        ),
        "features": metadata.get(
            "feature_columns",
            [],
        ),
        "quick_validation_roc_auc": metadata.get(
            "quick_val_roc_auc_NOT_formal_evaluation"
        ),
    }


# ---------------------------------------------------------
# Recent scoring statistics
# ---------------------------------------------------------

@router.get("/analytics")
def analytics():
    rows = get_recent_transactions(100)
    return {
        "total_transactions": len(rows),
        **{key: sum(row["recommended_action"] == action for row in rows)
           for key, action in [("approved_transactions", "APPROVE"),
                               ("review_transactions", "REVIEW"),
                               ("blocked_transactions", "BLOCK")]},
        "transactions": rows,
    }


def _score(transactions: list[TransactionFeatures]) -> list[dict]:
    frame = pd.DataFrame([txn.model_dump() for txn in transactions])
    results = service.score_batch(frame).to_dict("records")
    for txn, result in zip(transactions, results):
        save_transaction(txn.transaction_ref, txn.amount, result["fraud_probability"],
                         result["risk_level"], result["action"])
    return results


@router.post("/score", response_model=ScoreResponse)
def score_transaction(transaction: TransactionFeatures):
    return _score([transaction])[0]


@router.post("/score/batch", response_model=BatchScoreResponse)
def score_batch(request: BatchScoreRequest):
    if not request.transactions:
        raise HTTPException(400, "Transaction batch cannot be empty.")
    results = _score(request.transactions)
    return {"count": len(results), "results": results}


@router.get("/transactions/recent")
def recent_transactions(
    limit: int = 10,
):
    """Return recently scored transactions."""

    limit = max(1, min(limit, 100))

    results = get_recent_transactions(limit)

    return {
        "count": len(results),
        "transactions": results,
    }


# ---------------------------------------------------------
# Root
# ---------------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "AI Risk Manager API",
        "status": "running",
        "docs": "/docs",
    }

app.include_router(router)
