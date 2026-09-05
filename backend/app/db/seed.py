"""Seed mechanism for local development.

This is NOT the Phase 3 synthetic fraud-pattern dataset generator (that
comes later and will produce a much larger, behaviorally-realistic
dataset for ML training). This is a small, fast seed — a handful of
customers and transactions with a couple of risk assessments and alerts
already attached — so the CRUD APIs and frontend have something real to
hit while developing.

Usage:
    python -m app.db.seed          # seed (skips if data already exists)
    python -m app.db.seed --reset  # drop all rows and reseed
"""

import argparse
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from faker import Faker

from app.db.session import SessionLocal, engine
from app.models.alert import Alert
from app.models.customer import Customer
from app.models.enums import PaymentMethod, TransactionStatus
from app.models.risk_assessment import RiskAssessment
from app.models.transaction import Transaction
from app.services.risk_assessments import create_risk_assessment

fake = Faker()
Faker.seed(42)
random.seed(42)

COUNTRIES = ["IN", "US", "GB", "AE", "SG"]


def _make_customer(i: int) -> Customer:
    return Customer(
        customer_ref=f"CUST_{i:05d}",
        signup_date=fake.date_between(start_date="-2y", end_date="-1d"),
        country=random.choice(COUNTRIES),
    )


def _make_transaction(i: int, customer: Customer, base_time: datetime) -> Transaction:
    occurred_at = base_time - timedelta(
        hours=random.randint(0, 24 * 30), minutes=random.randint(0, 59)
    )
    return Transaction(
        transaction_ref=f"TXN_{10000 + i}",
        customer_id=customer.id,
        amount=Decimal(str(round(random.uniform(100, 25000), 2))),
        currency="INR",
        payment_method=random.choice(list(PaymentMethod)),
        status=random.choices(
            list(TransactionStatus), weights=[0.88, 0.10, 0.02], k=1
        )[0],
        card_ref=f"CARD_{random.randint(1, 40):04d}",
        device_ref=f"DEV_{random.randint(1, 60):04d}",
        ip_ref=f"IP_{random.randint(1, 80):04d}",
        country=customer.country,
        occurred_at=occurred_at,
    )


def seed(db_session_factory=SessionLocal, num_customers: int = 25, num_transactions: int = 150) -> None:
    db = db_session_factory()
    try:
        if db.query(Customer).first() is not None:
            print("Database already has data — skipping seed. Use --reset to reseed.")
            return

        now = datetime.now(timezone.utc)

        customers = [_make_customer(i) for i in range(1, num_customers + 1)]
        db.add_all(customers)
        db.flush()  # assign customer ids

        transactions = [
            _make_transaction(i, random.choice(customers), now)
            for i in range(1, num_transactions + 1)
        ]
        db.add_all(transactions)
        db.flush()  # assign transaction ids

        # Attach a handful of illustrative risk assessments / alerts so the
        # alerts + transaction-detail endpoints have real data to return.
        # This is a stand-in for the real risk engine (Phase 5+).
        sample_size = max(1, len(transactions) // 10)
        for txn in random.sample(transactions, sample_size):
            score = round(random.uniform(55, 98), 1)
            reasons = [
                "Transaction amount is significantly above customer's historical average",
                f"Card {txn.card_ref} was previously associated with multiple accounts",
                f"Transaction originated from device {txn.device_ref}, seen on other accounts",
            ]
            create_risk_assessment(
                db, txn, risk_score=score, reasons=random.sample(reasons, k=2)
            )

        db.commit()
        print(
            f"Seeded {len(customers)} customers, {len(transactions)} transactions, "
            f"{sample_size} risk assessments/alerts."
        )
    finally:
        db.close()


def reset() -> None:
    """Clear all seeded rows without touching the Alembic-managed schema.

    Deletes in FK-safe order (children before parents) rather than
    dropping/recreating tables, so `alembic_version` stays in sync with
    the schema Alembic applied.
    """
    print("Clearing existing rows...")
    with engine.begin() as conn:
        for model in (Alert, RiskAssessment, Transaction, Customer):
            conn.execute(model.__table__.delete())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the AI Risk Manager database.")
    parser.add_argument(
        "--reset", action="store_true", help="Drop and recreate all tables before seeding."
    )
    args = parser.parse_args()

    if args.reset:
        reset()

    seed()
