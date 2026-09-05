"""Shared enums for risk levels, alert statuses, and transaction status.

Centralized here so the backend, ML layer, and API schemas all reference
the same values instead of duplicating string literals.
"""

import enum


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecommendedAction(str, enum.Enum):
    APPROVE = "approve"
    MONITOR = "monitor"
    VERIFY = "verify"
    HOLD_FOR_REVIEW = "hold_for_review"


class AlertStatus(str, enum.Enum):
    NEW = "new"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class TransactionStatus(str, enum.Enum):
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"


class PaymentMethod(str, enum.Enum):
    CARD = "card"
    UPI = "upi"
    NETBANKING = "netbanking"
    WALLET = "wallet"
