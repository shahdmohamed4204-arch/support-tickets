from app.cache import Cache


class FakeCache(Cache):
    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, ttl=60):
        self.store[key] = value

    def delete(self, key):
        self.store.pop(key, None)


def _create(client):
    return client.post("/tickets/", json={
        "title": "Charged twice",
        "description": "I need a refund asap",
    }).json()


def test_get_ticket_fills_cache(client, monkeypatch):
    fake = FakeCache()
    monkeypatch.setattr("app.routers.tickets.get_cache", lambda: fake)

    created = _create(client)
    assert fake.store == {}
    client.get(f"/tickets/{created['id']}")
    assert f"ticket:{created['id']}" in fake.store


def test_update_invalidates_cache(client, monkeypatch):
    fake = FakeCache()
    monkeypatch.setattr("app.routers.tickets.get_cache", lambda: fake)

    created = _create(client)
    client.get(f"/tickets/{created['id']}")
    client.patch(f"/tickets/{created['id']}", json={"status": "closed"})

    assert fake.store == {}
    assert client.get(f"/tickets/{created['id']}").json()["status"] == "closed"


def test_delete_invalidates_cache(client, monkeypatch):
    fake = FakeCache()
    monkeypatch.setattr("app.routers.tickets.get_cache", lambda: fake)

    created = _create(client)
    client.get(f"/tickets/{created['id']}")
    client.delete(f"/tickets/{created['id']}")

    assert fake.store == {}
    assert client.get(f"/tickets/{created['id']}").status_code == 404