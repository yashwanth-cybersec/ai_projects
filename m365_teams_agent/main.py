import uuid
import logging
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Dict, Any, Optional
from m365_teams_agent.config import HOST, PORT, MOCK_MODE
from m365_teams_agent.db_helper import CosmosDBStateStore
from m365_teams_agent.graph_helper import MSGraphHelper
from m365_teams_agent.cards import AdaptiveCardGenerator

# Logging config
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("TeamsAgentService")

app = FastAPI(
    title="M365 Teams Agent Service",
    description="Backend API and webhook receiver for Microsoft Teams Bot integration using the M365 Agent Toolkit.",
    version="1.0.0"
)

# Initialize Helpers
db_store = CosmosDBStateStore()
graph_helper = MSGraphHelper()

# Request Models
class TeamsActivity(BaseModel):
    conversation_id: str
    user_upn: str
    text: str

class AutomateWebhookRequest(BaseModel):
    event_type: str
    source_user: str
    message: str

@app.get("/health", tags=["System"])
def health_check():
    """
    Health check status endpoint.
    """
    return {
        "status": "healthy",
        "mock_mode": MOCK_MODE,
        "cosmos_db_connected": not db_store.mock_mode,
        "msgraph_connected": not graph_helper.mock_mode
    }

@app.post("/api/teams/webhook", tags=["Teams Webhook"])
async def teams_webhook(activity: TeamsActivity):
    """
    Process incoming activities from Microsoft Teams channels.
    """
    logger.info(f"Incoming Teams Activity: user={activity.user_upn}, conversation={activity.conversation_id}, text={activity.text}")
    
    # 1. Fetch conversation history from Cosmos DB
    state = db_store.get_session_state(activity.conversation_id)
    state["turns"].append({"role": "user", "text": activity.text})
    
    response_payload: Dict[str, Any] = {}
    
    # 2. Decide response based on text trigger
    cleaned_text = activity.text.lower().strip()
    
    if "calendar" in cleaned_text or "meetings" in cleaned_text:
        # Fetch upcoming events via Microsoft Graph API
        events = await graph_helper.get_calendar_events(activity.user_upn)
        # Generate Adaptive Card
        card = AdaptiveCardGenerator.create_calendar_events_card(events)
        response_payload = {
            "type": "message",
            "text": "Here are your upcoming calendar events:",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": card
                }
            ]
        }
    elif "alert" in cleaned_text or "incident" in cleaned_text:
        # Generate a simulation alert card
        card = AdaptiveCardGenerator.create_alert_card(
            title="CRITICAL SECURITY ALERT: Unauthorized Outbound Connection",
            description="Process python.exe initiated outbound telemetry connection to malicious subnet.",
            severity="CRITICAL"
        )
        response_payload = {
            "type": "message",
            "text": "Security Alert Detected:",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": card
                }
            ]
        }
    else:
        # Return plain text default response
        bot_reply = f"Hello! I received your message: '{activity.text}'. Ask me for 'calendar' or 'alert' to see Adaptive Card layouts."
        response_payload = {
            "type": "message",
            "text": bot_reply
        }
        
    # 3. Save state update
    state["turns"].append({"role": "bot", "text": response_payload.get("text", "Adaptive Card Sent")})
    db_store.save_session_state(activity.conversation_id, state)
    
    return response_payload

@app.post("/api/automate/trigger", tags=["Power Automate Integration"])
async def power_automate_webhook(payload: AutomateWebhookRequest):
    """
    Processes incoming automation triggers from Power Automate flows (SharePoint / Outlook).
    """
    logger.info(f"Received webhook trigger from Power Automate: event={payload.event_type}, user={payload.source_user}")
    
    # Return formatted validation response
    return {
        "status": "triggered",
        "tracking_id": str(uuid.uuid4()),
        "processed_event": payload.event_type,
        "message": f"Successfully parsed Power Automate event from {payload.source_user}. Triggering notification."
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
