# Spike AI Backend

A production-ready AI backend API that answers natural language questions about **Google Analytics 4 (GA4)** and **SEO Audit Data** (Screaming Frog exports).

## 🏗️ Architecture Overview

### System Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         API Layer                                │
│                    POST /query endpoint                          │
│              (Accepts: query, optional propertyId)               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       ORCHESTRATOR                               │
│              (Intent Detection & Agent Routing)                  │
│                                                                  │
│  1. Analyzes query keywords to determine intent                 │
│  2. Routes to appropriate agent(s) based on detection           │
│  3. Aggregates responses for multi-agent queries                │
└─────────────────────────────────────────────────────────────────┘
                              │
           ┌──────────────────┼──────────────────┐
           ▼                  ▼                  ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│   GA4 Agent     │ │   SEO Agent     │ │  Multi-Agent    │
│   (Tier 1)      │ │   (Tier 2)      │ │   (Tier 3)      │
│                 │ │                 │ │                 │
│ NL → GA4 API    │ │ NL → Pandas     │ │ Combines both   │
│ → NL Response   │ │ → NL Response   │ │ data sources    │
└─────────────────┘ └─────────────────┘ └─────────────────┘
         │                  │                   │
         ▼                  ▼                   │
┌─────────────────┐ ┌─────────────────┐         │
│ GA4 Data API    │ │ Google Sheets   │         │
│ (Live Data)     │ │ (SEO Exports)   │         │
└─────────────────┘ └─────────────────┘         │
                                                │
                    ┌───────────────────────────┘
                    ▼
         ┌─────────────────┐
         │   LiteLLM       │
         │   Proxy         │
         │ (Gemini Models) │
         └─────────────────┘
```

### Orchestrator Routing Logic

```
                    ┌─────────────────┐
                    │  Incoming Query │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ Intent Detection│
                    │  (Keyword-based)│
                    └────────┬────────┘
                             │
           ┌─────────────────┼─────────────────┐
           │                 │                 │
           ▼                 ▼                 ▼
    ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
    │ GA4 Keywords │ │ SEO Keywords │ │ Both Detected│
    │  detected?   │ │  detected?   │ │              │
    └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
           │                 │                 │
           ▼                 ▼                 ▼
    ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
    │  Route to    │ │  Route to    │ │  Route to    │
    │  GA4 Agent   │ │  SEO Agent   │ │ Multi-Agent  │
    └──────────────┘ └──────────────┘ └──────────────┘

GA4 Keywords: views, users, sessions, traffic, analytics, daily, weekly...
SEO Keywords: title tag, meta description, 404, https, indexability, crawl...
```

### Agent Interactions

```
┌─────────────────────────────────────────────────────────────────┐
│                    MULTI-AGENT WORKFLOW (Tier 3)                │
└─────────────────────────────────────────────────────────────────┘

Step 1: Query Decomposition
┌─────────────────┐
│   LLM Breaks    │ ──► ga4_query: "Top 10 pages by views"
│   Query Into    │ ──► seo_query: "Get title tags for pages"
│   Sub-queries   │ ──► fusion_strategy: "merge_by_url"
└─────────────────┘

Step 2: Parallel Agent Execution
┌─────────────────┐                    ┌─────────────────┐
│   GA4 Agent     │                    │   SEO Agent     │
│                 │                    │                 │
│ 1. Generate     │                    │ 1. Load CSV     │
│    report plan  │                    │    from Sheets  │
│ 2. Validate     │                    │ 2. Generate     │
│    metrics      │                    │    pandas code  │
│ 3. Query GA4    │                    │ 3. Execute      │
│    Data API     │                    │    query        │
│ 4. Return data  │                    │ 4. Return data  │
└────────┬────────┘                    └────────┬────────┘
         │                                      │
         └──────────────┬───────────────────────┘
                        ▼
         ┌─────────────────────────┐
         │   Response Synthesis    │
         │   (LLM combines both    │
         │    data sources into    │
         │    unified answer)      │
         └─────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Google Cloud credentials (for GA4 access)
- LiteLLM API key

### Setup

1. **Clone and navigate to the project:**

   ```bash
   cd spike-ai-backend
   ```

2. **Set up credentials:**

   - Place your Google service account `credentials.json` at the project root
   - Copy `.env.example` to `.env` and fill in your API key:
     ```bash
     cp .env.example .env
     ```

3. **Deploy:**

   ```bash
   chmod +x deploy.sh
   bash deploy.sh
   ```

   Or on Windows:

   ```cmd
   deploy.bat
   ```

4. **Test the API:**
   ```bash
   curl -X POST http://localhost:8080/query \
     -H "Content-Type: application/json" \
     -d '{"query": "Which pages are 404?"}'
   ```

## 📡 API Contract

### Endpoint

```
POST http://0.0.0.0:8080/query
```

### Request Body

**For GA4 queries (property ID required):**

```json
{
  "propertyId": "123456789",
  "query": "What are the top 5 pages by views?"
}
```

**For SEO queries (property ID optional):**

```json
{
  "query": "Which URLs have missing meta descriptions?"
}
```

### Response

```json
{
  "answer": "Natural language response with the data insights..."
}
```

## 🎯 Tier Capabilities

### Tier 1 - Analytics Agent (GA4)

Queries live Google Analytics 4 data using natural language.

**Example queries:**

- "How many users visited yesterday?"
- "Give me a daily breakdown of page views for the last 14 days"
- "What are the top 5 traffic sources?"
- "Compare sessions this week vs last week"

**Features:**

- Automatic metric/dimension inference from natural language
- Dynamic date range parsing
- Server-side field validation against GA4 allowlist
- Graceful handling of empty data

### Tier 2 - SEO Agent (Screaming Frog)

Analyzes SEO audit data from Screaming Frog exports via Google Sheets.

**Example queries:**

- "Which pages are 404?"
- "Which URLs do not use HTTPS?"
- "Show me pages with title tags longer than 60 characters"
- "Group all pages by indexability status"

**Features:**

- Live data ingestion from Google Sheets
- Dynamic Pandas query generation
- Support for filtering, grouping, and aggregations
- Schema-aware query interpretation

### Tier 3 - Multi-Agent System

Combines data from both GA4 and SEO sources for comprehensive insights.

**Example queries:**

- "What are the top 10 pages by views and their title tags?"
- "Which high-traffic pages have missing meta descriptions?"
- "Return the top 5 pages by views with their indexability status in JSON"

**Features:**

- Automatic intent detection
- Multi-agent routing
- Cross-agent data fusion
- Unified response synthesis

## 📁 Project Structure

```
spike-ai-backend/
├── main.py              # FastAPI entry point
├── config.py            # Configuration management
├── models.py            # Pydantic request/response models
├── llm_client.py        # LLM client with retry logic
├── orchestrator.py      # Multi-agent orchestrator
├── agents/
│   ├── __init__.py
│   ├── ga4_agent.py     # Tier 1: GA4 Analytics Agent
│   └── seo_agent.py     # Tier 2: SEO Agent
├── credentials.json     # Google service account credentials
├── requirements.txt     # Python dependencies
├── deploy.sh            # Deployment script (Linux/Mac)
├── deploy.bat           # Deployment script (Windows)
├── .env.example         # Environment variable template
├── ASSUMPTIONS.md       # Assumptions & trade-offs document
├── TEST_CASES.md        # Test cases for all tiers
└── README.md            # This file
```

## � Data Source Integrations

### 1. Google Analytics 4 (GA4) - Live API

| Aspect                | Details                                                |
| --------------------- | ------------------------------------------------------ |
| **API Used**          | Google Analytics Data API v1beta                       |
| **Authentication**    | Service Account via `credentials.json`                 |
| **Data Access**       | Live queries - no caching or static exports            |
| **Property Handling** | Property-agnostic; accepts any `propertyId` at runtime |

**How it works:**

1. Natural language query is converted to a GA4 reporting plan (metrics, dimensions, date ranges)
2. Reporting plan is validated against a server-side allowlist
3. Live API request is made to GA4 Data API
4. Response is synthesized into natural language

### 2. SEO Data (Screaming Frog) - Google Sheets

| Aspect              | Details                                                                                                                |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **Source**          | Google Sheets CSV export                                                                                               |
| **URL**             | `https://docs.google.com/spreadsheets/d/1zzf4ax_H2WiTBVrJigGjF2Q3Yz-qy2qMCbAMKvl6VEE/export?format=csv&gid=1438203274` |
| **Data Access**     | Live fetch on each query - always up-to-date                                                                           |
| **Schema Handling** | Dynamic - adapts to column changes                                                                                     |

**How it works:**

1. CSV data is fetched from Google Sheets on each request
2. Natural language query is converted to pandas code by LLM
3. Pandas operations (filter, group, aggregate) are executed
4. Results are synthesized into natural language with SEO insights

### 3. LLM Integration (LiteLLM Proxy)

| Aspect            | Details                                      |
| ----------------- | -------------------------------------------- |
| **Proxy URL**     | `http://3.110.18.218`                        |
| **Model**         | `gemini-2.5-flash`                           |
| **SDK**           | OpenAI Python SDK (compatible with LiteLLM)  |
| **Rate Limiting** | Exponential backoff retry (up to 5 attempts) |

---

## �🔧 Configuration

### Environment Variables

| Variable                         | Description                  | Default               |
| -------------------------------- | ---------------------------- | --------------------- |
| `LITELLM_API_KEY`                | Your LiteLLM API key         | Required              |
| `LITELLM_BASE_URL`               | LiteLLM proxy URL            | `http://3.110.18.218` |
| `LITELLM_MODEL`                  | LLM model to use             | `gemini-2.5-flash`    |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to credentials          | `credentials.json`    |
| `SEO_SPREADSHEET_URL`            | Google Sheets CSV export URL | Provided URL          |

### GA4 Setup

1. Create a project in [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the following APIs:
   - Google Analytics Admin API
   - Google Analytics Data API
3. Create a service account and download the JSON key
4. Add the service account email to your GA4 property with Viewer access
5. Place the JSON key as `credentials.json` in the project root

## 🛡️ Error Handling

- **Rate Limiting (429):** Automatic exponential backoff retry
- **Empty GA4 Data:** Returns informative message instead of crashing
- **Invalid Credentials:** Graceful error message with guidance
- **Schema Changes:** SEO agent adapts dynamically to column changes

## 📝 Assumptions & Limitations

### Assumptions

1. **GA4 Credentials:** The `credentials.json` file contains valid Google service account credentials with access to the requested GA4 property
2. **Property Access:** The service account has at least "Viewer" role on the GA4 property
3. **SEO Data Format:** The Google Sheets export follows standard Screaming Frog column naming (Address, Status Code, Title 1, Meta Description 1, Indexability)
4. **LLM Availability:** The LiteLLM proxy at `http://3.110.18.218` is available and the API key has sufficient budget
5. **Network Access:** The server can reach Google APIs and the LiteLLM proxy

### Limitations

1. **GA4 Data Volume:** Works with any data volume including empty properties, but very large datasets may be truncated (max 100 rows per query)
2. **Concurrent Requests:** Designed for moderate load; not optimized for high concurrency
3. **GA4 Sampling:** Uses default GA4 sampling behavior; unsampled data requires GA4 360
4. **Date Ranges:** GA4 supports relative dates up to the property's data retention period (default 14 months)
5. **SEO Schema Changes:** Dynamically adapts, but expects common Screaming Frog column patterns
6. **LLM Rate Limits:** Implements exponential backoff but may still fail under heavy concurrent load

> **See [ASSUMPTIONS.md](ASSUMPTIONS.md) for detailed assumptions, trade-offs, and open questions.**

## 🧪 Testing

### Test GA4 Agent

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{
    "propertyId": "YOUR_PROPERTY_ID",
    "query": "How many users visited the site yesterday?"
  }'
```

### Test SEO Agent

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Which pages return 404 status codes?"}'
```

### Test Multi-Agent

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{
    "propertyId": "YOUR_PROPERTY_ID",
    "query": "What are the top 10 pages by views and their title tags?"
  }'
```

## 📄 License

Built for the Spike AI Builder Hackathon.
