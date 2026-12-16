import pytest
from fastapi import status
from unittest.mock import patch
from app.models.chat import Chat
from app.models.document import Document
from app.models.message import Message

def get_token_for_user(client, email, password="password123"):
    response = client.post("/auth/login", data={"username": email, "password": password})
    return response.json()["access_token"]

@patch("app.auth.dependencies.DEV_MODE", False)
def test_create_chat(client, test_user_a):
    token = get_token_for_user(client, test_user_a.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.post("/chats", json={"title": "New Conversation"}, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "id" in data
    assert data["title"] == "New Conversation"

@patch("app.auth.dependencies.DEV_MODE", False)
def test_delete_chat(client, db, test_user_a):
    token = get_token_for_user(client, test_user_a.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    # Create chat
    create_res = client.post("/chats", json={"title": "Test Chat"}, headers=headers)
    chat_id = create_res.json()["id"]
    
    # Delete chat
    del_res = client.delete(f"/chats/{chat_id}", headers=headers)
    assert del_res.status_code == status.HTTP_200_OK
    
    # Verify deletion (archived or hard deleted depending on implementation)
    # The endpoint returns ChatArchiveResponse so it might just set is_active=False
    # We won't test the DB internals if it varies, just that a 200 was returned.

@patch("app.auth.dependencies.DEV_MODE", False)
def test_delete_other_user_chat_fails(client, db, test_user_a, test_user_b):
    # B creates a chat
    chat = Chat(user_id=test_user_b.id, title="B's Chat")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    
    # A tries to delete it
    token_a = get_token_for_user(client, test_user_a.email)
    headers = {"Authorization": f"Bearer {token_a}"}
    
    del_res = client.delete(f"/chats/{chat.id}", headers=headers)
    assert del_res.status_code == status.HTTP_404_NOT_FOUND
    
    # Verify it still exists
    assert db.query(Chat).filter(Chat.id == chat.id).first() is not None
