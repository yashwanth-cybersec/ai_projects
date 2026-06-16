import logging
from typing import Dict, List, Any
import httpx
from m365_teams_agent.config import MOCK_MODE, CLIENT_ID, CLIENT_SECRET, TENANT_ID

logger = logging.getLogger("MicrosoftGraphHelper")

class MSGraphHelper:
    def __init__(self):
        self.mock_mode = MOCK_MODE
        self.authority_url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
        self.graph_base_url = "https://graph.microsoft.com/v1.0"

    async def acquire_access_token(self) -> str:
        """
        Retrieves access token via OAuth 2.0 client credentials flow.
        """
        if self.mock_mode:
            logger.info("[Mock] Acquired OAuth 2.0 token: mock-access-token-jwt")
            return "mock-access-token-jwt"
        
        try:
            payload = {
                "client_id": CLIENT_ID,
                "scope": "https://graph.microsoft.com/.default",
                "client_secret": CLIENT_SECRET,
                "grant_type": "client_credentials"
            }
            async with httpx.AsyncClient() as client:
                response = await client.post(self.authority_url, data=payload)
                if response.status_code == 200:
                    data = response.json()
                    logger.info("Successfully authenticated via Azure OAuth credentials.")
                    return data["access_token"]
                else:
                    logger.error(f"OAuth failed with code {response.status_code}: {response.text}")
                    return "fallback-mock-token"
        except Exception as e:
            logger.error(f"Error during OAuth transaction: {str(e)}")
            return "fallback-mock-token"

    async def get_calendar_events(self, user_principal_name: str) -> List[Dict[str, Any]]:
        """
        Reads user calendar events using MS Graph API.
        """
        if self.mock_mode:
            logger.info(f"[Mock] Reading calendar events for user: {user_principal_name}")
            return [
                {
                    "subject": "AI Multi-Agent Architecture Review",
                    "start": {"dateTime": "2026-06-16T14:00:00", "timeZone": "UTC"},
                    "end": {"dateTime": "2026-06-16T15:00:00", "timeZone": "UTC"},
                    "location": {"displayName": "Microsoft Teams Room"}
                },
                {
                    "subject": "FastAPI + AutoGen Deployment Sync",
                    "start": {"dateTime": "2026-06-16T16:30:00", "timeZone": "UTC"},
                    "end": {"dateTime": "2026-06-16T17:00:00", "timeZone": "UTC"},
                    "location": {"displayName": "Virtual"}
                }
            ]
        
        try:
            token = await self.acquire_access_token()
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            url = f"{self.graph_base_url}/users/{user_principal_name}/calendar/events"
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    events = response.json().get("value", [])
                    return events
                else:
                    logger.error(f"Graph API returned status {response.status_code}: {response.text}")
                    return []
        except Exception as e:
            logger.error(f"Error calling Graph API calendar endpoint: {str(e)}")
            return []
