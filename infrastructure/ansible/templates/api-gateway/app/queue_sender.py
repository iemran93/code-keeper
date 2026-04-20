import pika
import os
import json


RABBITMQ_USER=os.getenv("RABBITMQ_USER")
RABBITMQ_PASSWORD=os.getenv("RABBITMQ_PASSWORD")
RABBITMQ_HOST=os.getenv("RABBITMQ_HOST")

RABBITMQ_URI=f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}:5672"

RABBITMQ_QUEUE = "billing_queue"


def send_message_to_billing_queue(body):
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URI))
    channel = connection.channel()
    channel.queue_declare(queue=RABBITMQ_QUEUE, durable=True)
    channel.basic_publish(exchange="",
                          routing_key=RABBITMQ_QUEUE,
                          body=json.dumps(body))
    channel.close()
    connection.close()
