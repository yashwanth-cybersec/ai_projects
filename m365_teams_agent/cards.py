from typing import Dict, Any, List

class AdaptiveCardGenerator:
    @staticmethod
    def create_calendar_events_card(events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Creates an Adaptive Card payload rendering a list of calendar events.
        """
        body_elements = [
            {
                "type": "TextBlock",
                "text": "Your Upcoming M365 Calendar Events",
                "weight": "Bolder",
                "size": "Medium",
                "color": "Accent"
            },
            {
                "type": "TextBlock",
                "text": "Retrieved directly via Microsoft Graph API:",
                "isSubtle": True,
                "spacing": "None"
            }
        ]
        
        for idx, event in enumerate(events):
            subject = event.get("subject", "No Subject")
            start_time = event.get("start", {}).get("dateTime", "Unknown")
            location = event.get("location", {}).get("displayName", "Virtual")
            
            body_elements.append({
                "type": "Container",
                "spacing": "Medium",
                "separator": True if idx > 0 else False,
                "items": [
                    {
                        "type": "TextBlock",
                        "text": f"📅 **{subject}**",
                        "wrap": True,
                        "weight": "Bold"
                    },
                    {
                        "type": "FactSet",
                        "facts": [
                            {"title": "Time:", "value": start_time},
                            {"title": "Location:", "value": location}
                        ]
                    }
                ]
            })

        return {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4",
            "body": body_elements,
            "actions": [
                {
                    "type": "Action.OpenUrl",
                    "title": "Open Calendar in Outlook",
                    "url": "https://outlook.office.com/calendar"
                }
            ]
        }

    @staticmethod
    def create_alert_card(title: str, description: str, severity: str) -> Dict[str, Any]:
        """
        Creates an Adaptive Card representing a system cyber defense threat alert.
        """
        color = "Attention" if severity.upper() == "CRITICAL" else "Warning"
        
        return {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4",
            "body": [
                {
                    "type": "TextBlock",
                    "text": f"🚨 {title}",
                    "weight": "Bolder",
                    "size": "Medium",
                    "color": color
                },
                {
                    "type": "TextBlock",
                    "text": description,
                    "wrap": True
                },
                {
                    "type": "FactSet",
                    "facts": [
                        {"title": "Severity:", "value": severity},
                        {"title": "Orchestrator Source:", "value": "Autonomous Cyber Defense"}
                    ]
                }
            ],
            "actions": [
                {
                    "type": "Action.Submit",
                    "title": "Acknowledge Incident",
                    "data": {"action": "acknowledge", "incident_id": "INC-88910"}
                }
            ]
        }
