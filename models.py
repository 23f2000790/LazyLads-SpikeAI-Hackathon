"""
Pydantic models for API request/response.
"""
from pydantic import BaseModel, Field
from typing import Optional, Any


class QueryRequest(BaseModel):
    """Request model for the /query endpoint."""
    propertyId: Optional[str] = Field(
        default=None,
        description="GA4 Property ID. Required for analytics queries."
    )
    query: str = Field(
        ...,
        description="Natural language question about analytics or SEO."
    )


class QueryResponse(BaseModel):
    """Response model for the /query endpoint."""
    answer: Any = Field(
        ...,
        description="Natural language answer or JSON data if requested."
    )


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str = "healthy"
    version: str = "1.0.0"


class GA4ReportingPlan(BaseModel):
    """Structured plan for GA4 API query."""
    metrics: list[str] = Field(
        default_factory=list,
        description="List of GA4 metrics to fetch."
    )
    dimensions: list[str] = Field(
        default_factory=list,
        description="List of GA4 dimensions to group by."
    )
    date_range_start: str = Field(
        default="30daysAgo",
        description="Start date for the report."
    )
    date_range_end: str = Field(
        default="today",
        description="End date for the report."
    )
    dimension_filter: Optional[dict] = Field(
        default=None,
        description="Optional filter for dimensions."
    )
    order_by: Optional[list[dict]] = Field(
        default=None,
        description="Optional ordering configuration."
    )
    limit: int = Field(
        default=10,
        description="Maximum number of rows to return."
    )
