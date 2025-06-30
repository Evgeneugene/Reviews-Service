import importlib
import pytest

# Import the tasks module AFTER our lightweight stubs are in place (see conftest)
tasks = importlib.import_module("app.worker.tasks")
importlib.reload(tasks)  # make sure it picks up the stubbed ReviewService


@pytest.mark.parametrize(
    "input_text, expected",
    [
        ("hello world", {"id": 42, "text": "hello world"}),
        ("foo bar", {"id": 42, "text": "foo bar"}),
    ],
)
def test_add_review_task(monkeypatch, input_text, expected):
    """Task should delegate to ReviewService.add_new_review and return its result."""

    monkeypatch.setattr(
        tasks.ReviewService,
        "add_new_review",
        lambda text: expected,
        raising=True,
    )

    result = tasks.add_review_task.run(input_text)

    assert result == expected


def test_find_similar_task(monkeypatch):
    """Task should delegate to ReviewService.find_similar and propagate result."""

    expected = {
        "query": "test",
        "results": [{"id": 7, "text": "sim", "similarity": 0.8}],
    }

    monkeypatch.setattr(
        tasks.ReviewService,
        "find_similar",
        lambda text, limit=3: expected,
        raising=True,
    )

    result = tasks.find_similar_reviews.run("test", 3)

    assert result == expected 