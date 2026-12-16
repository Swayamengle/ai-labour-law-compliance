import os
import sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.core.config import DOCUMENT_UPLOADS_DIR
from app.database.session import SessionLocal
from app.models.user import User
from app.models.chat import Chat
from app.models.document import Document
from app.models.chat_document import ChatDocument
from app.services.chat_service import delete_chat
from app.services.admin_service import delete_user_account
from app.services.vector_store_service import store_document_chunks, _get_collection

db = SessionLocal()

def run_tests():
    print("--- Setting up Test Data ---")
    
    # 1. Ensure DEV_USER exists (User ID 3) or create a dummy user
    user = db.query(User).filter(User.username == "del_test_user").first()
    if not user:
        user = User(username="del_test_user", email="del@test.com", hashed_password="pwd", full_name="Del Test")
        db.add(user)
        db.commit()
        db.refresh(user)

    # 2. Create Global Labour Law vector (in a different collection or as a special document)
    # We will simulate a global labour law document in ChromaDB
    print("Creating Global Labour Law vector...")
    store_document_chunks(
        document_id=9999, 
        filename="Labour_Law.pdf", 
        user_id=1, 
        chunks=["Global labour law chunk"], 
        embeddings=[[0.1] * 768], 
        collection_name="employment_contracts"
    )

    # 3. Create dummy chat, document, and chat_document
    chat = Chat(user_id=user.id, title="Test Chat Deletion")
    db.add(chat)
    db.commit()
    db.refresh(chat)

    DOCUMENT_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    test_del_file = DOCUMENT_UPLOADS_DIR / "test_del_file.pdf"
    with open(test_del_file, "w") as f:
        f.write("dummy pdf")

    doc = Document(
        user_id=user.id, 
        filename="test_del_file.pdf", 
        original_filename="test_del.pdf", 
        file_path=str(test_del_file), 
        file_size=10, 
        content_type="application/pdf"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    chat_doc = ChatDocument(chat_id=chat.id, document_id=doc.id)
    db.add(chat_doc)
    db.commit()

    # 4. Create user vector
    print("Creating User Document vector...")
    store_document_chunks(
        document_id=doc.id, 
        filename="test_del_file.pdf", 
        user_id=user.id, 
        chunks=["User document chunk"], 
        embeddings=[[0.2] * 768], 
        collection_name="employment_contracts"
    )

    # Verify setup
    collection = _get_collection("employment_contracts")
    res_global = collection.get(where={"document_id": 9999})
    res_user = collection.get(where={"document_id": doc.id})
    print(f"Setup verification - Global Vectors: {len(res_global['ids'])}, User Vectors: {len(res_user['ids'])}")

    print("\n--- Running TEST 1: Delete Chat ---")
    delete_chat(db, user, chat.id)

    # Verify Chat Deletion
    chat_check = db.query(Chat).filter(Chat.id == chat.id).first()
    doc_check = db.query(Document).filter(Document.id == doc.id).first()
    file_exists = test_del_file.exists()
    res_user_after = collection.get(where={"document_id": doc.id})
    res_global_after = collection.get(where={"document_id": 9999})

    print(f"Chat exists in DB: {chat_check is not None}")
    print(f"Doc exists in DB: {doc_check is not None}")
    print(f"File exists: {file_exists}")
    print(f"User Vectors remaining: {len(res_user_after['ids'])}")
    print(f"Global Vectors remaining: {len(res_global_after['ids'])}")

    assert chat_check is None
    assert doc_check is None
    assert not file_exists
    assert len(res_user_after['ids']) == 0
    assert len(res_global_after['ids']) > 0

    print("\n--- Running TEST 2: Account Deletion ---")
    # Add new doc for user
    chat2 = Chat(user_id=user.id, title="Test Account Deletion")
    db.add(chat2)
    db.commit()

    test_acc_file = DOCUMENT_UPLOADS_DIR / "test_account_del_file.pdf"
    with open(test_acc_file, "w") as f:
        f.write("dummy pdf 2")

    doc2 = Document(
        user_id=user.id, 
        filename="test_account_del_file.pdf", 
        original_filename="test_account.pdf", 
        file_path=str(test_acc_file), 
        file_size=10, 
        content_type="application/pdf"
    )
    db.add(doc2)
    db.commit()

    store_document_chunks(
        document_id=doc2.id, 
        filename="test_account_del_file.pdf", 
        user_id=user.id, 
        chunks=["User document chunk 2"], 
        embeddings=[[0.3] * 768], 
        collection_name="employment_contracts"
    )

    delete_user_account(db, user.id)

    user_check = db.query(User).filter(User.id == user.id).first()
    file2_exists = test_acc_file.exists()
    res_user2_after = collection.get(where={"document_id": doc2.id})
    res_global_final = collection.get(where={"document_id": 9999})

    print(f"User exists in DB: {user_check is not None}")
    print(f"File 2 exists: {file2_exists}")
    print(f"User 2 Vectors remaining: {len(res_user2_after['ids'])}")
    print(f"Global Vectors final: {len(res_global_final['ids'])}")

    assert user_check is None
    assert not file2_exists
    assert len(res_user2_after['ids']) == 0
    assert len(res_global_final['ids']) > 0

    print("\nALL DELETION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
