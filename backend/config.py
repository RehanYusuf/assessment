from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API Settings
    APP_NAME: str = "SHL Assessment Recommender"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    
    # LLM Settings
    LLM_PROVIDER: str = "groq" 
    GROQ_API_KEY: Optional[str] = None
    OPENROUTER_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    LLM_MODEL: str = "mixtral-8x7b-32768"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1024
    
    # Embedding Settings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # Vector Store Settings
    VECTOR_STORE_TYPE: str = "chromadb"  # chromadb, faiss
    CHROMA_PERSIST_DIR: str = "./data/vectors/chroma_db"
    FAISS_INDEX_PATH: str = "./data/vectors/faiss_index"
    
    # Retrieval Settings
    TOP_K_RETRIEVAL: int = 20
    TOP_K_RERANK: int = 10
    SIMILARITY_THRESHOLD: float = 0.6
    
    # Agent Settings
    MAX_CONVERSATION_TURNS: int = 8
    MAX_RECOMMENDATIONS: int = 10
    
    # Scraping Settings
    CATALOG_URL: str = "https://www.shl.com/solutions/products/product-catalog/"
    SCRAPE_TIMEOUT: int = 60
    REFRESH_INTERVAL_HOURS: int = 24
    
    # CORS
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:3001"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()