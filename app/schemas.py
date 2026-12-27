from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

class Status(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Category(str, Enum):
    BILLING = "billing"
    TECHNICAL = "technical"
    GENERAL = "general"

class TicketCreate(BaseModel):
    title: str
    description: str
class TicketBulkCreate(BaseModel):
    tickets: list[TicketCreate] = Field(min_length=1, max_length=50)
class TicketUpdate(BaseModel):
    status: Status | None = None
    priority: Priority | None = None

class TicketOut(BaseModel):
    id: int
    title: str
    description: str
    status: Status
    priority: Priority
    category: Category
    created_at: datetime