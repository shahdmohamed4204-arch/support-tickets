
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.grpc_classifier import ClassifierUnavailableError, InvalidInputError
from app.routers import auth, tickets

app = FastAPI(title="Support Tickets API")

app.include_router(tickets.router)
app.include_router(auth.router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


@app.exception_handler(ClassifierUnavailableError)
async def classifier_unavailable_handler(
    request: Request, exc: ClassifierUnavailableError
):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(InvalidInputError)
async def invalid_input_handler(request: Request, exc: InvalidInputError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})
