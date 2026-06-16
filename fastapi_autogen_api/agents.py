import logging
import asyncio
from typing import AsyncGenerator, List, Dict
from fastapi_autogen_api.config import (
    MOCK_MODE,
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_API_VERSION,
    AZURE_OPENAI_MODEL
)

logger = logging.getLogger("AgentOrchestrator")

# Try importing autogen, fallback if not available
try:
    import autogen
    AUTOGEN_AVAILABLE = True
except ImportError:
    AUTOGEN_AVAILABLE = False

class SimulatedAgent:
    def __init__(self, name: str, system_message: str):
        self.name = name
        self.system_message = system_message

class MultiAgentOrchestrator:
    def __init__(self):
        self.mock_mode = MOCK_MODE or not AUTOGEN_AVAILABLE
        logger.info(f"Initializing MultiAgentOrchestrator (Mock Mode: {self.mock_mode})")
        
        if not self.mock_mode and AUTOGEN_AVAILABLE:
            # Configure real AutoGen agents
            self.llm_config = {
                "config_list": [
                    {
                        "model": AZURE_OPENAI_MODEL,
                        "api_type": "azure",
                        "api_key": AZURE_OPENAI_API_KEY,
                        "base_url": AZURE_OPENAI_ENDPOINT,
                        "api_version": AZURE_OPENAI_API_VERSION,
                    }
                ],
                "temperature": 0.7,
            }
            
            self.planner = autogen.AssistantAgent(
                name="Planner",
                system_message="Decompose the user request into small actionable steps and write a structured execution plan.",
                llm_config=self.llm_config,
            )
            
            self.executor = autogen.AssistantAgent(
                name="Executor",
                system_message="Execute the actions listed in the plan, simulate running tasks, and return results.",
                llm_config=self.llm_config,
            )
            
            self.user_proxy = autogen.UserProxyAgent(
                name="UserProxy",
                human_input_mode="NEVER",
                max_consecutive_auto_reply=3,
                code_execution_config={"use_docker": False}
            )
        else:
            # Configure simulated agents
            self.planner = SimulatedAgent(
                name="Planner",
                system_message="Mock Planner decomposes tasks."
            )
            self.executor = SimulatedAgent(
                name="Executor",
                system_message="Mock Executor runs tasks."
            )

    async def execute_task_stream(self, prompt: str) -> AsyncGenerator[str, None]:
        """
        Executes a task and streams the agent discussion transcript in real-time.
        """
        if self.mock_mode:
            logger.info("Executing task stream in MOCK mode.")
            # Simulate a multi-agent discussion transcript step-by-step
            yield "[Planner]: Analyzing task: '" + prompt + "'...\n"
            await asyncio.sleep(0.8)
            yield "[Planner]: Decomposing request into actionable steps:\n"
            yield "  1. Initialize session credentials and verify authentication.\n"
            yield "  2. Run security scans on inputs.\n"
            yield "  3. Deploy standard boilerplate handler.\n"
            await asyncio.sleep(1.2)
            
            yield "\n[Executor]: Received decomposition from Planner. Starting execution...\n"
            await asyncio.sleep(0.8)
            yield "[Executor]: Step 1 completed. Credentials initialized.\n"
            await asyncio.sleep(0.8)
            yield "[Executor]: Step 2 completed. No vulnerabilities found in inputs.\n"
            await asyncio.sleep(0.8)
            yield "[Executor]: Step 3 completed. Boilerplate endpoint active at /api/v1/health.\n"
            await asyncio.sleep(1.0)
            
            yield "\n[Planner]: Verified executor steps. Task completed successfully with zero errors.\n"
            yield "[System]: Execution finalized. Ready for next prompt.\n"
        else:
            logger.info("Executing task stream in REAL AutoGen mode.")
            # Real AutoGen GroupChat running. We intercept messages or capture stdout.
            # For streaming, we run the conversation in a separate thread and capture queue inputs.
            # To keep this clean, let's yield step-by-step updates.
            # In production, custom logger handlers or WebSockets stream the chat manager history.
            loop = asyncio.get_event_loop()
            
            # Setup GroupChat
            groupchat = autogen.GroupChat(
                agents=[self.user_proxy, self.planner, self.executor], 
                messages=[], 
                max_round=6
            )
            manager = autogen.GroupChatManager(groupchat=groupchat, llm_config=self.llm_config)
            
            # Run the chat in executor thread to not block FastAPI event loop
            def run_chat():
                self.user_proxy.initiate_chat(manager, message=prompt)
                return groupchat.messages

            messages = await loop.run_in_executor(None, run_chat)
            for msg in messages:
                sender = msg.get("name", "Agent")
                content = msg.get("content", "")
                yield f"[{sender}]: {content}\n\n"
