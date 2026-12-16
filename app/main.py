from fastapi import FastAPI

from app import models  # noqa: F401
from app.database import Base, engine
from app.routers import tickets

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Support Tickets API")
app.include_router(tickets.router)