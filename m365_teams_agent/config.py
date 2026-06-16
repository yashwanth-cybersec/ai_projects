import os

# Server settings
PORT = int(os.getenv("TEAMS_PORT", 8080))
HOST = os.getenv("TEAMS_HOST", "127.0.0.1")

# M365 & OAuth Credentials (mapped from environment / Azure Key Vault references)
CLIENT_ID = os.getenv("AZURE_CLIENT_ID", "mock-client-id")
CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET", "mock-client-secret")
TENANT_ID = os.getenv("AZURE_TENANT_ID", "mock-tenant-id")

# Cosmos DB configuration
COSMOS_DB_ENDPOINT = os.getenv("COSMOS_DB_ENDPOINT", "https://mock-cosmos.documents.azure.com:443/")
COSMOS_DB_KEY = os.getenv("COSMOS_DB_KEY", "mock-key")
COSMOS_DB_DATABASE = "TeamsAgentDB"
COSMOS_DB_CONTAINER = "ConversationState"

# Toggle to enforce mock connections to MS Graph and Cosmos DB endpoints
MOCK_MODE = os.getenv("TEAMS_MOCK_MODE", "True").lower() == "true"
