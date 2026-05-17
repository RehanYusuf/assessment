from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .api.routes import health, chat, catalog, refresh
from .services.scraper import SHLCatalogScraper
from .core.rag.vector_store import get_vector_store

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="SHL Assessment Recommender AI Agent"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(chat.router, prefix="/api/v1", tags=["chat"])
app.include_router(catalog.router, prefix="/api/v1", tags=["catalog"])
app.include_router(refresh.router, prefix="/api/v1", tags=["refresh"])


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # Initialize vector store
    try:
        vector_store = get_vector_store()
        print("Vector store initialized")
    except Exception as e:
        print(f"Warning: Could not initialize vector store: {e}")
        
    # Initial catalog load if needed
    import os
    if not os.path.exists("./data/processed/assessments.json"):
        print("No catalog found. Run /refresh endpoint to scrape catalog.")


@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "endpoints": ["/health", "/api/v1/chat", "/api/v1/catalog", "/api/v1/refresh"]
    }