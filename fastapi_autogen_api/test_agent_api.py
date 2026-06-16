import unittest
from fastapi.testclient import TestClient
from fastapi_autogen_api.main import app

class TestAgentAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_check(self):
        """
        Tests the service health check endpoint.
        """
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("mock_mode", data)

    def test_rest_task_execution(self):
        """
        Tests sending a prompt via the REST API endpoint.
        """
        payload = {"prompt": "Build a deployment config"}
        response = self.client.post("/api/v1/task", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "completed")
        self.assertEqual(data["prompt"], "Build a deployment config")
        self.assertIn("Planner", data["result"])
        self.assertIn("Executor", data["result"])

    def test_websocket_chat_streaming(self):
        """
        Tests connection and message streaming over the WebSocket endpoint.
        """
        try:
            with self.client.websocket_connect("/ws/chat") as websocket:
                # Send prompt
                websocket.send_text("Design an API gateway configuration")
                
                # Receive system commencement message
                commence_msg = websocket.receive_text()
                self.assertIn("Commencing task execution", commence_msg)
                
                # Collect streaming chunks
                chunks = []
                while True:
                    msg = websocket.receive_text()
                    chunks.append(msg)
                    if "Task run complete" in msg:
                        break
                
                joined_text = "".join(chunks)
                self.assertIn("Planner", joined_text)
                self.assertIn("Executor", joined_text)
        except Exception as e:
            self.fail(f"WebSocket execution test raised an exception: {str(e)}")

if __name__ == "__main__":
    unittest.main()
