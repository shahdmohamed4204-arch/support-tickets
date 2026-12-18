def test_create_ticket_is_classified(client):
    r = client.post("/tickets/", json={
        "title": "Charged twice",
        "description": "I need a refund asap",
    })
    assert r.status_code == 201
    body = r.json()
    assert body["category"] == "billing"
    assert body["priority"] == "high"
    assert body["status"] == "open"


def test_update_ticket_status(client):
    created = client.post("/tickets/", json={
        "title": "App crash",
        "description": "There is an error on login",
    }).json()
    r = client.patch(f"/tickets/{created['id']}", json={"status": "closed"})
    assert r.status_code == 200
    assert r.json()["status"] == "closed"


def test_delete_ticket(client):
    created = client.post("/tickets/", json={
        "title": "Question",
        "description": "How do I change my plan?",
    }).json()
    assert client.delete(f"/tickets/{created['id']}").status_code == 204
    assert client.get(f"/tickets/{created['id']}").status_code == 404


def test_get_missing_ticket_returns_404(client):
    assert client.get("/tickets/9999").status_code == 404


def test_pagination(client):
    for i in range(5):
        client.post("/tickets/", json={
            "title": f"Ticket {i}",
            "description": "General question",
        })
    first = client.get("/tickets/", params={"limit": 2, "offset": 0}).json()
    second = client.get("/tickets/", params={"limit": 2, "offset": 2}).json()
    assert [t["id"] for t in first] == [1, 2]
    assert [t["id"] for t in second] == [3, 4]


def test_limit_too_large_returns_422(client):
    assert client.get("/tickets/", params={"limit": 500}).status_code == 422  