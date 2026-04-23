# Autonomous Multi-Agent AI System

> Production-grade multi-agent AI system where specialised agents collaborate to solve complex tasks autonomously.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [System Design](#system-design)
3. [Agent Design](#agent-design)
4. [Project Structure](#project-structure)
5. [Task Breakdown & Phases](#task-breakdown--phases)
6. [API Reference](#api-reference)
7. [Quick Start](#quick-start)
8. [Advanced Features](#advanced-features)
9. [Evaluation & Testing](#evaluation--testing)
10. [Deployment](#deployment)

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                        USER / CLIENT                             │
│                  POST /query  { "query": "..." }                 │
└─────────────────────────────┬────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                     FastAPI  (API Layer)                          │
│   routes.py  ─  dependencies.py  ─  app.py                      │
└─────────────────────────────┬────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR  (engine.py)                      │
│                                                                  │
│   ┌─────────┐    ┌───────────┐    ┌──────────┐    ┌──────────┐  │
│   │ PLANNER │───▶│ RETRIEVER │───▶│ EXECUTOR │───▶│VALIDATOR │  │
│   │  Agent  │    │   Agent   │    │  Agent   │    │  Agent   │  │
│   └─────────┘    └───────────┘    └──────────┘    └──────────┘  │
│        │                                               │         │
│        │              ┌──────────────┐                 │         │
│        └──────────────│ FEEDBACK LOOP│◀────────────────┘         │
│                       └──────────────┘                           │
│                              │                                   │
│                       ┌──────┴──────┐                            │
│                       │ SYNTHESISER │                             │
│                       └─────────────┘                            │
└────────┬─────────────────┬──────────────────┬────────────────────┘
         │                 │                  │
    ┌────▼────┐     ┌──────▼──────┐    ┌──────▼──────┐
    │ Memory  │     │ Vector DB   │    │   Tools     │
    │ Module  │     │ (FAISS)     │    │ (Web,APIs)  │
    └────┬────┘     └─────────────┘    └─────────────┘
         │
    ┌────▼──────────┐
    │  PostgreSQL   │
    │  (Long-term)  │
    └───────────────┘
```

### Execution Flow (Sequence)

```
User ──▶ API ──▶ Orchestrator
                    │
                    ├── 1. Planner.run(query)
                    │       └── Returns ExecutionPlan (sub-tasks)
                    │
                    ├── 2. For each sub-task (topological order):
                    │       │
                    │       ├── If retriever task:
                    │       │       Retriever.run() → RetrievalResults
                    │       │
                    │       ├── If executor task:
                    │       │       Executor.run(context) → ExecutionResult
                    │       │
                    │       ├── Validator.run(output)
                    │       │       ├── PASS → next task
                    │       │       └── FAIL + should_retry
                    │       │               └── Re-execute with feedback
                    │       │                   (up to N iterations)
                    │       │
                    │       └── Store in completed map
                    │
                    ├── 3. Synthesiser(all results) → final answer
                    │
                    └── 4. Return QueryResponse
```

---

## System Design

### High-Level Design

| Component | Responsibility | Technology |
|---|---|---|
| **API Layer** | HTTP interface, request validation, session management | FastAPI, Pydantic |
| **Orchestrator** | Agent coordination, task graph execution, feedback loops | Custom Python |
| **Planner Agent** | Query decomposition into sub-task DAG | GPT-4o + JSON mode |
| **Retriever Agent** | Knowledge retrieval from vector DB + external APIs | FAISS, OpenAI Embeddings |
| **Executor Agent** | Task execution (reasoning, computation, API calls) | GPT-4o + Tool system |
| **Validator Agent** | Quality assurance, hallucination detection | GPT-4o + JSON mode |
| **Memory Module** | Short-term (in-process) + long-term (DB) context | Python dict + PostgreSQL |
| **Vector Store** | Semantic similarity search for RAG | FAISS (local) / Pinecone |
| **Database** | Persistent storage for sessions, tasks, memories | PostgreSQL / SQLite |

### Agent Communication

Agents communicate through a **shared-state message-passing** model:

1. **WorkflowState** – A Pydantic model passed through the orchestrator that accumulates results from each agent.
2. **MemoryModule** – Agents write to and read from shared short-term memory scoped by session.
3. **Dependency context** – The orchestrator gathers outputs from completed tasks and passes them as context to dependent tasks.

### Failure Handling

| Failure Type | Strategy |
|---|---|
| LLM API error | Exponential backoff retry (3 attempts) via `tenacity` |
| JSON parse error | Fallback to raw text, log warning |
| Task execution failure | Mark task as `FAILED`, record error, continue pipeline |
| Validation failure | Feedback loop: re-execute with validator suggestions (up to 3 iterations) |
| Full pipeline error | Catch at orchestrator level, return error response |

---

## Agent Design

### 1. Planner Agent

| Property | Detail |
|---|---|
| **Role** | Decomposes user queries into structured task graphs |
| **Input** | `{ query, session_id, context }` |
| **Output** | `{ plan: ExecutionPlan }` with ordered `SubTask[]` |
| **LLM Mode** | JSON mode (structured output) |
| **Failure** | Returns minimal single-task plan as fallback |

### 2. Retriever Agent

| Property | Detail |
|---|---|
| **Role** | Fetches relevant knowledge from vector DB + APIs |
| **Input** | `{ task_description, session_id, queries? }` |
| **Output** | `{ retrieval_results: RetrievalResult[] }` |
| **Sources** | FAISS vector store, web search, external APIs |
| **Failure** | Falls back to LLM synthesis if no documents found |

### 3. Executor Agent

| Property | Detail |
|---|---|
| **Role** | Performs computations, reasoning, API calls |
| **Input** | `{ sub_task_id, task_description, context, tool?, tool_args? }` |
| **Output** | `{ execution_result: ExecutionResult }` |
| **Tools** | Calculator, API caller, web search, custom tools |
| **Failure** | Returns `success=false` with error details |

### 4. Validator Agent

| Property | Detail |
|---|---|
| **Role** | Quality assurance for executor outputs |
| **Input** | `{ sub_task_id, task_description, execution_output }` |
| **Output** | `{ validation_result: ValidationResult }` |
| **Criteria** | Correctness, completeness, consistency, quality |
| **Feedback** | Sets `should_retry=true` with `issues[]` and `suggestions[]` |

---




## API Reference

### `POST /query`

Submit a query for autonomous multi-agent execution.

**Request:**
```json
{
  "query": "Suggest the best laptop under ₹80,000 with performance analysis",
  "context": {},
  "session_id": null
}
```

**Response:**
```json
{
  "session_id": "abc123",
  "query": "Suggest the best laptop...",
  "answer": "Based on comprehensive analysis...",
  "plan": {
    "objective": "...",
    "sub_tasks": [...]
  },
  "execution_results": [...],
  "validation_results": [...],
  "total_duration_ms": 5420.3,
  "metadata": {}
}
```

### `GET /health`

```json
{ "status": "healthy", "version": "1.0.0", "timestamp": "..." }
```

### `GET /sessions/{session_id}`

Returns stored session data including query, answer, and timing.

### `GET /memory/{session_id}?last_n=20`

Returns short-term and long-term memory entries for a session.

---

## Quick Start

### Local Development

```bash
# 1. Clone & navigate
cd "Multi AI Agent"

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # Linux/Mac

# 3. Install dependencies
pip install -e ".[dev]"

# 4. Configure environment
copy .env.example .env
# Edit .env with your OPENAI_API_KEY

# 5. Run the server
uvicorn src.api.app:app --reload --port 8000

# 6. Test it
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the top 3 programming languages in 2025?"}'
```

### Docker

```bash
# Build & run everything
docker-compose up --build

# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### Run Tests

```bash
pytest tests/ -v --tb=short
pytest tests/unit/ -v          # Unit tests only
pytest tests/integration/ -v   # Integration tests only
```

---

## Advanced Features

### 1. Memory System

**Short-term memory** (per-session, in-process):
- Automatically populated as agents execute
- Used to provide context within a single workflow
- Eviction policy: keeps last N entries per session

**Long-term memory** (persisted to DB):
- Written at end of session via `persist_session()`
- Can be recalled for future sessions
- Enables personalisation and knowledge accumulation

### 2. Tool-Augmented Execution

Register custom tools for the Executor and Retriever:

```python
from src.orchestrator import Orchestrator

async def my_custom_api(**kwargs):
    # Call your API
    return {"data": "result"}

orchestrator = Orchestrator(
    tools={
        "my_api": my_custom_api,
        "calculator": calculator_tool,
    }
)
```

### 3. Feedback Loop

The Validator evaluates every execution output on 4 criteria:
- **Correctness** – factual accuracy
- **Completeness** – coverage of task requirements
- **Consistency** – no contradictions or hallucinations
- **Quality** – structure and usefulness

If `should_retry=True`, the orchestrator feeds the validator's `issues` and `suggestions` back into the Executor as additional context, creating an iterative improvement loop (up to `FEEDBACK_LOOP_MAX_ITERATIONS`).

### 4. RAG Pipeline

```
User Query
    │
    ▼
Retriever Agent
    ├── LLM generates optimal search queries
    ├── FAISS vector store (semantic search)
    ├── External tools (web search, APIs)
    ├── De-duplicate & rank results
    └── Return top-K RetrievalResults
          │
          ▼
    Executor Agent (uses retrieved context)
```

---

## Evaluation & Testing

### Metrics

| Metric | Description | Target |
|---|---|---|
| **Task Success Rate** | % of sub-tasks passing validation | > 85% |
| **Response Quality** | Average validation score (0-1) | > 0.8 |
| **Latency** | End-to-end response time | < 30s |
| **Retry Rate** | % of tasks needing retry | < 20% |

### Testing Strategy

| Level | What | How |
|---|---|---|
| **Unit** | Schemas, Memory, individual Agents, Tools | `pytest` with mocked LLM |
| **Integration** | Full pipeline, API endpoints | `pytest` with mocked LLM + real DB |
| **E2E** | Real LLM calls, real vector store | Manual / CI with API key |


---

## Deployment

### Docker (Recommended)

```bash
docker-compose up --build -d
```

This starts:
- **API** on port 8000
- **PostgreSQL** on port 5432
- **Redis** on port 6379

### AWS Deployment

1. **ECR** – Push Docker image to Amazon ECR
2. **ECS Fargate** – Deploy as a serverless container
3. **RDS** – Use managed PostgreSQL
4. **ElastiCache** – Use managed Redis
5. **ALB** – Application Load Balancer for HTTPS

```bash
# Build & push to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin <account>.dkr.ecr.<region>.amazonaws.com
docker build -t multi-agent-ai .
docker tag multi-agent-ai:latest <account>.dkr.ecr.<region>.amazonaws.com/multi-agent-ai:latest
docker push <account>.dkr.ecr.<region>.amazonaws.com/multi-agent-ai:latest
```

### Scaling Considerations

| Concern | Solution |
|---|---|
| **Concurrent requests** | Uvicorn workers (`API_WORKERS=4`) + horizontal pod scaling |
| **LLM rate limits** | Request queuing + exponential backoff (built-in via `tenacity`) |
| **Memory isolation** | Redis-backed shared memory for multi-instance deployments |
| **Vector DB scale** | Migrate from FAISS (local) to Pinecone (managed, distributed) |
| **Database** | Connection pooling via SQLAlchemy, read replicas for queries |

---

## License

MIT
