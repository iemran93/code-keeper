import os
import pika
import json

from app.orders import create_order

RABBITMQ_QUEUE = "billing_queue"

RABBITMQ_USER=os.getenv("RABBITMQ_USER")
RABBITMQ_PASSWORD=os.getenv("RABBITMQ_PASSWORD")
RABBITMQ_HOST=os.getenv("RABBITMQ_HOST")

RABBITMQ_URI=f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}:5672"


def consume_and_store_order(engine):
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URI))
    channel = connection.channel()
    channel.queue_declare(queue=RABBITMQ_QUEUE, durable=True)

    def callback(
            ch: pika.channel.Channel,
            method: pika.channel.spec.Basic.Deliver,
            properties: pika.channel.spec.BasicProperties,
            body: bytes
    ):
        print(f" [.] received: {body.decode()}")
        try:
            new_order = json.loads(body.decode())
            create_order(engine, new_order)
            print(" [x] created new order")
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            print(f" [-] error: {e}")

    channel.basic_consume(
        queue=RABBITMQ_QUEUE,
        on_message_callback=callback
    )
    channel.start_consuming()
