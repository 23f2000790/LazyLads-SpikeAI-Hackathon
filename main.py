"""
Spike AI Backend - Main FastAPI Application
Production-ready AI backend for answering questions about GA4 and SEO data.
"""
import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from models import QueryRequest, QueryResponse, HealthResponse
from orchestrator import get_orchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Spike AI Backend...")
    settings = get_settings()
    logger.info(f"LiteLLM Base URL: {settings.litellm_base_url}")
    logger.info(f"LLM Model: {settings.litellm_model}")
    logger.info(f"Server binding to {settings.host}:{settings.port}")
    
    # Pre-initialize orchestrator and agents
    orchestrator = get_orchestrator()
    logger.info("Orchestrator initialized")
    
    # Pre-load SEO data
    try:
        seo_agent = orchestrator.seo_agent
        schema = seo_agent.get_schema_summary()
        logger.info(f"SEO data loaded: {schema['row_count']} rows, {len(schema['columns'])} columns")
    except Exception as e:
        logger.warning(f"Failed to pre-load SEO data: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Spike AI Backend...")


# Create FastAPI app
app = FastAPI(
    title="Spike AI Backend",
    description="AI-powered backend for answering questions about Google Analytics 4 and SEO data",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint - health check."""
    return HealthResponse()


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse()


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Main query endpoint.
    
    Accepts natural language questions about GA4 analytics or SEO data.
    Routes to appropriate agent(s) based on query intent.
    
    - For GA4 queries: Include `propertyId` in the request
    - For SEO queries: `propertyId` is optional
    - For multi-agent queries: Both sources may be used
    """
    logger.info(f"Received query: {request.query}")
    logger.info(f"Property ID: {request.propertyId or 'Not provided'}")
    
    try:
        orchestrator = get_orchestrator()
        answer = await orchestrator.process_query(
            query=request.query,
            property_id=request.propertyId,
        )
        
        logger.info(f"Query processed successfully")
        return QueryResponse(answer=answer)
        
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing your query: {str(e)}",
        )


@app.get("/schema/seo")
async def get_seo_schema():
    """Get the schema of the SEO data source."""
    try:
        orchestrator = get_orchestrator()
        schema = orchestrator.seo_agent.get_schema_summary()
        return schema
    except Exception as e:
        logger.error(f"Error getting SEO schema: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get SEO schema: {str(e)}",
        )


@app.post("/reload/seo")
async def reload_seo_data():
    """Force reload of SEO data from Google Sheets."""
    try:
        orchestrator = get_orchestrator()
        orchestrator.seo_agent.reload_data()
        schema = orchestrator.seo_agent.get_schema_summary()
        return {"status": "reloaded", "schema": schema}
    except Exception as e:
        logger.error(f"Error reloading SEO data: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reload SEO data: {str(e)}",
        )


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        log_level="info",
    )
