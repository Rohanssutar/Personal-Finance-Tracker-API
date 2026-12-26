def test_create_transaction(client, admin_headers, admin_user):
    response = client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 150.50,
            "type": "expense",
            "category": "grocery",
            "description": "Weekly groceries",
            "date": "2026-04-06"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == admin_user.id
    assert data["amount"] == 150.50
    assert data["category"] == "grocery"


def test_get_all_transactions(client, admin_headers):
    client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 100,
            "type": "expense",
            "category": "travel",
            "description": "Bus ticket",
            "date": "2026-04-06"
        }
    )
    response = client.get(
        f"/transactions/",
        headers=admin_headers,
        )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_update_transaction(client, admin_headers):
    create_response = client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 1550,
            "type": "expense",
            "category": "shopping",
            "description": "Shoes",
            "date": "2026-04-06"
        })
    tx_id = create_response.json()["id"]

    update_respone = client.put(
        f"/transactions/{tx_id}",
        headers=admin_headers,
        json={
            "amount": 2000,
            "type": "expense",
            "category": "shopping",
            "description": "Adidas Shoes",
            "date": "2026-04-06"
        })

    assert update_respone.status_code == 200
    assert update_respone.json()["amount"] == 2000
    assert update_respone.json()["description"] == "Adidas Shoes"


def test_delete_transaction(client, admin_headers):
    create_response = client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 100,
            "type": "expense",
            "category": "shopping",
            "description": "T-shirt",
            "date": "2026-04-06"
        })
    tx_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/transactions/{tx_id}",
        headers=admin_headers,
        )
    assert delete_response.status_code == 200

    get_response = client.get(
        f"/transactions/{tx_id}",
        headers=admin_headers,
        )
    assert get_response.status_code == 404


def test_financial_summary(client, admin_headers):
    client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 5000,
            "type": "income",
            "category": "job",
            "description": "Salary",
            "date": "2026-04-01"
        })
    
    client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 1000,
            "type": "expense",
            "category": "grocery",
            "description": "Fruits and Vegetable",
            "date": "2026-04-05"
        })
    
    response = client.get(
        f"/transactions/summary",
        headers=admin_headers
        )

    assert response.status_code == 200
    data = response.json()
    assert data["total_income"] == 5000
    assert data["total_expenses"] == 1000
    assert data["balance"] == 4000


def test_category_wise_breakdown(client, admin_headers):
    client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 50,
            "type": "expense",
            "category": "grocery",
            "description": "Milk",
            "date": "2026-04-01"
        })
    
    client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 500,
            "type": "expense",
            "category": "grocery",
            "description": "Vegetables",
            "date": "2026-04-01"
        })
    
    client.post(
        f"/transactions/",
        headers=admin_headers,
        json={
            "amount": 5000,
            "type": "expense",
            "category": "travel",
            "description": "School trip",
            "date": "2026-04-01"
        })
    
    response = client.get(
        f"/transactions/category-wise-breakdown",
        headers=admin_headers,
        )
    assert response.status_code == 200
    data = response.json()

    grocery_data = next((item for item in data if item["category"] == "grocery"), None)
    travel_data = next((item for item in data if item["category"] == "travel"), None)

    assert grocery_data["total_expense"] == 550
    assert travel_data["total_expense"] == 5000

def test_admin_route_requires_authentication(client):
    response = client.post("/transactions/", json={
        "amount": 100,
        "type": "expense",
        "category": "shopping",
        "description": "Unauthorized transaction",
        "date": "2026-04-06",
    })

    assert response.status_code == 401

def test_admin_route_rejects_invalid_token(client):
    response = client.post(
        "/transactions/",
        headers={"Authorization": "Bearer invalid-token"},
        json={
            "amount": 100,
            "type": "expense",
            "category": "shopping",
            "description": "Invalid token transaction",
            "date": "2026-04-06",
        },
    )

    assert response.status_code == 401

def test_viewer_cannot_create_transaction(client, viewer_headers):
    response = client.post(
        "/transactions/",
        headers=viewer_headers,
        json={
            "amount": 100,
            "type": "expense",
            "category": "shopping",
            "description": "Forbidden transaction",
            "date": "2026-04-06",
        },
    )

    assert response.status_code == 403

def test_admin_can_create_transaction(client, admin_headers):
    response = client.post(
        "/transactions/",
        headers=admin_headers,
        json={
            "amount": 100,
            "type": "expense",
            "category": "shopping",
            "description": "Authorized transaction",
            "date": "2026-04-06",
        },
    )

    assert response.status_code == 200

def test_viewer_cannot_read_admin_transaction(
        client,
        admin_headers,
        viewer_headers
):
    create_response = client.post(
        "/transactions/",
        headers=admin_headers,
        json={
            "amount": 100,
            "type": "expense",
            "category": "shopping",
            "description": "Admin transaction",
            "date": "2026-04-06",
        },
    )

    assert create_response.status_code == 200
    transaction_id = create_response.json()["id"]

    response = client.get(
        f"/transactions/{transaction_id}",
        headers=viewer_headers,
    )

    assert response.status_code == 404

def test_viewer_cannot_update_admin_transaction(
    client,
    admin_headers,
    viewer_headers,
):
    create_response = client.post(
        "/transactions/",
        headers=admin_headers,
        json={
            "amount": 100,
            "type": "expense",
            "category": "shopping",
            "description": "Admin transaction",
            "date": "2026-04-06"
        }
    )

    transaction_id = create_response.json()["id"]
    response = client.put(
        f"/transactions/{transaction_id}",
        headers=viewer_headers,
        json={
            "amount": 200,
            "type": "expense",
            "category": "shopping",
            "description": "Unauthorized update",
            "date": "2026-04-06"
        }
    )

    assert response.status_code == 403

def test_admin_cannot_delete_another_users_transaction(
    client,
    db_session,
    admin_headers,
    viewer_user,
):
    from database_models import Transaction
    from datetime import date

    transaction = Transaction(
        user_id=viewer_user.id,
        amount=100,
        type="expense",
        category="shopping",
        description="Viewer transaction",
        date=date(2026,4,6),
    )

    db_session.add(transaction)
    db_session.commit()
    db_session.refresh(transaction)

    response = client.delete(
        f"/transactions/{transaction.id}",
        headers=admin_headers,
    )

    assert response.status_code == 404

def test_financial_summary_is_owner_scoped(
    client,
    db_session,
    admin_headers,
    admin_user,
    viewer_user,
):
    from database_models import Transaction
    from datetime import date

    admin_transaction = Transaction(
        user_id=admin_user.id,
        amount=500,
        type="income",
        category="job",
        description="Admin income",
        date=date(2026, 4, 1),
    )
    viewer_transaction = Transaction(
        user_id=viewer_user.id,
        amount=900,
        type="income",
        category="job",
        description="Viewer income",
        date=date(2026, 4, 1),
    )

    db_session.add_all([admin_transaction, viewer_transaction])
    db_session.commit()

    response = client.get(
        "/transactions/summary",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_income"] == 500