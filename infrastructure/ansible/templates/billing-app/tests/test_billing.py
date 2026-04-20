"""Tests for billing app — create_order and the RabbitMQ callback."""

import json
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.orders import Base, Order, create_order
from app.consume_queue import consume_and_store_order


@pytest.fixture(scope="function")
def engine():
    """In-memory SQLite engine, fresh per test."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


# --- create_order ---


class TestCreateOrder:
    def test_creates_row(self, engine):
        create_order(
            engine, {"user_id": 1, "number_of_items": 3, "total_amount": 59.99}
        )
        with Session(engine) as db:
            order = db.query(Order).first()
        assert order.user_id == 1
        assert order.number_of_items == 3
        assert order.total_amount == 59.99

    def test_multiple_orders(self, engine):
        create_order(engine, {"user_id": 1, "number_of_items": 1, "total_amount": 10.0})
        create_order(engine, {"user_id": 2, "number_of_items": 2, "total_amount": 20.0})
        with Session(engine) as db:
            assert db.query(Order).count() == 2

    def test_missing_field_raises(self, engine):
        with pytest.raises(Exception):
            create_order(engine, {"user_id": 1})  # missing required fields


# --- RabbitMQ callback (no real broker needed) ---


class TestCallback:
    def _get_callback(self, engine):
        """Reach into consume_and_store_order and extract the callback without starting a consumer."""
        with patch("app.consume_queue.pika.BlockingConnection") as mock_conn:
            mock_channel = MagicMock()
            mock_conn.return_value.channel.return_value = mock_channel

            # Capture the callback passed to basic_consume
            captured = {}

            def fake_basic_consume(queue, on_message_callback):
                captured["cb"] = on_message_callback

            mock_channel.basic_consume.side_effect = fake_basic_consume
            mock_channel.start_consuming.side_effect = lambda: None  # don't block

            consume_and_store_order(engine)
            return captured["cb"]

    def test_valid_message_creates_order(self, engine):
        cb = self._get_callback(engine)

        ch = MagicMock()
        method = MagicMock()
        body = json.dumps(
            {"user_id": 5, "number_of_items": 2, "total_amount": 30.0}
        ).encode()

        cb(ch, method, None, body)

        with Session(engine) as db:
            order = db.query(Order).first()
        assert order.user_id == 5
        ch.basic_ack.assert_called_once_with(delivery_tag=method.delivery_tag)

    def test_invalid_message_does_not_ack(self, engine):
        cb = self._get_callback(engine)

        ch = MagicMock()
        method = MagicMock()
        body = b"not valid json {"

        cb(ch, method, None, body)

        ch.basic_ack.assert_not_called()
        with Session(engine) as db:
            assert db.query(Order).count() == 0
