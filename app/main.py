
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from app.db.session import engine
from app.api.ingestion import router as ingestion_router

app = FastAPI(
    title="CloudPilot GTM Revenue Engine",
    description="Autonomous Signal-to-Pipeline Engine for B2B SaaS",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "cloudpilot-gtm-revenue-engine"
    }


@app.get("/health/db")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected"
            }
        )

app.include_router(ingestion_router)