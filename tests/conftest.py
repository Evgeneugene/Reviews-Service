import pytest
from unittest.mock import MagicMock, patch
import sys
import pathlib

# Add the project root to path to ensure imports work correctly
root_path = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))


class MockSettings:
    """Mock configuration settings for tests."""
    app_name = "test_app"
    app_version = "0.1.0"
    debug = False
    redis_host = "localhost"
    redis_port = 6379
    ml_path = "dummy-model"
    ml_id = "dummy-model-id"
    pg_host = pg_db = pg_user = pg_password = "stub"
    pg_port = 5432
    log_dir = "/tmp"

    @property
    def celery_broker_url(self):
        return "memory://"

    @property
    def celery_result_backend(self):
        return "cache+memory://"
    
    @property
    def database_url(self):
        return f"postgresql://{self.pg_user}:{self.pg_password}@{self.pg_host}:{self.pg_port}/{self.pg_db}"


@pytest.fixture(scope="session", autouse=True)
def mock_settings():
    """Mock the app settings for all tests."""
    with patch("app.shared.config.settings", MockSettings()):
        with patch("app.shared.config.get_settings", return_value=MockSettings()):
            yield MockSettings()


@pytest.fixture(scope="session", autouse=True)
def mock_ml_dependencies():
    """Mock ML dependencies that are heavy to import."""
    # Mock torch
    torch_mock = MagicMock()
    torch_mock.no_grad.return_value.__enter__ = lambda *args: None
    torch_mock.no_grad.return_value.__exit__ = lambda *args: None
    
    # Mock transformers
    tokenizer_mock = MagicMock()
    tokenizer_mock.__call__ = lambda *args, **kwargs: None
    
    model_mock = MagicMock()
    model_mock.eval.return_value = model_mock
    model_mock.__call__ = lambda *args, **kwargs: MagicMock(last_hidden_state=[[0.0]])
    
    transformers_mock = MagicMock()
    transformers_mock.AutoTokenizer.from_pretrained.return_value = tokenizer_mock
    transformers_mock.AutoModel.from_pretrained.return_value = model_mock
    
    with patch.dict(sys.modules, {
        'torch': torch_mock,
        'transformers': transformers_mock
    }):
        yield


@pytest.fixture
def ml_service():
    """Mock MLService for tests."""
    ml_service_mock = MagicMock()
    ml_service_mock.get_embedding.return_value = [0.0]
    ml_service_mock.batch_get_embeddings.return_value = [[0.0]]
    
    with patch("app.worker.services.ml_service.MLService", return_value=ml_service_mock):
        yield ml_service_mock


@pytest.fixture
def review_service():
    """Mock ReviewService for tests."""
    review_service_mock = MagicMock()
    review_service_mock.add_new_review.return_value = {"id": 1, "text": "test"}
    review_service_mock.find_similar.return_value = {
        "query": "test",
        "results": [
            {"id": 1, "text": "similar to test", "similarity": 0.9}
        ]
    }
    
    with patch("app.worker.services.review_service.ReviewService") as rs:
        rs.add_new_review = review_service_mock.add_new_review
        rs.find_similar = review_service_mock.find_similar
        yield review_service_mock


@pytest.fixture
def test_client():
    """Create a test client for FastAPI app."""
    from fastapi.testclient import TestClient
    from app.api.main import app
    
    client = TestClient(app)
    return client 