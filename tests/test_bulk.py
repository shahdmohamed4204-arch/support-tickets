from concurrent import futures

import grpc

from app.events import EventPublisher
from app.grpc_classifier import GrpcClassifier
from classifier_service.server import ClassifierService
from protos import classifier_pb2_grpc


class RecordingPublisher(EventPublisher):
    def __init__(self):
        self.events = []

    def publish(self, event_type, data):
        self.events.append((event_type, data))


def _payload():
    return {"tickets": [
        {"title": "Charged twice", "description": "I need a refund asap"},
        {"title": "App crash", "description": "There is an error on login"},
        {"title": "Question", "description": "How do I change my plan?"},
    ]}


def test_bulk_creates_and_classifies_all(client):
    r = client.post("/tickets/bulk", json=_payload())
    assert r.status_code == 201
    body = r.json()
    assert [t["category"] for t in body] == ["billing", "technical", "general"]
    assert [t["id"] for t in body] == sorted(t["id"] for t in body)
    assert len(client.get("/tickets/").json()) == 3


def test_bulk_validates_size(client):
    assert client.post("/tickets/bulk", json={"tickets": []}).status_code == 422
    too_many = {"tickets": [{"title": "t", "description": "d"}] * 51}
    assert client.post("/tickets/bulk", json=too_many).status_code == 422


def test_bulk_publishes_one_event_per_ticket(client, monkeypatch):
    recorder = RecordingPublisher()
    monkeypatch.setattr("app.routers.tickets.get_publisher", lambda: recorder)

    client.post("/tickets/bulk", json=_payload())

    assert [e[0] for e in recorder.events] == ["ticket.created"] * 3


def test_grpc_classify_many_round_trip():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    classifier_pb2_grpc.add_ClassifierServicer_to_server(
        ClassifierService(), server
    )
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    try:
        classifier = GrpcClassifier(f"127.0.0.1:{port}")
        results = classifier.classify_many(
            ["I need a refund asap", "the app has an error", "hello there"]
        )
    finally:
        server.stop(None)

    assert [category.value for category, _ in results] == [
        "billing", "technical", "general",
    ]