"""Customer endpoints.

Minimal CRUD: create and list/read. Customers are also created in bulk by
the synthetic data generator (Phase 3), so this router intentionally keeps
validation strict (e.g. unique `customer_ref`) since that generator will
rely on the same constraints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.customer import Customer
from app.schemas.common import Page
from app.schemas.customer import CustomerCreate, CustomerRead

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=CustomerRead, status_code=201)
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db)):
    customer = Customer(**payload.model_dump())
    db.add(customer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Customer with customer_ref '{payload.customer_ref}' already exists.",
        ) from exc
    db.refresh(customer)
    return customer


@router.get("", response_model=Page[CustomerRead])
def list_customers(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    country: str | None = Query(default=None, min_length=2, max_length=2),
    db: Session = Depends(get_db),
):
    stmt = select(Customer)
    if country:
        stmt = stmt.where(Customer.country == country.upper())

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(Customer.created_at.desc()).limit(limit).offset(offset)
    ).all()

    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found.")
    return customer
