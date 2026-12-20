from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.grpc_classifier import ClassifierUnavailableError
from app.routers import tickets

app = FastAPI(title="Support Tickets API")
app.include_router(tickets.router)


@app.exception_handler(ClassifierUnavailableError)
async def classifier_unavailable_handler(
    request: Request, exc: ClassifierUnavailableError
):
    return JSONResponse(status_code=503, content={"detail": str(exc)})