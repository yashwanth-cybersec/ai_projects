# Architecture Design Doc — FastAPI + AutoGen Agent API

This document details the architecture design decisions for wrapping AutoGen multi-agent workflows into standard web services.

## Architecture Diagram

The system exposes REST and WebSocket handlers that route requests through a task stream controller to AutoGen's conversational interface:

```mermaid
graph TD
    Client[Client Browser / API Client] -->|HTTP POST Request| REST[FastAPI REST Controller]
    Client -->|WebSocket Handshake| WS[FastAPI WebSocket Router]
    
    REST -->|Executes Sync/Await Task| Manager[Multi-Agent Orchestrator]
    WS -->|Streams Input Frames| Manager
    
    subgraph AutoGen Multi-Agent Team
        Manager -->|Decomposes Task| Planner[Planner Agent]
        Planner -->|Returns Plan Steps| Executor[Executor Agent]
        Executor -->|Performs Actions / Validates| Planner
    end
    
    Manager -->|Aggregated Output| REST
    Manager -->|Real-Time Text Stream Chunks| WS
```

---

## Technical Specifications

### 1. Web Framework (FastAPI)
FastAPI provides asynchronous handling of network requests, which is essential for managing the long-running, blocking nature of LLM conversations. The ASGI server runs Uvicorn.

### 2. GroupChat Orchestration
- **Planner Agent**: A specialized assistant system prompt instructing the model to break high-level tasks into discrete execution phases.
- **Executor Agent**: Interprets the steps, executing mock system processes or calling registered tools, reporting state transitions.
- **User Proxy Agent**: Functions as the programmatic supervisor of the team, injecting system messages and triggering steps without requiring manual command-line prompts (`human_input_mode="NEVER"`).

### 3. Asynchronous Streaming & Queue Management
Agent conversations are normally synchronous blocking functions (e.g. `initiate_chat`). 
- **In Mock Mode**: We use asyncio generators (`async for ... yield`) to step through fake execution logs.
- **In Real Mode**: We run `initiate_chat` in an external thread pool executor (`loop.run_in_executor`) to avoid blocking FastAPI's async main thread, capturing print statement queues or customized client callback handlers to yield chunks dynamically to the WebSocket router.

### 4. Resiliency & Mock Injection
To maintain pipeline reliability and facilitate offline testing, the system checks for `AZURE_OPENAI_API_KEY`. If empty, the orchestrator replaces live agents with `SimulatedAgent` modules, reproducing the correct payload stream formats without making external network calls.
