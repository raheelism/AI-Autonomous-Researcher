from langgraph.graph import StateGraph, END
from backend.state import ResearchState
from backend.agents import (
    generate_outline_1, generate_outline_2, generate_outline_3, generate_outline_4,
    aggregate_outlines, perform_research_search, scrape_and_index,
    write_sections_parallel, compile_final_report
)

def build_research_graph():
    graph = StateGraph(ResearchState)
    
    # Add Nodes
    graph.add_node("outline_1", generate_outline_1)
    graph.add_node("outline_2", generate_outline_2)
    graph.add_node("outline_3", generate_outline_3)
    graph.add_node("outline_4", generate_outline_4)
    
    graph.add_node("aggregate", aggregate_outlines)
    graph.add_node("search", perform_research_search)
    graph.add_node("scrape", scrape_and_index)
    graph.add_node("write", write_sections_parallel)
    graph.add_node("compile", compile_final_report)
    
    # Build Edges
    # Start -> Parallel Outlines
    # Dummy start node for fan-out
    def start_node(state):
        return {}
        
    graph.add_node("start", start_node)
    graph.set_entry_point("start")
    
    graph.add_edge("start", "outline_1")
    graph.add_edge("start", "outline_2")
    graph.add_edge("start", "outline_3")
    graph.add_edge("start", "outline_4")
    
    # All outlines -> Aggregate
    graph.add_edge("outline_1", "aggregate")
    graph.add_edge("outline_2", "aggregate")
    graph.add_edge("outline_3", "aggregate")
    graph.add_edge("outline_4", "aggregate")
    
    # Aggregate -> Search
    graph.add_edge("aggregate", "search")
    
    # Search -> Scrape
    graph.add_edge("search", "scrape")
    
    # Scrape -> Write
    graph.add_edge("scrape", "write")
    
    # Write -> Compile
    graph.add_edge("write", "compile")
    
    # Compile -> End
    graph.add_edge("compile", END)
    
    return graph.compile()
