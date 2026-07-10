"""Constitution endpoint integration tests."""

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_constitution_rules_endpoint_returns_immutable_rules(app: FastAPI) -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/constitution/rules")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 10
    assert body[0]["rule_id"] == "RULE_1_ONE_ACTIVE_POSITION"
