import pytest
from fastapi import status
from app.models.chat import Chat
from app.models.document import Document
from unittest.mock import patch

@pytest.fixture
def test_chat_b(db, test_user_b):
    chat = Chat(user_id=test_user_b.id, title="User B Chat")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat

@pytest.fixture
def test_doc_b(db, test_user_b):
    doc = Document(
        user_id=test_user_b.id,
        filename="User B Doc.pdf",
        original_filename="User B Doc.pdf",
        file_path="/tmp/user_b_doc.pdf",
        file_size=1024,
        content_type="application/pdf"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

def get_token_for_user(client, email, password="password123"):
    response = client.post("/auth/login", data={"username": email, "password": password})
    return response.json()["access_token"]

@patch("app.auth.dependencies.DEV_MODE", False)
def test_user_a_cannot_access_user_b_chat(client, test_user_a, test_chat_b):
    token = get_token_for_user(client, test_user_a.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(f"/chat/{test_chat_b.id}", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND

@patch("app.auth.dependencies.DEV_MODE", False)
def test_user_a_cannot_access_user_b_document(client, test_user_a, test_doc_b):
    token = get_token_for_user(client, test_user_a.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get(f"/documents/{test_doc_b.id}", headers=headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND

@patch("app.auth.dependencies.DEV_MODE", False)
def test_admin_dashboard_access_denied_for_normal_user(client, test_user_a):
    token = get_token_for_user(client, test_user_a.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/admin/users", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN

@patch("app.auth.dependencies.DEV_MODE", False)
def test_admin_dashboard_access_allowed_for_admin(client, admin_user):
    token = get_token_for_user(client, admin_user.email)
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/admin/users", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert isinstance(response.json(), list)


@patch("app.auth.dependencies.DEV_MODE", False)
def test_admin_deletion_isolation(client, db, admin_user, test_user_a, test_user_b):
    from app.models.user import User

    admin_token = get_token_for_user(client, admin_user.email)
    user_b_token = get_token_for_user(client, test_user_b.email)
    headers_admin = {"Authorization": f"Bearer {admin_token}"}
    headers_b = {"Authorization": f"Bearer {user_b_token}"}

    # Normal user cannot delete another user
    res = client.delete(f"/admin/users/{test_user_a.id}", headers=headers_b)
    assert res.status_code == status.HTTP_403_FORBIDDEN

    # Unauthenticated request rejected
    res = client.delete(f"/admin/users/{test_user_a.id}")
    assert res.status_code == status.HTTP_401_UNAUTHORIZED

    # Admin cannot delete themselves
    res = client.delete(f"/admin/users/{admin_user.id}", headers=headers_admin)
    assert res.status_code == status.HTTP_400_BAD_REQUEST

    # Admin deletes User A while User B remains intact
    with patch("app.services.document_cleanup_service.delete_document_chunks"):
        res = client.delete(f"/admin/users/{test_user_a.id}", headers=headers_admin)
    assert res.status_code == status.HTTP_200_OK

    db.expire_all()
    assert db.query(User).filter(User.id == test_user_a.id).first() is None
    assert db.query(User).filter(User.id == test_user_b.id).first() is not None
