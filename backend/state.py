import operator
from typing import Annotated, List, Dict, Any, TypedDict

class ResearchState(TypedDict):
    topic: str
    run_id: str
    outlines: Annotated[List[Dict[str, Any]], operator.add] # Append outlines
    aggregated_outline: Dict[str, Any] # {final_outline: [], keywords: []}
    keywords: List[str]
    search_results: List[Dict[str, Any]] # List of {url, title, snippet}
    scraped_content: List[Dict[str, Any]] # List of {url, content, title}
    sections: Annotated[Dict[str, str], operator.ior] # Map of section_title -> content.
    final_report: str
    status: str
