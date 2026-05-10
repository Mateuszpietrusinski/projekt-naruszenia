from __future__ import annotations

import jwt
import pytest

from naruszenia.kernel.security.tokens import (
    AccessClaims,
    JwtConfig,
    JwtIssuer,
    RefreshClaims,
    decode_access,
    decode_refresh,
)


@pytest.fixture
def cfg() -> JwtConfig:
    return JwtConfig(
        secret="x" * 64,
        access_ttl_minutes=15,
        refresh_ttl_days=7,
    )


@pytest.fixture
def issuer(cfg: JwtConfig) -> JwtIssuer:
    return JwtIssuer(config=cfg)


def test_access_roundtrip_preserves_sub_and_role(issuer: JwtIssuer, cfg: JwtConfig) -> None:
    token = issuer.issue_access(subject="user-123", claims={"role": "admin"})
    claims = decode_access(token, cfg)
    assert isinstance(claims, AccessClaims)
    assert claims.sub == "user-123"
    assert claims.role == "admin"
    assert claims.exp > claims.iat


def test_refresh_roundtrip_preserves_sub(issuer: JwtIssuer, cfg: JwtConfig) -> None:
    token = issuer.issue_refresh(subject="user-456")
    claims = decode_refresh(token, cfg)
    assert isinstance(claims, RefreshClaims)
    assert claims.sub == "user-456"


def test_decode_access_rejects_refresh_token(issuer: JwtIssuer, cfg: JwtConfig) -> None:
    refresh = issuer.issue_refresh(subject="user-123")
    with pytest.raises(jwt.PyJWTError):
        decode_access(refresh, cfg)


def test_decode_refresh_rejects_access_token(issuer: JwtIssuer, cfg: JwtConfig) -> None:
    access = issuer.issue_access(subject="user-123")
    with pytest.raises(jwt.PyJWTError):
        decode_refresh(access, cfg)


def test_expired_access_token_raises() -> None:
    cfg = JwtConfig(secret="x" * 64, access_ttl_minutes=-1)
    iss = JwtIssuer(config=cfg)
    token = iss.issue_access(subject="user-x")
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access(token, cfg)


def test_expired_refresh_token_raises() -> None:
    cfg = JwtConfig(secret="x" * 64, refresh_ttl_days=-1)
    iss = JwtIssuer(config=cfg)
    token = iss.issue_refresh(subject="user-y")
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_refresh(token, cfg)
