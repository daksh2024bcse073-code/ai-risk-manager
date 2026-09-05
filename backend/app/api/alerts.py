"""Alert endpoints.

Alerts aren't created via the public API — they're raised automatically
when a risk assessment crosses the alert threshold (see
`app/services/risk_assessments.py`). This router covers the merchant's
investigation workflow: list, read, resolve, and mark-false-positive.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.alert import Alert
from app.models.enums import AlertStatus
from app.schemas.alert import AlertRead, AlertStatusUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=Page[AlertRead])
def list_alerts(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status: AlertStatus | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(Alert)
    if status is not None:
        stmt = stmt.where(Alert.status == status)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(Alert.created_at.desc()).limit(limit).offset(offset)
    ).all()

    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/{alert_id}", response_model=AlertRead)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return alert


def _transition(db: Session, alert_id: int, new_status: AlertStatus) -> Alert:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.status = new_status
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return alert


@router.post("/{alert_id}/resolve", response_model=AlertRead)
def resolve_alert(
    alert_id: int, payload: AlertStatusUpdate | None = None, db: Session = Depends(get_db)
):
    return _transition(db, alert_id, AlertStatus.RESOLVED)


@router.post("/{alert_id}/false-positive", response_model=AlertRead)
def mark_alert_false_positive(
    alert_id: int, payload: AlertStatusUpdate | None = None, db: Session = Depends(get_db)
):
    return _transition(db, alert_id, AlertStatus.FALSE_POSITIVE)
