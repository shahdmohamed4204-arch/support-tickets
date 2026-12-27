from app.classifier import BaseClassifier
from app.grpc_classifier import InvalidInputError
from app.schemas import Category, Priority


class FakeClassifier(BaseClassifier):
    def __init__(self, fail=False):
        self.images = []
        self._fail = fail

    def classify(self, text, image=None):
        if self._fail:
            raise InvalidInputError("invalid image")
        self.images.append(image)
        category = Category.TECHNICAL if image else Category.GENERAL
        return category, Priority.MEDIUM


def _form():
    return {"title": "Help", "description": "hello there"}


def _post(client, content=b"fake-bytes", content_type="image/png"):
    return client.post(
        "/tickets/with-image",
        data=_form(),
        files={"image": ("shot.png", content, content_type)},
    )


def test_image_is_sent_to_classifier(client, monkeypatch):
    fake = FakeClassifier()
    monkeypatch.setattr("app.routers.tickets.get_classifier", lambda: fake)

    r = _post(client)

    assert r.status_code == 201
    assert r.json()["category"] == "technical"
    assert fake.images == [b"fake-bytes"]


def test_json_endpoint_sends_no_image(client, monkeypatch):
    fake = FakeClassifier()
    monkeypatch.setattr("app.routers.tickets.get_classifier", lambda: fake)

    client.post("/tickets/", json=_form())

    assert fake.images == [None]


def test_wrong_content_type_is_rejected(client):
    assert _post(client, content_type="text/plain").status_code == 415


def test_large_image_is_rejected(client):
    too_big = b"0" * (3 * 1024 * 1024 + 1)
    assert _post(client, content=too_big).status_code == 413


def test_invalid_image_returns_422(client, monkeypatch):
    fake = FakeClassifier(fail=True)
    monkeypatch.setattr("app.routers.tickets.get_classifier", lambda: fake)

    assert _post(client).status_code == 422