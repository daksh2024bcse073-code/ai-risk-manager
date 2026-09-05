"""ORM models package.

Every model must be imported here so that `Base.metadata` is complete —
both for Alembic autogenerate and for `Base.metadata.create_all()` in
scripts/tests.
"""

from app.models.alert import Alert
from app.models.customer import Customer
from app.models.risk_assessment import RiskAssessment
from app.models.transaction import Transaction
from app.models.user import User

__all__ = [
    "Alert",
    "Customer",
    "RiskAssessment",
    "Transaction",
    "User",
]
