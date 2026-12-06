import pytest


@pytest.mark.asyncio
async def test_create_and_get_project(api_client):
    # 1. Create project
    create_payload = {
        "name": "E-Commerce Microservice",
        "description": "Payment and order processing service",
        "primary_language": "python",
    }
    response = await api_client.post("/api/v1/projects", json=create_payload)
    assert response.status_code == 201
    created_project = response.json()
    assert created_project["name"] == create_payload["name"]
    assert created_project["description"] == create_payload["description"]
    assert created_project["primary_language"] == "python"
    assert "id" in created_project
    project_id = created_project["id"]

    # 2. Get project by ID
    get_res = await api_client.get(f"/api/v1/projects/{project_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == project_id

    # 3. List projects
    list_res = await api_client.get("/api/v1/projects")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert any(p["id"] == project_id for p in list_data["projects"])

    # 4. Delete project
    del_res = await api_client.delete(f"/api/v1/projects/{project_id}")
    assert del_res.status_code == 204

    # 5. Verify deleted returns 404 with error contract
    not_found_res = await api_client.get(f"/api/v1/projects/{project_id}")
    assert not_found_res.status_code == 404
    error_body = not_found_res.json()
    assert "error" in error_body
    assert error_body["error"]["code"] == "PROJECT_NOT_FOUND"
    assert "request_id" in error_body["error"]
