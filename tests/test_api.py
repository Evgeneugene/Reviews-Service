import importlib
from fastapi.testclient import TestClient
from unittest.mock import MagicMock

# The application instance – it will pick up the stubbed dependencies from conftest
app_module = importlib.import_module("app.api.main")
app = app_module.app
client = TestClient(app)


def test_add_review_endpoint(test_client, monkeypatch):
    """POST /add_review should return the task id provided by the Celery stub."""
    # Create a mock task result
    dummy_result = MagicMock()
    dummy_result.id = "abc123"
    
    # Patch the Celery task
    monkeypatch.setattr("app.api.routes.add_review_task.delay", lambda text: dummy_result)

    # Make the request
    resp = test_client.post("/api/v1/add_review", json={"text": "hello"})

    assert resp.status_code == 200
    assert resp.json() == {"task_id": "abc123"}


def test_find_similar_endpoint(test_client, monkeypatch):
    """POST /find_similar should propagate Celery task id back to the caller."""
    # Create a mock task results
    dummy_result = MagicMock()
    dummy_result.id = "xyz789"
    
    # Patch the Celery task
    monkeypatch.setattr(
        "app.api.routes.find_similar_reviews.delay", 
        lambda text, limit=2: dummy_result
    )

    # Make the request
    resp = test_client.post("/api/v1/find_similar?limit=2", json={"text": "hello"})

    assert resp.status_code == 200
    assert resp.json() == {"task_id": "xyz789"} 