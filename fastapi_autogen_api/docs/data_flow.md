# Data Flow & Schema Spec — FastAPI + AutoGen Agent API

This document details the request/response payloads, state transitions, and network communication frames between the client and the FastAPI backend.

---

## 1. REST API Payloads

### POST `/api/v1/task`

#### Request JSON Schema
```json
{
  "type": "object",
  "properties": {
    "prompt": {
      "type": "string",
      "description": "The task prompt or command delegated to the Multi-Agent team."
    }
  },
  "required": ["prompt"]
}
```

#### Response JSON Schema
```json
{
  "type": "object",
  "properties": {
    "status": {
      "type": "string",
      "enum": ["completed", "failed"]
    },
    "prompt": {
      "type": "string"
    },
    "result": {
      "type": "string",
      "description": "The accumulated transcript of the multi-agent planning and execution stages."
    },
    "mock_mode": {
      "type": "boolean"
    }
  },
  "required": ["status", "prompt", "result", "mock_mode"]
}
```

---

## 2. WebSocket Communication Stream

All exchanges through `/ws/chat` utilize raw string frames containing either system commands or agent-demarcated messages.

### Data Flow Lifecycle

```
Client                             FastAPI /ws/chat                       Orchestrator
  |                                       |                                    |
  |-------- WebSocket Connection -------->|                                    |
  |<------- Handshake Accepted -----------|                                    |
  |                                       |                                    |
  |--- "Design a service pipeline" ------>|                                    |
  |                                       |---- Run execute_task_stream() ---->|
  |<-- "[System]: Commencing task..." ----|                                    |
  |<-- "[Planner]: Analyzing task..." ----|                                    |
  |<-- "[Executor]: Step 1 complete..." --|                                    |
  |<-- "[System]: Task run complete" -----|                                    |
```

- **Client Input Frame**: Contains the plain text task description query.
- **Server Output Chunks**: Plain text strings prefixed with the speaking agent `[Planner]`, `[Executor]`, or `[System]` to indicate current state transitions.
