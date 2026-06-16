# FastAPI + AutoGen Agent API

A production-ready FastAPI backend designed to expose an autonomous AutoGen multi-agent team via synchronous RESTful API endpoints and real-time streaming WebSocket endpoints. 

This project demonstrates how to bridge stateful, long-running agentic conversations with stateless web routing protocols.

## Core Features

- **FastAPI Framework**: Low-latency web server exposing Swagger UI documentation and route validation.
- **AutoGen Orchestration**: A multi-agent team comprised of a **Planner Agent** (decomposing user request) and an **Executor Agent** (performing scheduled subtasks).
- **Hybrid Real-Time Streaming**: Supports streaming agent conversations word-by-word/line-by-line over WebSocket connections (`/ws/chat`) or polling/aggregation via RESTful requests (`/api/v1/task`).
- **Resilient Fallback (Mock Mode)**: Automatically scales back to simulated agents if no Azure OpenAI credentials are set, facilitating zero-cost local testing and robust CI/CD executions.
- **Enterprise-ready Authentication**: Built-in configs to hook up with Azure Active Directory (AD) tokens, Key Vault secret rotations, and client credentials flow.

---

## Installation & Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Backend Server**:
   ```bash
   python main.py
   ```
   By default, the server spins up at `http://127.0.0.1:8000`. 
   Navigate to `http://127.0.0.1:8000/docs` to access the auto-generated Swagger UI.

3. **Provide Azure OpenAI Keys (Optional)**:
   To run in production mode with real models, export the following environment variables:
   ```bash
   export AZURE_OPENAI_API_KEY="your-key"
   export AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
   export AZURE_OPENAI_API_VERSION="2024-02-15-preview"
   export AZURE_OPENAI_MODEL="gpt-4o"
   ```

---

## Running Verification Tests

To verify code syntax, API endpoints, mock triggers, and WebSocket handshake streams:
```bash
python -m unittest test_agent_api.py
```
