
def test_register_user_successfully(anonymous_client):
    response = anonymous_client.post(
        "/auth/register",
        json={
            "email": "newuser@example.com",
            "full_name": "New User",
            "password": "StrongPass@2026",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "newuser@example.com"
    assert body["role"] == "user"
    assert body["is_active"] is True
    assert "password_hash" not in body


def test_register_duplicate_email(anonymous_client):
    payload = {
        "email": "duplicate@example.com",
        "full_name": "First User",
        "password": "StrongPass@2026",
    }

    first = anonymous_client.post("/auth/register", json=payload)
    second = anonymous_client.post("/auth/register", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_register_rejects_short_password(anonymous_client):
    response = anonymous_client.post(
        "/auth/register",
        json={
            "email": "short@example.com",
            "full_name": "Short Password",
            "password": "123",
        },
    )

    assert response.status_code == 422


def test_login_successfully(anonymous_client):
    anonymous_client.post(
        "/auth/register",
        json={
            "email": "login@example.com",
            "full_name": "Login User",
            "password": "StrongPass@2026",
        },
    )

    response = anonymous_client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "StrongPass@2026",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_rejects_wrong_password(anonymous_client):
    anonymous_client.post(
        "/auth/register",
        json={
            "email": "wrongpass@example.com",
            "full_name": "Wrong Password",
            "password": "StrongPass@2026",
        },
    )

    response = anonymous_client.post(
        "/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPass@2026",
        },
    )

    assert response.status_code == 401



def test_tickets_reject_request_without_token(anonymous_client):
    response = anonymous_client.get("/tickets/")
    assert response.status_code == 401


def test_tickets_reject_invalid_token(anonymous_client):
    anonymous_client.headers.update({
        "Authorization": "Bearer invalid-token"
    })

    response = anonymous_client.get("/tickets/")
    assert response.status_code == 401


def test_user_cannot_update_ticket(client, db, make_token):
    from app.models import UserModel

    user = UserModel(
        email="regular@example.com",
        full_name="Regular User",
        password_hash="test-hash",
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = make_token(user.id)

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    created = client.post(
        "/tickets/",
        json={
            "title": "Test ticket",
            "description": "I need help",
        },
    )
    assert created.status_code == 201

    response = client.patch(
        f"/tickets/{created.json()['id']}",
        json={"status": "closed"},
    )

    assert response.status_code == 403


def test_user_cannot_delete_ticket(client, db, make_token):
    from app.models import UserModel

    user = UserModel(
        email="regular-delete@example.com",
        full_name="Regular User",
        password_hash="test-hash",
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = make_token(user.id)

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    created = client.post(
        "/tickets/",
        json={
            "title": "Test ticket",
            "description": "I need help",
        },
    )
    assert created.status_code == 201

    response = client.delete(f"/tickets/{created.json()['id']}")

    assert response.status_code == 403



def test_user_cannot_access_another_users_ticket(client, db, make_token):
    from app.models import UserModel

    # Create a ticket as the admin test client.
    created = client.post(
        "/tickets/",
        json={
            "title": "Private ticket",
            "description": "This belongs to another user",
        },
    )
    assert created.status_code == 201
    ticket_id = created.json()["id"]

    # Create a regular user.
    user = UserModel(
        email="another-user@example.com",
        full_name="Another User",
        password_hash="test-hash",
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = make_token(user.id)
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    # The user must not access the admin's ticket.
    response = client.get(f"/tickets/{ticket_id}")
    assert response.status_code == 404



def test_user_sees_only_own_tickets(client, db,make_token):
    from app.models import UserModel

    # Create a ticket as admin.
    admin_ticket = client.post(
        "/tickets/",
        json={
            "title": "Admin ticket",
            "description": "Admin private ticket",
        },
    )
    assert admin_ticket.status_code == 201

    # Create a regular user.
    user = UserModel(
        email="list-user@example.com",
        full_name="List User",
        password_hash="test-hash",
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = make_token(user.id)
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    # Create a ticket as this user.
    user_ticket = client.post(
        "/tickets/",
        json={
            "title": "User ticket",
            "description": "My own ticket",
        },
    )
    assert user_ticket.status_code == 201

    response = client.get("/tickets/")

    assert response.status_code == 200
    tickets = response.json()
    assert len(tickets) == 1
    assert tickets[0]["id"] == user_ticket.json()["id"]



def test_support_agent_can_update_ticket(client, db, make_token):
    from app.models import UserModel

    # Create a ticket as admin.
    created = client.post(
        "/tickets/",
        json={
            "title": "Customer issue",
            "description": "The application is not working",
        },
    )
    assert created.status_code == 201

    # Create a support agent.
    agent = UserModel(
        email="agent@example.com",
        full_name="Support Agent",
        password_hash="test-hash",
        role="support_agent",
        is_active=True,
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)

    token = make_token(agent.id)
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.patch(
        f"/tickets/{created.json()['id']}",
        json={"status": "closed"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"



def test_support_agent_can_see_all_tickets(client, db,make_token):
    from app.models import UserModel

    first = client.post(
        "/tickets/",
        json={
            "title": "First ticket",
            "description": "Created by admin",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/tickets/",
        json={
            "title": "Second ticket",
            "description": "Created by admin",
        },
    )
    assert second.status_code == 201

    agent = UserModel(
        email="agent-list@example.com",
        full_name="Support Agent",
        password_hash="test-hash",
        role="support_agent",
        is_active=True,
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)

    token = make_token(agent.id)
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.get("/tickets/")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_support_agent_cannot_delete_ticket(client, db, make_token):
    from app.models import UserModel

    created = client.post(
        "/tickets/",
        json={
            "title": "Protected ticket",
            "description": "Should not be deleted by agent",
        },
    )
    assert created.status_code == 201

    agent = UserModel(
        email="agent-delete@example.com",
        full_name="Support Agent",
        password_hash="test-hash",
        role="support_agent",
        is_active=True,
    )
    db.add(agent)
    db.commit()
    db.refresh(agent)

    token = make_token(agent.id)
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.delete(f"/tickets/{created.json()['id']}")

    assert response.status_code == 403



def test_inactive_user_cannot_login(anonymous_client, db):
    from app.models import UserModel
    from app.security import hash_password

    user = UserModel(
        email="inactive@example.com",
        full_name="Inactive User",
        password_hash=hash_password("StrongPass@2026"),
        role="user",
        is_active=False,
    )
    db.add(user)
    db.commit()

    response = anonymous_client.post(
        "/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "StrongPass@2026",
        },
    )

    assert response.status_code == 403


def test_inactive_user_cannot_use_existing_token(client, db, make_token):
    from app.models import UserModel

    user = UserModel(
        email="inactive-token@example.com",
        full_name="Inactive Token User",
        password_hash="test-hash",
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = make_token(user.id)

    user.is_active = False
    db.commit()

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.get("/tickets/")

    assert response.status_code == 403



def test_logout_revokes_session(anonymous_client):
    anonymous_client.post(
        "/auth/register",
        json={
            "email": "logout@example.com",
            "full_name": "Logout User",
            "password": "StrongPass@2026",
        },
    )

    login_response = anonymous_client.post(
        "/auth/login",
        json={
            "email": "logout@example.com",
            "password": "StrongPass@2026",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    authenticated_client = anonymous_client
    authenticated_client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    before_logout = authenticated_client.get("/tickets/")
    assert before_logout.status_code == 200

    logout_response = authenticated_client.post("/auth/logout")
    assert logout_response.status_code == 200
    assert logout_response.json()["message"] == "Logged out successfully"

    after_logout = authenticated_client.get("/tickets/")
    assert after_logout.status_code == 401


def test_bulk_rejects_request_without_token(anonymous_client):
    response = anonymous_client.post(
        "/tickets/bulk",
        json={
            "tickets": [
                {
                    "title": "Ticket 1",
                    "description": "Help me",
                }
            ]
        },
    )
    assert response.status_code == 401


def test_image_upload_rejects_request_without_token(anonymous_client):
    response = anonymous_client.post(
        "/tickets/with-image",
        data={
            "title": "Image ticket",
            "description": "I need help",
        },
        files={
            "image": ("test.png", b"fake-image", "image/png")
        },
    )
    assert response.status_code == 401


def test_user_bulk_tickets_belong_to_current_user(
    client, db, make_token
):
    from app.models import TicketModel, UserModel

    user = UserModel(
        email="bulk-user@example.com",
        full_name="Bulk User",
        password_hash="test-hash",
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = make_token(user.id)
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.post(
        "/tickets/bulk",
        json={
            "tickets": [
                {
                    "title": "My ticket 1",
                    "description": "First request",
                },
                {
                    "title": "My ticket 2",
                    "description": "Second request",
                },
            ]
        },
    )

    assert response.status_code == 201

    tickets = client.get("/tickets/").json()
    assert len(tickets) == 2

    stored_tickets = db.query(TicketModel).all()

    assert len(stored_tickets) == 2
    assert all(ticket.owner_id == user.id for ticket in stored_tickets)