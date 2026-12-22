import json
import logging
import os
from datetime import datetime, timezone
from functools import lru_cache

import pika

logger = logging.getLogger(__name__)

QUEUE = "ticket_events"
DLX = "ticket_events.dlx"
DEAD_QUEUE = "ticket_events.dead"
QUEUE_ARGS = {
    "x-dead-letter-exchange": DLX,
    "x-dead-letter-routing-key": "dead",
}


def declare_topology(channel) -> None:
    channel.exchange_declare(exchange=DLX, exchange_type="direct", durable=True)
    channel.queue_declare(queue=DEAD_QUEUE, durable=True)
    channel.queue_bind(queue=DEAD_QUEUE, exchange=DLX, routing_key="dead")
    channel.queue_declare(queue=QUEUE, durable=True, arguments=QUEUE_ARGS)


class EventPublisher:
    def publish(self, event_type: str, data: dict) -> None:
        raise NotImplementedError


class NoopPublisher(EventPublisher):
    def publish(self, event_type: str, data: dict) -> None:
        pass


class RabbitPublisher(EventPublisher):
    def __init__(self, url: str):
        self._params = pika.URLParameters(url)

    def publish(self, event_type: str, data: dict) -> None:
        body = json.dumps({
            "type": event_type,
            "data": data,
            "at": datetime.now(timezone.utc).isoformat(),
        })
        try:
            connection = pika.BlockingConnection(self._params)
            try:
                channel = connection.channel()
                declare_topology(channel)
                channel.basic_publish(
                    exchange="",
                    routing_key=QUEUE,
                    body=body,
                    properties=pika.BasicProperties(
                        delivery_mode=2, content_type="application/json"
                    ),
                )
            finally:
                connection.close()
        except pika.exceptions.AMQPError:
            logger.exception("Could not publish event %s", event_type)


@lru_cache
def get_publisher() -> EventPublisher:
    url = os.getenv("RABBITMQ_URL")
    if url:
        return RabbitPublisher(url)
    return NoopPublisher()