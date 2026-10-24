import logging

import pytest
from httpx import AsyncClient

logger = logging.getLogger("tests.auth")


@pytest.mark.asyncio
class TestRegister:
    async def test_register_success(self, client: AsyncClient):
        logger.info("TEST | register | success | sending valid registration payload")
        resp = await client.post(
            "/api/v1/auth/register",
            json={"username": "julio", "email": "julio@test.com", "password": "Str0ngPass"},
        )
        logger.info("TEST | register | success | response status=%d body=%s", resp.status_code, resp.json())
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "julio"
        assert data["email"] == "julio@test.com"
        assert "hashed_password" not in data
        logger.info("TEST | register | success | PASSED ✓ user_id=%d", data["id"])

    async def test_register_duplicate_username(self, client: AsyncClient, registered_user):
        logger.info(
            "TEST | register | duplicate_username | attempting re-register with username=%s",
            registered_user["username"],
        )
        resp = await client.post(
            "/api/v1/auth/register",
            json={"username": "testuser", "email": "other@test.com", "password": "Str0ngPass"},
        )
        logger.info("TEST | register | duplicate_username | response status=%d detail=%s", resp.status_code, resp.json().get("detail"))
        assert resp.status_code == 409
        assert "Username" in resp.json()["detail"]
        logger.info("TEST | register | duplicate_username | PASSED ✓ (409 Conflict as expected)")

    async def test_register_duplicate_email(self, client: AsyncClient, registered_user):
        logger.info(
            "TEST | register | duplicate_email | attempting re-register with email=%s",
            registered_user["email"],
        )
        resp = await client.post(
            "/api/v1/auth/register",
            json={"username": "otheruser", "email": "test@example.com", "password": "Str0ngPass"},
        )
        logger.info("TEST | register | duplicate_email | response status=%d detail=%s", resp.status_code, resp.json().get("detail"))
        assert resp.status_code == 409
        assert "Email" in resp.json()["detail"]
        logger.info("TEST | register | duplicate_email | PASSED ✓ (409 Conflict as expected)")

    async def test_register_weak_password(self, client: AsyncClient):
        logger.info("TEST | register | weak_password | sending password='weakpass' (no uppercase, no digit)")
        resp = await client.post(
            "/api/v1/auth/register",
            json={"username": "weakuser", "email": "weak@test.com", "password": "weakpass"},
        )
        logger.info("TEST | register | weak_password | response status=%d", resp.status_code)
        assert resp.status_code == 422
        logger.info("TEST | register | weak_password | PASSED ✓ (422 Unprocessable as expected)")

    async def test_register_short_username(self, client: AsyncClient):
        logger.info("TEST | register | short_username | sending username='ab' (< 3 chars)")
        resp = await client.post(
            "/api/v1/auth/register",
            json={"username": "ab", "email": "ab@test.com", "password": "Str0ngPass"},
        )
        logger.info("TEST | register | short_username | response status=%d", resp.status_code)
        assert resp.status_code == 422
        logger.info("TEST | register | short_username | PASSED ✓ (422 Unprocessable as expected)")


@pytest.mark.asyncio
class TestLogin:
    async def test_login_success(self, client: AsyncClient, registered_user):
        logger.info(
            "TEST | login | success | attempting login for username=%s",
            registered_user["username"],
        )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "Str0ngPass"},
        )
        logger.info("TEST | login | success | response status=%d", resp.status_code)
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        logger.info("TEST | login | success | PASSED ✓ access_token and refresh_token present")

    async def test_login_wrong_password(self, client: AsyncClient, registered_user):
        logger.info(
            "TEST | login | wrong_password | attempting login for username=%s with bad password",
            registered_user["username"],
        )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "WrongPass1"},
        )
        logger.info("TEST | login | wrong_password | response status=%d", resp.status_code)
        assert resp.status_code == 401
        logger.info("TEST | login | wrong_password | PASSED ✓ (401 Unauthorized as expected)")

    async def test_login_unknown_user(self, client: AsyncClient):
        logger.info("TEST | login | unknown_user | attempting login for username='nobody' (not registered)")
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "nobody", "password": "Str0ngPass"},
        )
        logger.info("TEST | login | unknown_user | response status=%d", resp.status_code)
        assert resp.status_code == 401
        logger.info("TEST | login | unknown_user | PASSED ✓ (401 Unauthorized as expected)")


@pytest.mark.asyncio
class TestRefresh:
    async def test_refresh_success(self, client: AsyncClient, registered_user):
        logger.info(
            "TEST | refresh | success | logging in first to get refresh_token for user_id=%d",
            registered_user["id"],
        )
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "Str0ngPass"},
        )
        refresh_token = login_resp.json()["refresh_token"]
        logger.info("TEST | refresh | success | refresh_token obtained, calling /auth/refresh")

        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        logger.info("TEST | refresh | success | response status=%d", resp.status_code)
        assert resp.status_code == 200
        assert "access_token" in resp.json()
        logger.info("TEST | refresh | success | PASSED ✓ new access_token issued")

    async def test_refresh_invalid_token(self, client: AsyncClient):
        logger.info("TEST | refresh | invalid_token | sending garbage token value")
        resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "not.a.valid.token"},
        )
        logger.info("TEST | refresh | invalid_token | response status=%d", resp.status_code)
        assert resp.status_code == 401
        logger.info("TEST | refresh | invalid_token | PASSED ✓ (401 Unauthorized as expected)")
