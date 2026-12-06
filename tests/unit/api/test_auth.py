import pytest


@pytest.mark.asyncio
async def test_user_registration_and_login_flow(api_client):
    email = "grace.hopper@compiler.org"
    password = "superSecurePassword123!"
    display_name = "Grace Hopper"

    # 1. Successful Registration
    register_payload = {
        "email": email,
        "password": password,
        "display_name": display_name,
        "skill_level": "EXPERT",
    }
    reg_res = await api_client.post("/api/v1/auth/register", json=register_payload)
    assert reg_res.status_code == 201
    user_data = reg_res.json()
    assert user_data["email"] == email
    assert user_data["display_name"] == display_name
    assert user_data["skill_level"] == "EXPERT"
    assert user_data["is_active"] is True
    assert "id" in user_data

    # 2. Duplicate Registration Rejection (409 Conflict)
    dup_res = await api_client.post("/api/v1/auth/register", json=register_payload)
    assert dup_res.status_code == 409
    dup_error = dup_res.json()
    assert dup_error["error"]["code"] == "EMAIL_ALREADY_EXISTS"

    # 3. Validation Error (Short Password)
    bad_pw_res = await api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "bad@example.com",
            "password": "short",
            "display_name": "Bad",
        },
    )
    assert bad_pw_res.status_code == 422
    assert bad_pw_res.json()["error"]["code"] == "VALIDATION_ERROR"

    # 4. Successful Login
    login_res = await api_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    token_data = login_res.json()
    assert "access_token" in token_data
    assert "refresh_token" in token_data
    assert token_data["token_type"] == "bearer"
    assert token_data["expires_in"] == 3600
    access_token = token_data["access_token"]
    refresh_token = token_data["refresh_token"]

    # 5. Invalid Password Login
    bad_login_res = await api_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "wrongPassword123!"},
    )
    assert bad_login_res.status_code == 401
    assert bad_login_res.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # 6. Access Protected Endpoint /api/v1/users/me
    # 6a. Without Token -> 401
    unauth_me = await api_client.get("/api/v1/users/me")
    assert unauth_me.status_code == 401
    assert unauth_me.json()["error"]["code"] == "NOT_AUTHENTICATED"

    # 6b. With Valid Bearer Token -> 200
    auth_me = await api_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert auth_me.status_code == 200
    me_data = auth_me.json()
    assert me_data["email"] == email
    assert me_data["display_name"] == display_name

    # 7. Refresh Token Flow
    refresh_res = await api_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    new_token_data = refresh_res.json()
    assert "access_token" in new_token_data
    assert "refresh_token" in new_token_data
    new_access_token = new_token_data["access_token"]

    # Verify new access token works
    new_auth_me = await api_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {new_access_token}"},
    )
    assert new_auth_me.status_code == 200

    # 8. Passing Access Token to Refresh Endpoint Rejection
    bad_type_res = await api_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_access_token},
    )
    assert bad_type_res.status_code == 401
    assert bad_type_res.json()["error"]["code"] == "INVALID_TOKEN_TYPE"

    # 9. Logout Endpoint
    logout_res = await api_client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200
    assert logout_res.json()["status"] == "logged_out"
