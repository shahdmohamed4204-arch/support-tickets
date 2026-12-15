from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_ticket_is_classified():
    r = client.post("/tickets/", json={
        "title": "Charged twice",
        "description": "I need a refund asap",
    })
    assert r.status_code == 201
    body = r.json()
    assert body["category"] == "billing"
    assert body["priority"] == "high"
    assert body["status"] == "open"

def test_update_ticket_status():
    created = client.post("/tickets/", json={
        "title": "App crash",
        "description": "There is an error on login",
    }).json()
    r = client.patch(f"/tickets/{created['id']}", json={"status": "closed"})
    assert r.status_code == 200
    assert r.json()["status"] == "closed"

def test_delete_ticket():
    created = client.post("/tickets/", json={
        "title": "Question",
        "description": "How do I change my plan?",
    }).json()
    assert client.delete(f"/tickets/{created['id']}").status_code == 204
    assert client.get(f"/tickets/{created['id']}").status_code == 404

def test_get_missing_ticket_returns_404():
    assert client.get("/tickets/9999").status_code == 404