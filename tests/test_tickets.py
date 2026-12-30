from sqlalchemy import select

from app.models import TicketHistoryModel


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

def test_status_change_creates_history(client, db):
    created = client.post("/tickets/", json={
        "title": "Charged twice",
        "description": "I need a refund",
    }).json()
    client.patch(f"/tickets/{created['id']}", json={"status": "closed"})

    rows = db.scalars(select(TicketHistoryModel)).all()
    assert len(rows) == 1
    assert rows[0].action == "status: open -> closed"


def test_priority_change_creates_no_history(client, db):
    created = client.post("/tickets/", json={
        "title": "Question",
        "description": "How do I change my plan?",
    }).json()
    client.patch(f"/tickets/{created['id']}", json={"priority": "low"})

    assert db.scalars(select(TicketHistoryModel)).all() == []     