def test_create_customer(client):
    response = client.post(
        "/api/customers",
        json={"customer_ref": "CUST_00042", "signup_date": "2024-01-01", "country": "IN"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["customer_ref"] == "CUST_00042"
    assert body["country"] == "IN"
    assert "id" in body


def test_create_customer_duplicate_ref_returns_409(client):
    payload = {"customer_ref": "CUST_00042", "signup_date": "2024-01-01", "country": "IN"}
    first = client.post("/api/customers", json=payload)
    assert first.status_code == 201

    second = client.post("/api/customers", json=payload)
    assert second.status_code == 409


def test_list_customers_returns_paginated_results(client):
    for i in range(3):
        client.post(
            "/api/customers",
            json={
                "customer_ref": f"CUST_0000{i}",
                "signup_date": "2024-01-01",
                "country": "IN",
            },
        )

    response = client.get("/api/customers?limit=2")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["limit"] == 2


def test_get_customer_not_found_returns_404(client):
    response = client.get("/api/customers/999999")
    assert response.status_code == 404


def test_get_customer_returns_the_right_record(client, sample_customer):
    response = client.get(f"/api/customers/{sample_customer.id}")
    assert response.status_code == 200
    assert response.json()["customer_ref"] == sample_customer.customer_ref
