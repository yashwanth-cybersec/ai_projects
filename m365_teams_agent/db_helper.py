import logging
from typing import Dict, Any, Optional
from m365_teams_agent.config import MOCK_MODE, COSMOS_DB_ENDPOINT, COSMOS_DB_KEY, COSMOS_DB_DATABASE, COSMOS_DB_CONTAINER

logger = logging.getLogger("CosmosDBHelper")

class CosmosDBStateStore:
    def __init__(self):
        self.mock_mode = MOCK_MODE
        self.memory_db: Dict[str, Dict[str, Any]] = {}
        
        if not self.mock_mode:
            try:
                # Try importing Azure Cosmos library if available
                from azure.cosmos import CosmosClient, PartitionKey
                self.client = CosmosClient(COSMOS_DB_ENDPOINT, credential=COSMOS_DB_KEY)
                self.db = self.client.create_database_if_not_exists(id=COSMOS_DB_DATABASE)
                self.container = self.db.create_container_if_not_exists(
                    id=COSMOS_DB_CONTAINER,
                    partition_key=PartitionKey(path="/session_id")
                )
                logger.info("Successfully connected to Azure Cosmos DB.")
            except Exception as e:
                logger.error(f"Failed to connect to real Cosmos DB. Falling back to local memory: {str(e)}")
                self.mock_mode = True

    def get_session_state(self, session_id: str) -> Dict[str, Any]:
        """
        Retrieves active conversation state/turns.
        """
        if self.mock_mode:
            logger.info(f"[Mock] Reading state for session {session_id}")
            return self.memory_db.get(session_id, {"session_id": session_id, "turns": []})
        
        try:
            item = self.container.read_item(item=session_id, partition_key=session_id)
            return item
        except Exception:
            # Return fresh session schema
            return {"session_id": session_id, "turns": []}

    def save_session_state(self, session_id: str, state: Dict[str, Any]) -> None:
        """
        Saves updated conversation state/turns to persistent store.
        """
        if self.mock_mode:
            logger.info(f"[Mock] Writing state for session {session_id}")
            self.memory_db[session_id] = state
            return
        
        try:
            state["id"] = session_id  # Cosmos DB needs 'id'
            self.container.upsert_item(state)
            logger.info(f"Upserted Cosmos DB state for session: {session_id}")
        except Exception as e:
            logger.error(f"Failed to upsert item to Cosmos DB: {str(e)}")
