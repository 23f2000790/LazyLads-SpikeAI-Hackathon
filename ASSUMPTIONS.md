# Assumptions & Open Questions

This document outlines the assumptions made during development and open questions for the Spike AI Backend.

## Assumptions

### 1. GA4 Data API

- **Property Access**: The service account in `credentials.json` has at least "Viewer" access to the GA4 property being queried.
- **Data Retention**: GA4 data is available for the default retention period (14 months for standard, 50 months for 360).
- **Relative Date Ranges**: GA4 accepts relative date strings like "7daysAgo", "yesterday", "today" which we use extensively.
- **Empty Data**: Properties with no traffic will return empty results, which is handled gracefully.

### 2. Metrics & Dimensions

- **Allowlist Approach**: We maintain an allowlist of valid GA4 metrics and dimensions for server-side validation.
- **Common Mappings**: Natural language terms are mapped to GA4 API names (e.g., "page views" → "screenPageViews").
- **Default Behavior**: If no specific metric is requested, we default to "activeUsers".

### 3. SEO Data Source

- **Screaming Frog Format**: The Google Sheets export follows standard Screaming Frog column naming conventions.
- **CSV Export**: We access the spreadsheet via CSV export URL, not the Sheets API.
- **Column Names**: Common columns include "Address", "Status Code", "Title 1", "Meta Description 1", "Indexability".
- **Live Updates**: Each query fetches fresh data from the spreadsheet (no caching).

### 4. LLM Integration

- **Model Availability**: The LiteLLM proxy at `http://3.110.18.218` is available and the API key has sufficient budget.
- **Rate Limits**: 429 errors are expected and handled with exponential backoff (up to 5 retries).
- **JSON Parsing**: LLM outputs for structured data are valid JSON that can be parsed.

### 5. Query Interpretation

- **Intent Detection**: Keyword-based intent detection is sufficient for routing queries.
- **Multi-Agent Queries**: Queries mentioning both analytics AND SEO concepts trigger multi-agent processing.
- **Property ID Requirement**: GA4 queries require a `propertyId`; SEO queries do not.

### 6. Deployment Environment

- **Python 3.10+**: The target environment has Python 3.10 or higher installed.
- **Network Access**: The server can reach the LiteLLM proxy and Google APIs.
- **Port 8080**: The port is available and not blocked by firewalls.

## Open Questions

### 1. Evaluation Specifics

- **Q**: Will evaluators test with properties that have very large datasets (millions of rows)?
- **A**: We've implemented row limits (max 100 for GA4, 50 for SEO display) to handle large datasets.

- **Q**: Are there specific GA4 metrics/dimensions the evaluators expect that might not be in our allowlist?
- **A**: We've included a comprehensive allowlist based on official GA4 documentation. Unknown metrics are logged as warnings and skipped.

### 2. Data Handling

- **Q**: Should the system cache SEO data to reduce API calls?
- **A**: Currently, we fetch fresh data each query for maximum accuracy. Caching could be added if needed.

- **Q**: How should we handle GA4 sampling for large date ranges?
- **A**: We use the default sampling behavior of the GA4 Data API. For unsampled data, the user would need GA4 360.

### 3. Response Format

- **Q**: When should responses be JSON vs natural language?
- **A**: Natural language is the default. JSON is returned when the query explicitly requests it (e.g., "in JSON format").

- **Q**: Should we include raw data alongside natural language explanations?
- **A**: Currently, we provide natural language summaries. Raw data can be exposed via the `/schema/seo` endpoint.

### 4. Error Handling

- **Q**: How verbose should error messages be?
- **A**: We provide user-friendly error messages without exposing internal details. Full stack traces are logged server-side.

- **Q**: Should we retry on all API errors or just rate limits?
- **A**: We retry on 429 (rate limit) and general API errors. Authentication errors fail immediately.

## Trade-offs Made

### 1. Keyword-Based vs LLM-Based Intent Detection

**Choice**: Keyword-based detection for routing.
**Rationale**: Faster, more predictable, and doesn't consume LLM budget for simple routing decisions.
**Trade-off**: May misroute edge-case queries that don't contain expected keywords.

### 2. Pandas Code Generation vs Pre-built Queries

**Choice**: LLM generates pandas code dynamically.
**Rationale**: Handles arbitrary natural language queries without predefined templates.
**Trade-off**: Generated code could fail on edge cases; mitigated with error handling.

### 3. Synchronous vs Asynchronous Processing

**Choice**: Async FastAPI with sync GA4 client.
**Rationale**: FastAPI is async-native, but GA4 client is synchronous.
**Trade-off**: GA4 queries block the event loop; acceptable for expected load levels.

### 4. Allowlist Size

**Choice**: Comprehensive but not exhaustive metric/dimension allowlists.
**Rationale**: Covers common use cases while preventing invalid API calls.
**Trade-off**: Some valid but rare metrics may be rejected.

## Future Enhancements

1. **Caching Layer**: Add Redis/in-memory caching for repeated queries.
2. **Streaming Responses**: Support streaming for large result sets.
3. **Additional Agents**: Easy to extend with new agents (e.g., Search Console, Ads).
4. **Query History**: Store and analyze query patterns for optimization.
5. **Async GA4 Client**: Wrap GA4 client in thread pool for true async operation.
