# CodeMentor AI — REST API Documentation (v1)

## 1. Overview & Base URL

- **Base URL**: `/api/v1`
- **Interactive OpenAPI Documentation**: `http://localhost:8000/docs`
- **ReDoc Documentation**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `/api/v1/openapi.json`

Every request is intercepted by middleware that injects:
- `X-Request-ID`: Unique UUID tracking each transaction.
- `X-Process-Time-Ms`: High-precision processing duration in milliseconds.

---

## 2. Standard API Error Contract

All error responses strictly adhere to the unified CodeMentor AI contract:

```json
{
  "error": {
    "code": "REVIEW_NOT_FOUND",
    "message": "Review with ID 'b29b63a9-e85c-4fc9-8086-44473855ff56' does not exist.",
    "request_id": "90e2418e-49b2-4d2c-9828-0951a83d73fc",
    "details": {
      "review_id": "b29b63a9-e85c-4fc9-8086-44473855ff56"
    }
  }
}
```

### Common Error Codes
| HTTP Code | Error Code | Description |
|---|---|---|
| `400` | `BAD_REQUEST` | Malformed request or invalid parameters |
| `404` | `PROJECT_NOT_FOUND` | Project entity does not exist |
| `404` | `REVIEW_NOT_FOUND` | Review entity does not exist |
| `409` | `RESOURCE_CONFLICT` | Resource already exists or conflict occurred |
| `422` | `VALIDATION_ERROR` | Schema validation failed (e.g. empty code) |
| `500` | `INTERNAL_SERVER_ERROR` | Unhandled server error |

---

## 3. Endpoints

### Health Check
- **`GET /api/v1/health`**
  - **Description**: Returns server status, version, environment, and subsystem operational checks.
  - **Response `200 OK`**:
    ```json
    {
      "status": "ok",
      "version": "0.1.0",
      "environment": "development",
      "timestamp": "2026-11-02T13:17:00Z",
      "services": {
        "database": "operational",
        "redis": "operational",
        "qdrant": "operational"
      }
    }
    ```

### Authentication API
- **`POST /api/v1/auth/register`**
  - **Description**: Registers a new developer account.
  - **Request Body**:
    ```json
    {
      "email": "developer@example.com",
      "password": "superSecurePassword123!",
      "display_name": "Ada Lovelace",
      "skill_level": "INTERMEDIATE"
    }
    ```
  - **Response `201 Created`**: Returns `UserResponse` with user ID and metadata.
- **`POST /api/v1/auth/login`**
  - **Description**: Verifies credentials and generates JWT access and refresh tokens.
  - **Request Body**:
    ```json
    {
      "email": "developer@example.com",
      "password": "superSecurePassword123!"
    }
    ```
  - **Response `200 OK`**:
    ```json
    {
      "access_token": "eyJhbGciOi...",
      "refresh_token": "eyJhbGciOi...",
      "token_type": "bearer",
      "expires_in": 3600
    }
    ```
- **`POST /api/v1/auth/refresh`**
  - **Description**: Issues a fresh pair of tokens using a valid refresh token.
  - **Request Body**:
    ```json
    {
      "refresh_token": "eyJhbGciOi..."
    }
    ```
  - **Response `200 OK`**: Returns new `TokenResponse`.
- **`POST /api/v1/auth/logout`**
  - **Response `200 OK`**: `{"status": "logged_out", "message": "Successfully logged out."}`

### Users API
- **`GET /api/v1/users/me`**
  - **Description**: Returns the authenticated developer's profile (requires `Authorization: Bearer <token>`).
  - **Response `200 OK`**:
    ```json
    {
      "id": "e67dbd11-5dc4-4d8b-9686-fc62ee493a38",
      "email": "developer@example.com",
      "display_name": "Ada Lovelace",
      "skill_level": "INTERMEDIATE",
      "is_active": true,
      "created_at": "2026-11-02T13:45:00Z"
    }
    ```

### Projects API
- **`POST /api/v1/projects`**
  - **Description**: Creates a new project container for reviews.
  - **Request Body**:
    ```json
    {
      "name": "E-Commerce Microservice",
      "description": "Payment and order processing service",
      "primary_language": "python"
    }
    ```
  - **Response `201 Created`**: Returns created `ProjectResponse`.
- **`GET /api/v1/projects`**
  - **Query Params**: `user_id` (optional)
  - **Response `200 OK`**: Returns `ProjectListResponse`.
- **`GET /api/v1/projects/{project_id}`**
  - **Response `200 OK`**: Returns `ProjectResponse`.
- **`PATCH /api/v1/projects/{project_id}`**
  - **Request Body**: `ProjectUpdate` fields.
  - **Response `200 OK`**: Returns updated `ProjectResponse`.
- **`DELETE /api/v1/projects/{project_id}`**
  - **Response `204 No Content`**

### Reviews API
- **`POST /api/v1/reviews`**
  - **Description**: Submits source code to be reviewed by the multi-agent pipeline.
  - **Request Body**:
    ```json
    {
      "project_id": "optional-project-uuid",
      "source_code": "def process(x):\n    return x * 2\n",
      "language": "python",
      "file_path": "main.py"
    }
    ```
  - **Response `201 Created`**:
    ```json
    {
      "id": "18fba900-5dd4-4696-a052-1f486448e8a6",
      "project_id": null,
      "status": "QUEUED",
      "language": "python",
      "overall_score": null,
      "scores": null,
      "findings_count": 0,
      "created_at": "2026-11-02T13:18:00Z",
      "completed_at": null
    }
    ```
- **`GET /api/v1/reviews`**
  - **Query Params**: `project_id` (optional)
  - **Response `200 OK`**: Returns list of reviews.
- **`GET /api/v1/reviews/{review_id}`**
  - **Response `200 OK`**: Returns review metadata and status.
- **`GET /api/v1/reviews/{review_id}/status`**
  - **Description**: Provides real-time review progress and step information for polling or status indicators.
  - **Status Enum**: `QUEUED`, `PARSING`, `STATIC_ANALYSIS`, `ROUTING`, `RUNNING_AGENTS`, `AGGREGATING`, `VERIFYING`, `MENTORING`, `COMPLETED`, `FAILED`, `PARTIAL`.
  - **Response `200 OK`**:
    ```json
    {
      "id": "18fba900-5dd4-4696-a052-1f486448e8a6",
      "status": "QUEUED",
      "current_step": "Queued in analysis pipeline",
      "progress_percent": 10,
      "created_at": "2026-11-02T13:18:00Z",
      "completed_at": null
    }
    ```
- **`GET /api/v1/reviews/{review_id}/findings`**
  - **Description**: Retrieves confirmed, verified findings with evidence and learning concepts.
  - **Response `200 OK`**:
    ```json
    {
      "review_id": "18fba900-5dd4-4696-a052-1f486448e8a6",
      "total_findings": 0,
      "findings": []
    }
    ```
- **`POST /api/v1/reviews/upload`**
  - **Description**: Uploads a `.py` source file (`multipart/form-data`) for code review, enforcing size limits (100 KB) and UTF-8 validation.
  - **Form Fields**: `file` (required `.py` file), `project_id` (optional).
  - **Response `201 Created`**: Returns `ReviewResponse`.
- **`GET /api/v1/reviews/{review_id}/submission`**
  - **Description**: Returns the submitted source code along with `line_count`, `size_bytes`, `content_hash` (SHA-256), and sanitized `file_path`.
  - **Response `200 OK`**: Returns `CodeSubmissionResponse`.
