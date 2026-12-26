from app.events import EventPublisher


class RecordingPublisher(EventPublisher):
    def __init__(self):
        self.events = []

    def publish(self, event_type, data):
        self.events.append((event_type, data))


def _create(client):
    return client.post("/tickets/", json={
        "title": "Charged twice",
        "description": "I need a refund asap",
    }).json()


def test_closing_ticket_publishes_event(client, monkeypatch):
    recorder = RecordingPublisher()
    monkeypatch.setattr("app.routers.tickets.get_publisher", lambda: recorder)

    created = _create(client)
    client.patch(f"/tickets/{created['id']}", json={"status": "closed"})

    assert [e[0] for e in recorder.events] == ["ticket.created", "ticket.closed"]
    assert recorder.events[1][1]["previous_status"] == "open"


def test_non_closing_change_publishes_no_closed_event(client, monkeypatch):
    recorder = RecordingPublisher()
    monkeypatch.setattr("app.routers.tickets.get_publisher", lambda: recorder)

    created = _create(client)
    client.patch(f"/tickets/{created['id']}", json={"status": "in_progress"})

    assert [e[0] for e in recorder.events] == ["ticket.created"]