# AI Autonomous Researcher

The AI Autonomous Researcher is a multi-agent research pipeline that takes a user topic and produces a structured, well-referenced research report using a swarm of AI agents.

## Architecture

```
User Query → 4 Parallel Outline Agents → Aggregator → Web Search → Scrape/Index → Section Writers → Final Compiler
```

- **LangGraph** orchestrates the pipeline with fan-out (4 parallel outlines) and fan-in patterns
- **Multi-model strategy** with automatic fallback to `llama-3.3-70b-versatile`
- **Per-run vector storage** using ChromaDB namespaced by `run_id`
- **FastAPI** backend with **Next.js** frontend

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- [Groq API Key](https://console.groq.com/)

### Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/raheelism/AI-Autonomous-Researcher.git
   cd AI-Autonomous-Researcher
   ```

2. Create `.env` in the repo root:
   ```
   GROQ_API_KEY=your_key_here
   ```

3. Start the backend:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn backend.main:app --reload --port 8000
   ```

4. Start the frontend (new terminal):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

5. Open [http://localhost:3000](http://localhost:3000) and enter a research topic.

## Project Structure

| Path | Purpose |
|------|---------|
| `backend/graph.py` | LangGraph workflow definition |
| `backend/agents.py` | Node functions (outline, aggregation, writing) |
| `backend/state.py` | `ResearchState` TypedDict with merge operators |
| `backend/tools.py` | Web search, scraping, vector ops |
| `backend/config.py` | Model assignments and API keys |
| `frontend/app/page.tsx` | Search input UI |
| `frontend/app/research/[id]/page.tsx` | Research progress & results |

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/research/start` | Start pipeline, returns `{run_id}` |
| GET | `/research/{run_id}` | Poll status and get `final_report` |

**Status flow:** `starting` → `generating_outlines` → `searching` → `scraping` → `writing` → `compiling` → `completed`

## Testing

```bash
cd backend
python -m pytest tests/
```

## Configuration

Edit `backend/config.py` to customize:
- LLM models for each pipeline stage
- ChromaDB storage path
- Embedding model

## License

See [LICENSE](LICENSE) for details.
