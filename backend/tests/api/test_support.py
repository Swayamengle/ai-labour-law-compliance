import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.user import User

def test_support_flow(client: TestClient, db: Session, test_user_a: User, admin_user: User):
    # Get tokens
    resp_normal = client.post("/auth/login", data={"username": test_user_a.email, "password": "password123"})
    normal_token = resp_normal.json()["access_token"]
    normal_headers = {"Authorization": f"Bearer {normal_token}"}

    resp_admin = client.post("/auth/login", data={"username": admin_user.email, "password": "password123"})
    admin_token = resp_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. User creates support conversation
    resp = client.post("/support/conversations", json={
        "subject": "Notice Period Question",
        "message": "Can my employer increase my notice period?"
    }, headers=normal_headers)
    assert resp.status_code == 200
    conv = resp.json()
    assert conv["subject"] == "Notice Period Question"
    conv_id = conv["id"]

    # 2. User sends another message
    resp = client.post(f"/support/conversations/{conv_id}/messages", json={
        "content": "Also, can they deduct pay?"
    }, headers=normal_headers)
    assert resp.status_code == 200

    # 3. Admin sees conversation and unread count
    resp = client.get("/admin/support/users", headers=admin_headers)
    assert resp.status_code == 200
    users = resp.json()
    user_item = next((u for u in users if u["user_id"] == test_user_a.id), None)
    assert user_item is not None
    assert user_item["unread_count"] == 2  # Two messages from user

    # 4. Admin replies
    resp = client.post(f"/admin/support/conversations/{conv_id}/read", headers=admin_headers)
    assert resp.status_code == 200

    resp = client.post(f"/admin/support/conversations/{conv_id}/messages", json={
        "content": "I can help with that."
    }, headers=admin_headers)
    assert resp.status_code == 200

    # 5. User sees reply and unread count increments for user
    resp = client.get("/support/conversations", headers=normal_headers)
    assert resp.status_code == 200
    user_convs = resp.json()
    my_conv = next(c for c in user_convs if c["id"] == conv_id)
    assert my_conv["unread_count"] == 1 # Admin sent 1 message

    # 6. User marks as read
    resp = client.post(f"/support/conversations/{conv_id}/read", headers=normal_headers)
    assert resp.status_code == 200

    resp = client.get("/support/conversations", headers=normal_headers)
    assert next(c for c in resp.json() if c["id"] == conv_id)["unread_count"] == 0

    # 8. Non-admin cannot access admin support endpoints
    resp = client.get("/admin/support/users", headers=normal_headers)
    assert resp.status_code == 403

    # 9. Admin can close conversation
    resp = client.post(f"/admin/support/conversations/{conv_id}/close", headers=admin_headers)
    assert resp.status_code == 200

    # 10. Closed conversation rejects new messages
    resp = client.post(f"/support/conversations/{conv_id}/messages", json={
        "content": "Trying to send after close"
    }, headers=normal_headers)
    assert resp.status_code == 400

    # 11. User can create a new support query after closing
    resp = client.post("/support/conversations", json={
        "subject": "New query",
        "message": "This is a new query"
    }, headers=normal_headers)
    assert resp.status_code == 200
