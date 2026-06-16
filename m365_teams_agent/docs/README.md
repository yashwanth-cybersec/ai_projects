# M365 Teams Agent

A webhook-based Teams integration service built with Python and FastAPI, designed to process bot interactions using the **M365 Agent Toolkit** and render dynamic **Adaptive Cards**.

The project simulates standard Azure Functions serverless endpoints processing JSON activity payloads, calling Microsoft Graph APIs to fetch calendar metrics, and preserving conversation turns inside Cosmos DB NoSQL partitions.

## Key Features

- **Serverless Webhook Handling**: Built with FastAPI to mirror Azure Functions triggers, accepting activity requests from Teams client endpoints.
- **Microsoft Graph API Client**: Integrated OAuth 2.0 client credentials flow, reading calendar event schedules and scheduling proactive updates.
- **Interactive Adaptive Cards**: Programmatic generation of interactive Adaptive Cards JSON schemas complete with text blocks, fact sets, and call-to-actions.
- **Cosmos DB State Storage**: Horizontally scalable NoSQL storage connection simulating session memory and historical conversation history tracking.
- **Zero-Config Local Demoing**: Toggles to mock helper components (in-memory db client & simulated MS Graph client) automatically if connection parameters are missing.

---

## Installation & Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run Webhook Service**:
   ```bash
   python main.py
   ```
   By default, the server spins up at `http://127.0.0.1:8080`. 

3. **Configure Environment Secret Keys (Optional)**:
   For live Azure Functions deployment and active Graph/Cosmos DB sync, export these values:
   ```bash
   export AZURE_CLIENT_ID="your-app-id"
   export AZURE_CLIENT_SECRET="your-app-secret"
   export AZURE_TENANT_ID="your-tenant-id"
   export COSMOS_DB_ENDPOINT="https://your-cosmos-db.documents.azure.com:443/"
   export COSMOS_DB_KEY="your-primary-key"
   export TEAMS_MOCK_MODE="False"
   ```

---

## Running Verification Tests

To verify webhook payloads, Graph authentication token retrieval, conversation states, and Adaptive Card formatting:
```bash
python -m unittest test_teams_agent.py
```
