#pytest -v -s -m debug tests/test_tasks.py

import logging
import time
import pdb
import pytest
from httpx import AsyncClient

logger = logging.getLogger("tests.tasks")

TASK_PAYLOAD = {
    "description": "Implement JWT authentication",
    "module": "Authentication",
    "estimation_hours": 4.0,
    "actual_working_hours": 0.0,
    "points": 5,
    "priority": "high",
    "difficulty": "hard",
    "status": "todo",
    "notes": "Use python-jose library",
}

TASK_PAYLOAD_2 = {
    "description": "Implement APIS",
    "module": "Test Module",
    "estimation_hours": 4.5,
    "actual_working_hours": 1.0,
    "points": 3,
    "priority": "high",
    "difficulty": "hard",
    "status": "todo",
    "notes": "Test Payload 2",
}


@pytest.mark.asyncio
class TestCreateTask:
    async def test_create_task_success(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | create_task | success | posting valid task payload module=Authentication")
        resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        logger.info("TEST | create_task | success | response status=%d", resp.status_code)
        assert resp.status_code == 201
        data = resp.json()
        assert data["description"] == TASK_PAYLOAD["description"]
        assert data["module"] == "Authentication"
        assert data["priority"] == "high"
        assert data["status"] == "todo"
        assert "id" in data
        assert "user_id" in data
        assert "created_at" in data
        logger.info(
            "TEST | create_task | success | PASSED ✓ task_id=%d user_id=%d module=%s priority=%s",
            data["id"], data["user_id"], data["module"], data["priority"],
        )

    async def test_create_task_unauthenticated(self, client: AsyncClient):
        logger.info("TEST | create_task | unauthenticated | posting task without Authorization header")
        resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD)
        logger.info("TEST | create_task | unauthenticated | response status=%d", resp.status_code)
        assert resp.status_code == 401
        logger.info("TEST | create_task | unauthenticated | PASSED ✓ (401 Unauthorized as expected)")

    async def test_create_task_missing_description(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | create_task | missing_description | posting payload without 'description' field")
        payload = {**TASK_PAYLOAD}
        del payload["description"]
        resp = await client.post("/api/v1/tasks", json=payload, headers=auth_headers)
        logger.info("TEST | create_task | missing_description | response status=%d", resp.status_code)
        assert resp.status_code == 422
        logger.info("TEST | create_task | missing_description | PASSED ✓ (422 Unprocessable as expected)")


@pytest.mark.asyncio
class TestListTasks:
    async def test_list_tasks_empty(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | list_tasks | empty | listing tasks for fresh user (no tasks created)")
        resp = await client.get("/api/v1/tasks", headers=auth_headers)
        logger.info("TEST | list_tasks | empty | response status=%d total=%d", resp.status_code, resp.json().get("total", -1))
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["items"] == []
        logger.info("TEST | list_tasks | empty | PASSED ✓ (total=0, items=[])")

    async def test_list_tasks_with_data(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | list_tasks | with_data | creating 2 tasks then listing")
        r1 = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        r2 = await client.post(
            "/api/v1/tasks",
            json={**TASK_PAYLOAD, "description": "Task 2", "module": "Backend"},
            headers=auth_headers,
        )
        logger.info(
            "TEST | list_tasks | with_data | created task_id=%d and task_id=%d",
            r1.json()["id"], r2.json()["id"],
        )
        resp = await client.get("/api/v1/tasks", headers=auth_headers)
        logger.info("TEST | list_tasks | with_data | response status=%d total=%d", resp.status_code, resp.json().get("total"))
        assert resp.status_code == 200
        assert resp.json()["total"] == 2
        logger.info("TEST | list_tasks | with_data | PASSED ✓ (total=2)")

    async def test_filter_by_module(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | list_tasks | filter_by_module | creating tasks in Authentication and Backend modules")
        await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        await client.post(
            "/api/v1/tasks",
            json={**TASK_PAYLOAD, "description": "Backend task", "module": "Backend"},
            headers=auth_headers,
        )
        logger.info("TEST | list_tasks | filter_by_module | filtering with ?module=Auth")
        resp = await client.get("/api/v1/tasks?module=Auth", headers=auth_headers)
        data = resp.json()
        logger.info(
            "TEST | list_tasks | filter_by_module | response status=%d total=%d",
            resp.status_code, data.get("total"),
        )
        assert resp.status_code == 200
        assert data["total"] == 1
        assert data["items"][0]["module"] == "Authentication"
        logger.info("TEST | list_tasks | filter_by_module | PASSED ✓ (total=1, module=Authentication)")

    async def test_filter_by_priority(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | list_tasks | filter_by_priority | creating tasks with priority=high and priority=low")
        await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        await client.post(
            "/api/v1/tasks",
            json={**TASK_PAYLOAD, "description": "Low task", "priority": "low"},
            headers=auth_headers,
        )
        logger.info("TEST | list_tasks | filter_by_priority | filtering with ?priority=high")
        resp = await client.get("/api/v1/tasks?priority=high", headers=auth_headers)
        logger.info(
            "TEST | list_tasks | filter_by_priority | response status=%d total=%d",
            resp.status_code, resp.json().get("total"),
        )
        assert resp.status_code == 200
        assert resp.json()["total"] == 1
        logger.info("TEST | list_tasks | filter_by_priority | PASSED ✓ (total=1 for priority=high)")

    async def test_pagination(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | list_tasks | pagination | creating 5 tasks then requesting page=1 page_size=2")
        task_ids = []
        for i in range(5):
            r = await client.post(
                "/api/v1/tasks",
                json={**TASK_PAYLOAD, "description": f"Task {i}"},
                headers=auth_headers,
            )
            task_ids.append(r.json()["id"])
        logger.info("TEST | list_tasks | pagination | created task_ids=%s", task_ids)

        resp = await client.get("/api/v1/tasks?page=1&page_size=2", headers=auth_headers)
        data = resp.json()
        logger.info(
            "TEST | list_tasks | pagination | response status=%d total=%d returned=%d",
            resp.status_code, data.get("total"), len(data.get("items", [])),
        )
        assert resp.status_code == 200
        assert data["total"] == 5
        assert len(data["items"]) == 2
        logger.info("TEST | list_tasks | pagination | PASSED ✓ (total=5, page returned 2 items)")


@pytest.mark.asyncio
class TestGetTask:

    @pytest.mark.debug
    async def test_get_task(self, client: AsyncClient, auth_headers: dict):
        logger.info("Test 01 Get a task")

        # Create a new task
        logger.info("*" * 70)
        logger.info("Preconditions:")
        await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        resp = await client.get("/api/v1/tasks", headers=auth_headers)
        task_id = resp.json()["items"][0]["id"]
        logger.info(f"TEST | get_task | success | GET /api/v1/tasks response {resp.status_code}, Data: {resp.json()}")
        logger.info(f"ID created: f{task_id}")

        await client.post("/api/v1/tasks", json=TASK_PAYLOAD_2, headers=auth_headers)
        resp2 = await client.get("/api/v1/tasks", headers=auth_headers)
        task_id2 = resp2.json()["items"][0]["id"]
        logger.info(f"TEST | get_task | success | GET /api/v1/tasks response {resp2.status_code}, Data: {resp2.json()}")
        logger.info(f"ID created: f{task_id2}")
        

        logger.info("*" * 70)
        logger.info("Test steps:")
        get_resp = await client.get("/api/v1/tasks", headers=auth_headers)
        logger.info(f"TEST | get_task | success | GET /api/v1/tasks response {get_resp.status_code}, Data: {get_resp.json()}") 
        
        assert get_resp.status_code == 200
        logger.info(f"Pass the response code expected 200, Received f{get_resp.status_code}")
        assert get_resp.json()["items"][0]["id"] == task_id2
        logger.info(f"Pass, Received f{get_resp.json()["items"][0]["id"]}")
        assert get_resp.json()["items"][1]["id"] == task_id
        logger.info(f"Pass, Received f{get_resp.json()["items"][1]["id"]}")

    @pytest.mark.smoke
    async def test_get_task_1(self, client: AsyncClient, auth_headers: dict):
        
        logger.info("Just checking 1")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        resp = await client.get("/api/v1/tasks", headers=auth_headers)
        logger.info(f"TEST | get_task | success | GET /api/v1/tasks response {resp.status_code}, Data: {resp.json()}")
        
        #assert resp.status_code == 200
        #assert resp.json()["id"] == task_id 

    @pytest.mark.smoke
    async def test_get_task_success(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | get_task | success | creating task then retrieving task list")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD_2, headers=auth_headers)
        task_id = create_resp.json()["id"]
        logger.info("TEST | get_task | success | created task_id=%d", task_id)
        print(f"Task_id: {task_id}")

        resp = await client.get("/api/v1/tasks", headers=auth_headers)
        logger.info("TEST | get_task | success | GET /api/v1/tasks response status=%d body=%s", resp.status_code, resp.json())
        print(f"Response: {resp.json()}")

        assert resp.status_code == 200
        assert resp.json()["id"] == task_id

    @pytest.mark.smoke
    async def test_get_task_not_found(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | get_task | not_found | requesting non-existent task_id=9999")
        resp = await client.get("/api/v1/tasks/9999", headers=auth_headers)
        logger.info("TEST | get_task | not_found | response status=%d detail=%s", resp.status_code, resp.json().get("detail"))
        assert resp.status_code == 404
        logger.info("TEST | get_task | not_found | PASSED ✓ (404 Not Found as expected)")


@pytest.mark.asyncio
class TestUpdateTask:
    async def test_put_update(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | update_task | put | creating a task then doing a full PUT update")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        task_id = create_resp.json()["id"]
        logger.info(f"TEST | update_task | put | created task_id={task_id}, updating status=in_progress actual_working_hours=2.0")

        resp = await client.put(
            f"/api/v1/tasks/{task_id}",
            json={"status": "in_progress", "actual_working_hours": 2.0},
            headers=auth_headers,
        )
        logger.info("TEST | update_task | put | response status=%d", resp.status_code)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "in_progress"
        assert data["actual_working_hours"] == 2.0
        logger.info(
            "TEST | update_task | put | PASSED ✓ task_id=%d status=%s actual_working_hours=%.1f",
            data["id"], data["status"], data["actual_working_hours"],
        )

    async def test_patch_working_hours_and_notes(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | update_task | patch | creating a task then patching actual_working_hours and notes")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        task_id = create_resp.json()["id"]
        logger.info(
            "TEST | update_task | patch | created task_id=%d, patching actual_working_hours=3.5 notes='Updated after standup'",
            task_id,
        )

        resp = await client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"actual_working_hours": 3.5, "notes": "Updated after standup"},
            headers=auth_headers,
        )
        logger.info("TEST | update_task | patch | response status=%d", resp.status_code)
        assert resp.status_code == 200
        data = resp.json()
        assert data["actual_working_hours"] == 3.5
        assert data["notes"] == "Updated after standup"
        logger.info(
            "TEST | update_task | patch | PASSED ✓ task_id=%d actual_working_hours=%.1f notes=%r",
            data["id"], data["actual_working_hours"], data["notes"],
        )

    async def test_patch_empty_body(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | update_task | patch_empty | creating a task then sending empty PATCH body")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        task_id = create_resp.json()["id"]
        logger.info("TEST | update_task | patch_empty | created task_id=%d, sending PATCH {}", task_id)

        resp = await client.patch(
            f"/api/v1/tasks/{task_id}", json={}, headers=auth_headers
        )
        logger.info("TEST | update_task | patch_empty | response status=%d", resp.status_code)
        assert resp.status_code == 422
        logger.info("TEST | update_task | patch_empty | PASSED ✓ (422 Unprocessable as expected)")


@pytest.mark.asyncio
class TestDeleteTask:
    async def test_delete_task(self, client: AsyncClient, auth_headers: dict):
        logger.info("TEST | delete_task | success | creating a task then deleting it")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        task_id = create_resp.json()["id"]
        logger.info("TEST | delete_task | success | created task_id=%d, sending DELETE", task_id)

        resp = await client.delete(f"/api/v1/tasks/{task_id}", headers=auth_headers)
        logger.info("TEST | delete_task | success | DELETE response status=%d", resp.status_code)
        assert resp.status_code == 204

        # Verify it's gone
        get_resp = await client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
        logger.info("TEST | delete_task | success | GET after delete response status=%d", get_resp.status_code)
        assert get_resp.status_code == 404
        logger.info("TEST | delete_task | success | PASSED ✓ task_id=%d deleted and returns 404", task_id)

    async def test_delete_other_user_task(self, client: AsyncClient, auth_headers: dict):
        """User should not be able to delete another user's task."""
        logger.info("TEST | delete_task | other_user | creating task as user1 then trying to delete as user2")
        create_resp = await client.post("/api/v1/tasks", json=TASK_PAYLOAD, headers=auth_headers)
        task_id = create_resp.json()["id"]
        logger.info("TEST | delete_task | other_user | task_id=%d created by user1", task_id)

        # Register a second user
        await client.post(
            "/api/v1/auth/register",
            json={"username": "user2", "email": "user2@test.com", "password": "Str0ngPass2"},
        )
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "user2", "password": "Str0ngPass2"},
        )
        other_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
        logger.info("TEST | delete_task | other_user | user2 logged in, attempting DELETE on task_id=%d", task_id)

        resp = await client.delete(f"/api/v1/tasks/{task_id}", headers=other_headers)
        logger.info("TEST | delete_task | other_user | response status=%d", resp.status_code)
        assert resp.status_code == 404  # Task not found for this user
        logger.info("TEST | delete_task | other_user | PASSED ✓ (404 — user2 cannot access user1's task)")


@pytest.mark.asyncio
class TestHealth:
    async def test_health_check(self, client: AsyncClient):
        logger.info("TEST | health_check | calling GET /health")
        resp = await client.get("/health")
        logger.info("TEST | health_check | response status=%d body=%s", resp.status_code, resp.json())
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
        logger.info("TEST | health_check | PASSED ✓ service is healthy")
