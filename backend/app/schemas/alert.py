"""Pydantic schemas for Alert CRUD.

Alerts are created internally when a risk assessment crosses the alert
threshold (from Phase 8 onward). The public API supports listing, reading,
and the investigation-workflow status transitions (resolve /
false-positive) described in the product spec.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import AlertStatus


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_id: int
    risk_assessment_id: int
    status: AlertStatus
    summary: str
    created_at: datetime
    resolved_at: datetime | None = None


class AlertStatusUpdate(BaseModel):
    """Optional note explaining why the alert was resolved / marked false-positive."""

    note: str | None = None
