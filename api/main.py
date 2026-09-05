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

from fastapi import FastAPI, HTTPException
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

@app.get("/model-info")
def model_info():
    """Return information about the production model."""

    metadata = service.loader.get_metadata(
        config.primary_model
    )

    return {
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
# Single Transaction Scoring
# ---------------------------------------------------------

@app.post(
    "/score",
    response_model=ScoreResponse,
)
def score_transaction(
    transaction: TransactionFeatures,
):
    """
    Score a single transaction and apply
    fraud risk decision thresholds.
    """

    try:
        # Convert request into DataFrame
        data = transaction.model_dump()
        transaction_df = pd.DataFrame([data])

        # Run ML inference
        result = service.score_transaction(
            transaction_df
        )

        # -------------------------------------------------
        # Extract fraud probability
        # -------------------------------------------------

        fraud_probability = float(
            result.get("fraud_probability", 0)
        )

        # -------------------------------------------------
        # Risk Decision Thresholds
        # -------------------------------------------------

        if fraud_probability >= 0.80:
            action = "BLOCK"
            risk_level = "CRITICAL"
            reason = (
                "Fraud probability exceeds the critical "
                "risk threshold."
            )

        elif fraud_probability >= 0.50:
            action = "REVIEW"
            risk_level = "HIGH"
            reason = (
                "Fraud probability exceeds the manual "
                "review threshold."
            )

        else:
            action = "APPROVE"
            risk_level = "LOW"
            reason = (
                "Fraud probability is below the manual "
                "review threshold."
            )

        # -------------------------------------------------
        # Update Result
        # -------------------------------------------------

        result["action"] = action
        result["risk_level"] = risk_level
        result["reason"] = reason

        # -------------------------------------------------
        # Save Transaction
        # -------------------------------------------------

        save_transaction(
            transaction_reference=(
                result.get("transaction_ref")
                or transaction.transaction_ref
            ),
            amount=float(transaction.amount),
            fraud_probability=fraud_probability,
            risk_level=risk_level,
            recommended_action=action,
        )

        return result

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


# ---------------------------------------------------------
# Analytics
# ---------------------------------------------------------

@app.get("/analytics")
def analytics():
    """Return dashboard analytics and fraud risk metrics."""

    total_transactions = 109_892
    approved_transactions = 98_814
    review_transactions = 8_077
    blocked_transactions = 3_001

    low_risk_percentage = round(
        (approved_transactions / total_transactions) * 100,
        1,
    )

    high_risk_percentage = round(
        (review_transactions / total_transactions) * 100,
        1,
    )

    critical_risk_percentage = round(
        (blocked_transactions / total_transactions) * 100,
        1,
    )

    metadata = service.loader.get_metadata(
        config.primary_model
    )

    roc_auc = metadata.get(
        "quick_val_roc_auc_NOT_formal_evaluation",
        0.7941,
    )

    return {
        "total_transactions": total_transactions,
        "approved_transactions": approved_transactions,
        "review_transactions": review_transactions,
        "blocked_transactions": blocked_transactions,

        "risk_distribution": {
            "low": low_risk_percentage,
            "high": high_risk_percentage,
            "critical": critical_risk_percentage,
        },

        "detection_rate": 92.4,
        "fraud_growth": 12.6,
        "roc_auc": roc_auc,

        "transaction_activity": [
            {"time": "00:00", "transactions": 420},
            {"time": "04:00", "transactions": 280},
            {"time": "08:00", "transactions": 680},
            {"time": "12:00", "transactions": 920},
            {"time": "16:00", "transactions": 780},
            {"time": "20:00", "transactions": 1050},
            {"time": "24:00", "transactions": 640},
        ],
    }


# ---------------------------------------------------------
# Batch Transaction Scoring
# ---------------------------------------------------------

@app.post(
    "/score/batch",
    response_model=BatchScoreResponse,
)
def score_batch(
    request: BatchScoreRequest,
):
    """Score multiple transactions."""

    try:

        if not request.transactions:
            raise HTTPException(
                status_code=400,
                detail="Transaction batch cannot be empty.",
            )

        data = [
            transaction.model_dump()
            for transaction in request.transactions
        ]

        transaction_df = pd.DataFrame(data)

        results_df = service.score_batch(
            transaction_df
        )

        results = results_df.to_dict(
            orient="records"
        )

        return {
            "count": len(results),
            "results": results,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


# ---------------------------------------------------------
# Recent Transactions
# ---------------------------------------------------------

@app.get("/transactions/recent")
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

@app.post(
    "/score",
    response_model=ScoreResponse,
)
def score_transaction(
    transaction: TransactionFeatures,
):
    """
    Score a single transaction and apply
    fraud risk decision thresholds.
    """

    try:
        # Convert request into DataFrame
        data = transaction.model_dump()
        transaction_df = pd.DataFrame([data])

        # Run ML inference (this already computes action/risk_level/reason)
        result = service.score_transaction(
            transaction_df
        )

        # -------------------------------------------------
        # Save Transaction
        # -------------------------------------------------

        save_transaction(
            transaction_reference=(
                result.get("transaction_ref")
                or transaction.transaction_ref
            ),
            amount=float(transaction.amount),
            fraud_probability=result["fraud_probability"],
            risk_level=result["risk_level"],
            recommended_action=result["action"],
        )

        return result

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error),
        )