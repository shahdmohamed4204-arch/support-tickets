from fastapi import APIRouter, HTTPException, Response
from app.classifier import KeywordClassifier
from app.schemas import (Priority, Status, TicketCreate,
                         TicketOut, TicketUpdate)
from app.service import TicketService

router = APIRouter(prefix="/tickets", tags=["tickets"])
service = TicketService(KeywordClassifier())

@router.post("/", response_model=TicketOut, status_code=201)
def create_ticket(data: TicketCreate):
    return service.create(data)

@router.get("/", response_model=list[TicketOut])
def list_tickets(status: Status | None = None,
                 priority: Priority | None = None):
    return service.list(status, priority)

@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int):
    ticket = service.get(ticket_id)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket

@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, data: TicketUpdate):
    ticket = service.update(ticket_id, data)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket

@router.delete("/{ticket_id}", status_code=204)
def delete_ticket(ticket_id: int):
    if not service.delete(ticket_id):
        raise HTTPException(404, "Ticket not found")
    return Response(status_code=204)