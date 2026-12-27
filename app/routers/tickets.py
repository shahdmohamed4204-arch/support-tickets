import os
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.classifier import BaseClassifier, KeywordClassifier
from app.database import get_db
from app.grpc_classifier import GrpcClassifier
from app.schemas import (Priority, Status, TicketBulkCreate, TicketCreate,
                         TicketOut, TicketUpdate)
from app.service import TicketService
from app.events import get_publisher
from app.cache import get_cache
from app.rate_limit import rate_limit

router = APIRouter(prefix="/tickets", tags=["tickets"])


@lru_cache
def get_classifier() -> BaseClassifier:
    address = os.getenv("CLASSIFIER_ADDR")
    if address:
        return GrpcClassifier(address)
    return KeywordClassifier()


def get_service(db: Session = Depends(get_db)) -> TicketService:
    return TicketService(db, get_classifier(), get_publisher(), get_cache())


@router.post("/", response_model=TicketOut, status_code=201,
             dependencies=[Depends(rate_limit)])
def create_ticket(data: TicketCreate,
                  service: TicketService = Depends(get_service)):
    return service.create(data)
@router.post("/bulk", response_model=list[TicketOut], status_code=201,
             dependencies=[Depends(rate_limit)])
def create_tickets_bulk(data: TicketBulkCreate,
                        service: TicketService = Depends(get_service)):
    return service.create_many(data.tickets)

@router.get("/", response_model=list[TicketOut])
def list_tickets(status: Status | None = None,
                 priority: Priority | None = None,
                 limit: int = Query(10, ge=1, le=100),
                 offset: int = Query(0, ge=0),
                 service: TicketService = Depends(get_service)):
    return service.list(status, priority, limit, offset)

@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int,
               service: TicketService = Depends(get_service)):
    ticket = service.get(ticket_id)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, data: TicketUpdate,
                  service: TicketService = Depends(get_service)):
    ticket = service.update(ticket_id, data)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket


@router.delete("/{ticket_id}", status_code=204)
def delete_ticket(ticket_id: int,
                  service: TicketService = Depends(get_service)):
    if not service.delete(ticket_id):
        raise HTTPException(404, "Ticket not found")
    return Response(status_code=204)