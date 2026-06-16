import unittest
from fastapi.testclient import TestClient
from m365_teams_agent.main import app

class TestTeamsAgent(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_check(self):
        """
        Tests endpoint health validation status.
        """
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertTrue(data["mock_mode"])

    def test_teams_webhook_plain_text(self):
        """
        Tests Teams activity webhook with a simple query triggering text replies.
        """
        payload = {
            "conversation_id": "test-session-123",
            "user_upn": "testuser@company.com",
            "text": "Hello bot"
        }
        response = self.client.post("/api/teams/webhook", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["type"], "message")
        self.assertIn("Hello! I received your message", data["text"])
        self.assertNotIn("attachments", data)

    def test_teams_webhook_calendar_card(self):
        """
        Tests calendar prompt triggering the Microsoft Graph client and rendering Adaptive Cards.
        """
        payload = {
            "conversation_id": "test-session-123",
            "user_upn": "testuser@company.com",
            "text": "Show my calendar events"
        }
        response = self.client.post("/api/teams/webhook", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["type"], "message")
        self.assertIn("attachments", data)
        
        # Validate Adaptive Card attachment layout
        attachment = data["attachments"][0]
        self.assertEqual(attachment["contentType"], "application/vnd.microsoft.card.adaptive")
        
        card = attachment["content"]
        self.assertEqual(card["type"], "AdaptiveCard")
        self.assertEqual(card["version"], "1.4")
        self.assertTrue(len(card["body"]) > 2)
        self.assertEqual(card["body"][0]["text"], "Your Upcoming M365 Calendar Events")

    def test_teams_webhook_alert_card(self):
        """
        Tests security alert prompts triggering the threat incident Adaptive Card layout.
        """
        payload = {
            "conversation_id": "test-session-123",
            "user_upn": "testuser@company.com",
            "text": "Trigger test security alert"
        }
        response = self.client.post("/api/teams/webhook", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("attachments", data)
        
        card = data["attachments"][0]["content"]
        self.assertIn("CRITICAL SECURITY ALERT", card["body"][0]["text"])

    def test_power_automate_trigger(self):
        """
        Tests incoming Power Automate webhook triggers.
        """
        payload = {
            "event_type": "SharePointFileCreated",
            "source_user": "HR-Manager",
            "message": "New policy document uploaded."
        }
        response = self.client.post("/api/automate/trigger", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "triggered")
        self.assertIn("HR-Manager", data["message"])
        self.assertIn("tracking_id", data)

if __name__ == "__main__":
    unittest.main()
