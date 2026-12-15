
from datetime import datetime
from app.classifier import BaseClassifier
from app.schemas import (Priority, Status, TicketCreate,
                         TicketOut, TicketUpdate)

from app.utils import log_time, timer

class TicketService:
    def __init__(self, classifier: BaseClassifier):
        self._classifier = classifier
        self._tickets: dict[int, TicketOut] = {}
        self._next_id = 1

    @log_time
    def create(self, data: TicketCreate) -> TicketOut:
        with timer("classification"):
            category, priority = self._classifier.classify(
                f"{data.title} {data.description}"
            )
        ticket = TicketOut(
            id=self._next_id, **data.model_dump(),
            status=Status.OPEN, priority=priority,
            category=category, created_at=datetime.now(),
        )
        self._tickets[ticket.id] = ticket
        self._next_id += 1
        return ticket

    def list(self, status: Status | None = None,
             priority: Priority | None = None) -> list[TicketOut]:
        result = list(self._tickets.values())
        if status:
            result = [t for t in result if t.status == status]
        if priority:
            result = [t for t in result if t.priority == priority]
        return result

    def get(self, ticket_id: int) -> TicketOut | None:
        return self._tickets.get(ticket_id)

    def update(self, ticket_id: int, data: TicketUpdate) -> TicketOut | None:
        ticket = self._tickets.get(ticket_id)
        if ticket is None:
            return None
        updated = ticket.model_copy(update=data.model_dump(exclude_none=True))
        self._tickets[ticket_id] = updated
        return updated

    def delete(self, ticket_id: int) -> bool:
        return self._tickets.pop(ticket_id, None) is not None