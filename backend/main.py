from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4
import asyncio
from backend.graph import build_research_graph
from backend.state import ResearchState

app = FastAPI(title="AI Autonomous Researcher")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for results (use DB in production)
results_store = {}

class ResearchRequest(BaseModel):
    topic: str
    depth: Optional[str] = "professional"

class ResearchResponse(BaseModel):
    run_id: str

@app.post("/research/start", response_model=ResearchResponse)
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    run_id = str(uuid4())
    results_store[run_id] = {
        "status": "starting", 
        "topic": request.topic, 
        "final_report": None,
        "logs": []
    }
    
    background_tasks.add_task(run_pipeline, request.topic, run_id)
    return {"run_id": run_id}

@app.get("/research/{run_id}")
async def get_research_status(run_id: str):
    return results_store.get(run_id, {"status": "not_found"})

async def run_pipeline(topic: str, run_id: str):
    print(f"Starting pipeline for {run_id}")
    graph = build_research_graph()
    
    initial_state = {
        "topic": topic,
        "run_id": run_id,
        "outlines": [],
        "aggregated_outline": {},
        "keywords": [],
        "search_results": [],
        "scraped_content": [],
        "sections": {},
        "final_report": "",
        "status": "running"
    }
    
    try:
        results_store[run_id]["status"] = "generating_outlines"
        
        async for event in graph.astream(initial_state):
            for key, value in event.items():
                print(f"Node {key} completed.")
                if key == "aggregate":
                    results_store[run_id]["status"] = "searching"
                elif key == "search":
                    results_store[run_id]["status"] = "scraping"
                elif key == "scrape":
                    results_store[run_id]["status"] = "writing"
                elif key == "write":
                    results_store[run_id]["status"] = "compiling"
                elif key == "compile":
                    results_store[run_id]["final_report"] = value.get("final_report")
                    results_store[run_id]["status"] = "completed"
                    
    except Exception as e:
        print(f"Pipeline failed: {e}")
        results_store[run_id]["status"] = "failed"
        results_store[run_id]["error"] = str(e)
