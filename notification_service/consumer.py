import json
import logging
import os
import time

import pika

QUEUE = "ticket_events"
DLX = "ticket_events.dlx"
DEAD_QUEUE = "ticket_events.dead"
QUEUE_ARGS = {
    "x-dead-letter-exchange": DLX,
    "x-dead-letter-routing-key": "dead",
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("notification-service")


def declare_topology(channel) -> None:
    channel.exchange_declare(exchange=DLX, exchange_type="direct", durable=True)
    channel.queue_declare(queue=DEAD_QUEUE, durable=True)
    channel.queue_bind(queue=DEAD_QUEUE, exchange=DLX, routing_key="dead")
    channel.queue_declare(queue=QUEUE, durable=True, arguments=QUEUE_ARGS)


def handle(event: dict) -> None:
    d = event["data"]
    if event["type"] == "ticket.created":
        log.info(
            "New ticket #%s [%s / %s]: %s",
            d["id"], d["category"], d["priority"], d["title"],
        )
    elif event["type"] == "ticket.closed":
        log.info(
            "Ticket #%s closed (was %s): %s",
            d["id"], d["previous_status"], d["title"],
        )
    else:
        log.info("Ignoring event type %s", event["type"])


def on_message(channel, method, properties, body):
    try:
        handle(json.loads(body))
    except Exception:
        log.exception("Failed to handle message, sending it to the dead-letter queue")
        channel.basic_nack(method.delivery_tag, requeue=False)
        return
    channel.basic_ack(method.delivery_tag)


def connect(url: str, retries: int = 10, delay: float = 3.0):
    params = pika.URLParameters(url)
    for attempt in range(1, retries + 1):
        try:
            return pika.BlockingConnection(params)
        except pika.exceptions.AMQPConnectionError:
            log.warning("RabbitMQ not ready (attempt %s/%s)", attempt, retries)
            time.sleep(delay)
    raise RuntimeError("Could not connect to RabbitMQ")


def main() -> None:
    connection = connect(os.environ["RABBITMQ_URL"])
    channel = connection.channel()
    declare_topology(channel)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE, on_message_callback=on_message)
    log.info("Waiting for events...")
    channel.start_consuming()


if __name__ == "__main__":
    main()