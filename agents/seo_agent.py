"""
SEO Agent - Tier 2
Analyzes SEO data from Screaming Frog exports via Google Sheets.
Translates Natural Language -> Pandas Query -> Data -> Natural Language Response
"""
import logging
import json
import io
from typing import Optional, Any
import pandas as pd
import httpx
from llm_client import get_llm_client
from config import get_settings

logger = logging.getLogger(__name__)


class SEOAgent:
    """Agent for analyzing SEO audit data from Screaming Frog exports."""
    
    def __init__(self):
        self.llm = get_llm_client()
        self.settings = get_settings()
        self._df: Optional[pd.DataFrame] = None
        self._df_loaded = False
    
    @property
    def df(self) -> pd.DataFrame:
        """Lazy load the SEO data from Google Sheets."""
        if not self._df_loaded:
            self._load_data()
        return self._df
    
    def _load_data(self) -> None:
        """Load SEO data from Google Sheets CSV export."""
        try:
            url = self.settings.seo_spreadsheet_url
            logger.info(f"Loading SEO data from: {url}")
            
            response = httpx.get(url, follow_redirects=True, timeout=30.0)
            response.raise_for_status()
            
            # Parse CSV into DataFrame
            self._df = pd.read_csv(io.StringIO(response.text))
            self._df_loaded = True
            
            logger.info(f"Loaded SEO data: {len(self._df)} rows, {len(self._df.columns)} columns")
            logger.info(f"Columns: {list(self._df.columns)}")
            
        except Exception as e:
            logger.error(f"Failed to load SEO data: {e}")
            self._df = pd.DataFrame()
            self._df_loaded = True
    
    def reload_data(self) -> None:
        """Force reload of SEO data."""
        self._df_loaded = False
        self._load_data()
    
    async def process_query(self, query: str) -> str:
        """
        Process a natural language query about SEO data.
        
        Args:
            query: Natural language question about SEO.
            
        Returns:
            Natural language answer.
        """
        try:
            # Ensure data is loaded
            df = self.df
            
            if df.empty:
                return "No SEO data available. The data source may be unavailable or empty."
            
            # Step 1: Generate pandas query code from natural language
            pandas_code = self._generate_pandas_code(query, df)
            logger.info(f"Generated pandas code:\n{pandas_code}")
            
            # Step 2: Execute the pandas query safely
            result = self._execute_pandas_query(pandas_code, df)
            logger.info(f"Query result type: {type(result)}, shape: {result.shape if hasattr(result, 'shape') else 'N/A'}")
            
            # Step 3: Synthesize the response
            answer = self._synthesize_response(query, result, pandas_code)
            return answer
            
        except Exception as e:
            logger.error(f"SEO Agent error: {e}")
            return f"I encountered an error while processing your SEO query: {str(e)}"
    
    def _generate_pandas_code(self, query: str, df: pd.DataFrame) -> str:
        """Use LLM to generate pandas code from natural language."""
        # Get DataFrame info for context
        columns_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            sample = df[col].dropna().head(3).tolist()
            columns_info.append(f"  - {col} ({dtype}): sample values {sample}")
        
        columns_str = "\n".join(columns_info)
        
        system_prompt = """You are an expert Python developer specializing in pandas data analysis.

Given a user question about SEO data and the DataFrame schema, generate Python pandas code to answer the question.

Rules:
1. The DataFrame is already loaded as 'df'
2. Output ONLY the pandas code, no explanations or markdown
3. The final result should be stored in a variable called 'result'
4. 'result' should be a DataFrame, Series, or scalar value
5. Handle potential NaN values gracefully
6. Use case-insensitive string matching when filtering text columns
7. For counting/grouping, use .value_counts() or .groupby()
8. Limit results to 50 rows maximum to avoid overwhelming output

Common SEO column patterns:
- URL columns often named: "Address", "URL", "url"
- Status codes: "Status Code"
- Title tags: "Title 1", "Title", "Page Title"
- Meta descriptions: "Meta Description 1", "Meta Description"
- Indexability: "Indexability", "Indexability Status"
- Protocol: Check if URL starts with "https://" or look for specific columns

Examples:
- "Which pages are 404?" -> result = df[df['Status Code'] == 404]
- "Group by indexability" -> result = df['Indexability'].value_counts()
- "Pages without HTTPS" -> result = df[~df['Address'].str.startswith('https://', na=False)]"""

        prompt = f"""DataFrame schema ({len(df)} rows):
{columns_str}

User question: {query}

Generate pandas code to answer this question. Output ONLY the code, ending with result = ..."""

        response = self.llm.generate_text(prompt, system_prompt)
        
        # Clean up the response - extract just the code
        code = response.strip()
        if code.startswith("```python"):
            code = code[9:]
        elif code.startswith("```"):
            code = code[3:]
        if code.endswith("```"):
            code = code[:-3]
        
        return code.strip()
    
    def _execute_pandas_query(self, code: str, df: pd.DataFrame) -> Any:
        """Safely execute the pandas query code."""
        # Create a restricted execution environment
        allowed_builtins = {
            'len': len,
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict,
            'tuple': tuple,
            'set': set,
            'range': range,
            'enumerate': enumerate,
            'zip': zip,
            'map': map,
            'filter': filter,
            'sorted': sorted,
            'sum': sum,
            'min': min,
            'max': max,
            'abs': abs,
            'round': round,
            'True': True,
            'False': False,
            'None': None,
        }
        
        local_vars = {
            'df': df.copy(),
            'pd': pd,
            'result': None,
        }
        
        try:
            exec(code, {"__builtins__": allowed_builtins}, local_vars)
            result = local_vars.get('result')
            
            if result is None:
                # Fallback: Check if 'df' was modified in place
                modified_df = local_vars.get('df')
                if modified_df is not None and not modified_df.equals(df):
                    result = modified_df
                else:
                    # Return original df if no result was assigned
                    result = df
            
            # Limit result size
            if isinstance(result, pd.DataFrame) and len(result) > 50:
                result = result.head(50)
            elif isinstance(result, pd.Series) and len(result) > 50:
                result = result.head(50)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to execute pandas code: {e}\nCode:\n{code}")
            raise ValueError(f"Failed to execute the data query: {str(e)}")
    
    def _synthesize_response(self, query: str, result: Any, code: str) -> str:
        """Use LLM to convert pandas result to natural language response."""
        # Convert result to string representation
        if isinstance(result, pd.DataFrame):
            row_count = len(result)
            if result.empty:
                result_str = "Empty DataFrame (no rows match the criteria)"
            else:
                result_str = result.to_string(max_rows=50)
        elif isinstance(result, pd.Series):
            result_str = result.to_string()
            row_count = len(result)
        else:
            result_str = str(result)
            row_count = 1
        
        system_prompt = """You are an SEO expert providing analysis. Given raw data results from a Screaming Frog SEO audit and the original user question, provide a clear, concise, and actionable answer.

Guidelines:
- Directly answer the user's question
- Include specific data from the results
- Provide SEO insights and recommendations where relevant
- If the user asked for JSON output, return valid JSON
- Format the response for clarity
- If data is empty, explain what that means in SEO context"""

        prompt = f"""Original question: {query}

Pandas code executed:
{code}

Data result ({row_count} items):
{result_str}

Provide a natural language answer to the user's question based on this data. Include SEO insights if relevant."""

        return self.llm.generate_text(prompt, system_prompt)
    
    def get_schema_summary(self) -> dict:
        """Get a summary of the SEO data schema."""
        df = self.df
        return {
            "row_count": len(df),
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        }


# Singleton instance
_seo_agent: Optional[SEOAgent] = None


def get_seo_agent() -> SEOAgent:
    """Get singleton SEO agent instance."""
    global _seo_agent
    if _seo_agent is None:
        _seo_agent = SEOAgent()
    return _seo_agent
