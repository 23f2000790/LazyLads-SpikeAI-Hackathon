"""
Multi-Agent Orchestrator - Tier 3
Routes queries to appropriate agents and handles cross-agent fusion.
"""
import logging
import json
from typing import Optional, Tuple
from enum import Enum
from llm_client import get_llm_client
from agents.ga4_agent import get_ga4_agent
from agents.seo_agent import get_seo_agent

logger = logging.getLogger(__name__)


class AgentType(Enum):
    """Types of agents available."""
    GA4 = "ga4"
    SEO = "seo"
    MULTI = "multi"


class Orchestrator:
    """
    Central decision-making layer for routing queries to agents.
    Handles intent detection, agent routing, and response aggregation.
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        self.ga4_agent = get_ga4_agent()
        self.seo_agent = get_seo_agent()
    
    async def process_query(self, query: str, property_id: Optional[str] = None) -> str:
        """
        Process a query by routing to the appropriate agent(s).
        
        Args:
            query: Natural language question.
            property_id: Optional GA4 property ID.
            
        Returns:
            Natural language answer.
        """
        # Step 1: Detect intent and determine routing
        agent_type, reasoning = self._detect_intent(query, property_id)
        logger.info(f"Intent detected: {agent_type.value} - {reasoning}")
        
        # Step 2: Route to appropriate agent(s)
        if agent_type == AgentType.GA4:
            if not property_id:
                return "This question requires analytics data, but no GA4 property ID was provided. Please include a propertyId in your request."
            return await self.ga4_agent.process_query(query, property_id)
        
        elif agent_type == AgentType.SEO:
            return await self.seo_agent.process_query(query)
        
        elif agent_type == AgentType.MULTI:
            return await self._process_multi_agent_query(query, property_id)
        
        else:
            return "I couldn't determine how to process your question. Please try rephrasing it."
    
    def _detect_intent(self, query: str, property_id: Optional[str]) -> Tuple[AgentType, str]:
        """
        Detect the intent of the query and determine which agent(s) to use.
        
        Returns:
            Tuple of (AgentType, reasoning string)
        """
        query_lower = query.lower()
        
        # Keywords indicating GA4/analytics
        ga4_keywords = [
            "views", "pageviews", "page views", "users", "sessions", "traffic",
            "visitors", "bounce rate", "engagement", "active users", "daily",
            "weekly", "monthly", "analytics", "conversions", "events",
            "source", "medium", "channel", "device", "country", "city",
            "top pages by", "most viewed", "most visited"
        ]
        
        # Keywords indicating SEO
        seo_keywords = [
            "title tag", "meta description", "status code", "404", "301", "302",
            "https", "indexability", "indexable", "canonical", "h1", "heading",
            "seo", "crawl", "screaming frog", "redirect", "broken link",
            "duplicate", "missing", "length", "character"
        ]
        
        has_ga4_intent = any(kw in query_lower for kw in ga4_keywords)
        has_seo_intent = any(kw in query_lower for kw in seo_keywords)
        
        # Decision logic
        if has_ga4_intent and has_seo_intent:
            return AgentType.MULTI, "Query contains both analytics and SEO concepts"
        
        if has_ga4_intent and property_id:
            return AgentType.GA4, "Query is about analytics and property ID is provided"
        
        if has_seo_intent:
            return AgentType.SEO, "Query is about technical SEO"
        
        if property_id:
            # If property ID is provided, assume GA4 query
            return AgentType.GA4, "Property ID provided, assuming analytics query"
        
        # Default to SEO if no property ID
        return AgentType.SEO, "No property ID, defaulting to SEO analysis"
    
    async def _process_multi_agent_query(self, query: str, property_id: Optional[str]) -> str:
        """
        Process a query that requires data from multiple agents.
        
        Typical flow:
        1. Get list of URLs from GA4 (top pages by views)
        2. Filter SEO data using those URLs
        3. Combine and synthesize results
        """
        try:
            # Use LLM to decompose the multi-agent query
            decomposition = self._decompose_query(query)
            logger.info(f"Query decomposition: {decomposition}")
            
            ga4_data = None
            seo_data = None
            
            # Step 1: Execute GA4 query if needed
            if decomposition.get("needs_ga4") and property_id:
                ga4_subquery = decomposition.get("ga4_query", query)
                logger.info(f"Executing GA4 subquery: {ga4_subquery}")
                ga4_data = await self.ga4_agent.process_query(ga4_subquery, property_id)
            elif decomposition.get("needs_ga4") and not property_id:
                return "This question requires analytics data, but no GA4 property ID was provided."
            
            # Step 2: Execute SEO query if needed
            if decomposition.get("needs_seo"):
                seo_subquery = decomposition.get("seo_query", query)
                
                # If we have GA4 data, incorporate it into SEO query
                if ga4_data:
                    seo_subquery = f"{seo_subquery}\n\nContext from analytics: {ga4_data}"
                
                logger.info(f"Executing SEO subquery: {seo_subquery}")
                seo_data = await self.seo_agent.process_query(seo_subquery)
            
            # Step 3: Synthesize combined response
            return self._synthesize_multi_agent_response(query, ga4_data, seo_data)
            
        except Exception as e:
            logger.error(f"Multi-agent query error: {e}")
            return f"I encountered an error processing your multi-domain query: {str(e)}"
    
    def _decompose_query(self, query: str) -> dict:
        """Use LLM to decompose a multi-agent query into sub-queries."""
        system_prompt = """You are an expert at breaking down complex questions about web analytics and SEO.

Given a question that might need data from both Google Analytics (GA4) and SEO audits (Screaming Frog), decompose it into sub-queries.

Output a JSON object with:
- needs_ga4: boolean - does this need Google Analytics data?
- needs_seo: boolean - does this need SEO audit data?
- ga4_query: string - the specific question for Google Analytics (if needed)
- seo_query: string - the specific question for SEO data (if needed)
- fusion_strategy: string - how to combine the results ("sequential", "merge_by_url", "independent")

Example:
Question: "What are the top 10 pages by views and their title tags?"
Output:
{
  "needs_ga4": true,
  "needs_seo": true,
  "ga4_query": "What are the top 10 pages by page views?",
  "seo_query": "What are the title tags for the top viewed pages?",
  "fusion_strategy": "merge_by_url"
}

Output ONLY valid JSON."""

        prompt = f"Decompose this question: {query}"
        
        try:
            return self.llm.generate_json(prompt, system_prompt)
        except Exception as e:
            logger.warning(f"Failed to decompose query: {e}")
            return {
                "needs_ga4": True,
                "needs_seo": True,
                "ga4_query": query,
                "seo_query": query,
                "fusion_strategy": "independent",
            }
    
    def _synthesize_multi_agent_response(
        self,
        original_query: str,
        ga4_data: Optional[str],
        seo_data: Optional[str],
    ) -> str:
        """Synthesize a combined response from multiple agent outputs."""
        system_prompt = """You are an expert at combining insights from web analytics and SEO data.

Given the original question and data from both Google Analytics and SEO audits, provide a unified, comprehensive answer.

Guidelines:
- Combine insights from both data sources coherently
- Highlight correlations between analytics and SEO data
- Provide actionable recommendations
- If the user asked for JSON, return valid JSON
- Be concise but thorough"""

        context_parts = []
        if ga4_data:
            context_parts.append(f"Google Analytics Data:\n{ga4_data}")
        if seo_data:
            context_parts.append(f"SEO Audit Data:\n{seo_data}")
        
        if not context_parts:
            return "I couldn't retrieve data from either source to answer your question."
        
        context = "\n\n".join(context_parts)
        
        prompt = f"""Original question: {original_query}

{context}

Provide a unified answer that combines insights from all available data sources."""

        return self.llm.generate_text(prompt, system_prompt)


# Singleton instance
_orchestrator: Optional[Orchestrator] = None


def get_orchestrator() -> Orchestrator:
    """Get singleton orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator
