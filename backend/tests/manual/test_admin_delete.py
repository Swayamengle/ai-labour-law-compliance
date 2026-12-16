import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.database.session import engine, SessionLocal
from app.models.user import User
from app.models.chat import Chat
from app.models.document import Document
from app.auth import dependencies
from app.auth.hashing import hash_password

dependencies.DEV_MODE = False

client = TestClient(app)

def setup_test_users(db: Session):
    # Create an admin user
    admin = User(
        full_name="Admin User",
        email="admin_del_test@example.com",
        username="admin_del_test",
        role="admin",
        hashed_password=hash_password("password")
    )
    # Create user A
    user_a = User(
        full_name="User A",
        email="user_a_del@example.com",
        username="user_a_del",
        role="user",
        hashed_password=hash_password("password")
    )
    # Create user B
    user_b = User(
        full_name="User B",
        email="user_b_del@example.com",
        username="user_b_del",
        role="user",
        hashed_password=hash_password("password")
    )
    
    db.add(admin)
    db.add(user_a)
    db.add(user_b)
    db.commit()
    db.refresh(admin)
    db.refresh(user_a)
    db.refresh(user_b)
    
    # Create chats for A and B
    chat_a = Chat(user_id=user_a.id, title="Chat A")
    chat_b = Chat(user_id=user_b.id, title="Chat B")
    db.add(chat_a)
    db.add(chat_b)
    db.commit()
    
    # Create docs for A and B
    doc_a = Document(user_id=user_a.id, filename="doc_a.pdf", original_filename="doc_a.pdf", file_path="uploads/doc_a.pdf", content_type="application/pdf", file_size=100)
    doc_b = Document(user_id=user_b.id, filename="doc_b.pdf", original_filename="doc_b.pdf", file_path="uploads/doc_b.pdf", content_type="application/pdf", file_size=100)
    db.add(doc_a)
    db.add(doc_b)
    db.commit()
    
    return admin, user_a, user_b

def test_admin_deletion_isolation():
    db = SessionLocal()
    try:
        users_to_delete = db.query(User).filter(User.email.in_(["admin_del_test@example.com", "user_a_del@example.com", "user_b_del@example.com"])).all()
        for u in users_to_delete:
            db.delete(u)
        db.commit()
        
        admin, user_a, user_b = setup_test_users(db)
        
        # Authenticate as admin
        response = client.post("/auth/login", data={"username": admin.username, "password": "password"})
        admin_token = response.json()["access_token"]
        
        # Authenticate as user B
        response = client.post("/auth/login", data={"username": user_b.username, "password": "password"})
        user_b_token = response.json()["access_token"]
        
        headers_admin = {"Authorization": f"Bearer {admin_token}"}
        headers_b = {"Authorization": f"Bearer {user_b_token}"}
        
        # Test 1: User B tries to delete User A
        res = client.delete(f"/admin/users/{user_a.id}", headers=headers_b)
        assert res.status_code == 403, f"Normal user should not be able to delete accounts, got {res.status_code} {res.text}"
        
        # Test 2: Unauthenticated tries to delete User A
        res = client.delete(f"/admin/users/{user_a.id}")
        assert res.status_code == 401, f"Unauthenticated user should not be able to delete accounts, got {res.status_code} {res.text}"
        
        # Test 3: Admin tries to delete themselves
        res = client.delete(f"/admin/users/{admin.id}", headers=headers_admin)
        assert res.status_code == 400, f"Admin should not be able to delete themselves, got {res.status_code} {res.text}"
        
        # Test 4: Admin deletes User A
        res = client.delete(f"/admin/users/{user_a.id}", headers=headers_admin)
        assert res.status_code == 200, f"Admin should successfully delete User A, got {res.status_code} {res.text}"
        
        user_a_id = user_a.id
        user_b_id = user_b.id
        admin_id = admin.id
        
        # Verify User A is gone
        db.expire_all()
        assert db.query(User).filter(User.id == user_a_id).first() is None
        assert db.query(Chat).filter(Chat.user_id == user_a_id).first() is None
        assert db.query(Document).filter(Document.user_id == user_a_id).first() is None
        
        # Verify User B is intact
        assert db.query(User).filter(User.id == user_b_id).first() is not None
        assert db.query(Chat).filter(Chat.user_id == user_b_id).first() is not None
        assert db.query(Document).filter(Document.user_id == user_b_id).first() is not None
        
        print("All data isolation and authorization tests passed successfully.")
        
    finally:
        # Cleanup
        users_to_delete = db.query(User).filter(User.email.in_(["admin_del_test@example.com", "user_a_del@example.com", "user_b_del@example.com"])).all()
        for u in users_to_delete:
            db.delete(u)
        db.commit()
        db.close()

if __name__ == "__main__":
    test_admin_deletion_isolation()
