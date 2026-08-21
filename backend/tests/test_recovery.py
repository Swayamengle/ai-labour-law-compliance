import pytest
from fastapi import status
from unittest.mock import patch
from app.models.user import PasswordResetToken

def test_forgot_password_valid(client, test_user_a):
    response = client.post("/auth/forgot-password", json={
        "email": test_user_a.email
    })
    assert response.status_code == status.HTTP_200_OK
    assert "sent" in response.json()["message"]

def test_forgot_password_invalid(client):
    response = client.post("/auth/forgot-password", json={
        "email": "nobody@example.com"
    })
    # Should still return 200 to prevent account enumeration
    assert response.status_code == status.HTTP_200_OK
    assert "sent" in response.json()["message"]

def test_reset_password_valid(client, db, test_user_a):
    # First request a reset token
    client.post("/auth/forgot-password", json={
        "email": test_user_a.email
    })
    
    # Get the token from the DB
    token_record = db.query(PasswordResetToken).filter(PasswordResetToken.user_id == test_user_a.id).first()
    assert token_record is not None
    
    response = client.post("/auth/reset-password", json={
        "token": token_record.token,
        "new_password": "NewStrongPassword123!"
    })
    assert response.status_code == status.HTTP_200_OK
    
    # Verify we can login with the new password
    login_res = client.post("/auth/login", data={
        "username": test_user_a.email,
        "password": "NewStrongPassword123!"
    })
    assert login_res.status_code == status.HTTP_200_OK

def test_reset_password_invalid_token(client):
    response = client.post("/auth/reset-password", json={
        "token": "invalid_token",
        "new_password": "NewStrongPassword123!"
    })
    assert response.status_code == status.HTTP_400_BAD_REQUEST

def test_forgot_username_valid(client, test_user_a):
    response = client.post("/auth/forgot-username", json={
        "email": test_user_a.email
    })
    assert response.status_code == status.HTTP_200_OK
    assert "sent" in response.json()["message"]
