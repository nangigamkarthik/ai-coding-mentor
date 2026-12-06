import pytest


@pytest.mark.asyncio
async def test_create_and_get_review(api_client):
    source_code = """
def calculate_discount(price, discount):
    if discount > 1.0:
        raise ValueError("Invalid discount")
    return price * (1 - discount)
"""
    # 1. Create Review
    create_payload = {
        "source_code": source_code,
        "language": "python",
        "file_path": "pricing.py",
    }
    response = await api_client.post("/api/v1/reviews", json=create_payload)
    assert response.status_code == 201
    review = response.json()
    assert "id" in review
    assert review["status"] == "QUEUED"
    assert review["language"] == "python"
    review_id = review["id"]

    # 2. Get Review
    get_res = await api_client.get(f"/api/v1/reviews/{review_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == review_id
    assert get_res.json()["status"] == "COMPLETED"

    # 3. Get Status
    status_res = await api_client.get(f"/api/v1/reviews/{review_id}/status")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["id"] == review_id
    assert status_data["status"] == "COMPLETED"
    assert status_data["progress_percent"] == 100
    assert "completed" in status_data["current_step"]

    # 4. Get Findings
    findings_res = await api_client.get(f"/api/v1/reviews/{review_id}/findings")
    assert findings_res.status_code == 200
    findings_data = findings_res.json()
    assert findings_data["review_id"] == review_id
    assert findings_data["total_findings"] == 0
    assert isinstance(findings_data["findings"], list)


@pytest.mark.asyncio
async def test_review_not_found(api_client):
    response = await api_client.get("/api/v1/reviews/non-existent-review-id")
    assert response.status_code == 404
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "REVIEW_NOT_FOUND"
    assert "request_id" in body["error"]
    assert "Review with ID 'non-existent-review-id' does not exist." in body["error"]["message"]


@pytest.mark.asyncio
async def test_review_validation_error(api_client):
    # Empty source_code should trigger Pydantic validation error (min_length=1)
    response = await api_client.post("/api/v1/reviews", json={"source_code": ""})
    assert response.status_code == 422
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "request_id" in body["error"]
    assert "validation_errors" in body["error"]["details"]
