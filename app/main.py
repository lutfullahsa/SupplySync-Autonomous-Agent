from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine
from app.models.domain import Base
from app.api.v1.endpoints import ingestion, reconciliation

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Multi-Tenant 3-Way Reconciliation & Autonomous Supply Chain Agent API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingestion.router, prefix=f"{settings.API_V1_STR}/ingest", tags=["1. Data Ingestion"])
app.include_router(reconciliation.router, prefix=f"{settings.API_V1_STR}/reconcile", tags=["2. Reconciliation & Agent"])

@app.get("/health", tags=["System"])
def health_check():
    return {"status": "healthy", "service": settings.PROJECT_NAME}
