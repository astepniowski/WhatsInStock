from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

# Load backend/.env before importing modules that read environment variables.
BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

from app.database import initialize_database
from app.routers import auth, items, locations, reports, users

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="WhatsInStock API",
    description="API for managing inventory, locations, and stock history.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(items.router)
app.include_router(locations.router)
app.include_router(reports.router)
app.include_router(auth.router)
app.include_router(users.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}