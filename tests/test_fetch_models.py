"""Tests for fetching remote model lists from Base URL (POST /api/v1/agent/fetch-models)."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from moltskin.services.core import agent as side_agent
from moltskin.services.core import db, main
from moltskin.services.core.security import get_token


@pytest.fixture
def api(data_dir):
    db.init_db()
    with TestClient(
        main.app,
        headers={"Authorization": f"Bearer {get_token()}"},
        raise_server_exceptions=True,
    ) as client:
        yield client


def test_fetch_models_v1_fallback_and_persistence(api, monkeypatch):
    seen_urls: list[str] = []
    seen_auth: list[str] = []

    def fake_handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        seen_auth.append(request.headers.get("Authorization", ""))
        if request.url.path == "/models":
            return httpx.Response(404, text="not found")
        if request.url.path == "/v1/models":
            return httpx.Response(
                200,
                json={
                    "object": "list",
                    "data": [
                        {"id": "deepseek-v3.2-exp", "object": "model"},
                        {"id": "gpt-4.1-mini", "object": "model"},
                        {"id": "claude-sonnet-4", "object": "model"},
                    ],
                },
            )
        return httpx.Response(500)

    orig_client = httpx.Client

    def patched_client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(fake_handler)
        return orig_client(*args, **kwargs)

    monkeypatch.setattr(side_agent.httpx, "Client", patched_client)

    resp = api.post(
        "/api/v1/agent/fetch-models",
        json={
            "provider": "custom",
            "base_url": "https://relay.example.com",
            "api_key": "sk-test-relay-12345678",
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["count"] == 3
    assert [m["id"] for m in data["models"]] == ["deepseek-v3.2-exp", "gpt-4.1-mini", "claude-sonnet-4"]
    assert seen_urls == ["https://relay.example.com/models", "https://relay.example.com/v1/models"]
    assert seen_auth[-1] == "Bearer sk-test-relay-12345678"

    # Verify persistence across subsequent GET /api/v1/agent/config calls
    cfg = api.get("/api/v1/agent/config").json()["data"]
    custom_prov = next(p for p in cfg["providers"] if p["id"] == "custom")
    assert custom_prov["fetched_count"] == 3
    assert custom_prov["base_url"] == "https://relay.example.com"
    assert custom_prov["has_api_key"] is True
    assert [m["id"] for m in custom_prov["models"]] == ["deepseek-v3.2-exp", "gpt-4.1-mini", "claude-sonnet-4"]
