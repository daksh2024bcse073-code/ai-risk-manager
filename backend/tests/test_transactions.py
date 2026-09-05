def _txn_payload(sample_customer, **overrides):
    payload = {
        "transaction_ref": "TXN_10001",
        "customer_id": sample_customer.id,
        "amount": "1500.00",
        "currency": "INR",
        "payment_method": "card",
        "status": "success",
        "card_ref": "CARD_0001",
        "device_ref": "DEV_0001",
        "ip_ref": "IP_0001",
        "country": "IN",
        "occurred_at": "2026-01-01T10:00:00Z",
    }
    payload.update(overrides)
    return payload


def test_create_transaction(client, sample_customer):
    response = client.post("/api/transactions", json=_txn_payload(sample_customer))
    assert response.status_code == 201
    body = response.json()
    assert body["transaction_ref"] == "TXN_10001"
    assert body["amount"] == "1500.00"


def test_create_transaction_unknown_customer_returns_422(client):
    response = client.post("/api/transactions", json=_txn_payload(type("C", (), {"id": 999999})))
    assert response.status_code == 422


def test_create_transaction_duplicate_ref_returns_409(client, sample_customer):
    payload = _txn_payload(sample_customer)
    first = client.post("/api/transactions", json=payload)
    assert first.status_code == 201

    second = client.post("/api/transactions", json=payload)
    assert second.status_code == 409


def test_create_transaction_rejects_non_positive_amount(client, sample_customer):
    response = client.post(
        "/api/transactions", json=_txn_payload(sample_customer, amount="0.00")
    )
    assert response.status_code == 422


def test_list_transactions_filters_by_status(client, sample_customer):
    client.post(
        "/api/transactions",
        json=_txn_payload(sample_customer, transaction_ref="TXN_A", status="success"),
    )
    client.post(
        "/api/transactions",
        json=_txn_payload(sample_customer, transaction_ref="TXN_B", status="failed"),
    )

    response = client.get("/api/transactions?status=failed")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["transaction_ref"] == "TXN_B"


def test_list_transactions_filters_by_amount_range(client, sample_customer):
    client.post(
        "/api/transactions",
        json=_txn_payload(sample_customer, transaction_ref="TXN_LOW", amount="100.00"),
    )
    client.post(
        "/api/transactions",
        json=_txn_payload(sample_customer, transaction_ref="TXN_HIGH", amount="9000.00"),
    )

    response = client.get("/api/transactions?min_amount=500")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["transaction_ref"] == "TXN_HIGH"


def test_get_transaction_detail_includes_null_risk_assessment_when_unscored(
    client, sample_customer
):
    created = client.post("/api/transactions", json=_txn_payload(sample_customer)).json()

    response = client.get(f"/api/transactions/{created['id']}")
    assert response.status_code == 200
    body = response.json()
    assert body["risk_assessment"] is None


def test_get_transaction_not_found_returns_404(client):
    response = client.get("/api/transactions/999999")
    assert response.status_code == 404
