"""Database-backed transaction endpoints."""
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.customer import Customer
from app.models.enums import PaymentMethod, RiskLevel, TransactionStatus
from app.models.risk_assessment import RiskAssessment
from app.models.transaction import Transaction
from app.schemas.common import Page
from app.schemas.transaction import TransactionCreate, TransactionRead, TransactionDetail

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("", response_model=TransactionRead, status_code=201)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    if db.get(Customer, payload.customer_id) is None:
        raise HTTPException(422, "Unknown customer")
    transaction = Transaction(**payload.model_dump())
    db.add(transaction)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Transaction conflicts with an existing record") from exc
    db.refresh(transaction)
    return transaction


@router.get("", response_model=Page[TransactionRead])
def list_transactions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status: TransactionStatus | None = None,
    payment_method: PaymentMethod | None = None,
    risk_level: RiskLevel | None = None,
    customer_id: int | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
    db: Session = Depends(get_db),
):
    query = select(Transaction)
    if status is not None:
        query = query.where(Transaction.status == status)
    if payment_method is not None:
        query = query.where(Transaction.payment_method == payment_method)
    if risk_level is not None:
        query = query.join(Transaction.risk_assessment).where(RiskAssessment.risk_level == risk_level)
    if customer_id is not None:
        query = query.where(Transaction.customer_id == customer_id)
    if min_amount is not None:
        query = query.where(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.where(Transaction.amount <= max_amount)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
                       .limit(limit).offset(offset)).all()
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/{transaction_id:int}", response_model=TransactionDetail)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    transaction = db.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(404, "Transaction not found")
    return transaction
