# Interview Q&A Preparation — FastAPI + AutoGen Agent API

This guide provides answers to common architectural and engineering questions about the FastAPI + AutoGen project, tailored for backend developer and AI agent orchestration interviews.

---

### Q1: Why did you design the agent interaction with WebSockets instead of standard REST long-polling?
**Answer**:
Autonomous multi-agent tasks are inherently high-latency and unpredictable. An execution team might involve multiple LLM queries, tool invocations, and plan updates, taking anywhere from 5 seconds to over a minute.
- **REST Long-Polling / Polling**: Generates excessive network overhead, runs the risk of connection timeouts at proxy layers (e.g. Nginx, Cloudflare), and fails to capture incremental updates.
- **WebSocket Streaming**: Maintains a single persistent TCP connection. It allows us to stream the agentic internal monologue (`thought` tokens) and execution logs in real-time, providing immediate visual feedback to the user and avoiding request timeouts.

---

### Q2: How does AutoGen manage conversation history and context limits in multi-agent group chats?
**Answer**:
AutoGen maintains conversation state inside a historical message registry within each agent and the `GroupChat` orchestrator.
1. **State Persistence**: On each turn, messages are appended to a shared list representing the chat log.
2. **Context Window Limitations**: As conversation logs grow, the orchestrator might exceed model context limits (e.g. 128k for GPT-4o). In production, we mitigate this by implementing customized filter layers, summarizing historical context windows, or registering a custom `reply_func` that dynamically truncates messages before they are forwarded to the model backend.

---

### Q3: How do you secure Azure OpenAI endpoint credentials and protect against prompt injection in your API?
**Answer**:
1. **Secret Management**: We never hardcode credentials. All connection parameters (`AZURE_OPENAI_API_KEY`, endpoints) are pulled from environment variables, which in Azure App Service are referenced directly from **Azure Key Vault** using managed identities.
2. **Token Authentication**: We secure API endpoints using JWT auth tokens.
3. **Input Sanitization**: Incoming client prompts are validated against Pydantic schemas. Before forwarding queries to the AutoGen agents, the input is passed through validation middleware to detect prompt injection keywords (e.g., "ignore previous instructions") and system metric overrides.

---

### Q4: Explain the benefit of separating your agent logic into a "Planner" and an "Executor" instead of a single agent.
**Answer**:
Separating concerns prevents context confusion and optimizes LLM reasoning capacity:
- **Planner Agent**: Holds a specialized system prompt focused exclusively on decomposing large queries, setting criteria, and listing checkpoints. It does not run commands or tools.
- **Executor Agent**: Focuses purely on task execution, file writes, or API queries following the planner's checklist. 
This decoupling yields cleaner outputs, makes it significantly easier to register specialized tool access exclusively for the executor agent, and prevents the "hallucination loop" where a single agent makes assumptions, executes them, and marks its own incorrect work as correct.
