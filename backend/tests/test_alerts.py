from datetime import datetime, timezone
from decimal import Decimal

from app.models.enums import PaymentMethod, TransactionStatus
from app.models.transaction import Transaction
from app.services.risk_assessments import create_risk_assessment


def _make_high_risk_transaction(db_session, sample_customer, ref="TXN_HR_1"):
    txn = Transaction(
        transaction_ref=ref,
        customer_id=sample_customer.id,
        amount=Decimal("9999.00"),
        currency="INR",
        payment_method=PaymentMethod.CARD,
        status=TransactionStatus.SUCCESS,
        card_ref="CARD_0099",
        device_ref="DEV_0099",
        ip_ref="IP_0099",
        country="IN",
        occurred_at=datetime.now(timezone.utc),
    )
    db_session.add(txn)
    db_session.flush()

    create_risk_assessment(
        db_session,
        txn,
        risk_score=91.0,
        reasons=["Transaction amount far above customer's historical average"],
    )
    db_session.commit()
    return txn


def test_high_risk_transaction_creates_an_alert(client, db_session, sample_customer):
    _make_high_risk_transaction(db_session, sample_customer)

    response = client.get("/api/alerts")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["status"] == "new"


def test_low_risk_transaction_does_not_create_an_alert(client, db_session, sample_customer):
    txn = Transaction(
        transaction_ref="TXN_LOW_RISK",
        customer_id=sample_customer.id,
        amount=Decimal("100.00"),
        currency="INR",
        payment_method=PaymentMethod.CARD,
        status=TransactionStatus.SUCCESS,
        card_ref="CARD_0001",
        device_ref="DEV_0001",
        ip_ref="IP_0001",
        country="IN",
        occurred_at=datetime.now(timezone.utc),
    )
    db_session.add(txn)
    db_session.flush()
    create_risk_assessment(db_session, txn, risk_score=5.0, reasons=[])
    db_session.commit()

    response = client.get("/api/alerts")
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_resolve_alert_updates_status_and_timestamp(client, db_session, sample_customer):
    _make_high_risk_transaction(db_session, sample_customer)
    alert_id = client.get("/api/alerts").json()["items"][0]["id"]

    response = client.post(f"/api/alerts/{alert_id}/resolve")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "resolved"
    assert body["resolved_at"] is not None


def test_mark_alert_false_positive(client, db_session, sample_customer):
    _make_high_risk_transaction(db_session, sample_customer)
    alert_id = client.get("/api/alerts").json()["items"][0]["id"]

    response = client.post(f"/api/alerts/{alert_id}/false-positive")
    assert response.status_code == 200
    assert response.json()["status"] == "false_positive"


def test_resolve_nonexistent_alert_returns_404(client):
    response = client.post("/api/alerts/999999/resolve")
    assert response.status_code == 404


def test_list_alerts_filters_by_status(client, db_session, sample_customer):
    _make_high_risk_transaction(db_session, sample_customer, ref="TXN_HR_2")
    alert_id = client.get("/api/alerts").json()["items"][0]["id"]
    client.post(f"/api/alerts/{alert_id}/resolve")

    response = client.get("/api/alerts?status=resolved")
    assert response.status_code == 200
    assert response.json()["total"] == 1

    response = client.get("/api/alerts?status=new")
    assert response.status_code == 200
    assert response.json()["total"] == 0
