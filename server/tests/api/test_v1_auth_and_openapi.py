"""Phase 2.6 API tests: auth, authz, OpenAPI, error mapping (DB-free where possible)."""

from __future__ import annotations

import uuid

import pytest

from app.api.v1.security import JWTValidator, Principal, sign_access_token
from app.exceptions.errors import AuthenticationError, AuthorizationError
from app.infrastructure.persistence.enums import RoleType


# ---- Authentication (JWT) ----
@pytest.mark.unit
def test_jwt_sign_and_validate_roundtrip() -> None:
    uid = uuid.uuid4()
    token = sign_access_token(subject=str(uid), roles=[RoleType.STUDENT], user_id=uid)
    principal = JWTValidator().validate(token)
    assert principal.subject == str(uid)
    assert RoleType.STUDENT in principal.roles
    assert principal.auth_method == "jwt"


@pytest.mark.unit
def test_jwt_invalid_token_raises() -> None:
    with pytest.raises(AuthenticationError):
        JWTValidator().validate("not-a-jwt")


# ---- Authorization (RBAC resolution) ----
@pytest.mark.unit
def test_principal_permissions_by_role() -> None:
    student = Principal(subject="s", roles=[RoleType.STUDENT])
    admin = Principal(subject="a", roles=[RoleType.ADMINISTRATOR])
    assert student.has_permission("chat.ask")
    assert not student.has_permission("kb.manage")
    assert admin.has_permission("kb.manage")


@pytest.mark.unit
def test_primary_role_prefers_higher_privilege() -> None:
    p = Principal(subject="x", roles=[RoleType.STUDENT, RoleType.ADMINISTRATOR])
    assert p.primary_role is RoleType.ADMINISTRATOR


@pytest.mark.unit
async def test_require_permissions_denies_missing() -> None:
    from app.api.v1.dependencies.authz import require_permissions

    guard = require_permissions("kb.manage")
    with pytest.raises(AuthorizationError):
        await guard(principal=Principal(subject="s", roles=[RoleType.STUDENT]))


# ---- OpenAPI (AICD §15) ----
@pytest.mark.unit
def test_openapi_includes_v1_endpoints(client) -> None:  # type: ignore[no-untyped-def]
    schema = client.app.openapi()
    paths = set(schema["paths"].keys())
    assert "/api/v1/chat" in paths
    assert "/api/v1/chat/stream" in paths
    assert "/api/v1/documents" in paths
    assert "/api/v1/admin/config" in paths
    tags = {t["name"] for t in schema["tags"]}
    assert {"chat", "knowledge", "admin"} <= tags
    assert "bearerAuth" in schema["components"]["securitySchemes"]


@pytest.mark.unit
def test_unauthenticated_chat_returns_401_envelope(client) -> None:  # type: ignore[no-untyped-def]
    resp = client.post("/api/v1/chat", json={"content": "hi", "client_message_id": "m1"})
    assert resp.status_code == 401
    body = resp.json()
    assert set(body.keys()) >= {"code", "message", "category", "correlation_id"}
    assert body["category"] == "authentication"
