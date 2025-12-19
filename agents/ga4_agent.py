"""
GA4 Analytics Agent - Tier 1
Translates Natural Language -> GA4 API Request -> Data -> Natural Language Response
"""
import logging
import json
from typing import Optional, Any
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    RunReportRequest,
    DateRange,
    Dimension,
    Metric,
    FilterExpression,
    Filter,
    OrderBy,
)
from llm_client import get_llm_client
from config import get_settings

logger = logging.getLogger(__name__)

# Allowlist of valid GA4 metrics and dimensions for validation
VALID_METRICS = {
    "activeUsers", "newUsers", "totalUsers", "sessions", "sessionsPerUser",
    "averageSessionDuration", "screenPageViews", "screenPageViewsPerSession",
    "screenPageViewsPerUser", "eventCount", "eventCountPerUser", "eventsPerSession",
    "userEngagementDuration", "engagementRate", "engagedSessions", "engagedSessionsPerUser",
    "bounceRate", "conversions", "transactions", "transactionRevenue", "purchaseRevenue",
    "totalRevenue", "ecommercePurchases", "addToCarts", "checkouts", "itemRevenue",
    "itemsPurchased", "itemsViewed", "itemsAddedToCart", "itemsCheckedOut",
    "dauPerMau", "dauPerWau", "wauPerMau", "crashAffectedUsers", "crashFreeUsersRate",
    "userConversionRate", "sessionConversionRate", "adClicks", "adCost", "adImpressions",
    "views", "pageviews", "scrolledUsers"
}

VALID_DIMENSIONS = {
    "date", "dateHour", "dateHourMinute", "day", "dayOfWeek", "dayOfWeekName",
    "firstSessionDate", "hour", "isoWeek", "isoYear", "isoYearIsoWeek", "minute",
    "month", "nthDay", "nthHour", "nthMinute", "nthMonth", "nthWeek", "nthYear",
    "week", "year", "yearMonth", "yearWeek",
    "city", "cityId", "continent", "continentId", "country", "countryId", "region",
    "subContinent", "subContinentId",
    "browser", "deviceCategory", "deviceModel", "language", "mobileDeviceBranding",
    "mobileDeviceMarketingName", "mobileDeviceModel", "operatingSystem",
    "operatingSystemVersion", "operatingSystemWithVersion", "platform", "screenResolution",
    "pagePath", "pagePathPlusQueryString", "pageTitle", "landingPage", "landingPagePlusQueryString",
    "hostName", "pageReferrer", "exitPage",
    "sessionSource", "sessionMedium", "sessionCampaignName", "sessionDefaultChannelGroup",
    "firstUserSource", "firstUserMedium", "firstUserCampaignName", "firstUserDefaultChannelGroup",
    "source", "medium", "campaignName", "defaultChannelGroup",
    "eventName", "isConversionEvent", "streamId", "streamName",
    "audienceId", "audienceName", "newVsReturning", "percentScrolled",
    "sessionSourceMedium", "firstUserSourceMedium"
}


class GA4Agent:
    """Agent for querying Google Analytics 4 data."""
    
    def __init__(self):
        self.llm = get_llm_client()
        self.settings = get_settings()
        self._client: Optional[BetaAnalyticsDataClient] = None
    
    @property
    def client(self) -> BetaAnalyticsDataClient:
        """Lazy load the GA4 client."""
        if self._client is None:
            self._client = BetaAnalyticsDataClient()
        return self._client
    
    async def process_query(self, query: str, property_id: str) -> str:
        """
        Process a natural language query about GA4 analytics.
        
        Args:
            query: Natural language question.
            property_id: GA4 property ID.
            
        Returns:
            Natural language answer.
        """
        try:
            # Step 1: Generate a reporting plan from the query
            reporting_plan = self._generate_reporting_plan(query)
            logger.info(f"Generated reporting plan: {reporting_plan}")
            
            # Step 2: Validate the reporting plan
            validated_plan = self._validate_reporting_plan(reporting_plan)
            logger.info(f"Validated reporting plan: {validated_plan}")
            
            # Step 3: Execute the GA4 API request
            report_data = self._execute_report(property_id, validated_plan)
            logger.info(f"Retrieved {len(report_data)} rows from GA4")
            
            # Step 4: Synthesize the response
            answer = self._synthesize_response(query, report_data, validated_plan)
            return answer
            
        except Exception as e:
            logger.error(f"GA4 Agent error: {e}")
            return f"I encountered an error while processing your analytics query: {str(e)}"
    
    def _generate_reporting_plan(self, query: str) -> dict:
        """Use LLM to convert natural language to GA4 reporting plan."""
        system_prompt = """You are an expert at converting natural language questions about web analytics into structured GA4 (Google Analytics 4) reporting plans.

Given a user question, output a JSON object with the following fields:
- metrics: array of GA4 metric names (e.g., ["activeUsers", "sessions", "screenPageViews"])
- dimensions: array of GA4 dimension names (e.g., ["date", "pagePath", "country"])
- date_range_start: start date as a relative string (e.g., "30daysAgo", "7daysAgo", "yesterday") or YYYY-MM-DD format
- date_range_end: end date as a relative string (e.g., "today", "yesterday") or YYYY-MM-DD format
- page_path_filter: optional page path to filter on (e.g., "/pricing", "/home")
- limit: number of rows to return (default 10, max 100)
- order_by_metric: optional metric name to order by
- order_descending: boolean, true for descending order (default true)

Common mappings:
- "page views" or "views" -> "screenPageViews"
- "users" -> "activeUsers"
- "sessions" -> "sessions"
- "bounce rate" -> "bounceRate"
- "average session duration" -> "averageSessionDuration"
- "by day" or "daily breakdown" -> add "date" to dimensions
- "by country" -> add "country" to dimensions
- "by device" -> add "deviceCategory" to dimensions
- "by source" or "traffic source" -> add "sessionSource" to dimensions
- "by page" -> add "pagePath" to dimensions

For date ranges:
- "last 7 days" -> "7daysAgo" to "today"
- "last 14 days" -> "14daysAgo" to "today"
- "last 30 days" -> "30daysAgo" to "today"
- "yesterday" -> "yesterday" to "yesterday"
- "previous 30 days" or "prior 30 days" -> "60daysAgo" to "31daysAgo"

Output ONLY valid JSON, no explanations."""

        prompt = f"Convert this analytics question to a GA4 reporting plan:\n\n{query}"
        
        return self.llm.generate_json(prompt, system_prompt)
    
    def _validate_reporting_plan(self, plan: dict) -> dict:
        """Validate and sanitize the reporting plan against allowlists."""
        validated = {
            "metrics": [],
            "dimensions": [],
            "date_range_start": plan.get("date_range_start", "30daysAgo"),
            "date_range_end": plan.get("date_range_end", "today"),
            "limit": min(int(plan.get("limit", 10)), 100),
        }
        
        # Validate metrics
        for metric in plan.get("metrics", []):
            if metric in VALID_METRICS:
                validated["metrics"].append(metric)
            else:
                logger.warning(f"Invalid metric '{metric}' removed from plan")
        
        # Ensure at least one metric
        if not validated["metrics"]:
            validated["metrics"] = ["activeUsers"]
        
        # Validate dimensions
        for dimension in plan.get("dimensions", []):
            if dimension in VALID_DIMENSIONS:
                validated["dimensions"].append(dimension)
            else:
                logger.warning(f"Invalid dimension '{dimension}' removed from plan")
        
        # Handle page path filter
        if plan.get("page_path_filter"):
            validated["page_path_filter"] = plan["page_path_filter"]
        
        # Handle ordering
        if plan.get("order_by_metric") and plan["order_by_metric"] in VALID_METRICS:
            validated["order_by_metric"] = plan["order_by_metric"]
            validated["order_descending"] = plan.get("order_descending", True)
        
        return validated
    
    def _execute_report(self, property_id: str, plan: dict) -> list[dict]:
        """Execute the GA4 report request."""
        # Sanitize property_id - remove 'properties/' prefix if present
        clean_property_id = property_id.replace("properties/", "")
        
        # Build the request
        request = RunReportRequest(
            property=f"properties/{clean_property_id}",
            date_ranges=[
                DateRange(
                    start_date=plan["date_range_start"],
                    end_date=plan["date_range_end"],
                )
            ],
            metrics=[Metric(name=m) for m in plan["metrics"]],
            dimensions=[Dimension(name=d) for d in plan["dimensions"]] if plan["dimensions"] else [],
            limit=plan["limit"],
        )
        
        # Add page path filter if specified
        if plan.get("page_path_filter"):
            request.dimension_filter = FilterExpression(
                filter=Filter(
                    field_name="pagePath",
                    string_filter=Filter.StringFilter(
                        match_type=Filter.StringFilter.MatchType.CONTAINS,
                        value=plan["page_path_filter"],
                    ),
                )
            )
        
        # Add ordering if specified
        if plan.get("order_by_metric"):
            request.order_bys = [
                OrderBy(
                    metric=OrderBy.MetricOrderBy(metric_name=plan["order_by_metric"]),
                    desc=plan.get("order_descending", True),
                )
            ]
        
        # Execute the request
        response = self.client.run_report(request)
        
        # Parse the response into a list of dicts
        results = []
        dimension_headers = [h.name for h in response.dimension_headers]
        metric_headers = [h.name for h in response.metric_headers]
        
        for row in response.rows:
            row_data = {}
            for i, dim_value in enumerate(row.dimension_values):
                row_data[dimension_headers[i]] = dim_value.value
            for i, metric_value in enumerate(row.metric_values):
                row_data[metric_headers[i]] = metric_value.value
            results.append(row_data)
        
        return results
    
    def _synthesize_response(self, query: str, data: list[dict], plan: dict) -> str:
        """Use LLM to convert GA4 data to natural language response."""
        if not data:
            return "No data found for this period. The property may have no traffic during the specified date range, or the filters may not match any pages."
        
        system_prompt = """You are an analytics expert. Given raw GA4 (Google Analytics 4) data and the original user question, provide a clear, concise, and insightful natural language answer.

Guidelines:
- Directly answer the user's question
- Include specific numbers from the data
- Highlight trends or notable patterns if relevant
- Format large numbers with commas for readability
- If the user asked for JSON output, return valid JSON instead of prose
- Keep the response focused and professional"""

        data_json = json.dumps(data, indent=2)
        plan_json = json.dumps(plan, indent=2)
        
        prompt = f"""Original question: {query}

Reporting plan used:
{plan_json}

GA4 Data returned ({len(data)} rows):
{data_json}

Provide a natural language answer to the user's question based on this data."""

        return self.llm.generate_text(prompt, system_prompt)


# Singleton instance
_ga4_agent: Optional[GA4Agent] = None


def get_ga4_agent() -> GA4Agent:
    """Get singleton GA4 agent instance."""
    global _ga4_agent
    if _ga4_agent is None:
        _ga4_agent = GA4Agent()
    return _ga4_agent
