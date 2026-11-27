import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine
import models

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Creates missing tables. It does not delete existing records.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Smart Classroom API",
    lifespan=lifespan,
)

origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=["Content-Type"],
)

# The active Funno frontend uses Supabase directly, where row-level security
# scopes student records to a teacher's studio. The legacy SQLAlchemy router
# has no user authentication or tenant ownership checks, so it must not be
# mounted as a public API until those controls are implemented.


@app.get("/")
def home():
    return {
        "message": "Smart Classroom backend is running"
    }
