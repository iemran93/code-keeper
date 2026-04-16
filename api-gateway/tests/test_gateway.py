import pytest
from unittest.mock import patch, MagicMock
from app import create_app


@pytest.fixture
def app():
    app = create_app()
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    return app.test_client()


# --- Billing endpoint tests ---


def test_billing_missing_json(client):
    response = client.post("/api/billing/", data="not json", content_type="text/plain")
    assert response.status_code == 400
    assert b"JSON" in response.data


def test_billing_success(client):
    with patch("app.send_message_to_billing_queue") as mock_send:
        mock_send.return_value = None
        response = client.post("/api/billing/", json={"user_id": 1, "item": "book"})
        assert response.status_code == 200
        mock_send.assert_called_once_with({"user_id": 1, "item": "book"})


def test_billing_queue_failure(client):
    with patch(
        "app.queue_sender.send_message_to_billing_queue",
        side_effect=Exception("RabbitMQ down"),
    ):
        response = client.post("/api/billing/", json={"user_id": 1})
        assert response.status_code == 500


# --- Proxy endpoint tests ---


def test_proxy_service_not_found(client):
    response = client.get("/api/unknown/resource")
    assert response.status_code == 404
    assert b"Service not found" in response.data


def test_proxy_movies_success(client):
    mock_response = MagicMock()
    mock_response.content = b'[{"id": 1, "title": "Inception"}]'
    mock_response.status_code = 200
    mock_response.headers = {"Content-Type": "application/json"}

    with patch("app.proxy.requests.request", return_value=mock_response):
        response = client.get("/api/movies/")
        assert response.status_code == 200


def test_proxy_upstream_failure(client):
    with patch("app.proxy.requests.request", side_effect=Exception("upstream error")):
        response = client.get("/api/movies/")
        assert response.status_code == 500


# --- General error handling ---


def test_404_handler(client):
    response = client.get("/nonexistent")
    assert response.status_code == 404
