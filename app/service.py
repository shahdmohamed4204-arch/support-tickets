from sqlalchemy import select
from sqlalchemy.orm import Session

from app.classifier import BaseClassifier
from app.models import TicketHistoryModel, TicketModel
from app.schemas import (Priority, Status, TicketCreate,
                         TicketOut, TicketUpdate)
from app.utils import log_time, timer
from app.events import EventPublisher, NoopPublisher
from app.cache import Cache, NoopCache

class TicketService:
    def __init__(self, db: Session, classifier: BaseClassifier,
                 publisher: EventPublisher | None = None,
                 cache: Cache | None = None):
        self._db = db
        self._classifier = classifier
        self._publisher = publisher or NoopPublisher()
        self._cache = cache or NoopCache()
    @log_time
    def create(self, data: TicketCreate) -> TicketOut:
        with timer("classification"):
            category, priority = self._classifier.classify(
                f"{data.title} {data.description}"
            )
        ticket = TicketModel(
            title=data.title,
            description=data.description,
            status=Status.OPEN.value,
            priority=priority.value,
            category=category.value,
        )
        self._db.add(ticket)
        self._db.commit()
        self._db.refresh(ticket)
        self._publisher.publish("ticket.created", {
            "id": ticket.id,
            "title": ticket.title,
            "category": ticket.category,
            "priority": ticket.priority,
        })
        return TicketOut.model_validate(ticket, from_attributes=True)

    def list(self, status: Status | None = None,
             priority: Priority | None = None,
             limit: int = 10, offset: int = 0) -> list[TicketOut]:
        stmt = select(TicketModel)
        if status:
            stmt = stmt.where(TicketModel.status == status.value)
        if priority:
            stmt = stmt.where(TicketModel.priority == priority.value)
        stmt = stmt.order_by(TicketModel.id).limit(limit).offset(offset)
        rows = self._db.scalars(stmt).all()
        return [TicketOut.model_validate(r, from_attributes=True) for r in rows]
    
    def get(self, ticket_id: int) -> TicketOut | None:
        key = f"ticket:{ticket_id}"
        cached = self._cache.get(key)
        if cached is not None:
            return TicketOut.model_validate(cached)
        ticket = self._db.get(TicketModel, ticket_id)
        if ticket is None:
            return None
        out = TicketOut.model_validate(ticket, from_attributes=True)
        self._cache.set(key, out.model_dump(mode="json"))
        return out
    def update(self, ticket_id: int, data: TicketUpdate) -> TicketOut | None:
        ticket = self._db.get(TicketModel, ticket_id)
        self._cache.delete(f"ticket:{ticket_id}")
        if ticket is None:
            return None
        old_status = ticket.status
        try:
            for field, value in data.model_dump(exclude_none=True).items():
                setattr(ticket, field, value.value)
            if ticket.status != old_status:
                self._db.add(TicketHistoryModel(
                    ticket_id=ticket.id,
                    action=f"status: {old_status} -> {ticket.status}",
                ))
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise
        self._db.refresh(ticket)
        if ticket.status != old_status and ticket.status == Status.CLOSED.value:
            self._publisher.publish("ticket.closed", {
                "id": ticket.id,
                "title": ticket.title,
                "previous_status": old_status,
            })
        return TicketOut.model_validate(ticket, from_attributes=True)
    
    def delete(self, ticket_id: int) -> bool:
        ticket = self._db.get(TicketModel, ticket_id)
        if ticket is None:
            return False
        self._db.delete(ticket)
        self._db.commit()
        self._cache.delete(f"ticket:{ticket_id}")
        return True    