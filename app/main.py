from fastapi import FastAPI
from app.routers import tickets

app = FastAPI(title="Support Tickets API")
app.include_router(tickets.router)
