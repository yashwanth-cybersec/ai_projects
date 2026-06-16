# Architecture Design Doc — M365 Teams Agent

This document outlines the architecture, integrations, and security design details for the Microsoft Teams integration backend.

## Architecture Diagram

The integration service functions as a webhook listener deployed to Azure (Azure Functions/App Service) handling chat prompts, querying M365 Graph, and persisting logs:

```mermaid
graph TD
    User[Microsoft Teams User] -->|Inputs Message| Bot[Teams Bot Interface / Teams Channel]
    Bot -->|HTTP POST Request| Webhook[FastAPI Webhook /api/teams/webhook]
    
    PowerAutomate[Power Automate Flow] -->|Webhook Call| Trigger[FastAPI Webhook /api/automate/trigger]
    
    Webhook -->|Get/Set Conversation State| Cosmos[(Azure Cosmos DB State Store)]
    Webhook -->|OAuth Client Token Request| AzureAD[Azure AD token authorization]
    Webhook -->|Reads Calendar Events| Graph[Microsoft Graph API]
    
    Webhook -->|Returns Adaptive Card Payload| Bot
    Bot -->|Renders Adaptive Card| User
```

---

## Technical Specifications

### 1. Webhook Routing & Azure Functions Wrapper
FastAPI acts as a serverless-friendly routing framework. In Azure production, these routes map directly to Azure Functions using WSGI/ASGI adapters, handling Teams Bot Framework telemetry calls.

### 2. Microsoft Graph API client
Uses `httpx` to implement OAuth 2.0 client credentials flow, fetching tenant-wide application-permission tokens. The client queries `/users/{id}/calendar/events` to scan schedules.

### 3. State Management (Azure Cosmos DB)
To support multi-turn dialogues across serverless cold starts, we implement state preservation. Each message payload contains a unique `conversation_id`, which maps to the Cosmos DB partition key, avoiding full database scans.

### 4. Integration via Power Automate
Power Automate workflows (e.g. triggering from Outlook incoming emails or SharePoint file uploads) trigger actions via HTTP POST to `/api/automate/trigger`. This endpoint processes metadata and routes alert cards to Teams channels asynchronously.

### 5. Azure Key Vault & Security
Secrets (App client credentials, Cosmos primary keys) are protected in Azure Key Vault. Environment values in the configuration refer to Key Vault secrets directly via application settings references.
