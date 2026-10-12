from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import Base, engine
from .routers import assessments, auth, courses, engagement, people, predictions, workbook


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # use Alembic migrations in production
    yield


app = FastAPI(title="SL A/L Commerce LMS", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"],
                   allow_credentials=True)
for r in (auth, courses, assessments, workbook, engagement, people, predictions):
    app.include_router(r.router)
app.include_router(predictions.syllabus_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
